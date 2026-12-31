"""The RuneCast Home Assistant integration."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta
from functools import partial
import json
import logging
import time
from typing import Any

import voluptuous as vol

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry, SOURCE_INTEGRATION_DISCOVERY
from homeassistant.const import EVENT_STATE_CHANGED, Platform
from homeassistant.core import Event, HomeAssistant, ServiceCall, callback
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    discovery_flow,
    entity_registry as er,
)
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from .const import (
    ACTION_LABELS,
    APPLE_TV_POLL_SECONDS,
    APPLE_TV_WAIT_SECONDS,
    PLEX_ANDROID_APP,
    PLEX_ANDROID_LINK,
    PLEX_CONNECT_SECONDS,
    ATTR_ACTION_TYPE,
    ATTR_DEVICE_PREFIX,
    ATTR_MEDIA,
    ATTR_PAYLOAD,
    ATTR_SLEEP_MINUTES,
    ATTR_SPEAKER_OVERRIDE,
    ATTR_TARGET_PLAYER,
    ATTR_VOLUME,
    CONF_ALLOWED_PLAYERS,
    CONF_APPLE_TV_REMOTE,
    AUDIO_START_SECONDS,
    CARD_RESUME_SECONDS,
    CONF_DEBOUNCE_SECONDS,
    CONF_DEFAULT_PLAYER,
    CONF_ENTRY_TYPE,
    CONF_HUB_ENTRY_ID,
    CONF_LED_LIGHT,
    CONF_PLEX_FILMS_LIBRARY,
    CONF_PLEX_SCAN_BUTTON,
    CONF_PLEX_TV_LIBRARY,
    CONF_READER_AREA,
    CONF_READER_AUDIO_ENABLED,
    CONF_READER_CONTROLS_ENABLED,
    CONF_READER_DEVICE,
    CONF_READER_LED,
    CONF_READER_LED_EFFECT,
    CONF_READER_LED_FLASH_SECONDS,
    CONF_READER_LED_IDLE_ACTION,
    CONF_READER_LED_MODE,
    CONF_READER_NAME,
    CONF_READER_ON_TV_END,
    CONF_READER_ON_TV_PAUSE,
    CONF_READER_ON_VIDEO_END,
    CONF_READER_ON_VIDEO_PAUSE,
    CONF_READER_PLAYER,
    CONF_READER_PLEX_FILMS_LIBRARY,
    CONF_READER_PLEX_TV_LIBRARY,
    CONF_READER_PRE_AUDIO_ACTION,
    CONF_READER_PRE_TV_ACTION,
    CONF_READER_PRE_VIDEO_ACTION,
    CONF_READER_ROLE,
    CONF_READER_ROLE_LABEL,
    CONF_READER_RUNEBOUND,
    CONF_READER_SCENES_ENABLED,
    CONF_READER_TESTING_MODE,
    CONF_READER_TV_POWER,
    CONF_READER_VIDEO_ENABLED,
    CONF_READER_VIDEO_END_TIMEOUT,
    CONF_READER_VIDEO_PLAYER,
    CONF_READER_VOLUME,
    CONF_READERS,
    CONF_SCREENS,
    CONF_SPEAKERS,
    DEFAULT_DEBOUNCE_SECONDS,
    DEFAULT_LED_FLASH_SECONDS,
    DEFAULT_LED_IDLE_ACTION,
    DEFAULT_LED_MODE,
    DEFAULT_PLEX_FILMS_LIBRARY,
    DEFAULT_PLEX_TV_LIBRARY,
    DEFAULT_READER_VOLUME,
    DEFAULT_RGB,
    DEFAULT_RUNEBOUND_MODE,
    DEFAULT_VIDEO_END_TIMEOUT,
    DOMAIN,
    ENTRY_TYPE_HUB,
    ENTRY_TYPE_READER,
    EVENT_SHARD_SCANNED,
    LED_IDLE_DIM_AMBER,
    LED_IDLE_OFF,
    LED_MODE_FLASH_RESTORE,
    LED_MODE_PERSISTENT,
    SERVICE_PLAY_SHARD,
    SERVICE_WRITE_SHARD,
    SIGNAL_LIBRARY_CHANGED,
    SIGNAL_READERS_CHANGED,
    SIGNAL_SHARD_SCANNED,
)
from .library import (
    classify_nfc_tag,
    library_category_for_type,
    normalize_uid,
    shard_item_to_payload,
    uid_cache_action_for_writer_status,
)
from .library_store import async_get_library
from .ndef import (
    ShardPayload,
    category_rgb,
    encode_shard_payload,
    parse_plex_media_spec,
    parse_shard_payload,
)
from .panel import async_register_panel_and_ws, async_unregister_panel
from .discovery import DiscoveredRuneDevice, format_reader_title
from .media_setup import (
    AUDIO_ONLY_PLATFORMS,
    KIND_ANDROID_TV,
    KIND_APPLE_TV,
    KIND_DIRECT,
    make_screen,
    normalize_screens,
    normalize_speakers,
    starting_media,
)
from .plex_link import find_plex_page, same_film
from .registry import (
    describe_media_players,
    discover_rune_devices,
    find_device_entity,
    find_wled_selects,
)
from .routing import (
    ReaderRoute,
    build_light_restore_call,
    build_light_turn_on_data,
    clamp_quiet_volume,
    describe_dry_run_action,
    is_quiet_time,
    is_shard_allowed,
    is_toggle_entity,
    merge_reader_maps,
    normalize_quiet_and_preset_settings,
    parse_action_spec,
    resolve_action_call,
    resolve_effective_volume,
    resolve_reader_route,
    shard_group_for_type,
)

_LOGGER = logging.getLogger(__name__)

EVENT_TAG_SCANNED = "tag_scanned"
# Let the Forge's UID / NDEF entities settle after it reports DONE
WRITER_CACHE_SYNC_SECONDS = 1.0
HUB_PLATFORMS: list[Platform] = [Platform.SENSOR]
READER_PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.SELECT,
    Platform.SWITCH,
    Platform.NUMBER,
]


def _entry_config(entry: ConfigEntry) -> dict[str, Any]:
    return {**entry.data, **entry.options}


def _domain_store(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    store = hass.data.setdefault(DOMAIN, {})
    store.setdefault("runtimes", {})
    store.setdefault("readers", {})
    store.setdefault("uid_cache", {})
    return store


def get_all_configured_readers(
    hass: HomeAssistant,
    hub_entry: ConfigEntry | None = None,
) -> dict[str, Any]:
    """Return merged reader routing dicts from hub options and Reader entries."""
    store = _domain_store(hass)
    hub_readers = hub_entry.options.get(CONF_READERS) if hub_entry is not None else None
    return merge_reader_maps(hub_readers, store["readers"])


def get_hub_allowed_players(hass: HomeAssistant) -> list[str]:
    """Return the players offered in dropdowns (empty = auto MA + TVs)."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB) == ENTRY_TYPE_HUB:
            merged = _entry_config(entry)
            if CONF_SPEAKERS in merged:
                rows = normalize_speakers(merged[CONF_SPEAKERS]) + normalize_screens(
                    merged.get(CONF_SCREENS)
                )
                return [row["entity_id"] for row in rows]
            raw = merged.get(CONF_ALLOWED_PLAYERS)
            if isinstance(raw, list):
                return [str(eid) for eid in raw if eid]
    return []


def get_media_setup(
    hass: HomeAssistant, hub_entry: ConfigEntry | None
) -> dict[str, Any]:
    """Return the Speakers & Screens list.

    Until it has been saved once, it is worked out from the players that
    readers and the old speaker filter already use. Nothing is stored.
    """
    config = _entry_config(hub_entry) if hub_entry is not None else {}
    if CONF_SPEAKERS in config or CONF_SCREENS in config:
        return {
            "saved": True,
            "speakers": normalize_speakers(config.get(CONF_SPEAKERS)),
            "screens": normalize_screens(config.get(CONF_SCREENS)),
        }
    readers = get_all_configured_readers(hass, hub_entry)
    return {
        "saved": False,
        **starting_media(
            describe_media_players(hass),
            [cfg for cfg in readers.values() if isinstance(cfg, dict)],
            default_player=str(config.get(CONF_DEFAULT_PLAYER) or ""),
            allowed_players=config.get(CONF_ALLOWED_PLAYERS) or [],
            apple_tv_remote=str(config.get(CONF_APPLE_TV_REMOTE) or ""),
        ),
    }


