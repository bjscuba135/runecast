"""The RuneCast Home Assistant integration."""

from __future__ import annotations

import asyncio
import base64
from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta
import logging
import time
from typing import Any
import uuid

import voluptuous as vol

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry, SOURCE_INTEGRATION_DISCOVERY
from homeassistant.const import EVENT_STATE_CHANGED, Platform
from homeassistant.core import Event, HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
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
    APPLE_TV_POLL_SECONDS,
    APPLE_TV_WAIT_SECONDS,
    PLEX_ANDROID_APP,
    PLEX_ANDROID_LINK,
    PLEX_CONNECT_SECONDS,
    CONF_REFUSE_MIFARE,
    ATTR_ACTION_TYPE,
    ATTR_BY,
    ATTR_DEVICE_ID,
    ATTR_MEDIA_ID,
    ATTR_MEDIA,
    ATTR_PAYLOAD,
    ATTR_SHARD_ID,
    ATTR_SLEEP_MINUTES,
    ATTR_SPEAKER_OVERRIDE,
    ATTR_TARGET_PLAYER,
    ATTR_VOLUME,
    ATTR_YEAR,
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
    EVENT_CARD_SCAN,
    EVENT_SHARD_SCANNED,
    EVENT_WRITE_RESULT,
    LED_IDLE_DIM_AMBER,
    LED_IDLE_OFF,
    LED_MODE_FLASH_RESTORE,
    LED_MODE_PERSISTENT,
    READER_PROTOCOL,
    SERVICE_PLAY_SHARD,
    SERVICE_WRITE_SHARD,
    SIGNAL_CARDS_CHANGED,
    SIGNAL_LIBRARY_CHANGED,
    SIGNAL_READERS_CHANGED,
    SIGNAL_SHARD_SCANNED,
    WRITE_RESULT_SECONDS,
)
from .library import (
    MIFARE_WARNING,
    classify_nfc_tag,
    is_mifare_classic,
    library_category_for_type,
    normalize_uid,
    shard_item_to_payload,
)
from .library_store import async_get_library
from .finder import Found, async_find, can_find
from .ndef import (
    CARD_BLANK,
    CARD_MIFARE_OFF,
    CARD_OK,
    CARD_UNREAD,
    PLEX_TYPES,
    CardRead,
    ShardPayload,
    category_rgb,
    decode_card,
    encode_card,
    parse_shard_payload,
    same_action,
    same_media,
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
from .plex_link import plex_page_link, same_film
from .registry import (
    describe_media_players,
    device_action,
    discover_rune_devices,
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
from .resolver import FOUND

_LOGGER = logging.getLogger(__name__)

EVENT_TAG_SCANNED = "tag_scanned"
# Finding a shard's details must not hold up saving or burning it for long
DETAILS_TIMEOUT_SECONDS = 6
# Red blinks shown when a card can't be used, as (colour or None for off, seconds)
ERROR_BLINKS: tuple[tuple[tuple[int, int, int] | None, float], ...] = (
    ((255, 0, 0), 0.35),
    (None, 0.25),
    ((255, 0, 0), 0.35),
    (None, 0.25),
    ((255, 0, 0), 0.7),
)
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
    store.setdefault("live_cards", {})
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
        # Changes with every card played, so a slow lookup can tell it is outdated
        self._latest_play: dict[str, object] = {}
        self._last_scan_key: str = ""
        self._last_scan_ts: float = 0.0
        self._sleep_cancels: dict[str, Any] = {}
        self._jobs: dict[str, dict[str, Any]] = {}
        self._video_sessions: dict[str, dict[str, Any]] = {}
        # What each Runebound reader's card is playing, so it can carry on
        self._audio_sessions: dict[str, dict[str, Any]] = {}
        self._led_restore_cancels: dict[str, Any] = {}
        self._led_snapshots: dict[str, dict[str, Any]] = {}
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
        for event_type, handler in (
            (EVENT_CARD_SCAN, self._handle_card_scan),
            (EVENT_WRITE_RESULT, self._handle_write_result),
            (EVENT_TAG_SCANNED, self._handle_tag_scanned),
        ):
            self._unsubs.append(self.hass.bus.async_listen(event_type, handler))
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
        # Ask what is already seated. Readers that connect later tell us themselves.
        await self.async_refresh_cards()

    async def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        for player in list(self._sleep_cancels):
            self._cancel_sleep_timer(player)
        for job in self._jobs.values():
            job["cancel"]()
        self._jobs.clear()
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

    async def _call_reader(
        self, device_id: str | None, name: str, data: dict[str, Any] | None = None
    ) -> bool:
        """Call one of a reader's own actions. Returns False if it doesn't have it."""
        action = device_action(self.hass, device_id, name)
        if action is None:
            return False
        await self.hass.services.async_call("esphome", action, data or {}, blocking=False)
        return True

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

    def _snapshot_light(self, light_entity: str) -> None:
        """Remember how a light looks, unless it is already showing a flash."""
        if light_entity in self._led_snapshots:
            return
        st = self.hass.states.get(light_entity)
        attrs = st.attributes if st is not None else {}
        self._led_snapshots[light_entity] = {
            "state": st.state if st is not None else "off",
            **{
                key: attrs.get(key)
                for key in (
                    "brightness",
                    "rgb_color",
                    "rgbw_color",
                    "rgbww_color",
                    "hs_color",
                    "xy_color",
                    "color_temp_kelvin",
                    "color_mode",
                    "effect",
                )
            },
        }

    async def _flash_error(self, route: ReaderRoute) -> None:
        """Blink a reader's light red, then put it back as it was."""
        light = route.led_light
        st = self.hass.states.get(light) if light else None
        if st is None or st.state == "unavailable":
            return
        self._snapshot_light(light)
        if (cancel := self._led_restore_cancels.pop(light, None)) is not None:
            cancel()

        async def _blink() -> None:
            for colour, seconds in ERROR_BLINKS:
                service, data = "turn_off", {"entity_id": light}
                if colour is not None:
                    service = "turn_on"
                    data = build_light_turn_on_data(
                        light,
                        colour,
                        supported_color_modes=st.attributes.get("supported_color_modes"),
                    )
                await self.hass.services.async_call("light", service, data, blocking=False)
                await asyncio.sleep(seconds)
            self._led_restore_cancels.pop(light, None)
            await self._restore_light(light)

        task = self.hass.async_create_background_task(_blink(), "runecast_flash_error")
        self._led_restore_cancels[light] = task.cancel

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
            self._snapshot_light(light_entity)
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

    # --- Burning cards ---------------------------------------------------------

    async def async_find_details(
        self, shard: ShardPayload, link: str = ""
    ) -> dict[str, Any]:
        """Look up the artist, year, ID and exact link for a shard, if possible."""
        if not can_find(self.hass, shard):
            return {}
        try:
            async with asyncio.timeout(DETAILS_TIMEOUT_SECONDS):
                found = await async_find(
                    self.hass, shard, library=self._plex_library(shard, None), link=link
                )
        except TimeoutError:
            return {}
        return found.remember

    async def _remember_media(self, shard_id: str, details: dict[str, Any]) -> None:
        """Keep what was learnt about a shard's media in the Library."""
        library = await async_get_library(self.hass)
        if details and library.remember_media(shard_id, details):
            async_dispatcher_send(self.hass, SIGNAL_LIBRARY_CHANGED)

    async def async_write_card(
        self, shard: ShardPayload, shard_id: str = "", device_id: str = ""
    ) -> str:
        """Send a shard to a RuneForge to burn. Returns the job ID."""
        if not device_id:
            device_id = next(
                (d.device_id for d in discover_rune_devices(self.hass) if d.has_writer), ""
            )
        if not device_id:
            raise ServiceValidationError("No RuneForge writer device found")
        if device_action(self.hass, device_id, "runecast_write") is None:
            raise ServiceValidationError(
                "This RuneForge is offline, or needs to be reflashed with newer firmware"
            )

        if not shard.media_id:
            details = await self.async_find_details(shard)
            shard = replace(
                shard,
                by=shard.by or details.get("by", ""),
                year=shard.year or details.get("year", 0),
                media_id=details.get("media_id", ""),
            )
            if shard_id:
                await self._remember_media(shard_id, details)
        try:
            message = encode_card(shard, shard_id)
        except ValueError as err:
            raise ServiceValidationError(str(err)) from err

        job_id = uuid.uuid4().hex[:12]

        @callback
        def _no_result(_now: Any) -> None:
            job = self._jobs.pop(job_id, None)
            if job is not None:
                self.hass.async_create_task(
                    self._record_burn(
                        job,
                        "burn_failed",
                        detail="The RuneForge didn't report back. Check this shard "
                        "before using it.",
                    )
                )

        self._jobs[job_id] = {
            "shard": shard,
            "shard_id": shard_id,
            "device_id": device_id,
            "cancel": async_call_later(self.hass, WRITE_RESULT_SECONDS, _no_result),
        }
        await self._call_reader(
            device_id,
            "runecast_write",
            {"job": job_id, "ndef": base64.b64encode(message).decode()},
        )
        return job_id

    async def async_refresh_cards(self) -> None:
        """Ask every reader what is seated on it."""
        for dev in discover_rune_devices(self.hass):
            await self._call_reader(dev.device_id, "runecast_state")

    async def _handle_write_result(self, event: Event) -> None:
        """Finish a burn once its RuneForge says how it went."""
        job = self._jobs.pop(str(event.data.get("job") or ""), None)
        if job is None:
            return
        job["cancel"]()
        result = event.data.get("result")
        message = str(event.data.get("message") or "")
        uid = normalize_uid(event.data.get("uid"))
        if result == "cancelled":
            return
        if result != "ok":
            await self._record_burn(job, "burn_failed", uid=uid, detail=message)
        elif str(event.data.get("verified")) != "1":
            await self._record_burn(
                job,
                "burn_failed",
                uid=uid,
                detail="Written, but this type of shard couldn't be checked. Tap it on "
                "a reader to make sure it works.",
            )
        else:
            if job["shard_id"]:
                library = await async_get_library(self.hass)
                await library.async_mark_workflow([job["shard_id"]], burned=True)
            await self._record_burn(job, "burned", uid=uid)

    async def _record_burn(
        self, job: dict[str, Any], status: str, *, uid: str = "", detail: str = ""
    ) -> None:
        library = await async_get_library(self.hass)
        item = library.get_by_id(job["shard_id"])
        shard: ShardPayload = job["shard"]
        name, room = self._device_place(job["device_id"])
        await library.async_record_activity(
            {
                "device_id": job["device_id"],
                "device_name": name,
                "room": room or name or "RuneForge",
                "action_type": shard.type,
                "media": shard.media,
                "title": (item or {}).get("title") or shard.media,
                "uid": uid,
                "status": status,
                "library_id": job["shard_id"],
                "detail": detail,
            }
        )
        async_dispatcher_send(self.hass, SIGNAL_LIBRARY_CHANGED)

    # --- Reading cards ---------------------------------------------------------

    def _device_place(self, device_id: str | None) -> tuple[str, str]:
        """Return a device's name and the room it is in."""
        dev = dr.async_get(self.hass).async_get(device_id) if device_id else None
        if dev is None:
            return "", ""
        area = ar.async_get(self.hass).async_get_area(dev.area_id) if dev.area_id else None
        return dev.name_by_user or dev.name or "", area.name if area is not None else ""

    def _tag_name(self, tag_id: str) -> str:
        """Return the name given to a tag on Home Assistant's own Tags page."""
        ent_reg = er.async_get(self.hass)
        entity_id = ent_reg.async_get_entity_id("tag", "tag", tag_id)
        ent = ent_reg.async_get(entity_id) if entity_id else None
        return str(ent.name or ent.original_name or "") if ent is not None else ""

    def _forget_repeat(self, key: str, seconds: float) -> bool:
        """Return True if this is the scan we have only just handled."""
        now = time.monotonic()
        if key == self._last_scan_key and now - self._last_scan_ts < seconds:
            return True
        self._last_scan_key, self._last_scan_ts = key, now
        return False

    async def _record_problem(
        self,
        device_id: str | None,
        *,
        title: str,
        status: str,
        detail: str = "",
        uid: str = "",
        tag_type: str = "",
        library_id: str = "",
    ) -> None:
        name, room = self._device_place(device_id)
        library = await async_get_library(self.hass)
        await library.async_record_activity(
            {
                "device_id": str(device_id or ""),
                "device_name": name,
                "room": room or name or str(device_id or "Unknown"),
                "title": title,
                "uid": uid,
                "tag_type": tag_type,
                "status": status,
                "library_id": library_id,
                "detail": detail,
            }
        )
        async_dispatcher_send(self.hass, SIGNAL_LIBRARY_CHANGED)

    async def _handle_card_scan(self, event: Event) -> None:
        """Handle a card reported by a RuneCast reader."""
        device_id = event.data.get("device_id")
        raw_uid = str(event.data.get("uid") or "")
        uid = normalize_uid(raw_uid)
        reason = event.data.get("reason")
        tag_type = classify_nfc_tag(raw_uid, event.data.get("tag_type"))["label"]
        proto = str(event.data.get("proto") or "")
        if not proto.isdigit() or int(proto) > READER_PROTOCOL:
            if reason == "scan" and not self._forget_repeat(f"proto|{device_id}", 8.0):
                await self._record_problem(
                    device_id,
                    title="This reader needs a newer RuneCast",
                    status="refused",
                    detail="Update RuneCast to use this reader's firmware.",
                    uid=uid,
                    tag_type=tag_type,
                )
            return

        mifare = is_mifare_classic(uid, event.data.get("tag_type"))
        if not mifare:
            card = decode_card(str(event.data.get("ndef") or ""))
        elif self.config.get(CONF_REFUSE_MIFARE, False):
            card = CardRead(CARD_MIFARE_OFF)
        else:
            # Only the link counts, whatever is written on the card
            card = CardRead(CARD_BLANK)
        library = await async_get_library(self.hass)
        item: dict[str, Any] | None = None
        shard = card.shard
        if shard is not None:
            item = library.find_for_card(shard, shard_id=card.shard_id, uid=uid)
        elif card.refusal:
            item = library.get_by_id(card.shard_id)
        else:
            item = library.find_by_uid(uid)
            if item is not None:
                shard = shard_item_to_payload(item)
            else:
                shard = parse_shard_payload(self._tag_name(raw_uid))
            if shard is None and not mifare and event.data.get("read") == "failed":
                # Not blank: the reader saw the shard but couldn't get its contents
                card = CardRead(CARD_UNREAD)
        self._show_card(device_id, uid, tag_type, card, shard, item, link_only=mifare)

        # A reason we don't know must not play anything either
        if reason != "scan":
            return
        if card.refusal:
            if self._forget_repeat(f"refused|{device_id}|{uid}", 8.0):
                return
            _LOGGER.warning("RuneCast refused shard %s: %s", uid, card.status)
            await self._flash_error(self.resolve_device_route(device_id))
            await self._record_problem(
                device_id,
                title=(item or {}).get("title") or f"Shard {uid}",
                status="refused",
                detail=card.refusal,
                uid=uid,
                tag_type=tag_type,
                library_id=card.shard_id if item else "",
            )
            return
        if shard is None:
            if self._forget_repeat(f"unmapped|{device_id}|{uid}", 8.0):
                return
            await self._record_problem(
                device_id,
                title=f"MIFARE Classic card not linked ({uid})"
                if mifare
                else f"Blank or unreadable shard ({uid})"
                if card.status == CARD_BLANK
                else f"Not a RuneShard ({uid})",
                status="unmapped",
                detail=MIFARE_WARNING if mifare else "",
                uid=uid,
                tag_type=tag_type,
            )
            return
        await self._play_scanned(device_id, shard, uid, tag_type, item)

    def _show_card(
        self,
        device_id: str | None,
        uid: str,
        tag_type: str,
        card: CardRead,
        shard: ShardPayload | None,
        item: dict[str, Any] | None,
        *,
        link_only: bool,
    ) -> None:
        """Tell the panel what is on a reader."""
        if not device_id:
            return
        out_of_date = (
            card.status == CARD_OK
            and item is not None
            and item["id"] == card.shard_id
            and not same_action(card.shard, shard_item_to_payload(item))
        )
        same = (
            item is not None
            and shard is not None
            and same_media(shard, shard_item_to_payload(item))
        )
        _domain_store(self.hass)["live_cards"][device_id] = {
            "uid": uid,
            "tag_type": tag_type,
            "status": card.status,
            "refusal": card.refusal,
            "action_type": shard.type if shard else "",
            "media": shard.media if shard else "",
            "title": item["title"] if same else shard.media if shard else "",
            "library_id": item["id"] if item else "",
            "raw": shard.raw if shard and isinstance(shard.raw, str) else "",
            "volume": shard.volume if shard else 0,
            "sleep_minutes": shard.sleep_minutes if shard else 0,
            "speaker_override": (shard.speaker or "") if shard else "",
            "by": shard.by if shard else "",
            "year": shard.year if shard else 0,
            "media_id": shard.media_id if shard else "",
            "uid_mapped": card.status != CARD_OK and shard is not None,
            "out_of_date": out_of_date,
            "link_only": link_only,
        }
        async_dispatcher_send(self.hass, SIGNAL_CARDS_CHANGED)

    async def _handle_tag_scanned(self, event: Event) -> None:
        """Handle Home Assistant's own tag event, for scans that aren't from our readers."""
        device_id = event.data.get("device_id")
        if self._find_sibling_entity(device_id, "_runecast_protocol"):
            # This reader sends the whole card itself
            return
        uid = normalize_uid(event.data.get("tag_id"))
        if self._find_sibling_entity(
            device_id, "_runecast_firmware"
        ) or self._find_sibling_entity(device_id, "_card_present"):
            if not self._forget_repeat(f"reflash|{device_id}", 8.0):
                await self._record_problem(
                    device_id,
                    title="Reflash this reader",
                    status="refused",
                    detail="Its firmware is too old for this version of RuneCast.",
                    uid=uid,
                )
            return

        shard = parse_shard_payload(event.data.get("name") or event.data.get("tag_id"))
        item: dict[str, Any] | None = None
        if shard is None:
            library = await async_get_library(self.hass)
            if (item := library.find_by_uid(uid)) is not None:
                shard = shard_item_to_payload(item)
        if shard is not None:
            await self._play_scanned(
                device_id, shard, uid, classify_nfc_tag(event.data.get("tag_id"))["label"], item
            )

    async def _play_scanned(
        self,
        device_id: str | None,
        shard: ShardPayload,
        uid: str,
        tag_type: str,
        item: dict[str, Any] | None,
    ) -> None:
        """Play a scanned shard, unless it is a repeat or not allowed here."""
        debounce = float(self.config.get(CONF_DEBOUNCE_SECONDS, DEFAULT_DEBOUNCE_SECONDS))
        audio_key = shard.key
        audio_session = self._audio_sessions.get(str(device_id or ""))
        # A card put back after being lifted is not a duplicate read
        put_back = (
            audio_session is not None
            and audio_session["lifted"] is not None
            and audio_session["key"] == audio_key
        )
        if self._forget_repeat(f"{device_id}|{shard.key}", 0 if put_back else debounce):
            _LOGGER.debug("Debounced duplicate RuneShard scan: %s", shard.key)
            return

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
        dev_name, area_name = self._device_place(device_id)
        room_label = area_name or dev_name or str(device_id or "Unknown")

        dry_run = bool(route.testing_mode)
        starting: asyncio.Task[tuple[str, str, dict[str, Any]]] | None = None
        library_id = str(item["id"]) if item else ""
        same = item is not None and same_media(shard, shard_item_to_payload(item))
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
                shard,
                route=route,
                device_id=device_id,
                carry_on=carry_on,
                link=item["link"] if same else "",
            )

        lib_obj = await async_get_library(self.hass)
        if library_id:
            await lib_obj.async_record_seen(
                library_id, room=room_label, device_id=str(device_id or "")
            )
        act_status = "dry_run" if dry_run else ("blocked" if not allowed else "played")
        activity = {
            "device_id": str(device_id or ""),
            "device_name": dev_name or "",
            "room": room_label,
            "action_type": shard.type,
            "media": shard.media,
            "title": item["title"] if same else shard.media,
            "uid": uid,
            "tag_type": tag_type,
            "status": act_status,
            "library_id": library_id,
            "detail": "No screen chosen for this room"
            if no_screen and act_status == "blocked"
            else "",
        }
        if starting is None:
            await lib_obj.async_record_activity(activity)
        else:
            # Media can take a while to start, so log what actually happened
            async def _record_when_started() -> None:
                status, detail, remember = await starting
                if same:
                    await self._remember_media(library_id, remember)
                await lib_obj.async_record_activity(
                    {**activity, "status": status, "detail": detail}
                )

            self.hass.async_create_background_task(
                _record_when_started(), "runecast_record_start"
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
            "library_id": library_id or None,
            "tag_uid": uid,
            "tag_type": tag_type,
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

    def _film_is_on(self, screen: dict[str, str], found: Found) -> bool:
        """Whether this exact film is already playing or paused on a screen."""
        state, playing = self._plex_app_state(screen)
        if state not in {"paused", "playing"}:
            return False
        st = self.hass.states.get(self._watched_plex_app(screen) or "")
        key = str(st.attributes.get("media_content_id") or "") if st else ""
        if key.isdigit():
            return key == found.link.rsplit("/", 1)[-1]
        return same_film(playing, found.title)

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
                "Plex opened, but this TV's app can't be told to play. Film shards "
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
        shard: ShardPayload,
        route: ReaderRoute | None,
        target: str,
        title: str,
        device_id: str | None,
        session: dict[str, Any] | None,
        link: str,
    ) -> tuple[str, str, dict[str, Any]]:
        """Find and start a film or episode."""

        def _stopped() -> bool:
            # A newer card took over, or this one was lifted out
            return session is not None and (
                self._video_sessions.get(device_id or "") is not session
                or bool(session.get("paused"))
            )

        error = ""
        detail = ""
        remember: dict[str, Any] = {}
        try:
            # Look for it first, so a missing film doesn't switch the TV on
            found = await async_find(
                self.hass, shard, library=self._plex_library(shard, route), link=link
            )
            if found.status != FOUND:
                raise HomeAssistantError(found.detail)
            remember = found.remember
            player: str | None = target
            screen = self._screen_for(target)
            android = screen["kind"] == KIND_ANDROID_TV
            is_film = shard.type == "plex_film"
            if android:
                if (
                    is_film
                    and self._find_plex_player(screen) is None
                    and self._film_is_on(screen, found)
                ):
                    # The same film is already on this TV, so carry on. Plex can be
                    # slow to report a pause, so ask it to play either way.
                    self._watch_page_session(session, screen, has_played=True)
                    await self.hass.services.async_call(
                        "media_player", "media_play", {"entity_id": target}, blocking=True
                    )
                    return "played", "", remember
            if android and self._find_plex_player(screen) is None:
                page = plex_page_link(found.link, is_show=not is_film)
                player = await self._wait_for_plex(screen, _stopped, page)
            elif screen["kind"] != KIND_DIRECT:
                player = await self._wait_for_plex(screen, _stopped)
            if _stopped():
                if device_id and self._video_sessions.get(device_id) is session:
                    await self._end_video_session(device_id)
                return "cancelled", "Shard lifted or replaced before Plex was ready", remember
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
                        "media_content_type": "movie"
                        if shard.type == "plex_film"
                        else "episode",
                        "media_content_id": found.play_id,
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
            return "played", detail, remember

        self._report_failure(title, target, error, device_id)
        if device_id and self._video_sessions.get(device_id) is session:
            # Don't leave the room in cinema mode with nothing playing
            await self._end_video_session(device_id)
        return "failed", error, remember

    def _report_failure(
        self, title: str, target: str, error: str, device_id: str | None
    ) -> None:
        """Say why something didn't play, on screen and on the reader's light."""
        _LOGGER.warning("RuneCast could not play %s on %s: %s", title, target, error)
        persistent_notification.async_create(
            self.hass,
            f"**{title}** didn't start on `{target}`.\n\n{error}",
            title="RuneCast couldn't play a shard",
            notification_id=f"runecast_play_{device_id or 'cast'}",
        )
        if device_id:
            self.hass.async_create_task(
                self._flash_error(self.resolve_device_route(device_id))
            )

    def _plex_library(self, shard: ShardPayload, route: ReaderRoute | None) -> str:
        """Return the Plex library to look in when a card doesn't name one."""
        if shard.type == "plex_film":
            return (route.plex_films_library if route else None) or self.config.get(
                CONF_PLEX_FILMS_LIBRARY, DEFAULT_PLEX_FILMS_LIBRARY
            )
        return (route.plex_tv_library if route else None) or self.config.get(
            CONF_PLEX_TV_LIBRARY, DEFAULT_PLEX_TV_LIBRARY
        )

    async def _start_audio(
        self, shard: ShardPayload, target: str, device_id: str | None, link: str
    ) -> tuple[str, str, dict[str, Any]]:
        """Find and start music, a book or a podcast."""
        this_play = self._latest_play[device_id or target]
        session = self._audio_sessions.get(device_id or "")
        remember: dict[str, Any] = {}
        try:
            media = shard.media
            if can_find(self.hass, shard):
                found = await async_find(self.hass, shard, link=link)
                if found.status != FOUND:
                    raise HomeAssistantError(found.detail)
                media, remember = found.play_id, found.remember
                if self._latest_play[device_id or target] is not this_play:
                    return "cancelled", "Another shard was read first", remember
                if session is not None and session["lifted"] is not None:
                    # Nothing has started, so putting it back starts from scratch
                    if self._audio_sessions.get(device_id or "") is session:
                        self._audio_sessions.pop(device_id or "")
                    return "cancelled", "Shard lifted before it started", remember
            await self._play_audio(shard, target, media)
        except Exception as err:  # noqa: BLE001 - other integrations raise many types
            error = str(err) or type(err).__name__
            if session is not None and self._audio_sessions.get(device_id or "") is session:
                self._audio_sessions.pop(device_id or "")
            self._report_failure(shard.media, target, error, device_id)
            return "failed", error, remember
        return "played", "", remember

    async def _play_audio(self, shard: ShardPayload, target: str, media: str) -> None:
        ma_type = {"playlist_shuffle": "playlist", "podcast_latest": "podcast"}.get(
            shard.type, shard.type
        )
        if not self.hass.services.has_service("music_assistant", "play_media"):
            await self.hass.services.async_call(
                "media_player",
                "play_media",
                {
                    "entity_id": target,
                    "media_content_id": media,
                    "media_content_type": ma_type,
                },
                blocking=True,
            )
            return
        data: dict[str, Any] = {"entity_id": target, "media_id": media}
        if ma_type != "uri":
            data["media_type"] = ma_type
        if shard.type in {"playlist_shuffle", "podcast_latest"}:
            data["enqueue"] = "replace"
        if shard.type == "podcast_latest":
            data["start_item"] = "latest"
        await self.hass.services.async_call(
            "music_assistant", "play_media", data, blocking=True
        )
        if shard.type == "playlist_shuffle":
            await self.hass.services.async_call(
                "media_player",
                "shuffle_set",
                {"entity_id": target, "shuffle": True},
                blocking=False,
            )

    async def async_execute_shard(
        self,
        shard: ShardPayload,
        player_override: str | None = None,
        volume_override: int | None = None,
        sleep_override: int | None = None,
        route: ReaderRoute | None = None,
        device_id: str | None = None,
        carry_on: bool = False,
        link: str = "",
    ) -> asyncio.Task[tuple[str, str, dict[str, Any]]] | None:
        """Execute a parsed RuneShard payload.

        ``carry_on`` resumes what an audio shard was already playing. ``link`` is the
        exact item the Library remembers for this shard.

        Media starts in the background. The returned task gives ``(status, detail,
        details for the Library)`` once playback has started or failed.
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

        if is_audio or is_video:
            self._latest_play[device_id or target] = object()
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

        if shard.type in PLEX_TYPES:
            title = shard.plex_spec("")[1]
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
            return self.hass.async_create_background_task(
                self._start_plex(shard, route, target, title, device_id, session, link),
                "runecast_start_plex",
            )

        return self.hass.async_create_background_task(
            self._start_audio(shard, target, device_id, link), "runecast_start_audio"
        )

    async def async_cast_from_library(
        self,
        shard: ShardPayload,
        *,
        device_id: str | None = None,
        target_player: str | None = None,
        volume_override: int | None = None,
        sleep_override: int | None = None,
        link: str = "",
        library_id: str = "",
    ) -> None:
        """Execute a library shard using an optional room device's full route."""
        route = self.resolve_device_route(device_id) if device_id else None
        starting = await self.async_execute_shard(
            shard,
            player_override=target_player,
            volume_override=volume_override,
            sleep_override=sleep_override,
            route=route,
            device_id=device_id,
            link=link,
        )
        if starting is not None and library_id:

            async def _remember() -> None:
                await self._remember_media(library_id, (await starting)[2])

            self.hass.async_create_background_task(_remember(), "runecast_remember_media")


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
        shard_id = str(call.data.get(ATTR_SHARD_ID) or "").strip()
        if shard_id:
            item = (await async_get_library(hass)).get_by_id(shard_id)
            if item is None:
                raise ServiceValidationError("That shard is no longer in the Library")
            shard = shard_item_to_payload(item)
        else:
            shard = ShardPayload(
                type=str(call.data.get(ATTR_ACTION_TYPE) or "").strip().lower(),
                media=str(call.data.get(ATTR_MEDIA) or "").strip(),
                volume=int(call.data.get(ATTR_VOLUME) or 0),
                sleep_minutes=int(call.data.get(ATTR_SLEEP_MINUTES) or 0),
                speaker=str(call.data.get(ATTR_SPEAKER_OVERRIDE) or "").strip() or None,
                by=str(call.data.get(ATTR_BY) or "").strip(),
                year=int(call.data.get(ATTR_YEAR) or 0),
                media_id=str(call.data.get(ATTR_MEDIA_ID) or "").strip(),
            )
        await runtime.async_write_card(
            shard, shard_id, str(call.data.get(ATTR_DEVICE_ID) or "").strip()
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