def _sync_reader_store(hass: HomeAssistant, entry: ConfigEntry) -> str:
    """Copy a Reader ConfigEntry's effective settings into runtime memory."""
    store = _domain_store(hass)
    merged = _entry_config(entry)
    device_id = str(merged[CONF_READER_DEVICE])
    reader_cfg: dict[str, Any] = {
        CONF_READER_PLAYER: merged.get(CONF_READER_PLAYER),
        CONF_READER_RUNEBOUND: bool(
            merged.get(CONF_READER_RUNEBOUND, DEFAULT_RUNEBOUND_MODE)
        ),
        CONF_READER_VOLUME: int(
            merged.get(CONF_READER_VOLUME, DEFAULT_READER_VOLUME) or 0
        ),
    }
    led_val = merged.get(CONF_READER_LED)
    reader_cfg[CONF_READER_LED] = led_val.strip() if isinstance(led_val, str) else ""
    reader_cfg[CONF_READER_LED_MODE] = str(
        merged.get(CONF_READER_LED_MODE) or DEFAULT_LED_MODE
    ).strip()
    raw_fs = merged.get(CONF_READER_LED_FLASH_SECONDS, DEFAULT_LED_FLASH_SECONDS)
    try:
        reader_cfg[CONF_READER_LED_FLASH_SECONDS] = max(
            1, min(15, int(DEFAULT_LED_FLASH_SECONDS if raw_fs is None else raw_fs))
        )
    except (TypeError, ValueError):
        reader_cfg[CONF_READER_LED_FLASH_SECONDS] = DEFAULT_LED_FLASH_SECONDS
    fx_val = merged.get(CONF_READER_LED_EFFECT)
    reader_cfg[CONF_READER_LED_EFFECT] = fx_val.strip() if isinstance(fx_val, str) else ""
    reader_cfg[CONF_READER_LED_IDLE_ACTION] = str(
        merged.get(CONF_READER_LED_IDLE_ACTION) or DEFAULT_LED_IDLE_ACTION
    ).strip()
    vid_val = merged.get(CONF_READER_VIDEO_PLAYER)
    reader_cfg[CONF_READER_VIDEO_PLAYER] = vid_val.strip() if isinstance(vid_val, str) else ""
    pre_val = merged.get(CONF_READER_PRE_VIDEO_ACTION)
    reader_cfg[CONF_READER_PRE_VIDEO_ACTION] = pre_val.strip() if isinstance(pre_val, str) else ""
    tv_pwr = merged.get(CONF_READER_TV_POWER)
    reader_cfg[CONF_READER_TV_POWER] = tv_pwr.strip() if isinstance(tv_pwr, str) else ""
    pre_tv = merged.get(CONF_READER_PRE_TV_ACTION)
    reader_cfg[CONF_READER_PRE_TV_ACTION] = pre_tv.strip() if isinstance(pre_tv, str) else ""
    on_pause = merged.get(CONF_READER_ON_VIDEO_PAUSE)
    reader_cfg[CONF_READER_ON_VIDEO_PAUSE] = on_pause.strip() if isinstance(on_pause, str) else ""
    on_end = merged.get(CONF_READER_ON_VIDEO_END)
    reader_cfg[CONF_READER_ON_VIDEO_END] = on_end.strip() if isinstance(on_end, str) else ""
    on_tv_pause = merged.get(CONF_READER_ON_TV_PAUSE)
    reader_cfg[CONF_READER_ON_TV_PAUSE] = on_tv_pause.strip() if isinstance(on_tv_pause, str) else ""
    on_tv_end = merged.get(CONF_READER_ON_TV_END)
    reader_cfg[CONF_READER_ON_TV_END] = on_tv_end.strip() if isinstance(on_tv_end, str) else ""
    raw_to = merged.get(CONF_READER_VIDEO_END_TIMEOUT, DEFAULT_VIDEO_END_TIMEOUT)
    try:
        reader_cfg[CONF_READER_VIDEO_END_TIMEOUT] = max(0, min(180, int(DEFAULT_VIDEO_END_TIMEOUT if raw_to is None else raw_to)))
    except (TypeError, ValueError):
        reader_cfg[CONF_READER_VIDEO_END_TIMEOUT] = DEFAULT_VIDEO_END_TIMEOUT
    pre_aud = merged.get(CONF_READER_PRE_AUDIO_ACTION)
    reader_cfg[CONF_READER_PRE_AUDIO_ACTION] = pre_aud.strip() if isinstance(pre_aud, str) else ""
    pf_val = merged.get(CONF_READER_PLEX_FILMS_LIBRARY)
    reader_cfg[CONF_READER_PLEX_FILMS_LIBRARY] = pf_val.strip() if isinstance(pf_val, str) else ""
    pt_val = merged.get(CONF_READER_PLEX_TV_LIBRARY)
    reader_cfg[CONF_READER_PLEX_TV_LIBRARY] = pt_val.strip() if isinstance(pt_val, str) else ""
    reader_cfg[CONF_READER_AUDIO_ENABLED] = bool(merged.get(CONF_READER_AUDIO_ENABLED, True))
    reader_cfg[CONF_READER_VIDEO_ENABLED] = bool(merged.get(CONF_READER_VIDEO_ENABLED, True))
    reader_cfg[CONF_READER_CONTROLS_ENABLED] = bool(merged.get(CONF_READER_CONTROLS_ENABLED, True))
    reader_cfg[CONF_READER_SCENES_ENABLED] = bool(merged.get(CONF_READER_SCENES_ENABLED, True))
    reader_cfg[CONF_READER_TESTING_MODE] = bool(merged.get(CONF_READER_TESTING_MODE, False))
    store["readers"][device_id] = reader_cfg
    return device_id


def _prune_hub_reader_override(hass: HomeAssistant, device_id: str) -> None:
    """Remove any stale hub-level route duplicate for a device_id."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB) != ENTRY_TYPE_HUB:
            continue
        readers = entry.options.get(CONF_READERS)
        if not isinstance(readers, dict) or device_id not in readers:
            continue
        updated_opts = dict(entry.options)
        updated_readers = dict(readers)
        updated_readers.pop(device_id, None)
        updated_opts[CONF_READERS] = updated_readers
        hass.config_entries.async_update_entry(entry, options=updated_opts)


def async_update_reader_settings(
    hass: HomeAssistant,
    entry: ConfigEntry,
    updates: dict[str, Any],
) -> None:
    """Persist partial updates to a Reader ConfigEntry's options."""
    merged = {**_entry_config(entry), **updates}
    new_opts: dict[str, Any] = {
        CONF_READER_PLAYER: merged.get(CONF_READER_PLAYER, ""),
        CONF_READER_RUNEBOUND: bool(
            merged.get(CONF_READER_RUNEBOUND, DEFAULT_RUNEBOUND_MODE)
        ),
        CONF_READER_VOLUME: int(
            merged.get(CONF_READER_VOLUME, DEFAULT_READER_VOLUME) or 0
        ),
    }
    led_val = merged.get(CONF_READER_LED)
    new_opts[CONF_READER_LED] = led_val.strip() if isinstance(led_val, str) else ""
    new_opts[CONF_READER_LED_MODE] = str(
        merged.get(CONF_READER_LED_MODE) or DEFAULT_LED_MODE
    ).strip()
    raw_fs = merged.get(CONF_READER_LED_FLASH_SECONDS, DEFAULT_LED_FLASH_SECONDS)
    try:
        new_opts[CONF_READER_LED_FLASH_SECONDS] = max(
            1, min(15, int(DEFAULT_LED_FLASH_SECONDS if raw_fs is None else raw_fs))
        )
    except (TypeError, ValueError):
        new_opts[CONF_READER_LED_FLASH_SECONDS] = DEFAULT_LED_FLASH_SECONDS
    fx_val = merged.get(CONF_READER_LED_EFFECT)
    new_opts[CONF_READER_LED_EFFECT] = fx_val.strip() if isinstance(fx_val, str) else ""
    new_opts[CONF_READER_LED_IDLE_ACTION] = str(
        merged.get(CONF_READER_LED_IDLE_ACTION) or DEFAULT_LED_IDLE_ACTION
    ).strip()
    vid_val = merged.get(CONF_READER_VIDEO_PLAYER)
    new_opts[CONF_READER_VIDEO_PLAYER] = vid_val.strip() if isinstance(vid_val, str) else ""
    pre_val = merged.get(CONF_READER_PRE_VIDEO_ACTION)
    new_opts[CONF_READER_PRE_VIDEO_ACTION] = pre_val.strip() if isinstance(pre_val, str) else ""
    tv_pwr = merged.get(CONF_READER_TV_POWER)
    new_opts[CONF_READER_TV_POWER] = tv_pwr.strip() if isinstance(tv_pwr, str) else ""
    pre_tv = merged.get(CONF_READER_PRE_TV_ACTION)
    new_opts[CONF_READER_PRE_TV_ACTION] = pre_tv.strip() if isinstance(pre_tv, str) else ""
    on_pause = merged.get(CONF_READER_ON_VIDEO_PAUSE)
    new_opts[CONF_READER_ON_VIDEO_PAUSE] = on_pause.strip() if isinstance(on_pause, str) else ""
    on_end = merged.get(CONF_READER_ON_VIDEO_END)
    new_opts[CONF_READER_ON_VIDEO_END] = on_end.strip() if isinstance(on_end, str) else ""
    on_tv_pause = merged.get(CONF_READER_ON_TV_PAUSE)
    new_opts[CONF_READER_ON_TV_PAUSE] = on_tv_pause.strip() if isinstance(on_tv_pause, str) else ""
    on_tv_end = merged.get(CONF_READER_ON_TV_END)
    new_opts[CONF_READER_ON_TV_END] = on_tv_end.strip() if isinstance(on_tv_end, str) else ""
    raw_to = merged.get(CONF_READER_VIDEO_END_TIMEOUT, DEFAULT_VIDEO_END_TIMEOUT)
    try:
        new_opts[CONF_READER_VIDEO_END_TIMEOUT] = max(0, min(180, int(DEFAULT_VIDEO_END_TIMEOUT if raw_to is None else raw_to)))
    except (TypeError, ValueError):
        new_opts[CONF_READER_VIDEO_END_TIMEOUT] = DEFAULT_VIDEO_END_TIMEOUT
    pre_aud = merged.get(CONF_READER_PRE_AUDIO_ACTION)
    new_opts[CONF_READER_PRE_AUDIO_ACTION] = pre_aud.strip() if isinstance(pre_aud, str) else ""
    pf_val = merged.get(CONF_READER_PLEX_FILMS_LIBRARY)
    new_opts[CONF_READER_PLEX_FILMS_LIBRARY] = pf_val.strip() if isinstance(pf_val, str) else ""
    pt_val = merged.get(CONF_READER_PLEX_TV_LIBRARY)
    new_opts[CONF_READER_PLEX_TV_LIBRARY] = pt_val.strip() if isinstance(pt_val, str) else ""
    new_opts[CONF_READER_AUDIO_ENABLED] = bool(merged.get(CONF_READER_AUDIO_ENABLED, True))
    new_opts[CONF_READER_VIDEO_ENABLED] = bool(merged.get(CONF_READER_VIDEO_ENABLED, True))
    new_opts[CONF_READER_CONTROLS_ENABLED] = bool(merged.get(CONF_READER_CONTROLS_ENABLED, True))
    new_opts[CONF_READER_SCENES_ENABLED] = bool(merged.get(CONF_READER_SCENES_ENABLED, True))
    new_opts[CONF_READER_TESTING_MODE] = bool(merged.get(CONF_READER_TESTING_MODE, False))
    new_opts.update(normalize_quiet_and_preset_settings(merged))
    hass.config_entries.async_update_entry(entry, options=new_opts)
    device_id = merged.get(CONF_READER_DEVICE)
    if device_id:
        _prune_hub_reader_override(hass, str(device_id))


class RuneCastRuntime:
    """Runtime coordinator for a single RuneCast config entry."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._last_scan_key: str = ""
        self._last_scan_ts: float = 0.0
        self._sleep_cancels: dict[str, Any] = {}
        self._pending_burns: dict[str, dict[str, str]] = {}
        self._video_sessions: dict[str, dict[str, Any]] = {}
        # What each Runebound reader's card is playing, so it can carry on
        self._audio_sessions: dict[str, dict[str, Any]] = {}
        self._led_restore_cancels: dict[str, Any] = {}
        self._led_snapshots: dict[str, dict[str, Any]] = {}
        self._uid_shard_cache: dict[str, ShardPayload] = {}
        self._uid_sync_cancels: dict[str, Any] = {}
        self._unsubs: list[Any] = []

    @property
    def config(self) -> dict[str, Any]:
        return _entry_config(self.entry)

    @property
    def effective_config(self) -> dict[str, Any]:
        return {
            **self.config,
            CONF_READERS: get_all_configured_readers(self.hass, self.entry),
        }

    def _trigger_reader_discoveries(self) -> None:
        configured = get_all_configured_readers(self.hass, self.entry)
        reader_entry_ids = {
            str(e.data.get(CONF_READER_DEVICE))
            for e in self.hass.config_entries.async_entries(DOMAIN)
            if e.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_READER
            and e.data.get(CONF_READER_DEVICE)
        }
        detected = discover_rune_devices(
            self.hass,
            configured_readers=configured,
            hub_default_player=self.config.get(CONF_DEFAULT_PLAYER),
        )
        for dev in detected:
            if dev.device_id in reader_entry_ids:
                self._sync_reader_role(dev)
                continue
            existing_cfg = configured.get(dev.device_id)
            suggested_player = (
                existing_cfg.get(CONF_READER_PLAYER)
                if isinstance(existing_cfg, dict)
                else None
            ) or dev.suggested_player or ""
            discovery_flow.async_create_flow(
                self.hass,
                DOMAIN,
                context={"source": SOURCE_INTEGRATION_DISCOVERY},
                data={
                    CONF_HUB_ENTRY_ID: self.entry.entry_id,
                    CONF_READER_DEVICE: dev.device_id,
                    CONF_READER_NAME: dev.name,
                    CONF_READER_ROLE: dev.role,
                    CONF_READER_ROLE_LABEL: dev.role_label,
                    CONF_READER_AREA: dev.area_name or "Unassigned",
                    CONF_READER_PLAYER: suggested_player,
                    CONF_READER_LED: dev.detected_led or "",
                },
            )

    @callback
    def _sync_reader_role(self, dev: DiscoveredRuneDevice) -> None:
        """Correct readers saved with the wrong type (RuneTaps saved as RuneBoxes)."""
        for entry in self.hass.config_entries.async_entries(DOMAIN):
            if (
                entry.data.get(CONF_ENTRY_TYPE) != ENTRY_TYPE_READER
                or entry.data.get(CONF_READER_DEVICE) != dev.device_id
                or entry.data.get(CONF_READER_ROLE) == dev.role
            ):
                continue
            old_title = format_reader_title(
                entry.data.get(CONF_READER_ROLE_LABEL, ""),
                entry.data.get(CONF_READER_NAME, ""),
            )
            self.hass.config_entries.async_update_entry(
                entry,
                data={
                    **entry.data,
                    CONF_READER_ROLE: dev.role,
                    CONF_READER_ROLE_LABEL: dev.role_label,
                },
                # Leave a title the user has changed alone
                title=format_reader_title(
                    dev.role_label, entry.data.get(CONF_READER_NAME, "")
                )
                if entry.title == old_title
                else entry.title,
            )

    @callback
    def _handle_registry_updated(self, _event: Event) -> None:
        self._trigger_reader_discoveries()

    async def async_start(self) -> None:
        self._unsubs.append(
            self.hass.bus.async_listen(EVENT_TAG_SCANNED, self._handle_tag_scanned)
        )
        self._unsubs.append(
            self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._handle_state_changed)
        )
        self._unsubs.append(
            self.hass.bus.async_listen(
                er.EVENT_ENTITY_REGISTRY_UPDATED, self._handle_registry_updated
            )
        )
        self._unsubs.append(
            self.hass.bus.async_listen(
                dr.EVENT_DEVICE_REGISTRY_UPDATED, self._handle_registry_updated
            )
        )
        self._trigger_reader_discoveries()

    async def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        for player in list(self._sleep_cancels):
            self._cancel_sleep_timer(player)
        self._pending_burns.clear()
        for dev_id in list(self._video_sessions):
            self._cancel_video_end_timer(dev_id)
        self._video_sessions.clear()
        self._audio_sessions.clear()
        # Put any light that is mid-flash back before we stop
        for cancel in list(self._led_restore_cancels.values()):
            cancel()
        self._led_restore_cancels.clear()
        for light in list(self._led_snapshots):
            await self._restore_light(light)
        for cancel in list(self._uid_sync_cancels.values()):
            cancel()
        self._uid_sync_cancels.clear()

    async def _invoke_entity_action(
        self,
        action_spec: str | None,
        *,
        default_verb: str = "on",
        force_turn_off: bool = False,
    ) -> None:
        resolved = resolve_action_call(
            action_spec, default_verb=default_verb, force_turn_off=force_turn_off
        )
        if resolved is None:
            return
        domain, service, entity_id = resolved
        await self.hass.services.async_call(
            domain, service, {"entity_id": entity_id}, blocking=False
        )

    def _cancel_video_end_timer(self, device_id: str) -> None:
        session = self._video_sessions.get(device_id)
        if session and session.get("end_timer_cancel") is not None:
            session["end_timer_cancel"]()
            session["end_timer_cancel"] = None

    def _schedule_video_end_timer(self, device_id: str, minutes: int) -> None:
        self._cancel_video_end_timer(device_id)
        session = self._video_sessions.get(device_id)
        if session is None or minutes <= 0:
            return

        @callback
        def _timeout(_now: Any) -> None:
            s = self._video_sessions.get(device_id)
            if s is not None:
                s["end_timer_cancel"] = None
            self.hass.async_create_task(self._end_video_session(device_id))

        session["end_timer_cancel"] = async_call_later(
            self.hass, timedelta(minutes=minutes), _timeout
        )

    async def _pause_video_session(self, device_id: str) -> None:
        session = self._video_sessions.get(device_id)
        if session is None or session.get("paused"):
            return
        session["paused"] = True
        route: ReaderRoute = session["route"]
        pause_action = session.get("pause_action")
        if pause_action:
            await self._invoke_entity_action(pause_action, default_verb="on")
        if route.video_end_timeout > 0:
            self._schedule_video_end_timer(device_id, route.video_end_timeout)

    async def _resume_video_session(self, device_id: str) -> None:
        session = self._video_sessions.get(device_id)
        if session is None:
            return
        self._cancel_video_end_timer(device_id)
        was_paused = bool(session.get("paused"))
        session["paused"] = False
        mode_action = session.get("mode_entity")
        if was_paused and mode_action:
            parsed = parse_action_spec(mode_action, default_verb="on")
            if parsed and is_toggle_entity(parsed[0]) and parsed[1] == "on":
                await self._invoke_entity_action(mode_action, default_verb="on")

    async def _end_video_session(self, device_id: str) -> None:
        self._cancel_video_end_timer(device_id)
        session = self._video_sessions.pop(device_id, None)
        if session is None:
            return
        mode_action = session.get("mode_entity")
        if mode_action:
            parsed = parse_action_spec(mode_action, default_verb="on")
            if parsed and is_toggle_entity(parsed[0]) and parsed[1] == "on":
                await self._invoke_entity_action(parsed[0], force_turn_off=True)
        end_action = session.get("end_action")
        if end_action:
            await self._invoke_entity_action(end_action, default_verb="off")

    def _cancel_sleep_timer(self, player: str) -> None:
        if (cancel := self._sleep_cancels.pop(player, None)) is not None:
            cancel()

    def _schedule_sleep_timer(self, player: str, minutes: int) -> None:
        """Pause one player after a delay. Each player has its own timer."""
        self._cancel_sleep_timer(player)
        if minutes <= 0:
            return

        @callback
        def _finish(_now: Any) -> None:
            self._sleep_cancels.pop(player, None)
            self.hass.async_create_task(
                self.hass.services.async_call(
                    "media_player",
                    "media_pause",
                    {"entity_id": player},
                    blocking=False,
                )
            )

        self._sleep_cancels[player] = async_call_later(
            self.hass, timedelta(minutes=minutes), _finish
        )

    def _now_playing(self, player: str) -> tuple[Any, Any]:
        """Identify what a player has loaded; ``(None, None)`` if it doesn't say."""
        st = self.hass.states.get(player)
        attrs = st.attributes if st is not None else {}
        return attrs.get("media_content_id"), attrs.get("media_title")

    def _start_audio_session(self, device_id: str, key: str, target: str) -> None:
        """Remember what a Runebound reader's card has just been asked to play."""
        self._audio_sessions[device_id] = {
            "key": key,
            "target": target,
            "requested": time.monotonic(),
            "started": False,
            "content": self._now_playing(target),
            "lifted": None,
        }

    def _should_carry_on(self, device_id: str, key: str, target: str | None) -> bool:
        """Whether a card that has been read again should not start afresh."""
        session = self._audio_sessions.get(device_id)
        st = self.hass.states.get(target) if target else None
        if (
            session is None
            or st is None
            or session["key"] != key
            or session["target"] != target
        ):
            return False
        lifted = session["lifted"]
        if lifted is None:
            # The reader lost sight of the card or restarted: let the music be
            return st.state == "playing"
        if time.monotonic() - lifted > CARD_RESUME_SECONDS:
            return False
        content = self._now_playing(st.entity_id)
        if session["started"] and any(content) and content != session["content"]:
            # Something else has been played on this speaker since
            return False
        # Music Assistant keeps its place after going idle; other players don't
        return st.state in {"playing", "paused"} or (
            st.state == "idle" and self._platform_of(st.entity_id) == "music_assistant"
        )

    async def _track_audio_sessions(self, player: str, started_playing: bool) -> None:
        """Note when a card's music starts, and stop it if the card has gone."""
        for session in list(self._audio_sessions.values()):
            if session["target"] != player or session["started"]:
                continue
            content = self._now_playing(player)
            if not started_playing and content == session["content"]:
                continue
            if session["lifted"] is None:
                session["started"] = True
            elif time.monotonic() - session["requested"] <= AUDIO_START_SECONDS:
                # The card was lifted while its music was still loading
                session["started"] = True
                session["content"] = content
                await self.hass.services.async_call(
                    "media_player", "media_pause", {"entity_id": player}, blocking=False
                )

    def _is_quiet_now(self, route: ReaderRoute | None) -> bool:
        now = dt_util.now()
        return is_quiet_time(route, now.hour * 60 + now.minute)

    def _playback_limits(
        self,
        shard: ShardPayload,
        route: ReaderRoute | None,
        target: str | None,
        volume_override: int | None = None,
        sleep_override: int | None = None,
    ) -> tuple[int, int]:
        """Return the volume and sleep minutes to apply, honouring Quiet Hours."""
        group = shard_group_for_type(shard.type)
        # A control card such as Volume Up must not reset the room to its default
        room_volume = route.default_volume if route and group != "controls" else 0
        volume = resolve_effective_volume(shard.volume, room_volume, volume_override)
        sleep = sleep_override if sleep_override is not None else shard.sleep_minutes
        if route is None or not self._is_quiet_now(route):
            return volume, sleep or 0

        starts_playback = group in {"audio", "video"} or shard.media.lower() in {
            "play_pause",
            "next",
            "previous",
            "transfer",
        }
        if group != "scenes" and (volume > 0 or starts_playback):
            st = self.hass.states.get(target) if target else None
            level = st.attributes.get("volume_level") if st is not None else None
            volume = clamp_quiet_volume(volume, route.quiet_max_volume, level)
        # Audio only: nobody wants a film to pause itself part-way through
        if not sleep and group == "audio":
            sleep = route.quiet_auto_sleep
        return volume, sleep or 0

    def _find_sibling_entity(
        self, device_id: str | None, suffix: str
    ) -> str | None:
        if not device_id:
            return None
        ent_reg = er.async_get(self.hass)
        for ent in er.async_entries_for_device(ent_reg, device_id):
            if ent.platform == DOMAIN:
                continue
            if ent.entity_id.endswith(suffix):
                return ent.entity_id
        return None

    def _find_device_light_entity(self, device_id: str | None) -> str | None:
        if not device_id:
            return None
        ent_reg = er.async_get(self.hass)
        fallback_light: str | None = None
        for ent in er.async_entries_for_device(ent_reg, device_id):
            if ent.domain != "light":
                continue
            if "_rune_ring" in ent.entity_id:
                return ent.entity_id
            if fallback_light is None:
                fallback_light = ent.entity_id
        return fallback_light

    def resolve_device_route(self, device_id: str | None) -> ReaderRoute:
        sibling_speaker: str | None = None
        sibling_led: str | None = None
        sibling_runebound: bool | None = None
        sibling_volume: int | None = None

        if device_id:
            spk_ent = self._find_sibling_entity(device_id, "_target_speaker")
            if spk_ent and (st := self.hass.states.get(spk_ent)):
                sibling_speaker = st.state

            sibling_led = self._find_device_light_entity(device_id)

            rb_ent = self._find_sibling_entity(device_id, "_runebound_mode")
            if rb_ent and (st := self.hass.states.get(rb_ent)):
                if st.state == "on":
                    sibling_runebound = True
                elif st.state == "off":
                    sibling_runebound = False

            vol_ent = self._find_sibling_entity(device_id, "_default_volume")
            if vol_ent and (st := self.hass.states.get(vol_ent)):
                try:
                    sibling_volume = int(float(st.state))
                except (TypeError, ValueError):
                    sibling_volume = None

        return resolve_reader_route(
            self.effective_config,
            device_id,
            sibling_speaker=sibling_speaker,
            sibling_led=sibling_led,
            sibling_runebound=sibling_runebound,
            sibling_volume=sibling_volume,
        )

    def needs_screen(self, route: ReaderRoute) -> bool:
        """Return True when a room has nothing that could show a film."""
        if route.video_player:
            return False
        platform = self._platform_of(route.target_player or "")
        return not route.target_player or platform in AUDIO_ONLY_PLATFORMS

    def _screen_for(self, entity_id: str) -> dict[str, str]:
        """Return how a screen plays Plex, from the list or worked out."""
        hub_entry = self.entry
        for row in get_media_setup(self.hass, hub_entry)["screens"]:
            if row["entity_id"] == entity_id:
                return row
        players = describe_media_players(self.hass)
        player = next((p for p in players if p["entity_id"] == entity_id), None)
        return make_screen(player or {"entity_id": entity_id}, players)

    async def _restore_light(self, light_entity: str) -> None:
        """Put a light back exactly how it was before RuneCast flashed it."""
        snap = self._led_snapshots.pop(light_entity, None)
        if snap is None:
            return
        # Selecting a WLED preset restores its colours and effect in one go
        selects: list[tuple[str, str]] = []
        if snap.get("used_preset"):
            if snap.get("preset"):
                selects = [snap["preset"]]
            elif snap.get("palette"):
                selects = [snap["palette"]]
        for select_entity, option in selects:
            await self.hass.services.async_call(
                "select",
                "select_option",
                {"entity_id": select_entity, "option": option},
                blocking=True,
            )
        if snap.get("used_preset") and snap.get("preset") and snap["state"] == "on":
            return
        service, data = build_light_restore_call(light_entity, snap)
        await self.hass.services.async_call("light", service, data, blocking=False)

    def _select_option_state(self, select_entity: str | None) -> tuple[str, str] | None:
        """Return ``(entity_id, option)`` if a select currently has a valid option."""
        st = self.hass.states.get(select_entity) if select_entity else None
        if st is None or st.state not in (st.attributes.get("options") or []):
            return None
        return select_entity, st.state

    async def _set_led_for_shard(
        self,
        shard_type: str,
        route: ReaderRoute | None = None,
        led_light: str | None = None,
    ) -> None:
        if route is not None:
            light_entity = route.led_light
        else:
            light_entity = led_light or self.config.get(CONF_LED_LIGHT)
        if not light_entity:
            return

        st = self.hass.states.get(light_entity)
        attrs = dict(st.attributes) if st is not None else {}
        rgb = category_rgb(shard_type)
        mode = route.led_mode if route is not None else DEFAULT_LED_MODE
        effect = route.led_effect if route is not None else None
        turn_on_data = build_light_turn_on_data(
            light_entity,
            rgb,
            supported_color_modes=attrs.get("supported_color_modes"),
            effect=effect,
            effect_list=attrs.get("effect_list"),
        )
        flash_call = ("light", "turn_on", turn_on_data)

        preset_name = (
            route.led_presets.get(library_category_for_type(shard_type))
            if route is not None
            else None
        )
        preset_select: str | None = None
        palette_select: str | None = None
        if preset_name:
            preset_select, palette_select = find_wled_selects(self.hass, light_entity)
            preset_st = self.hass.states.get(preset_select) if preset_select else None
            if preset_st is not None and preset_name in (
                preset_st.attributes.get("options") or []
            ):
                flash_call = (
                    "select",
                    "select_option",
                    {"entity_id": preset_select, "option": preset_name},
                )
        used_preset = flash_call[0] == "select"

        if mode == LED_MODE_FLASH_RESTORE:
            if light_entity not in self._led_snapshots:
                self._led_snapshots[light_entity] = {
                    "state": st.state if st is not None else "off",
                    "brightness": attrs.get("brightness"),
                    "rgb_color": attrs.get("rgb_color"),
                    "rgbw_color": attrs.get("rgbw_color"),
                    "rgbww_color": attrs.get("rgbww_color"),
                    "hs_color": attrs.get("hs_color"),
                    "xy_color": attrs.get("xy_color"),
                    "color_temp_kelvin": attrs.get("color_temp_kelvin"),
                    "color_mode": attrs.get("color_mode"),
                    "effect": attrs.get("effect"),
                }
            if used_preset and not self._led_snapshots[light_entity].get("used_preset"):
                self._led_snapshots[light_entity].update(
                    used_preset=True,
                    preset=self._select_option_state(preset_select),
                    palette=self._select_option_state(palette_select),
                )
            old_cancel = self._led_restore_cancels.pop(light_entity, None)
            if old_cancel is not None:
                old_cancel()

            await self.hass.services.async_call(*flash_call, blocking=False)

            flash_s = (
                route.led_flash_seconds
                if route is not None
                else DEFAULT_LED_FLASH_SECONDS
            )

            @callback
            def _restore(_now: Any) -> None:
                self._led_restore_cancels.pop(light_entity, None)
                self.hass.async_create_task(self._restore_light(light_entity))

            self._led_restore_cancels[light_entity] = async_call_later(
                self.hass, timedelta(seconds=flash_s), _restore
            )
            return

        await self.hass.services.async_call(*flash_call, blocking=False)

    async def _resolve_player(
        self, override: str | None, fallback: str | None = None
    ) -> str | None:
        if override:
            if override.startswith("media_player.") and self.hass.states.get(override):
                return override
            lower = override.lower()
            for st in self.hass.states.async_all("media_player"):
                fname = str(st.attributes.get("friendly_name", "")).lower()
                if fname == lower or st.entity_id.lower() == lower:
                    return st.entity_id
        if fallback:
            return await self._resolve_player(fallback, fallback=None) if not (
                fallback.startswith("media_player.") and self.hass.states.get(fallback)
            ) else fallback
        return self.config.get(CONF_DEFAULT_PLAYER)

    def _remember_uid_shard(self, norm_uid: str, shard: ShardPayload | None) -> None:
        """Cache a UID's current shard, or forget the UID when shard is None."""
        panel_cache = _domain_store(self.hass)["uid_cache"]
        if shard is None:
            self._uid_shard_cache.pop(norm_uid, None)
            panel_cache.pop(norm_uid, None)
            return
        self._uid_shard_cache[norm_uid] = shard
        panel_cache[norm_uid] = {
            "action_type": shard.type,
            "media": shard.media,
            "title": shard.media,
        }

    @callback
    def _schedule_uid_cache_sync(self, entity_id: str, status: str) -> None:
        """After a RuneForge write/erase, stop the UID cache replaying old content."""
        action = uid_cache_action_for_writer_status(status)
        ent = er.async_get(self.hass).async_get(entity_id) if action else None
        device_id = ent.device_id if ent is not None else None
        if not device_id:
            return

        @callback
        def _sync(_now: Any) -> None:
            self._uid_sync_cancels.pop(device_id, None)

            def _sibling_state(suffix: str) -> Any:
                eid = self._find_sibling_entity(device_id, suffix)
                st = self.hass.states.get(eid) if eid else None
                return st.state if st is not None else None

            norm_uid = normalize_uid(_sibling_state("_current_card"))
            if not norm_uid:
                return
            shard = (
                parse_shard_payload(_sibling_state("_card_ndef"))
                if action == "store"
                else None
            )
            self._remember_uid_shard(norm_uid, shard)

        if (old := self._uid_sync_cancels.pop(device_id, None)) is not None:
            old()
        self._uid_sync_cancels[device_id] = async_call_later(
            self.hass, WRITER_CACHE_SYNC_SECONDS, _sync
        )

    def note_burn_started(self, prefix: str, burn: dict[str, str]) -> None:
        """Remember what a RuneForge was asked to write until it reports back."""
        ent = er.async_get(self.hass).async_get(f"button.{prefix}_write_next_card")
        if ent is not None and ent.device_id:
            self._pending_burns[ent.device_id] = burn

    async def _finish_burn(self, entity_id: str, status: str) -> None:
        """Mark a shard burned once the RuneForge confirms the card was written."""
        text = str(status or "").strip().upper()
        if not text.startswith(("DONE", "FAILED", "ERROR", "CANCEL")):
            return
        ent = er.async_get(self.hass).async_get(entity_id)
        device_id = ent.device_id if ent is not None else None
        burn = self._pending_burns.pop(device_id, None) if device_id else None
        if burn is None or not (text.startswith("DONE") and "WRITTEN" in text):
            return

        library = await async_get_library(self.hass)
        matched = library.find_by_payload(burn["action_type"], burn["media"])
        if matched is not None:
            await library.async_mark_workflow([str(matched["id"])], burned=True)
        dev = dr.async_get(self.hass).async_get(device_id)
        dev_name = (dev.name_by_user or dev.name or "") if dev is not None else ""
        area = (
            ar.async_get(self.hass).async_get_area(dev.area_id)
            if dev is not None and dev.area_id
            else None
        )
        await library.async_record_activity(
            {
                "device_id": device_id,
                "device_name": dev_name,
                "room": area.name if area is not None else dev_name or "RuneForge",
                "action_type": burn["action_type"],
                "media": burn["media"],
                "title": (matched.get("title") if matched else None) or burn["media"],
                "status": "burned",
                "library_id": str(matched["id"]) if matched else "",
            }
        )
        async_dispatcher_send(self.hass, SIGNAL_LIBRARY_CHANGED)

    async def _handle_tag_scanned(self, event: Event) -> None:
        device_id = event.data.get("device_id")
        raw_payload: Any = None

        ndef_entity = self._find_sibling_entity(device_id, "_card_ndef")
        if ndef_entity and (st := self.hass.states.get(ndef_entity)):
            raw_payload = st.state

        if not parse_shard_payload(raw_payload):
            raw_payload = event.data.get("name") or event.data.get("tag_id")

        raw_uid = event.data.get("tag_id")
        if not normalize_uid(raw_uid):
            uid_entity = self._find_sibling_entity(device_id, "_current_card")
            if uid_entity and (st := self.hass.states.get(uid_entity)):
                raw_uid = st.state

        shard = parse_shard_payload(raw_payload)
        norm_uid = normalize_uid(raw_uid)
        store = _domain_store(self.hass)
        matched_library_id: str | None = None
        if shard is not None and norm_uid:
            # Cache valid NDEF reads keyed by UID so partial RF polls still resolve cleanly
            self._remember_uid_shard(norm_uid, shard)
        elif shard is None and norm_uid:
            library = store.get("library")
            if library is not None and (lib_item := library.find_by_uid(norm_uid)):
                shard = shard_item_to_payload(lib_item)
                matched_library_id = str(lib_item["id"])
                _LOGGER.debug(
                    "Resolved read-only NFC UID %s via RuneShard Library (%s)",
                    norm_uid,
                    lib_item.get("title"),
                )
            elif (cached := self._uid_shard_cache.get(norm_uid)) is not None:
                shard = cached
                _LOGGER.debug(
                    "Resolved partial RF read for NFC UID %s via UID cache (%s: %s)",
                    norm_uid,
                    cached.type,
                    cached.media,
                )

        if shard is None:
            _LOGGER.debug(
                "Ignoring unrecognised tag payload: %r (uid=%r)", raw_payload, raw_uid
            )
            if norm_uid:
                unmap_key = f"unmapped|{device_id}|{norm_uid}"
                now_u = time.monotonic()
                if unmap_key != self._last_scan_key or (now_u - self._last_scan_ts) >= 8.0:
                    self._last_scan_key = unmap_key
                    self._last_scan_ts = now_u
                    lib_obj = store.get("library")
                    if lib_obj is None:
                        lib_obj = await async_get_library(self.hass)
                    u_dev_name = ""
                    u_room = ""
                    if device_id:
                        u_dev = dr.async_get(self.hass).async_get(device_id)
                        if u_dev is not None:
                            u_dev_name = u_dev.name_by_user or u_dev.name or ""
                            if u_dev.area_id:
                                area_obj = ar.async_get(self.hass).async_get_area(u_dev.area_id)
                                if area_obj is not None:
                                    u_room = area_obj.name
                    tag_type_entity = self._find_sibling_entity(device_id, "_card_tag_type")
                    hw_tt = (
                        self.hass.states.get(tag_type_entity).state
                        if tag_type_entity and self.hass.states.get(tag_type_entity)
                        else None
                    )
                    await lib_obj.async_record_activity(
                        {
                            "device_id": str(device_id or ""),
                            "device_name": u_dev_name,
                            "room": u_room or u_dev_name or str(device_id or "Unknown"),
                            "action_type": "",
                            "media": "",
                            "title": f"Blank / Unmapped Tag ({norm_uid})",
                            "uid": norm_uid,
                            "tag_type": classify_nfc_tag(raw_uid, hw_tt)["label"],
                            "status": "unmapped",
                        }
                    )
            return

        debounce = float(self.config.get(CONF_DEBOUNCE_SECONDS, DEFAULT_DEBOUNCE_SECONDS))
        scan_key = f"{device_id}|{shard.type}|{shard.media}"
        now = time.monotonic()
        audio_key = f"{shard.type}|{shard.media}"
        audio_session = self._audio_sessions.get(str(device_id or ""))
        # A card put back after being lifted is not a duplicate read
        put_back = (
            audio_session is not None
            and audio_session["lifted"] is not None
            and audio_session["key"] == audio_key
        )
        if (
            debounce > 0
            and not put_back
            and scan_key == self._last_scan_key
            and (now - self._last_scan_ts) < debounce
        ):
            _LOGGER.debug("Debounced duplicate RuneShard scan: %s", scan_key)
            return
        self._last_scan_key = scan_key
        self._last_scan_ts = now

        route = self.resolve_device_route(device_id)
        group = shard_group_for_type(shard.type)
        is_video = group == "video"
        no_screen = (
            is_video
            and route.video_enabled
            and not shard.speaker
            and self.needs_screen(route)
        )
        if no_screen:
            route = replace(route, video_enabled=False)
        allowed = is_shard_allowed(route, shard.type)
        effective_target = await self._resolve_player(
            shard.speaker,
            fallback=(route.video_player or route.target_player)
            if is_video
            else route.target_player,
        )
        effective_vol, effective_sleep = self._playback_limits(
            shard, route, effective_target
        )
        quiet = self._is_quiet_now(route) and group != "scenes"
        films_lib = route.plex_films_library or self.config.get(
            CONF_PLEX_FILMS_LIBRARY, DEFAULT_PLEX_FILMS_LIBRARY
        )
        tv_lib = route.plex_tv_library or self.config.get(
            CONF_PLEX_TV_LIBRARY, DEFAULT_PLEX_TV_LIBRARY
        )
        would_do = describe_dry_run_action(
            shard.type,
            shard.media,
            route,
            resolved_player=effective_target,
            volume=effective_vol,
            sleep_minutes=effective_sleep,
            quiet=quiet,
            films_library=films_lib,
            tv_library=tv_lib,
        )
        dev_name: str | None = None
        area_name: str = ""
        if device_id:
            dev = dr.async_get(self.hass).async_get(device_id)
            if dev is not None:
                dev_name = dev.name_by_user or dev.name
                if dev.area_id:
                    area_obj = ar.async_get(self.hass).async_get_area(dev.area_id)
                    if area_obj is not None:
                        area_name = area_obj.name
        room_label = area_name or dev_name or str(device_id or "Unknown")

        dry_run = bool(route.testing_mode)
        starting: asyncio.Task[tuple[str, str]] | None = None
        if dry_run:
            _LOGGER.info("RuneCast [TEST MODE] on %s: %s", dev_name or device_id, would_do)
        elif not allowed:
            _LOGGER.info(
                "Skipping %s shard on %s: %s group disabled",
                shard.type,
                dev_name or device_id,
                group,
            )
        else:
            carry_on = False
            if group == "audio" and device_id:
                if route.runebound_mode and effective_target:
                    carry_on = self._should_carry_on(
                        device_id, audio_key, effective_target
                    )
                    self._start_audio_session(device_id, audio_key, effective_target)
                    if carry_on:
                        st = self.hass.states.get(effective_target)
                        self._audio_sessions[device_id]["started"] = (
                            st is not None and st.state == "playing"
                        )
                else:
                    self._audio_sessions.pop(device_id, None)
            elif group == "video" and device_id:
                self._audio_sessions.pop(device_id, None)
            elif audio_session is not None:
                # A Play or Next card may start the music again after a lift
                audio_session["started"] = True
            starting = await self.async_execute_shard(
                shard, route=route, device_id=device_id, carry_on=carry_on
            )

        tag_type_entity = self._find_sibling_entity(device_id, "_card_tag_type")
        hw_tag_type: str | None = None
        if tag_type_entity and (st := self.hass.states.get(tag_type_entity)):
            hw_tag_type = st.state
        tag_info = classify_nfc_tag(raw_uid, hw_tag_type)

        # Record Last Seen & persistent Scan Activity Log entry
        lib_obj = store.get("library")
        if lib_obj is None:
            lib_obj = await async_get_library(self.hass)
        seen_item = await lib_obj.async_record_seen(
            matched_library_id,
            uid=norm_uid,
            action_type=shard.type,
            media=shard.media,
            room=room_label,
            device_id=str(device_id or ""),
        )
        if seen_item is not None and not matched_library_id:
            matched_library_id = str(seen_item.get("id") or "")
        act_status = "dry_run" if dry_run else ("blocked" if not allowed else "played")
        activity = {
            "device_id": str(device_id or ""),
            "device_name": dev_name or "",
            "room": room_label,
            "action_type": shard.type,
            "media": shard.media,
            "title": (seen_item.get("title") if seen_item else None) or shard.media,
            "uid": norm_uid,
            "tag_type": tag_info["label"],
            "status": act_status,
            "library_id": matched_library_id or "",
            "detail": "No screen chosen for this room"
            if no_screen and act_status == "blocked"
            else "",
        }
        if starting is None:
            await lib_obj.async_record_activity(activity)
        else:
            # Plex can take a while to open, so log what actually happened
            async def _record_when_started() -> None:
                status, detail = await starting
                await lib_obj.async_record_activity(
                    {**activity, "status": status, "detail": detail}
                )

            self.hass.async_create_background_task(
                _record_when_started(), "runecast_record_plex_start"
            )

        event_payload = {
            "device_id": device_id,
            "device_name": dev_name,
            "type": shard.type,
            "media": shard.media,
            "group": group,
            "allowed": allowed,
            "dry_run": dry_run,
            "would_do": would_do,
            "target_player": effective_target,
            "volume": effective_vol,
            "sleep_minutes": effective_sleep,
            "quiet_hours": quiet,
            "library_id": matched_library_id,
            "tag_uid": normalize_uid(raw_uid),
            "tag_type": tag_info["label"],
        }
        self.hass.bus.async_fire(EVENT_SHARD_SCANNED, event_payload)
        if device_id:
            async_dispatcher_send(
                self.hass,
                f"{SIGNAL_SHARD_SCANNED}_{device_id}",
                {
                    **event_payload,
                    "payload": f"{shard.type}: {shard.media}",
                },
            )

    async def _handle_state_changed(self, event: Event) -> None:
        entity_id: str = event.data.get("entity_id", "")
        old_state = event.data.get("old_state")
        new_state = event.data.get("new_state")

        if entity_id.startswith("media_player.") and new_state is not None:
            new_val = new_state.state
            old_val = old_state.state if old_state is not None else None
            if new_val == "playing" and self._audio_sessions:
                await self._track_audio_sessions(entity_id, old_val != "playing")
            if new_val != old_val:
                for dev_id, session in list(self._video_sessions.items()):
                    if entity_id not in session.get("players", set()):
                        continue
                    if session.get("starting"):
                        # Opening Plex makes an Apple TV report playing, then idle
                        continue
                    if new_val == "playing":
                        session["has_played"] = True
                        if session.get("paused"):
                            await self._resume_video_session(dev_id)
                        else:
                            self._cancel_video_end_timer(dev_id)
                    elif new_val == "paused" and session.get("has_played"):
                        await self._pause_video_session(dev_id)
                    elif (
                        (
                            new_val in {"idle", "off", "standby"}
                            # Plex drops these apps as soon as the film stops
                            or (new_val == "unavailable" and "page_screen" in session)
                        )
                        and session.get("has_played")
                    ):
                        await self._end_video_session(dev_id)
            return

        if entity_id.endswith("_writer_status"):
            # Ignore the old status being restored when a Forge reconnects
            if (
                old_state is not None
                and new_state is not None
                and old_state.state not in {"unavailable", "unknown"}
                and old_state.state != new_state.state
            ):
                self._schedule_uid_cache_sync(entity_id, new_state.state)
                await self._finish_burn(entity_id, new_state.state)
            return

        if not entity_id.endswith("_card_present"):
            return
        if (
            old_state is None
            or new_state is None
            or old_state.state != "on"
            or new_state.state != "off"
        ):
            return
        ent = er.async_get(self.hass).async_get(entity_id)
        device_id = ent.device_id if ent is not None else None
        route = self.resolve_device_route(device_id)
        if (
            not route.testing_mode
            and route.led_light
            and route.led_mode == LED_MODE_PERSISTENT
        ):
            if route.led_idle_action == LED_IDLE_OFF:
                await self.hass.services.async_call(
                    "light", "turn_off", {"entity_id": route.led_light}, blocking=False
                )
            elif route.led_idle_action == LED_IDLE_DIM_AMBER:
                st = self.hass.states.get(route.led_light)
                attrs = dict(st.attributes) if st is not None else {}
                idle_data = build_light_turn_on_data(
                    route.led_light,
                    DEFAULT_RGB,
                    supported_color_modes=attrs.get("supported_color_modes"),
                    brightness_pct=15,
                )
                await self.hass.services.async_call(
                    "light", "turn_on", idle_data, blocking=False
                )
        if not route.runebound_mode or route.testing_mode:
            return
        video = self._video_sessions.get(device_id or "")
        if device_id and video is not None:
            await self._pause_video_session(device_id)
        pause_candidate = route.target_player
        if route.video_player:
            vid_state = self.hass.states.get(route.video_player)
            if vid_state is not None and vid_state.state == "playing":
                pause_candidate = route.video_player
        player = await self._resolve_player(None, fallback=pause_candidate)
        session = self._audio_sessions.get(device_id or "")
        if session is not None:
            # A card can name its own speaker, so pause the one it is playing on
            player = session["target"]
            st = self.hass.states.get(player)
            if (
                st is not None
                and session["started"]
                and st.state not in {"playing", "paused"}
            ):
                # It had already finished, so next time starts afresh
                self._audio_sessions.pop(device_id or "", None)
            else:
                session["lifted"] = time.monotonic()
                session["content"] = self._now_playing(player)
        elif video is not None and "page_screen" in video:
            # Nothing to pause until the viewer has started the film
            player = video["page_screen"] if video["has_played"] else None
        if player:
            await self.hass.services.async_call(
                "media_player",
                "media_pause",
                {"entity_id": player},
                blocking=False,
            )

    def _platform_of(self, entity_id: str) -> str:
        ent = er.async_get(self.hass).async_get(entity_id)
        return ent.platform if ent is not None else ""

    def _plex_candidates(self, screen: dict[str, str]) -> list[str]:
        """Return the Plex apps that could belong to a screen, connected or not."""
        if chosen := screen["plex_player"]:
            return [chosen]
        wanted = "appletv" if screen["kind"] == KIND_APPLE_TV else "androidtv"
        # Another screen's Plex app must never be used by mistake
        taken = {
            row["plex_player"]
            for row in get_media_setup(self.hass, self.entry)["screens"]
            if row["entity_id"] != screen["entity_id"]
        }
        return [
            st.entity_id
            for st in self.hass.states.async_all("media_player")
            if st.entity_id not in taken
            and wanted in st.entity_id.lower().replace("_", "")
            and (
                st.entity_id.startswith("media_player.plex_")
                or self._platform_of(st.entity_id) == "plex"
            )
        ]

    def _find_plex_player(self, screen: dict[str, str]) -> str | None:
        """Return the connected Plex app that belongs to a screen."""
        android = screen["kind"] == KIND_ANDROID_TV

        def _connected(entity_id: str) -> bool:
            st = self.hass.states.get(entity_id)
            if st is None or st.state in {"unavailable", "unknown"}:
                return False
            # An app only seen because something is playing can't be controlled
            return not (android and st.attributes.get("player_source") == "session")

        found = [eid for eid in self._plex_candidates(screen) if _connected(eid)]
        if android and len(found) != 1:
            return None
        return found[0] if found else None

    def _watched_plex_app(self, screen: dict[str, str]) -> str | None:
        """Return the Plex app to watch on a screen that can't be controlled."""
        apps = self._plex_candidates(screen)
        return apps[0] if len(apps) == 1 else None

    def _plex_app_state(self, screen: dict[str, str]) -> tuple[str, str]:
        """Return the state and title of a screen's Plex app."""
        app = self._watched_plex_app(screen)
        st = self.hass.states.get(app) if app else None
        if st is None:
            return "", ""
        return st.state, str(st.attributes.get("media_title") or "")

    def _plex_on_show(self, screen: dict[str, str]) -> bool:
        """Whether an Android TV has Plex in front."""
        st = self.hass.states.get(screen["entity_id"])
        return st is not None and st.attributes.get("app_id") == PLEX_ANDROID_APP

    async def _wait_for_plex(
        self,
        screen: dict[str, str],
        should_stop: Callable[[], bool],
        android_link: str = PLEX_ANDROID_LINK,
    ) -> str | None:
        """Wake a screen, open Plex on it and wait for Plex to connect.

        On an Android TV ``android_link`` says what to open. The wait is short
        there, as many versions of its Plex app never connect.
        """
        player = screen["entity_id"]
        android = screen["kind"] == KIND_ANDROID_TV

        def _is_off() -> bool:
            st = self.hass.states.get(player)
            return st is not None and st.state in {"off", "standby"}

        async def _call(domain: str, service: str, data: dict[str, Any]) -> None:
            await self.hass.services.async_call(domain, service, data, blocking=False)

        if not _is_off() and (found := self._find_plex_player(screen)):
            return found

        was_off = _is_off()
        remote = screen["remote"]
        if not remote:
            remote = player.replace("media_player.", "remote.", 1)
            if self.hass.states.get(remote) is None:
                remote = "" if android else self.config.get(CONF_APPLE_TV_REMOTE) or ""
        if remote:
            await _call("remote", "turn_on", {"entity_id": remote})
        if _is_off():
            await _call("media_player", "turn_on", {"entity_id": player})

        opened_at: list[int] = []
        scan_button = self.config.get(CONF_PLEX_SCAN_BUTTON)
        loops = max(1, APPLE_TV_WAIT_SECONDS // APPLE_TV_POLL_SECONDS)
        for attempt in range(loops):
            await asyncio.sleep(APPLE_TV_POLL_SECONDS)
            if should_stop():
                return None
            st = self.hass.states.get(player)
            attrs = st.attributes if st is not None else {}
            in_plex = (
                attrs.get("app_name") == "Plex" or attrs.get("app_id") == PLEX_ANDROID_APP
            )
            if _is_off() and attempt < 10:
                # Still waking up, which can take 15 seconds or more
                continue
            # A waking screen can miss the first request, so ask once more. Never
            # keep asking: that interrupts someone choosing who is watching.
            if (not opened_at and (android or not in_plex)) or (
                not in_plex
                and was_off
                and len(opened_at) == 1
                and attempt - opened_at[0] == 4
            ):
                opened_at.append(attempt)
                if not android:
                    await _call(
                        "media_player",
                        "select_source",
                        {"entity_id": player, "source": "Plex"},
                    )
                elif remote:
                    await _call(
                        "remote",
                        "turn_on",
                        {"entity_id": remote, "activity": android_link},
                    )
                else:
                    await _call(
                        "media_player",
                        "play_media",
                        {
                            "entity_id": player,
                            "media_content_type": "url",
                            "media_content_id": android_link,
                        },
                    )
            if scan_button:
                await _call("button", "press", {"entity_id": scan_button})
            if not _is_off() and (found := self._find_plex_player(screen)):
                await asyncio.sleep(1.0)
                return found
            if android and opened_at:
                waited = (attempt - opened_at[0]) * APPLE_TV_POLL_SECONDS
                if waited >= PLEX_CONNECT_SECONDS:
                    return None
                if waited and self._plex_app_state(screen)[0] == "playing":
                    # Someone has already pressed Watch
                    return None
        return None

    @staticmethod
    def _plex_not_ready(screen: dict[str, str]) -> str:
        """Explain why a film could not be sent to a screen."""
        if screen["kind"] == KIND_APPLE_TV:
            return (
                f"Plex on {screen['name']} didn't let Home Assistant control it. "
                "Plex's 2026 Apple TV app can't be controlled this way. Plex says "
                "version 2027.0 brings it back, under Settings > Advanced > "
                "Allow Remote Control."
            )
        return f"Plex didn't open on {screen['name']}"

    async def async_test_screen(self, screen: dict[str, str]) -> tuple[bool, str]:
        """Turn a screen on and open Plex. Return ``(ok, message)``."""
        entity_id = screen["entity_id"]
        if self.hass.states.get(entity_id) is None:
            return False, "Home Assistant can't find this player"
        if screen["power_entity"]:
            await self._invoke_entity_action(screen["power_entity"])
        if screen["kind"] == KIND_DIRECT:
            st = self.hass.states.get(entity_id)
            if st is None or st.state in {"unavailable", "unknown"}:
                return False, "This player isn't available. Is it switched on?"
            return True, "This player is available and ready for a film"
        found = await self._wait_for_plex(screen, lambda: False)
        if found is None and self._plex_on_show(screen):
            return True, (
                "Plex opened, but this TV's app can't be told to play. Film cards "
                "will open the film's page, then you press OK on the TV remote."
            )
        if found is None:
            return False, self._plex_not_ready(screen)
        return True, "Plex is open and ready for a film"

    def _watch_page_session(
        self,
        session: dict[str, Any] | None,
        screen: dict[str, str],
        *,
        has_played: bool,
    ) -> None:
        """Follow a film the viewer starts themselves from its page."""
        if session is None:
            return
        session["page_screen"] = screen["entity_id"]
        session["has_played"] = has_played
        if app := self._watched_plex_app(screen):
            session["players"].add(app)

    async def _start_plex(
        self,
        target: str,
        content_type: str,
        content_id: str,
        title: str,
        device_id: str | None,
        session: dict[str, Any] | None,
        library: str = "",
    ) -> tuple[str, str]:
        """Start a Plex film or episode and return ``(status, detail)``."""

        def _stopped() -> bool:
            # A newer card took over, or this one was lifted out
            return session is not None and (
                self._video_sessions.get(device_id or "") is not session
                or bool(session.get("paused"))
            )

        error = ""
        detail = ""
        try:
            player: str | None = target
            screen = self._screen_for(target)
            android = screen["kind"] == KIND_ANDROID_TV
            is_film = content_type == "movie"
            if android:
                app_state, playing = self._plex_app_state(screen)
                if (
                    is_film
                    and app_state in {"paused", "playing"}
                    and self._find_plex_player(screen) is None
                    and same_film(playing, title)
                ):
                    # The same film is already on this TV, so carry on. Plex can be
                    # slow to report a pause, so ask it to play either way.
                    self._watch_page_session(session, screen, has_played=True)
                    await self.hass.services.async_call(
                        "media_player", "media_play", {"entity_id": target}, blocking=True
                    )
                    return "played", ""
            if android and self._find_plex_player(screen) is None:
                link = await self.hass.async_add_executor_job(
                    partial(
                        find_plex_page, self.hass, library, title, is_show=not is_film
                    )
                )
                player = await self._wait_for_plex(screen, _stopped, link)
            elif screen["kind"] != KIND_DIRECT:
                player = await self._wait_for_plex(screen, _stopped)
            if _stopped():
                if device_id and self._video_sessions.get(device_id) is session:
                    await self._end_video_session(device_id)
                return "cancelled", "Card lifted or replaced before Plex was ready"
            if player is None and android and self._plex_on_show(screen):
                self._watch_page_session(
                    session,
                    screen,
                    has_played=self._plex_app_state(screen)[0] == "playing",
                )
                detail = "Opened its page in Plex. Press OK on the TV remote to play"
            elif player is None:
                error = self._plex_not_ready(screen)
            else:
                if session is not None:
                    session["players"].add(player)
                await self.hass.services.async_call(
                    "media_player",
                    "play_media",
                    {
                        "entity_id": player,
                        "media_content_type": content_type,
                        "media_content_id": content_id,
                    },
                    blocking=True,
                )
                started = self.hass.states.get(player)
                if session is not None and started and started.state == "playing":
                    session["has_played"] = True
        except Exception as err:  # noqa: BLE001 - other integrations raise many types
            error = str(err) or type(err).__name__
        finally:
            if session is not None:
                session["starting"] = False

        if not error:
            return "played", detail

        _LOGGER.warning("RuneCast could not play %s on %s: %s", title, target, error)
        persistent_notification.async_create(
            self.hass,
            f"**{title}** didn't start on `{target}`.\n\n{error}",
            title="RuneCast couldn't play a card",
            notification_id=f"runecast_play_{device_id or 'cast'}",
        )
        if device_id and self._video_sessions.get(device_id) is session:
            # Don't leave the room in cinema mode with nothing playing
            await self._end_video_session(device_id)
        return "failed", error

    async def async_execute_shard(
        self,
        shard: ShardPayload,
        player_override: str | None = None,
        volume_override: int | None = None,
        sleep_override: int | None = None,
        route: ReaderRoute | None = None,
        device_id: str | None = None,
        carry_on: bool = False,
    ) -> asyncio.Task[tuple[str, str]] | None:
        """Execute a parsed RuneShard payload.

        ``carry_on`` resumes what an audio card was already playing.

        Plex shards start in the background. The returned task gives their
        ``(status, detail)`` once playback has started or failed.
        """
        is_video = shard_group_for_type(shard.type) == "video"
        is_audio = shard_group_for_type(shard.type) == "audio"
        mode_action: str | None = None
        if is_video and route is not None:
            power = route.tv_power_entity
            screen_id = player_override or shard.speaker or route.video_player or ""
            setup = get_media_setup(self.hass, self.entry)
            if setup["saved"]:
                for row in setup["screens"]:
                    if row["entity_id"] == screen_id:
                        power = row["power_entity"]
            if power:
                await self._invoke_entity_action(power)
            mode_action = (
                route.pre_video_action
                if shard.type == "plex_film"
                else route.pre_tv_action
            )
            if mode_action:
                await self._invoke_entity_action(mode_action)
        elif is_audio and not carry_on and route is not None and route.pre_audio_action:
            await self._invoke_entity_action(route.pre_audio_action)
        if is_video and route is not None:
            default_player = route.video_player or route.target_player
        elif route is not None:
            default_player = route.target_player
        else:
            default_player = self.config.get(CONF_DEFAULT_PLAYER)

        await self._set_led_for_shard(shard.type, route=route)

        if shard.type in {"scene", "script"}:
            await self.hass.services.async_call(
                shard.type, "turn_on", {"entity_id": shard.media}, blocking=False
            )
            return

        target = await self._resolve_player(
            player_override or shard.speaker, fallback=default_player
        )
        if not target:
            _LOGGER.warning("RuneCast has no target media_player configured")
            return

        vol_pct, sleep_min = self._playback_limits(
            shard, route, target, volume_override, sleep_override
        )
        if carry_on and not self._is_quiet_now(route):
            # Keep any change made to the volume since the card was first read
            vol_pct = 0
        if vol_pct > 0:
            await self.hass.services.async_call(
                "media_player",
                "volume_set",
                {"entity_id": target, "volume_level": round(vol_pct / 100.0, 2)},
                blocking=False,
            )

        if sleep_min > 0:
            self._schedule_sleep_timer(target, sleep_min)

        if carry_on:
            st = self.hass.states.get(target)
            if st is None or st.state != "playing":
                await self.hass.services.async_call(
                    "media_player", "media_play", {"entity_id": target}, blocking=False
                )
            return

        if is_audio:
            # This replaces what another reader's card was playing here
            for other in [
                dev
                for dev, row in self._audio_sessions.items()
                if row["target"] == target and dev != device_id
            ]:
                self._audio_sessions.pop(other)

        if shard.type == "cmd":
            cmd = shard.media.lower()
            if cmd == "pause":
                await self.hass.services.async_call(
                    "media_player", "media_pause", {"entity_id": target}, blocking=False
                )
            elif cmd == "stop":
                await self.hass.services.async_call(
                    "media_player", "media_stop", {"entity_id": target}, blocking=False
                )
            elif cmd == "play_pause":
                await self.hass.services.async_call(
                    "media_player", "media_play_pause", {"entity_id": target}, blocking=False
                )
            elif cmd == "next":
                await self.hass.services.async_call(
                    "media_player", "media_next_track", {"entity_id": target}, blocking=False
                )
            elif cmd == "previous":
                await self.hass.services.async_call(
                    "media_player",
                    "media_previous_track",
                    {"entity_id": target},
                    blocking=False,
                )
            elif cmd == "vol_up" and self._is_quiet_now(route):
                st = self.hass.states.get(target)
                level = st.attributes.get("volume_level") if st is not None else None
                step = round(level * 100) + 5 if isinstance(level, (int, float)) else 0
                capped = clamp_quiet_volume(step, route.quiet_max_volume, level)
                await self.hass.services.async_call(
                    "media_player",
                    "volume_set",
                    {"entity_id": target, "volume_level": round(capped / 100.0, 2)},
                    blocking=False,
                )
            elif cmd == "vol_up":
                await self.hass.services.async_call(
                    "media_player", "volume_up", {"entity_id": target}, blocking=False
                )
            elif cmd == "vol_down":
                await self.hass.services.async_call(
                    "media_player", "volume_down", {"entity_id": target}, blocking=False
                )
            elif cmd == "sleep_15":
                self._schedule_sleep_timer(target, 15)
            elif cmd == "sleep_30":
                self._schedule_sleep_timer(target, 30)
            elif cmd == "transfer":
                if self.hass.services.has_service("music_assistant", "transfer_queue"):
                    # With no source given, Music Assistant moves the queue of the
                    # first player that is playing.
                    await self.hass.services.async_call(
                        "music_assistant",
                        "transfer_queue",
                        {"entity_id": target, "auto_play": True},
                        blocking=False,
                    )
                else:
                    _LOGGER.warning("Bring Music Here needs the Music Assistant integration")
            return

        if shard.type in {
            "plex_film",
            "plex_show",
            "plex_shuffle",
            "plex_season",
            "plex_episode",
        }:
            default_lib = (
                (route.plex_films_library if route is not None else None)
                or self.config.get(CONF_PLEX_FILMS_LIBRARY, DEFAULT_PLEX_FILMS_LIBRARY)
                if shard.type == "plex_film"
                else (route.plex_tv_library if route is not None else None)
                or self.config.get(CONF_PLEX_TV_LIBRARY, DEFAULT_PLEX_TV_LIBRARY)
            )
            library, title, season_num, episode_num = parse_plex_media_spec(
                shard.media, default_lib
            )

            session: dict[str, Any] | None = None
            if device_id and route is not None:
                is_film = shard.type == "plex_film"
                self._cancel_video_end_timer(device_id)
                self._video_sessions[device_id] = session = {
                    "starting": True,
                    "players": {target},
                    "mode_entity": mode_action,
                    "pause_action": route.on_video_pause_action
                    if is_film
                    else route.on_tv_pause_action,
                    "end_action": route.on_video_end_action
                    if is_film
                    else route.on_tv_end_action,
                    "route": route,
                    "has_played": False,
                    "paused": False,
                    "end_timer_cancel": None,
                }
            content_spec: dict[str, Any] = {"library_name": library}
            if shard.type == "plex_film":
                content_spec["title"] = title
                content_spec["resume"] = 1
                content_type = "movie"
            else:
                content_spec["show_name"] = title
                content_type = "episode"
                if shard.type == "plex_shuffle":
                    content_spec["shuffle"] = 1
                elif shard.type == "plex_season":
                    if season_num is not None:
                        content_spec["season_number"] = season_num
                    content_spec["episode.unwatched"] = True
                    content_spec["maxresults"] = 1
                    content_spec["resume"] = 1
                elif shard.type == "plex_episode":
                    if season_num is not None:
                        content_spec["season_number"] = season_num
                    if episode_num is not None:
                        content_spec["episode_number"] = episode_num
                    content_spec["resume"] = 1
                else:
                    content_spec["episode.unwatched"] = True
                    content_spec["maxresults"] = 1
                    content_spec["resume"] = 1

            return self.hass.async_create_background_task(
                self._start_plex(
                    target,
                    content_type,
                    f"plex://{json.dumps(content_spec)}",
                    title,
                    device_id,
                    session,
                    library,
                ),
                "runecast_start_plex",
            )

        # Music Assistant / generic media_player audio playback
        if shard.type == "playlist_shuffle":
            ma_type = "playlist"
        elif shard.type == "podcast_latest":
            ma_type = "podcast"
        else:
            ma_type = shard.type
        if self.hass.services.has_service("music_assistant", "play_media"):
            data: dict[str, Any] = {
                "entity_id": target,
                "media_id": shard.media,
                "media_type": ma_type,
            }
            if shard.type == "playlist_shuffle":
                data["enqueue"] = "replace"
            elif shard.type == "podcast_latest":
                data["start_item"] = "latest"
                data["enqueue"] = "replace"
            await self.hass.services.async_call(
                "music_assistant", "play_media", data, blocking=False
            )
            if shard.type == "playlist_shuffle":
                await self.hass.services.async_call(
                    "media_player",
                    "shuffle_set",
                    {"entity_id": target, "shuffle": True},
                    blocking=False,
                )
        else:
            await self.hass.services.async_call(
                "media_player",
                "play_media",
                {
                    "entity_id": target,
                    "media_content_id": shard.media,
                    "media_content_type": ma_type,
                },
                blocking=False,
            )

    async def async_cast_from_library(
        self,
        shard: ShardPayload,
        *,
        device_id: str | None = None,
        target_player: str | None = None,
        volume_override: int | None = None,
        sleep_override: int | None = None,
    ) -> None:
        """Execute a library shard using an optional room device's full route."""
        route = self.resolve_device_route(device_id) if device_id else None
        await self.async_execute_shard(
            shard,
            player_override=target_player,
            volume_override=volume_override,
            sleep_override=sleep_override,
            route=route,
            device_id=device_id,
        )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up a RuneCast hub or individual Reader config entry."""
    store = _domain_store(hass)
    entry_type = entry.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB)

    if entry_type == ENTRY_TYPE_READER:
        device_id = _sync_reader_store(hass, entry)
        _prune_hub_reader_override(hass, device_id)
        ent_reg = er.async_get(hass)
        old_speaker_ent = ent_reg.async_get_entity_id(
            "sensor", DOMAIN, f"{entry.entry_id}_routed_speaker"
        )
        if old_speaker_ent:
            ent_reg.async_remove(old_speaker_ent)

        entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
        await hass.config_entries.async_forward_entry_setups(entry, READER_PLATFORMS)

        # Clean up legacy unmerged separate device created in beta.7/beta.8
        dev_reg = dr.async_get(hass)
        source_dev = dev_reg.async_get(device_id)
        legacy_ident = (DOMAIN, f"reader_{device_id}")
        if source_dev is not None and source_dev.connections:
            for dev in dr.async_entries_for_config_entry(dev_reg, entry.entry_id):
                if (
                    dev.id != source_dev.id
                    and legacy_ident in dev.identifiers
                    and not er.async_entries_for_device(
                        ent_reg, dev.id, include_disabled_entities=True
                    )
                ):
                    dev_reg.async_remove_device(dev.id)

        async_dispatcher_send(hass, SIGNAL_READERS_CHANGED)
        return True

    await async_get_library(hass)
    runtime = RuneCastRuntime(hass, entry)
    await runtime.async_start()
    store["runtimes"][entry.entry_id] = runtime

    async def _handle_play_shard(call: ServiceCall) -> None:
        shard = parse_shard_payload(call.data.get(ATTR_PAYLOAD))
        if shard is None:
            raise vol.Invalid(f"Invalid RuneShard payload: {call.data.get(ATTR_PAYLOAD)!r}")
        await runtime.async_execute_shard(
            shard,
            player_override=call.data.get(ATTR_TARGET_PLAYER),
            volume_override=call.data.get(ATTR_VOLUME),
            sleep_override=call.data.get(ATTR_SLEEP_MINUTES),
        )

    async def _handle_write_shard(call: ServiceCall) -> None:
        action_type = str(call.data[ATTR_ACTION_TYPE]).strip().lower()
        media = str(call.data[ATTR_MEDIA]).strip()
        volume = int(call.data.get(ATTR_VOLUME, 0) or 0)
        sleep_min = int(call.data.get(ATTR_SLEEP_MINUTES, 0) or 0)
        speaker = call.data.get(ATTR_SPEAKER_OVERRIDE)
        # Validate payload encoding before touching writer entities
        encode_shard_payload(action_type, media, volume, sleep_min, speaker)

        prefix = (call.data.get(ATTR_DEVICE_PREFIX) or "").strip()
        if not prefix:
            for st in hass.states.async_all("button"):
                if st.entity_id.endswith("_write_next_card"):
                    prefix = st.entity_id.removeprefix("button.").removesuffix(
                        "_write_next_card"
                    )
                    break
        if not prefix:
            raise vol.Invalid("No RuneForge writer device found")

        # Entity prefixes can differ on one device (area changes, renamed or
        # recreated entities), so look controls up through the device itself.
        anchor = er.async_get(hass).async_get(f"button.{prefix}_write_next_card")
        writer_device = anchor.device_id if anchor is not None else None

        def _control(domain: str, name: str) -> str:
            found = (
                find_device_entity(hass, writer_device, domain, f"_{name}")
                if writer_device
                else None
            )
            return found or f"{domain}.{prefix}_{name}"

        action_label = next(
            (
                lbl
                for lbl, (stype, fixed) in ACTION_LABELS.items()
                if stype == action_type and (fixed is None or fixed == media.lower())
            ),
            None,
        )
        if action_label:
            select_eid = _control("select", "card_action")
            sel_state = hass.states.get(select_eid)
            options = sel_state.attributes.get("options") if sel_state is not None else None
            if isinstance(options, (list, tuple)) and action_label not in options:
                raise vol.Invalid(
                    f"Update your RuneForge firmware to burn '{action_label}' shards "
                    "(or bind a card UID in RuneShard Studio)."
                )
            await hass.services.async_call(
                "select",
                "select_option",
                {"entity_id": select_eid, "option": action_label},
                blocking=True,
            )
        await hass.services.async_call(
            "text",
            "set_value",
            {"entity_id": _control("text", "card_media_title"), "value": media},
            blocking=True,
        )
        await hass.services.async_call(
            "number",
            "set_value",
            {"entity_id": _control("number", "card_volume"), "value": volume},
            blocking=True,
        )
        await hass.services.async_call(
            "number",
            "set_value",
            {"entity_id": _control("number", "card_sleep_timer"), "value": sleep_min},
            blocking=True,
        )
        await hass.services.async_call(
            "text",
            "set_value",
            {
                "entity_id": _control("text", "card_speaker_override"),
                "value": speaker or "",
            },
            blocking=True,
        )
        runtime.note_burn_started(prefix, {"action_type": action_type, "media": media})
        await hass.services.async_call(
            "button",
            "press",
            {"entity_id": f"button.{prefix}_write_next_card"},
            blocking=True,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_PLAY_SHARD):
        hass.services.async_register(DOMAIN, SERVICE_PLAY_SHARD, _handle_play_shard)
    if not hass.services.has_service(DOMAIN, SERVICE_WRITE_SHARD):
        hass.services.async_register(DOMAIN, SERVICE_WRITE_SHARD, _handle_write_shard)

    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    await hass.config_entries.async_forward_entry_setups(entry, HUB_PLATFORMS)
    await async_register_panel_and_ws(hass)

    return True


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Apply live updates for Reader entries or reload the Hub entry."""
    if entry.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB) == ENTRY_TYPE_READER:
        _sync_reader_store(hass, entry)
        async_dispatcher_send(hass, SIGNAL_READERS_CHANGED)
        return
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a RuneCast hub or Reader config entry."""
    store = _domain_store(hass)
    entry_type = entry.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB)
    platforms = READER_PLATFORMS if entry_type == ENTRY_TYPE_READER else HUB_PLATFORMS
    unload_ok = await hass.config_entries.async_unload_platforms(entry, platforms)

    if entry_type == ENTRY_TYPE_READER:
        device_id = entry.data.get(CONF_READER_DEVICE)
        if device_id:
            store["readers"].pop(str(device_id), None)
        async_dispatcher_send(hass, SIGNAL_READERS_CHANGED)
        return unload_ok

    runtime: RuneCastRuntime | None = store["runtimes"].pop(entry.entry_id, None)
    if runtime is not None:
        await runtime.async_stop()
    if not store["runtimes"]:
        hass.services.async_remove(DOMAIN, SERVICE_PLAY_SHARD)
        hass.services.async_remove(DOMAIN, SERVICE_WRITE_SHARD)
        async_unregister_panel(hass)
    return unload_ok
