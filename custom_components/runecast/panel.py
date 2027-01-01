"""Custom sidebar panel and WebSocket API for RuneCast."""

from __future__ import annotations

import asyncio
import base64
from collections.abc import Mapping
import logging
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlparse

import aiohttp
import voluptuous as vol

from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import (
    async_dispatcher_connect,
    async_dispatcher_send,
)
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.network import NoURLAvailableError, get_url

from .const import (
    ACTION_LABELS,
    CONF_ALLOWED_PLAYERS,
    CONF_APPLE_TV_REMOTE,
    CONF_DEBOUNCE_SECONDS,
    CONF_DEFAULT_PLAYER,
    CONF_ENTRY_TYPE,
    CONF_LED_LIGHT,
    CONF_PLEX_FILMS_LIBRARY,
    CONF_PLEX_SCAN_BUTTON,
    CONF_REFUSE_MIFARE,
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
    CONF_RUNEBOUND_MODE,
    DEFAULT_DEBOUNCE_SECONDS,
    DEFAULT_LED_FLASH_SECONDS,
    DEFAULT_LED_IDLE_ACTION,
    DEFAULT_LED_MODE,
    DEFAULT_PLEX_FILMS_LIBRARY,
    DEFAULT_PLEX_TV_LIBRARY,
    DEFAULT_READER_VOLUME,
    DEFAULT_RUNEBOUND_MODE,
    DEFAULT_VIDEO_END_TIMEOUT,
    DOMAIN,
    ENTRY_TYPE_HUB,
    ENTRY_TYPE_READER,
    FLASHER_URL,
    LATEST_FIRMWARE_VERSION,
    PANEL_ICONS_URL,
    PANEL_STATIC_URL,
    PANEL_URL_PATH,
    PANEL_VERSION,
    SPEAKER_TEST_SECONDS,
    SIGNAL_CARDS_CHANGED,
    SIGNAL_LIBRARY_CHANGED,
    SIGNAL_READERS_CHANGED,
)
from .discovery import group_discovered_devices
from .finder import collect_live_plex_apis
from .library import (
    check_firmware_update,
    extract_google_books_cover_candidates,
    extract_openlibrary_cover_candidates,
    extract_plex_search_candidates,
    extract_plex_section_keys,
    normalize_uid,
    shard_item_to_payload,
    simplify_artwork_query,
)
from .library_store import async_get_library
from .ndef import ShardPayload, encode_shard_payload, parse_shard_payload
from .media_setup import (
    AUDIO_ONLY_PLATFORMS,
    entity_changes,
    guess_screen_kind,
    normalize_screens,
    normalize_speakers,
    suggest_media,
)
from .registry import (
    describe_media_players,
    discover_rune_devices,
    find_device_entity as _find_device_entity,
    find_wled_selects,
    get_filtered_media_players,
)
from .resolver import main_title
from .routing import (
    light_supports_rgb,
    normalize_quiet_and_preset_settings,
    shard_group_for_type,
)

_LOGGER = logging.getLogger(__name__)
MAX_ARTWORK_FETCH_BYTES = 2_500_000


def _find_hub_entry(hass: HomeAssistant) -> ConfigEntry | None:
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB) == ENTRY_TYPE_HUB:
            return entry
    return None


def _reader_entries_by_device(hass: HomeAssistant) -> dict[str, ConfigEntry]:
    mapping: dict[str, ConfigEntry] = {}
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_READER:
            dev_id = entry.data.get(CONF_READER_DEVICE)
            if dev_id:
                mapping[str(dev_id)] = entry
    return mapping


def _read_last_shard_for_device(
    hass: HomeAssistant,
    device_id: str,
    reader_entry: ConfigEntry | None,
) -> tuple[str | None, str | None]:
    ent_reg = er.async_get(hass)
    if reader_entry is not None:
        last_ent_id = ent_reg.async_get_entity_id(
            "sensor", DOMAIN, f"{reader_entry.entry_id}_last_shard"
        )
        if last_ent_id and (st := hass.states.get(last_ent_id)):
            if st.state not in {"unknown", "unavailable", ""}:
                stype = st.attributes.get("type")
                if not stype and (parsed := parse_shard_payload(st.state)):
                    stype = parsed.type
                return st.state, str(stype) if stype else None
        for ent in er.async_entries_for_config_entry(ent_reg, reader_entry.entry_id):
            if ent.entity_id.startswith("sensor.") and ent.entity_id.endswith(
                "_last_runeshard"
            ):
                st = hass.states.get(ent.entity_id)
                if st and st.state not in {"unknown", "unavailable", ""}:
                    stype = st.attributes.get("type")
                    if not stype and (parsed := parse_shard_payload(st.state)):
                        stype = parsed.type
                    return st.state, str(stype) if stype else None
    return None, None


def _esphome_builder_path(hass: HomeAssistant, device_id: str) -> str:
    """Return the page of the ESPHome app if it manages this device, or ""."""
    dev = dr.async_get(hass).async_get(device_id)
    # ESPHome only points a device at its app when the app has that device's config
    url = str((dev.configuration_url if dev else None) or "")
    scheme = "homeassistant://"
    return f"/{url.removeprefix(scheme)}" if url.startswith(scheme) else ""


def _find_esphome_entry_id(hass: HomeAssistant, device_id: str) -> str | None:
    """Return the ESPHome ConfigEntry ID owning this device, if any."""
    dev = dr.async_get(hass).async_get(device_id)
    if dev is None:
        return None
    candidate_ids: list[str] = []
    primary = getattr(dev, "config_entry_id", None)
    if primary:
        candidate_ids.append(primary)
    else:
        legacy_primary = getattr(dev, "primary_config_entry", None)
        if legacy_primary:
            candidate_ids.append(legacy_primary)
    if not candidate_ids:
        candidate_ids.extend(getattr(dev, "config_entries", ()) or ())
    for ce_id in candidate_ids:
        entry = hass.config_entries.async_get_entry(ce_id)
        if entry is not None and entry.domain == "esphome":
            return entry.entry_id
    return None


def _find_last_shard_entity(
    hass: HomeAssistant, reader_entry: ConfigEntry | None
) -> str | None:
    if reader_entry is None:
        return None
    ent_reg = er.async_get(hass)
    last_ent_id = ent_reg.async_get_entity_id(
        "sensor", DOMAIN, f"{reader_entry.entry_id}_last_shard"
    )
    if last_ent_id:
        return last_ent_id
    for ent in er.async_entries_for_config_entry(ent_reg, reader_entry.entry_id):
        if ent.entity_id.startswith("sensor.") and ent.entity_id.endswith(
            "_last_runeshard"
        ):
            return ent.entity_id
    return None


def _list_entities_with_icons(
    hass: HomeAssistant, domain: str
) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    for st in hass.states.async_all(domain):
        name = str(st.attributes.get("friendly_name") or st.entity_id)
        icon = str(st.attributes.get("icon") or "")
        items.append({"entity_id": st.entity_id, "name": name, "icon": icon})
    items.sort(key=lambda item: (item["name"].lower(), item["entity_id"].lower()))
    return items


def _list_pre_video_actions(hass: HomeAssistant) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    for domain, kind in (
        ("input_boolean", "Toggle"),
        ("switch", "Switch"),
        ("script", "Script"),
        ("scene", "Scene"),
    ):
        for st in hass.states.async_all(domain):
            name = str(st.attributes.get("friendly_name") or st.entity_id)
            items.append({"entity_id": st.entity_id, "name": name, "kind": kind})
    items.sort(key=lambda item: (item["kind"], item["name"].lower(), item["entity_id"].lower()))
    return items


def _list_tv_power_entities(hass: HomeAssistant) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    for domain, kind in (("media_player", "Media Player"), ("switch", "Switch")):
        for st in hass.states.async_all(domain):
            name = str(st.attributes.get("friendly_name") or st.entity_id)
            items.append({"entity_id": st.entity_id, "name": name, "kind": kind})
    items.sort(key=lambda item: (item["kind"], item["name"].lower(), item["entity_id"].lower()))
    return items


def _read_last_shard_meta(
    hass: HomeAssistant,
    reader_entry: ConfigEntry | None,
) -> tuple[bool, str | None]:
    last_ent_id = _find_last_shard_entity(hass, reader_entry)
    if last_ent_id and (st := hass.states.get(last_ent_id)):
        return bool(st.attributes.get("dry_run", False)), (
            str(st.attributes["would_do"])
            if st.attributes.get("would_do")
            else None
        )
    return False, None


def _list_lights_with_meta(hass: HomeAssistant) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for st in hass.states.async_all("light"):
        attrs = st.attributes
        supports_rgb = light_supports_rgb(attrs.get("supported_color_modes"))
        raw_fx = attrs.get("effect_list")
        effects = [str(fx) for fx in raw_fx if fx] if isinstance(raw_fx, (list, tuple)) else []
        preset_select, _palette = find_wled_selects(hass, st.entity_id)
        preset_state = hass.states.get(preset_select) if preset_select else None
        raw_presets = (
            preset_state.attributes.get("options") if preset_state is not None else None
        )
        items.append(
            {
                "entity_id": st.entity_id,
                "name": str(attrs.get("friendly_name") or st.entity_id),
                "kind": "RGB" if supports_rgb else "Light",
                "supports_rgb": supports_rgb,
                "effect_list": effects,
                "presets": [str(p) for p in raw_presets or []],
            }
        )
    items.sort(key=lambda item: (item["name"].lower(), item["entity_id"].lower()))
    return items


def _list_entities_for_domain(hass: HomeAssistant, domain: str) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    for st in hass.states.async_all(domain):
        name = str(st.attributes.get("friendly_name") or st.entity_id)
        items.append({"entity_id": st.entity_id, "name": name})
    items.sort(key=lambda item: (item["name"].lower(), item["entity_id"].lower()))
    return items


@websocket_api.websocket_command({vol.Required("type"): "runecast/overview"})
@websocket_api.async_response
async def ws_runecast_overview(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return grouped hub settings, RuneBoxes, RuneTaps, RuneForges, and entities."""
    from . import get_all_configured_readers, get_media_setup

    hub_entry = _find_hub_entry(hass)
    hub_merged: dict[str, Any] = (
        {**hub_entry.data, **hub_entry.options} if hub_entry is not None else {}
    )
    described = describe_media_players(hass)
    platforms = {p["entity_id"]: p["platform"] for p in described}
    areas_by_player = {p["entity_id"]: p["area_id"] for p in described}
    screen_kinds = {p["entity_id"]: guess_screen_kind(p) for p in described}
    media_setup = get_media_setup(hass, hub_entry)
    listed = {
        row["entity_id"] for key in ("speakers", "screens") for row in media_setup[key]
    }
    suggested = {
        key: [row for row in rows if row["entity_id"] not in listed]
        for key, rows in suggest_media(described).items()
    }
    area_names = {
        area.id: area.name for area in ar.async_get(hass).async_list_areas()
    }
    all_readers = get_all_configured_readers(hass, hub_entry)
    reader_entries = _reader_entries_by_device(hass)
    dev_reg = dr.async_get(hass)
    detected = discover_rune_devices(
        hass,
        configured_readers=all_readers,
        hub_default_player=hub_merged.get(CONF_DEFAULT_PLAYER),
    )
    grouped = group_discovered_devices(detected)
    seen_ids = {d.device_id for d in detected}

    def _needs_screen(cfg: dict[str, Any], target: str) -> bool:
        if str(cfg.get(CONF_READER_VIDEO_PLAYER) or "").strip():
            return False
        return not target or platforms.get(target) in AUDIO_ONLY_PLATFORMS

    live_cards = hass.data.get(DOMAIN, {}).get("live_cards", {})

    def _serialize_device(dev: Any) -> dict[str, Any]:
        cfg = all_readers.get(dev.device_id) if isinstance(all_readers, dict) else {}
        if not isinstance(cfg, dict):
            cfg = {}
        reader_entry = reader_entries.get(dev.device_id)
        last_shard, last_shard_type = _read_last_shard_for_device(
            hass, dev.device_id, reader_entry
        )
        last_dry_run, last_would_do = _read_last_shard_meta(hass, reader_entry)
        has_runebound = CONF_READER_RUNEBOUND in cfg and cfg[CONF_READER_RUNEBOUND] is not None
        effective_led = (
            str(cfg.get(CONF_READER_LED) or "").strip()
            if dev.is_configured
            else str(dev.detected_led or "").strip()
        )
        fw_entity = _find_device_entity(
            hass, dev.device_id, "sensor", "_runecast_firmware"
        )
        fw_state = hass.states.get(fw_entity) if fw_entity else None
        fw_check = check_firmware_update(
            fw_state.state if fw_state is not None else None,
            LATEST_FIRMWARE_VERSION,
            reports_version=fw_entity is not None,
        )
        target_player = str(
            cfg.get(CONF_READER_PLAYER)
            or dev.suggested_player
            or hub_merged.get(CONF_DEFAULT_PLAYER)
            or ""
        )
        return {
            "device_id": dev.device_id,
            "entry_id": reader_entry.entry_id if reader_entry else None,
            "esphome_entry_id": _find_esphome_entry_id(hass, dev.device_id),
            "esphome_url": _esphome_builder_path(hass, dev.device_id),
            "firmware_version": fw_check["installed"],
            "firmware_latest": fw_check["latest"],
            "firmware_update_available": bool(fw_check["update_available"]),
            # Firmware from before card format v1 can't send or burn cards any more
            "needs_reflash": _find_device_entity(
                hass, dev.device_id, "sensor", "_runecast_protocol"
            )
            is None,
            "name": dev.name,
            "role": dev.role,
            "role_label": dev.role_label,
            "area": dev.area_name or "Unassigned",
            "area_id": dev.area_id or "",
            "has_writer": dev.has_writer,
            "live_card": live_cards.get(dev.device_id),
            "configured": dev.is_configured,
            "target_player": target_player,
            "suggested_player": dev.suggested_player or "",
            "video_player": str(cfg.get(CONF_READER_VIDEO_PLAYER) or "").strip(),
            "tv_power_entity": str(cfg.get(CONF_READER_TV_POWER) or "").strip(),
            "pre_video_action": str(cfg.get(CONF_READER_PRE_VIDEO_ACTION) or "").strip(),
            "pre_tv_action": str(cfg.get(CONF_READER_PRE_TV_ACTION) or "").strip(),
            "on_video_pause_action": str(cfg.get(CONF_READER_ON_VIDEO_PAUSE) or "").strip(),
            "on_video_end_action": str(cfg.get(CONF_READER_ON_VIDEO_END) or "").strip(),
            "on_tv_pause_action": str(cfg.get(CONF_READER_ON_TV_PAUSE) or "").strip(),
            "on_tv_end_action": str(cfg.get(CONF_READER_ON_TV_END) or "").strip(),
            "video_end_timeout": int(
                cfg.get(CONF_READER_VIDEO_END_TIMEOUT, DEFAULT_VIDEO_END_TIMEOUT)
                if cfg.get(CONF_READER_VIDEO_END_TIMEOUT) is not None
                else DEFAULT_VIDEO_END_TIMEOUT
            ),
            "pre_audio_action": str(cfg.get(CONF_READER_PRE_AUDIO_ACTION) or "").strip(),
            "plex_films_library": str(cfg.get(CONF_READER_PLEX_FILMS_LIBRARY) or "").strip(),
            "plex_tv_library": str(cfg.get(CONF_READER_PLEX_TV_LIBRARY) or "").strip(),
            "audio_enabled": bool(cfg.get(CONF_READER_AUDIO_ENABLED, True)),
            "needs_screen": _needs_screen(cfg, target_player),
            "video_enabled": bool(cfg.get(CONF_READER_VIDEO_ENABLED, True)),
            "controls_enabled": bool(cfg.get(CONF_READER_CONTROLS_ENABLED, True)),
            "scenes_enabled": bool(cfg.get(CONF_READER_SCENES_ENABLED, True)),
            "testing_mode": bool(cfg.get(CONF_READER_TESTING_MODE, False)),
            **normalize_quiet_and_preset_settings(cfg),
            "led_light": effective_led,
            "led_mode": str(cfg.get(CONF_READER_LED_MODE) or DEFAULT_LED_MODE).strip(),
            "led_flash_seconds": int(
                cfg.get(CONF_READER_LED_FLASH_SECONDS, DEFAULT_LED_FLASH_SECONDS)
                if cfg.get(CONF_READER_LED_FLASH_SECONDS) is not None
                else DEFAULT_LED_FLASH_SECONDS
            ),
            "led_effect": str(cfg.get(CONF_READER_LED_EFFECT) or "").strip(),
            "led_idle_action": str(
                cfg.get(CONF_READER_LED_IDLE_ACTION) or DEFAULT_LED_IDLE_ACTION
            ).strip(),
            "runebound_mode": bool(cfg[CONF_READER_RUNEBOUND])
            if has_runebound
            else bool(hub_merged.get(CONF_RUNEBOUND_MODE, DEFAULT_RUNEBOUND_MODE)),
            "default_volume": int(
                cfg.get(CONF_READER_VOLUME, DEFAULT_READER_VOLUME) or 0
            ),
            "last_shard": last_shard,
            "last_shard_type": last_shard_type,
            "last_dry_run": last_dry_run,
            "last_would_do": last_would_do,
            "card_present_entity": _find_device_entity(
                hass, dev.device_id, "binary_sensor", "_card_present"
            ),
            "card_uid_entity": _find_device_entity(
                hass, dev.device_id, "sensor", "_current_card"
            ),
            "card_tag_type_entity": _find_device_entity(
                hass, dev.device_id, "sensor", "_card_tag_type"
            ),
            "writer_status_entity": _find_device_entity(
                hass, dev.device_id, "sensor", "_writer_status"
            ),
            "cancel_write_entity": _find_device_entity(
                hass, dev.device_id, "button", "_cancel_write"
            ),
            "erase_card_entity": _find_device_entity(
                hass, dev.device_id, "button", "_erase_wipe_card"
            ),
            "last_shard_entity": _find_last_shard_entity(hass, reader_entry),
        }

    other_devices: list[dict[str, Any]] = []
    for dev_id, cfg in all_readers.items():
        if dev_id in seen_ids or not isinstance(cfg, dict):
            continue
        device = dev_reg.async_get(dev_id)
        reader_entry = reader_entries.get(dev_id)
        name = (
            (device.name_by_user or device.name) if device is not None else None
        ) or (
            reader_entry.data.get(CONF_READER_NAME) if reader_entry else None
        ) or dev_id
        last_shard, last_shard_type = _read_last_shard_for_device(
            hass, dev_id, reader_entry
        )
        last_dry_run, last_would_do = _read_last_shard_meta(hass, reader_entry)
        other_devices.append(
            {
                "device_id": dev_id,
                "entry_id": reader_entry.entry_id if reader_entry else None,
                "esphome_entry_id": _find_esphome_entry_id(hass, dev_id),
                "name": str(name),
                "role": reader_entry.data.get(CONF_READER_ROLE, "custom")
                if reader_entry
                else "custom",
                "role_label": reader_entry.data.get(CONF_READER_ROLE_LABEL, "NFC Reader")
                if reader_entry
                else "NFC Reader",
                "area": reader_entry.data.get(CONF_READER_AREA, "Unassigned")
                if reader_entry
                else "Unassigned",
                "has_writer": False,
                "live_card": live_cards.get(dev_id),
                "configured": True,
                "target_player": cfg.get(CONF_READER_PLAYER) or "",
                "suggested_player": "",
                "video_player": str(cfg.get(CONF_READER_VIDEO_PLAYER) or "").strip(),
                "tv_power_entity": str(cfg.get(CONF_READER_TV_POWER) or "").strip(),
                "pre_video_action": str(cfg.get(CONF_READER_PRE_VIDEO_ACTION) or "").strip(),
                "pre_tv_action": str(cfg.get(CONF_READER_PRE_TV_ACTION) or "").strip(),
                "on_video_pause_action": str(cfg.get(CONF_READER_ON_VIDEO_PAUSE) or "").strip(),
                "on_video_end_action": str(cfg.get(CONF_READER_ON_VIDEO_END) or "").strip(),
                "on_tv_pause_action": str(cfg.get(CONF_READER_ON_TV_PAUSE) or "").strip(),
                "on_tv_end_action": str(cfg.get(CONF_READER_ON_TV_END) or "").strip(),
                "video_end_timeout": int(
                    cfg.get(CONF_READER_VIDEO_END_TIMEOUT, DEFAULT_VIDEO_END_TIMEOUT)
                    if cfg.get(CONF_READER_VIDEO_END_TIMEOUT) is not None
                    else DEFAULT_VIDEO_END_TIMEOUT
                ),
                "pre_audio_action": str(cfg.get(CONF_READER_PRE_AUDIO_ACTION) or "").strip(),
                "plex_films_library": str(cfg.get(CONF_READER_PLEX_FILMS_LIBRARY) or "").strip(),
                "plex_tv_library": str(cfg.get(CONF_READER_PLEX_TV_LIBRARY) or "").strip(),
                "audio_enabled": bool(cfg.get(CONF_READER_AUDIO_ENABLED, True)),
                "needs_screen": _needs_screen(
                    cfg, str(cfg.get(CONF_READER_PLAYER) or "")
                ),
                "video_enabled": bool(cfg.get(CONF_READER_VIDEO_ENABLED, True)),
                "controls_enabled": bool(cfg.get(CONF_READER_CONTROLS_ENABLED, True)),
                "scenes_enabled": bool(cfg.get(CONF_READER_SCENES_ENABLED, True)),
                "testing_mode": bool(cfg.get(CONF_READER_TESTING_MODE, False)),
                **normalize_quiet_and_preset_settings(cfg),
                "led_light": cfg.get(CONF_READER_LED) or "",
                "led_mode": str(cfg.get(CONF_READER_LED_MODE) or DEFAULT_LED_MODE).strip(),
                "led_flash_seconds": int(
                    cfg.get(CONF_READER_LED_FLASH_SECONDS, DEFAULT_LED_FLASH_SECONDS)
                    if cfg.get(CONF_READER_LED_FLASH_SECONDS) is not None
                    else DEFAULT_LED_FLASH_SECONDS
                ),
                "led_effect": str(cfg.get(CONF_READER_LED_EFFECT) or "").strip(),
                "led_idle_action": str(
                    cfg.get(CONF_READER_LED_IDLE_ACTION) or DEFAULT_LED_IDLE_ACTION
                ).strip(),
                "runebound_mode": bool(
                    cfg.get(
                        CONF_READER_RUNEBOUND,
                        hub_merged.get(CONF_RUNEBOUND_MODE, DEFAULT_RUNEBOUND_MODE),
                    )
                ),
                "default_volume": int(
                    cfg.get(CONF_READER_VOLUME, DEFAULT_READER_VOLUME) or 0
                ),
                "last_shard": last_shard,
                "last_shard_type": last_shard_type,
                "last_dry_run": last_dry_run,
                "last_would_do": last_would_do,
                "card_present_entity": _find_device_entity(
                    hass, dev_id, "binary_sensor", "_card_present"
                ),
                "card_uid_entity": _find_device_entity(
                    hass, dev_id, "sensor", "_current_card"
                ),
                "card_tag_type_entity": _find_device_entity(
                    hass, dev_id, "sensor", "_card_tag_type"
                ),
                "writer_status_entity": _find_device_entity(
                    hass, dev_id, "sensor", "_writer_status"
                ),
                "cancel_write_entity": _find_device_entity(
                    hass, dev_id, "button", "_cancel_write"
                ),
                "erase_card_entity": _find_device_entity(
                    hass, dev_id, "button", "_erase_wipe_card"
                ),
                "last_shard_entity": _find_last_shard_entity(hass, reader_entry),
            }
        )

    library = await async_get_library(hass)
    library_items = library.list_items()
    library_uid_map: dict[str, dict[str, str]] = {}
    for item in library_items:
        if item.get("uid"):
            library_uid_map[str(item["uid"])] = {
                "id": str(item["id"]),
                "title": str(item.get("title") or item.get("media") or ""),
                "action_type": str(item.get("action_type") or ""),
                "media": str(item.get("media") or ""),
            }
    connection.send_result(
        msg["id"],
        {
            "version": PANEL_VERSION,
            "flasher_url": FLASHER_URL,
            "icons_url": PANEL_ICONS_URL,
            "library_count": len(library_items),
            "library_uid_map": library_uid_map,
            "hub": {
                "entry_id": hub_entry.entry_id if hub_entry else None,
                "title": hub_entry.title if hub_entry else "RuneCast",
                "default_player": hub_merged.get(CONF_DEFAULT_PLAYER, ""),
                "led_light": hub_merged.get(CONF_LED_LIGHT, ""),
                "runebound_mode": bool(
                    hub_merged.get(CONF_RUNEBOUND_MODE, DEFAULT_RUNEBOUND_MODE)
                ),
                "refuse_mifare_classic": bool(hub_merged.get(CONF_REFUSE_MIFARE, False)),
                "debounce_seconds": int(
                    hub_merged.get(CONF_DEBOUNCE_SECONDS, DEFAULT_DEBOUNCE_SECONDS)
                ),
                "plex_films_library": hub_merged.get(
                    CONF_PLEX_FILMS_LIBRARY, DEFAULT_PLEX_FILMS_LIBRARY
                ),
                "plex_tv_library": hub_merged.get(
                    CONF_PLEX_TV_LIBRARY, DEFAULT_PLEX_TV_LIBRARY
                ),
                "apple_tv_remote": hub_merged.get(CONF_APPLE_TV_REMOTE, ""),
                "plex_scan_button": hub_merged.get(CONF_PLEX_SCAN_BUTTON, ""),
                "allowed_players": list(hub_merged.get(CONF_ALLOWED_PLAYERS) or []),
            },
            "groups": {
                "runeboxes": [_serialize_device(d) for d in grouped["runeboxes"]],
                "runetaps": [_serialize_device(d) for d in grouped["runetaps"]],
                "runeforges": [_serialize_device(d) for d in grouped["runeforges"]],
                "other": other_devices,
            },
            "media_players": [
                {
                    "entity_id": row["entity_id"],
                    "name": row["name"],
                    "kind": label,
                }
                for key, label in (("speakers", "Speaker"), ("screens", "Screen"))
                for row in media_setup[key]
            ]
            if media_setup["saved"] and listed
            else get_filtered_media_players(
                hass,
                allowed_players=hub_merged.get(CONF_ALLOWED_PLAYERS),
            ),
            "media_setup": {
                **media_setup,
                "suggested": suggested,
                "filtered": bool(hub_merged.get(CONF_ALLOWED_PLAYERS)),
                "areas": sorted(
                    ({"id": k, "name": v} for k, v in area_names.items()),
                    key=lambda a: a["name"].lower(),
                ),
                "plex_players": [
                    {"entity_id": p["entity_id"], "name": p["name"]}
                    for p in described
                    if p["platform"] == "plex"
                ],
            },
            "all_media_players": [
                {
                    **item,
                    "area_id": areas_by_player.get(item["entity_id"], ""),
                    "screen_kind": screen_kinds.get(item["entity_id"]) or "",
                }
                for item in _list_entities_for_domain(hass, "media_player")
            ],
            "lights": _list_lights_with_meta(hass),
            "remotes": _list_entities_for_domain(hass, "remote"),
            "buttons": _list_entities_for_domain(hass, "button"),
            "scenes": _list_entities_with_icons(hass, "scene"),
            "scripts": _list_entities_with_icons(hass, "script"),
            "pre_video_actions": _list_pre_video_actions(hass),
            "tv_power_entities": _list_tv_power_entities(hass),
            "action_labels": [
                {"label": lbl, "type": stype, "fixed_cmd": fixed}
                for lbl, (stype, fixed) in ACTION_LABELS.items()
            ],
        },
    )


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/save_reader",
        vol.Required("device_id"): str,
        vol.Required("target_player"): str,
        vol.Optional("video_player"): vol.Any(str, None),
        vol.Optional("tv_power_entity"): vol.Any(str, None),
        vol.Optional("pre_video_action"): vol.Any(str, None),
        vol.Optional("pre_tv_action"): vol.Any(str, None),
        vol.Optional("on_video_pause_action"): vol.Any(str, None),
        vol.Optional("on_video_end_action"): vol.Any(str, None),
        vol.Optional("on_tv_pause_action"): vol.Any(str, None),
        vol.Optional("on_tv_end_action"): vol.Any(str, None),
        vol.Optional("video_end_timeout"): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=180)
        ),
        vol.Optional("pre_audio_action"): vol.Any(str, None),
        vol.Optional("plex_films_library"): vol.Any(str, None),
        vol.Optional("plex_tv_library"): vol.Any(str, None),
        vol.Optional("audio_enabled"): bool,
        vol.Optional("video_enabled"): bool,
        vol.Optional("controls_enabled"): bool,
        vol.Optional("scenes_enabled"): bool,
        vol.Optional("testing_mode"): bool,
        vol.Optional("led_light"): vol.Any(str, None),
        vol.Optional("led_mode"): str,
        vol.Optional("led_flash_seconds"): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=15)
        ),
        vol.Optional("led_effect"): vol.Any(str, None),
        vol.Optional("led_idle_action"): str,
        vol.Required("runebound_mode"): bool,
        vol.Required("default_volume"): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=100)
        ),
        vol.Optional("led_presets"): dict,
        vol.Optional("quiet_hours_enabled"): bool,
        vol.Optional("quiet_hours_start"): str,
        vol.Optional("quiet_hours_end"): str,
        vol.Optional("quiet_max_volume"): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=100)
        ),
        vol.Optional("quiet_auto_sleep"): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=120)
        ),
    }
)
@websocket_api.async_response
async def ws_runecast_save_reader(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Save room routing settings for a reader directly from the RuneCast panel."""
    device_id: str = msg["device_id"]
    reader_cfg: dict[str, Any] = {
        CONF_READER_PLAYER: msg["target_player"],
        CONF_READER_RUNEBOUND: bool(msg["runebound_mode"]),
        CONF_READER_VOLUME: int(msg["default_volume"]),
    }
    led_light = msg.get("led_light")
    reader_cfg[CONF_READER_LED] = led_light.strip() if isinstance(led_light, str) else ""
    reader_cfg[CONF_READER_LED_MODE] = str(
        msg.get("led_mode") or DEFAULT_LED_MODE
    ).strip()
    reader_cfg[CONF_READER_LED_FLASH_SECONDS] = int(
        msg.get("led_flash_seconds", DEFAULT_LED_FLASH_SECONDS)
    )
    fx_val = msg.get("led_effect")
    reader_cfg[CONF_READER_LED_EFFECT] = fx_val.strip() if isinstance(fx_val, str) else ""
    reader_cfg[CONF_READER_LED_IDLE_ACTION] = str(
        msg.get("led_idle_action") or DEFAULT_LED_IDLE_ACTION
    ).strip()
    vid_player = msg.get("video_player")
    reader_cfg[CONF_READER_VIDEO_PLAYER] = (
        vid_player.strip() if isinstance(vid_player, str) else ""
    )
    pre_action = msg.get("pre_video_action")
    reader_cfg[CONF_READER_PRE_VIDEO_ACTION] = (
        pre_action.strip() if isinstance(pre_action, str) else ""
    )
    tv_pwr = msg.get("tv_power_entity")
    reader_cfg[CONF_READER_TV_POWER] = tv_pwr.strip() if isinstance(tv_pwr, str) else ""
    pre_tv = msg.get("pre_tv_action")
    reader_cfg[CONF_READER_PRE_TV_ACTION] = pre_tv.strip() if isinstance(pre_tv, str) else ""
    on_pause = msg.get("on_video_pause_action")
    reader_cfg[CONF_READER_ON_VIDEO_PAUSE] = (
        on_pause.strip() if isinstance(on_pause, str) else ""
    )
    on_end = msg.get("on_video_end_action")
    reader_cfg[CONF_READER_ON_VIDEO_END] = on_end.strip() if isinstance(on_end, str) else ""
    on_tv_pause = msg.get("on_tv_pause_action")
    reader_cfg[CONF_READER_ON_TV_PAUSE] = (
        on_tv_pause.strip() if isinstance(on_tv_pause, str) else ""
    )
    on_tv_end = msg.get("on_tv_end_action")
    reader_cfg[CONF_READER_ON_TV_END] = (
        on_tv_end.strip() if isinstance(on_tv_end, str) else ""
    )
    reader_cfg[CONF_READER_VIDEO_END_TIMEOUT] = int(
        msg.get("video_end_timeout", DEFAULT_VIDEO_END_TIMEOUT)
    )
    pre_audio = msg.get("pre_audio_action")
    reader_cfg[CONF_READER_PRE_AUDIO_ACTION] = (
        pre_audio.strip() if isinstance(pre_audio, str) else ""
    )
    pf_val = msg.get("plex_films_library")
    reader_cfg[CONF_READER_PLEX_FILMS_LIBRARY] = (
        pf_val.strip() if isinstance(pf_val, str) else ""
    )
    pt_val = msg.get("plex_tv_library")
    reader_cfg[CONF_READER_PLEX_TV_LIBRARY] = (
        pt_val.strip() if isinstance(pt_val, str) else ""
    )
    reader_cfg[CONF_READER_AUDIO_ENABLED] = bool(msg.get("audio_enabled", True))
    reader_cfg[CONF_READER_VIDEO_ENABLED] = bool(msg.get("video_enabled", True))
    reader_cfg[CONF_READER_CONTROLS_ENABLED] = bool(msg.get("controls_enabled", True))
    reader_cfg[CONF_READER_SCENES_ENABLED] = bool(msg.get("scenes_enabled", True))
    reader_cfg[CONF_READER_TESTING_MODE] = bool(msg.get("testing_mode", False))
    from . import get_all_configured_readers

    existing = get_all_configured_readers(hass, _find_hub_entry(hass)).get(device_id) or {}
    reader_cfg.update(normalize_quiet_and_preset_settings({**existing, **msg}))

    reader_entries = _reader_entries_by_device(hass)
    if device_id in reader_entries:
        from . import _prune_hub_reader_override

        entry = reader_entries[device_id]
        hass.config_entries.async_update_entry(entry, options=reader_cfg)
        _prune_hub_reader_override(hass, device_id)
        connection.send_result(msg["id"], {"ok": True, "mode": "reader_entry"})
        return

    hub_entry = _find_hub_entry(hass)
    if hub_entry is None:
        connection.send_error(msg["id"], "not_found", "No RuneCast hub entry found")
        return

    updated_options = dict(hub_entry.options)
    readers_map = dict(updated_options.get(CONF_READERS) or {})
    readers_map[device_id] = reader_cfg
    updated_options[CONF_READERS] = readers_map
    hass.config_entries.async_update_entry(hub_entry, options=updated_options)
    connection.send_result(msg["id"], {"ok": True, "mode": "hub_override"})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/save_hub",
        vol.Required("default_player"): str,
        vol.Optional("allowed_players"): [str],
        vol.Optional("led_light"): vol.Any(str, None),
        vol.Optional("led_mode"): str,
        vol.Optional("led_flash_seconds"): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=15)
        ),
        vol.Optional("led_effect"): vol.Any(str, None),
        vol.Optional("led_idle_action"): str,
        vol.Required("runebound_mode"): bool,
        vol.Optional("refuse_mifare_classic"): bool,
        vol.Required("debounce_seconds"): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=30)
        ),
        vol.Required("plex_films_library"): str,
        vol.Required("plex_tv_library"): str,
        vol.Optional("apple_tv_remote"): vol.Any(str, None),
        vol.Optional("plex_scan_button"): vol.Any(str, None),
    }
)
@websocket_api.async_response
async def ws_runecast_save_hub(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Save hub-wide default settings directly from the RuneCast panel."""
    hub_entry = _find_hub_entry(hass)
    if hub_entry is None:
        connection.send_error(msg["id"], "not_found", "No RuneCast hub entry found")
        return

    updated_options = dict(hub_entry.options)
    updated_options[CONF_DEFAULT_PLAYER] = msg["default_player"].strip()
    if "allowed_players" in msg:
        updated_options[CONF_ALLOWED_PLAYERS] = [
            eid.strip() for eid in msg["allowed_players"] if eid.strip()
        ]
    led_val = msg.get("led_light")
    updated_options[CONF_LED_LIGHT] = led_val.strip() if isinstance(led_val, str) else ""
    updated_options[CONF_RUNEBOUND_MODE] = bool(msg["runebound_mode"])
    if "refuse_mifare_classic" in msg:
        updated_options[CONF_REFUSE_MIFARE] = msg["refuse_mifare_classic"]
    updated_options[CONF_DEBOUNCE_SECONDS] = int(msg["debounce_seconds"])
    updated_options[CONF_PLEX_FILMS_LIBRARY] = (
        msg["plex_films_library"].strip() or DEFAULT_PLEX_FILMS_LIBRARY
    )
    updated_options[CONF_PLEX_TV_LIBRARY] = (
        msg["plex_tv_library"].strip() or DEFAULT_PLEX_TV_LIBRARY
    )
    if "apple_tv_remote" in msg:
        updated_options[CONF_APPLE_TV_REMOTE] = str(msg["apple_tv_remote"] or "").strip()
    scan_val = msg.get("plex_scan_button")
    updated_options[CONF_PLEX_SCAN_BUTTON] = (
        scan_val.strip() if isinstance(scan_val, str) else ""
    )

    hass.config_entries.async_update_entry(hub_entry, options=updated_options)
    connection.send_result(msg["id"], {"ok": True})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/save_media_setup",
        vol.Required("speakers"): [dict],
        vol.Required("screens"): [dict],
    }
)
@websocket_api.async_response
async def ws_runecast_save_media_setup(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Save the Speakers & Screens list, moving readers to any swapped player."""
    from . import async_update_reader_settings, get_media_setup

    hub_entry = _find_hub_entry(hass)
    if hub_entry is None:
        connection.send_error(msg["id"], "not_found", "No RuneCast hub entry found")
        return

    before = get_media_setup(hass, hub_entry)
    speakers = normalize_speakers(msg["speakers"])
    screens = normalize_screens(msg["screens"])
    moved = {
        CONF_READER_PLAYER: entity_changes(before["speakers"], speakers),
        CONF_READER_VIDEO_PLAYER: entity_changes(before["screens"], screens),
    }

    def _moves(cfg: Any) -> dict[str, str]:
        return {
            key: changes[cfg[key]]
            for key, changes in moved.items()
            if cfg.get(key) in changes
        }

    options = {**hub_entry.options, CONF_SPEAKERS: speakers, CONF_SCREENS: screens}
    default_player = {**hub_entry.data, **hub_entry.options}.get(CONF_DEFAULT_PLAYER)
    if default_player in moved[CONF_READER_PLAYER]:
        options[CONF_DEFAULT_PLAYER] = moved[CONF_READER_PLAYER][default_player]
    if CONF_READERS in options:
        options[CONF_READERS] = {
            dev_id: {**cfg, **_moves(cfg)}
            for dev_id, cfg in options[CONF_READERS].items()
        }
    for entry in _reader_entries_by_device(hass).values():
        if updates := _moves({**entry.data, **entry.options}):
            async_update_reader_settings(hass, entry, updates)
    hass.config_entries.async_update_entry(hub_entry, options=options)
    connection.send_result(msg["id"], {"ok": True})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/test_media",
        vol.Required("role"): vol.In(["speaker", "screen"]),
        vol.Required("item"): dict,
    }
)
@websocket_api.async_response
async def ws_runecast_test_media(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Play a short sound on a speaker, or open Plex on a screen."""
    clean = normalize_speakers if msg["role"] == "speaker" else normalize_screens
    rows = clean([msg["item"]])
    if not rows:
        connection.send_error(msg["id"], "invalid_format", "Choose a player first")
        return
    entity_id = rows[0]["entity_id"]

    if msg["role"] == "screen":
        runtime = next(iter(hass.data.get(DOMAIN, {}).get("runtimes", {}).values()), None)
        if runtime is None:
            connection.send_error(msg["id"], "not_ready", "RuneCast is still starting")
            return
        try:
            ok, message = await runtime.async_test_screen(rows[0])
        except Exception as err:  # noqa: BLE001 - other integrations raise many types
            ok, message = False, str(err) or type(err).__name__
        connection.send_result(msg["id"], {"ok": ok, "message": message})
        return

    st = hass.states.get(entity_id)
    if st is None or st.state in {"unavailable", "unknown"}:
        connection.send_result(
            msg["id"], {"ok": False, "message": "This speaker isn't available right now"}
        )
        return
    started = asyncio.Event()

    @callback
    def _state_changed(event: Event) -> None:
        new_state = event.data.get("new_state")
        if new_state is not None and new_state.state == "playing":
            started.set()

    # Some speakers accept a sound without ever playing it, so watch what happens
    was_playing = st.state == "playing"
    stop_watching = async_track_state_change_event(hass, [entity_id], _state_changed)
    try:
        base = get_url(hass, prefer_external=False)
        await hass.services.async_call(
            "media_player",
            "play_media",
            {
                "entity_id": entity_id,
                "media_content_type": "music",
                "media_content_id": f"{base}{PANEL_ICONS_URL}/test-chime.mp3",
                "announce": True,
            },
            blocking=True,
        )
        if not was_playing:
            await asyncio.wait_for(started.wait(), SPEAKER_TEST_SECONDS)
        ok, message = True, "The sound was played. Did you hear it?"
    except TimeoutError:
        ok = False
        message = "The sound was sent, but this speaker never started playing it"
    except Exception as err:  # noqa: BLE001 - other integrations raise many types
        ok, message = False, str(err) or type(err).__name__
    finally:
        stop_watching()
    connection.send_result(msg["id"], {"ok": ok, "message": message})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/reset_reader",
        vol.Required("device_id"): str,
    }
)
@websocket_api.async_response
async def ws_runecast_reset_reader(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Reset a reader's routing to clean room-suggested defaults."""
    from . import _prune_hub_reader_override, get_all_configured_readers

    device_id: str = msg["device_id"]
    hub_entry = _find_hub_entry(hass)
    hub_merged: dict[str, Any] = (
        {**hub_entry.data, **hub_entry.options} if hub_entry is not None else {}
    )
    detected = discover_rune_devices(
        hass,
        configured_readers=get_all_configured_readers(hass, hub_entry),
        hub_default_player=hub_merged.get(CONF_DEFAULT_PLAYER),
    )
    match = next((d for d in detected if d.device_id == device_id), None)
    suggested_player = (
        (match.suggested_player if match is not None else None)
        or hub_merged.get(CONF_DEFAULT_PLAYER)
        or ""
    )
    reset_cfg: dict[str, Any] = {
        CONF_READER_PLAYER: str(suggested_player),
        CONF_READER_VIDEO_PLAYER: "",
        CONF_READER_TV_POWER: "",
        CONF_READER_PRE_VIDEO_ACTION: "",
        CONF_READER_PRE_TV_ACTION: "",
        CONF_READER_ON_VIDEO_PAUSE: "",
        CONF_READER_ON_VIDEO_END: "",
        CONF_READER_ON_TV_PAUSE: "",
        CONF_READER_ON_TV_END: "",
        CONF_READER_VIDEO_END_TIMEOUT: DEFAULT_VIDEO_END_TIMEOUT,
        CONF_READER_PRE_AUDIO_ACTION: "",
        CONF_READER_PLEX_FILMS_LIBRARY: "",
        CONF_READER_PLEX_TV_LIBRARY: "",
        CONF_READER_AUDIO_ENABLED: True,
        CONF_READER_VIDEO_ENABLED: True,
        CONF_READER_CONTROLS_ENABLED: True,
        CONF_READER_SCENES_ENABLED: True,
        CONF_READER_TESTING_MODE: False,
        **normalize_quiet_and_preset_settings(None),
        CONF_READER_LED: "",
        CONF_READER_LED_MODE: DEFAULT_LED_MODE,
        CONF_READER_LED_FLASH_SECONDS: DEFAULT_LED_FLASH_SECONDS,
        CONF_READER_LED_EFFECT: "",
        CONF_READER_LED_IDLE_ACTION: DEFAULT_LED_IDLE_ACTION,
        CONF_READER_RUNEBOUND: bool(
            hub_merged.get(CONF_RUNEBOUND_MODE, DEFAULT_RUNEBOUND_MODE)
        ),
        CONF_READER_VOLUME: DEFAULT_READER_VOLUME,
    }

    reader_entries = _reader_entries_by_device(hass)
    if device_id in reader_entries:
        hass.config_entries.async_update_entry(
            reader_entries[device_id], options=reset_cfg
        )
        _prune_hub_reader_override(hass, device_id)
        connection.send_result(msg["id"], {"ok": True, "settings": reset_cfg})
        return

    if hub_entry is None:
        connection.send_error(msg["id"], "not_found", "No RuneCast hub entry found")
        return

    updated_options = dict(hub_entry.options)
    readers_map = dict(updated_options.get(CONF_READERS) or {})
    readers_map[device_id] = reset_cfg
    updated_options[CONF_READERS] = readers_map
    hass.config_entries.async_update_entry(hub_entry, options=updated_options)
    connection.send_result(msg["id"], {"ok": True, "settings": reset_cfg})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/remove_reader",
        vol.Required("device_id"): str,
        vol.Optional("remove_esphome", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_runecast_remove_reader(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Remove a RuneCast reader entry (and optionally its ESPHome device)."""
    from . import _domain_store, _prune_hub_reader_override

    device_id: str = msg["device_id"]
    remove_esphome: bool = bool(msg.get("remove_esphome", False))

    esphome_entry_id = _find_esphome_entry_id(hass, device_id) if remove_esphome else None

    removed_reader = False
    reader_entries = _reader_entries_by_device(hass)
    if device_id in reader_entries:
        await hass.config_entries.async_remove(reader_entries[device_id].entry_id)
        removed_reader = True

    _domain_store(hass)["readers"].pop(device_id, None)
    _prune_hub_reader_override(hass, device_id)

    removed_esphome = False
    if remove_esphome and esphome_entry_id:
        await hass.config_entries.async_remove(esphome_entry_id)
        removed_esphome = True

    async_dispatcher_send(hass, SIGNAL_READERS_CHANGED)

    connection.send_result(
        msg["id"],
        {
            "ok": True,
            "removed_reader": removed_reader,
            "removed_esphome": removed_esphome,
        },
    )


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/set_testing_mode",
        vol.Required("device_id"): str,
        vol.Required("testing_mode"): bool,
    }
)
@websocket_api.async_response
async def ws_runecast_set_testing_mode(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Toggle dry-run Testing Mode on a single reader without changing other fields."""
    from . import async_update_reader_settings

    device_id: str = msg["device_id"]
    testing_mode: bool = bool(msg["testing_mode"])
    reader_entries = _reader_entries_by_device(hass)
    if device_id in reader_entries:
        async_update_reader_settings(
            hass,
            reader_entries[device_id],
            {CONF_READER_TESTING_MODE: testing_mode},
        )
        connection.send_result(msg["id"], {"ok": True, "testing_mode": testing_mode})
        return

    hub_entry = _find_hub_entry(hass)
    if hub_entry is None:
        connection.send_error(msg["id"], "not_found", "No RuneCast hub entry found")
        return

    updated_options = dict(hub_entry.options)
    readers_map = dict(updated_options.get(CONF_READERS) or {})
    existing = dict(readers_map.get(device_id) or {})
    existing[CONF_READER_TESTING_MODE] = testing_mode
    readers_map[device_id] = existing
    updated_options[CONF_READERS] = readers_map
    hass.config_entries.async_update_entry(hub_entry, options=updated_options)
    connection.send_result(msg["id"], {"ok": True, "testing_mode": testing_mode})


def _resolve_artwork_url(hass: HomeAssistant, raw_url: str) -> str | None:
    """Validate and resolve http/https or HA-relative /api/... image URLs."""
    text = str(raw_url or "").strip()
    if not text:
        return None
    if text.startswith("/api/"):
        try:
            base = get_url(hass, allow_internal=True)
        except NoURLAvailableError:
            base = "http://127.0.0.1:8123"
        return f"{base.rstrip('/')}{text}"
    parsed = urlparse(text)
    if parsed.scheme.lower() in {"http", "https"} and parsed.netloc:
        return text
    return None


async def _fetch_url_as_data_url(
    hass: HomeAssistant,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    verify_ssl: bool = False,
) -> str | None:
    """Fetch an image URL server-side and return a safe base64 data URL.

    Plex and Home Assistant often use self-signed certificates on the local
    network, so callers opt in to ``verify_ssl`` for addresses a person typed.
    """
    resolved = _resolve_artwork_url(hass, url)
    if not resolved:
        return None
    path = urlparse(resolved).path
    session = async_get_clientsession(hass, verify_ssl=verify_ssl)
    timeout = aiohttp.ClientTimeout(total=8)
    try:
        async with session.get(resolved, headers=headers, timeout=timeout) as resp:
            if resp.status != 200:
                _LOGGER.warning("Artwork fetch HTTP %s for %s", resp.status, path)
                return None
            ctype = str(resp.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
            if not ctype.startswith("image/"):
                _LOGGER.warning("Artwork fetch non-image content-type %s for %s", ctype, path)
                return None
            buf = bytearray()
            async for chunk in resp.content.iter_chunked(65536):
                buf.extend(chunk)
                if len(buf) > MAX_ARTWORK_FETCH_BYTES:
                    _LOGGER.warning("Artwork fetch exceeded %d bytes", MAX_ARTWORK_FETCH_BYTES)
                    return None
            if not buf:
                return None
            b64 = base64.b64encode(bytes(buf)).decode("ascii")
            return f"data:{ctype};base64,{b64}"
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, OSError) as err:
        _LOGGER.warning("Artwork fetch failed for %s: %s", path, type(err).__name__)
        return None


def _plex_headers(token: str) -> dict[str, str]:
    """Return standard Plex Media Server JSON API headers."""
    return {
        "X-Plex-Token": token,
        "X-Plex-Client-Identifier": "runecast-homeassistant",
        "X-Plex-Product": "RuneCast",
        "X-Plex-Version": PANEL_VERSION,
        "Accept": "application/json",
    }


def _extract_plex_creds_from_obj(obj: Any) -> tuple[str, str] | None:
    """Read ``(base_url, token)`` from a HA PlexServer wrapper or plexapi server."""
    if obj is None:
        return None
    api = getattr(obj, "_plex_server", None) or obj
    base_url = str(getattr(api, "_baseurl", "") or "").strip().rstrip("/")
    token = str(getattr(api, "_token", "") or "").strip()
    if base_url and token:
        return base_url, token
    return None


def _collect_plex_server_configs(hass: HomeAssistant) -> list[tuple[str, str]]:
    """Collect deduplicated ``(base_url, token)`` tuples for configured Plex servers."""
    configs: list[tuple[str, str]] = []
    seen: set[str] = set()

    def _add(base_url: Any, token: Any) -> None:
        clean_url = str(base_url or "").strip().rstrip("/")
        clean_tok = str(token or "").strip()
        if not clean_url or not clean_tok:
            return
        parsed = urlparse(clean_url)
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
            return
        key = clean_url.lower()
        if key in seen:
            return
        seen.add(key)
        configs.append((clean_url, clean_tok))

    for entry in hass.config_entries.async_entries("plex"):
        data = entry.data if isinstance(entry.data, Mapping) else {}
        sc = data.get("server_config")
        if isinstance(sc, Mapping):
            _add(sc.get("url"), sc.get("token"))
        _add(data.get("url"), data.get("token"))
        creds = _extract_plex_creds_from_obj(getattr(entry, "runtime_data", None))
        if creds:
            _add(creds[0], creds[1])

    plex_data = hass.data.get("plex")
    servers = (
        plex_data.get("servers")
        if isinstance(plex_data, Mapping)
        else getattr(plex_data, "servers", None)
    )
    if isinstance(servers, Mapping):
        for plex_server in servers.values():
            creds = _extract_plex_creds_from_obj(plex_server)
            if creds:
                _add(creds[0], creds[1])

    return configs


async def _plex_get_json(
    session: aiohttp.ClientSession,
    url: str,
    token: str,
    diagnostics: list[str],
) -> dict[str, Any] | None:
    path = urlparse(url).path
    timeout = aiohttp.ClientTimeout(total=8)
    try:
        async with session.get(url, headers=_plex_headers(token), timeout=timeout) as resp:
            if resp.status != 200:
                msg = f"HTTP {resp.status} on {path}"
                _LOGGER.warning("Plex artwork search: %s", msg)
                diagnostics.append(msg)
                return None
            payload = await resp.json(content_type=None)
            return payload if isinstance(payload, dict) else None
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, OSError) as err:
        msg = f"{type(err).__name__} on {path}"
        _LOGGER.warning("Plex artwork search failed: %s", msg)
        diagnostics.append(msg)
        return None


def _sync_plexapi_search_and_fetch(
    apis: list[Any],
    variants: list[str],
    action_type: str,
) -> tuple[list[dict[str, str]], list[str]]:
    """Fallback using HA's live authenticated ``plexapi`` session in an executor thread."""
    act = str(action_type or "").strip().lower()
    if act == "plex_film":
        wanted_sec_types = {"movie"}
    elif act in {"plex_show", "plex_shuffle"}:
        wanted_sec_types = {"show"}
    else:
        wanted_sec_types = {"movie", "show", "artist"}

    results: list[dict[str, str]] = []
    diagnostics: list[str] = []
    seen_keys: set[tuple[str, str]] = set()

    for api in apis:
        lib = getattr(api, "library", None)
        req_session = getattr(api, "_session", None)
        if lib is None or req_session is None:
            continue
        try:
            sections = lib.sections()
        except Exception as err:  # noqa: BLE001
            diagnostics.append(f"plexapi sections: {type(err).__name__}")
            continue

        matched_sections = [
            sec
            for sec in sections
            if str(getattr(sec, "type", "") or "").lower() in wanted_sec_types
        ]
        if not matched_sections:
            continue

        for q in variants:
            hits: list[Any] = []
            for sec in matched_sections:
                try:
                    hits.extend(sec.search(title=q, maxresults=6))
                except Exception as err:  # noqa: BLE001
                    diagnostics.append(f"plexapi search: {type(err).__name__}")
            if not hits:
                continue

            for item in hits:
                title = str(getattr(item, "title", "") or "").strip()
                if not title:
                    continue
                year = getattr(item, "year", None)
                lib_title = str(getattr(item, "librarySectionTitle", "") or "").strip()
                subtitle = " · ".join(p for p in (str(year) if year else "", lib_title) if p)
                key = (title.lower(), subtitle.lower())
                if key in seen_keys:
                    continue
                thumb = (
                    getattr(item, "thumb", None)
                    or getattr(item, "parentThumb", None)
                    or getattr(item, "grandparentThumb", None)
                )
                if not thumb:
                    continue
                try:
                    img_url = api.url(str(thumb), includeToken=True)
                    resp = req_session.get(img_url, timeout=8)
                except Exception as err:  # noqa: BLE001
                    diagnostics.append(f"plexapi image: {type(err).__name__}")
                    continue
                if resp.status_code != 200:
                    diagnostics.append(f"plexapi image HTTP {resp.status_code}")
                    continue
                ctype = str(resp.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
                if not ctype.startswith("image/"):
                    continue
                raw_bytes = resp.content
                if not raw_bytes or len(raw_bytes) > MAX_ARTWORK_FETCH_BYTES:
                    continue
                seen_keys.add(key)
                b64 = base64.b64encode(raw_bytes).decode("ascii")
                results.append(
                    {
                        "title": title,
                        "subtitle": subtitle,
                        "source": "Plex",
                        "media_title": title,
                        "year": year or 0,
                        "data_url": f"data:{ctype};base64,{b64}",
                    }
                )
                if len(results) >= 6:
                    return results, diagnostics
            if results:
                return results, diagnostics

    return results, diagnostics


async def _search_plex_artwork(
    hass: HomeAssistant, query: str, action_type: str
) -> tuple[list[dict[str, str]], list[str]]:
    diagnostics: list[str] = []
    configs = _collect_plex_server_configs(hass)
    apis = collect_live_plex_apis(hass)
    if not configs and not apis:
        return [], ["No Plex server configured in Home Assistant"]
    variants = simplify_artwork_query(query)
    if not variants:
        return [], []

    if configs:
        session = async_get_clientsession(hass, verify_ssl=False)
        found: list[tuple[str, str, dict[str, str]]] = []
        seen_global: set[tuple[str, str]] = set()

        for base_url, token in configs:
            server_candidates: list[dict[str, str]] = []
            sections_cache: list[tuple[str, str]] | None = None
            for q in variants:
                encoded_q = quote(q, safe="")
                hubs_payload = await _plex_get_json(
                    session,
                    f"{base_url}/hubs/search?query={encoded_q}&limit=12",
                    token,
                    diagnostics,
                )
                server_candidates = extract_plex_search_candidates(
                    hubs_payload, action_type, limit=8
                )
                if not server_candidates:
                    if sections_cache is None:
                        sec_payload = await _plex_get_json(
                            session,
                            f"{base_url}/library/sections",
                            token,
                            diagnostics,
                        )
                        sections_cache = extract_plex_section_keys(
                            sec_payload, action_type
                        )
                    sec_hits: list[dict[str, str]] = []
                    for sec_key, _sec_title in sections_cache:
                        sec_items = await _plex_get_json(
                            session,
                            f"{base_url}/library/sections/{quote(sec_key, safe='')}/all?title={encoded_q}",
                            token,
                            diagnostics,
                        )
                        sec_hits.extend(
                            extract_plex_search_candidates(
                                sec_items, action_type, limit=8
                            )
                        )
                        if len(sec_hits) >= 8:
                            break
                    server_candidates = sec_hits[:8]
                if not server_candidates:
                    search_payload = await _plex_get_json(
                        session,
                        f"{base_url}/search?query={encoded_q}",
                        token,
                        diagnostics,
                    )
                    server_candidates = extract_plex_search_candidates(
                        search_payload, action_type, limit=8
                    )
                if server_candidates:
                    break

            for cand in server_candidates:
                key = (cand["title"].lower(), cand["subtitle"].lower())
                if key in seen_global:
                    continue
                seen_global.add(key)
                found.append((base_url, token, cand))
                if len(found) >= 6:
                    break
            if len(found) >= 6:
                break

        if found:
            async def _hydrate(
                base_url: str, token: str, cand: dict[str, str]
            ) -> dict[str, str] | None:
                thumb_path = cand["thumb_path"]
                hdrs = _plex_headers(token)
                tok_q = quote(token, safe="")
                data_url: str | None = None
                if thumb_path.lower().startswith(("http://", "https://")):
                    sep = "&" if "?" in thumb_path else "?"
                    data_url = await _fetch_url_as_data_url(
                        hass, f"{thumb_path}{sep}X-Plex-Token={tok_q}", headers=hdrs
                    )
                else:
                    transcode_url = (
                        f"{base_url}/photo/:/transcode?width=480&height=720"
                        f"&minSize=1&upscale=1&url={quote(thumb_path, safe='')}"
                        f"&X-Plex-Token={tok_q}"
                    )
                    data_url = await _fetch_url_as_data_url(
                        hass, transcode_url, headers=hdrs
                    )
                    if not data_url:
                        direct_path = (
                            thumb_path if thumb_path.startswith("/") else f"/{thumb_path}"
                        )
                        data_url = await _fetch_url_as_data_url(
                            hass,
                            f"{base_url}{direct_path}?X-Plex-Token={tok_q}",
                            headers=hdrs,
                        )
                if not data_url:
                    return None
                return {
                    "title": cand["title"],
                    "subtitle": cand["subtitle"],
                    "source": cand["source"],
                    "media_title": cand["media_title"],
                    "year": cand["year"],
                    "data_url": data_url,
                }

            hydrated = await asyncio.gather(*(_hydrate(b, t, c) for b, t, c in found[:6]))
            ok_items = [item for item in hydrated if item is not None]
            if ok_items:
                return ok_items, diagnostics
            diagnostics.append("Plex matched items but image download failed")

    # Layer 2: Fallback to HA's live authenticated plexapi session
    if apis:
        api_results, api_diag = await hass.async_add_executor_job(
            _sync_plexapi_search_and_fetch, apis, variants, action_type
        )
        diagnostics.extend(api_diag)
        if api_results:
            return api_results, diagnostics

    return [], diagnostics


def _ma_media_types_for_action(action_type: str) -> list[str] | None:
    mapping = {
        "album": ["album"],
        "playlist": ["playlist"],
        "playlist_shuffle": ["playlist"],
        "audiobook": ["audiobook"],
        "artist": ["artist"],
        "track": ["track"],
        "podcast": ["podcast"],
        "podcast_latest": ["podcast"],
        "radio": ["radio"],
    }
    return mapping.get(action_type)


def _extract_ma_image_url(entry: dict[str, Any]) -> str | None:
    direct = entry.get("image")
    if isinstance(direct, str) and direct.strip():
        return direct.strip()
    if isinstance(direct, dict):
        path = direct.get("path") or direct.get("url")
        if isinstance(path, str) and path.strip():
            return path.strip()
    meta = entry.get("metadata")
    if isinstance(meta, dict):
        images = meta.get("images")
        if isinstance(images, list):
            for img in images:
                if isinstance(img, dict) and img.get("path"):
                    return str(img["path"]).strip()
    return None


async def _search_music_assistant_artwork(
    hass: HomeAssistant, query: str, action_type: str
) -> list[dict[str, str]]:
    if not hass.services.has_service("music_assistant", "search"):
        return []
    ma_entries = hass.config_entries.async_entries("music_assistant")
    if not ma_entries:
        return []

    media_types = _ma_media_types_for_action(action_type)
    candidates: list[dict[str, str]] = []
    seen_keys: set[tuple[str, str]] = set()
    for ma_entry in ma_entries:
        svc_data: dict[str, Any] = {
            "config_entry_id": ma_entry.entry_id,
            "name": query,
            "limit": 6,
        }
        if media_types:
            svc_data["media_type"] = media_types
        try:
            resp = await hass.services.async_call(
                "music_assistant",
                "search",
                svc_data,
                blocking=True,
                return_response=True,
            )
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Music Assistant artwork search failed: %s", err)
            continue
        if not isinstance(resp, dict):
            continue
        for bucket in (
            "albums",
            "audiobooks",
            "playlists",
            "artists",
            "tracks",
            "podcasts",
            "radio",
        ):
            rows = resp.get(bucket)
            if not isinstance(rows, list):
                continue
            for row in rows:
                if not isinstance(row, dict):
                    continue
                name = str(row.get("name") or "").strip()
                img_url = _extract_ma_image_url(row)
                if not name or not img_url:
                    continue
                sub_parts: list[str] = []
                artists = row.get("artists")
                if isinstance(artists, list) and artists:
                    first = artists[0]
                    if isinstance(first, dict) and first.get("name"):
                        sub_parts.append(str(first["name"]))
                    elif isinstance(first, str):
                        sub_parts.append(first)
                if row.get("authors") and isinstance(row["authors"], list):
                    sub_parts.append(str(row["authors"][0]))
                if row.get("owner"):
                    sub_parts.append(str(row["owner"]))
                subtitle = " · ".join(p for p in sub_parts if p) or bucket.rstrip("s").title()
                key = (name.lower(), subtitle.lower())
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                candidates.append(
                    {
                        "title": name,
                        "subtitle": subtitle,
                        "source": "Music Assistant",
                        "media_title": name,
                        "raw_url": img_url,
                    }
                )
                if len(candidates) >= 8:
                    break
            if len(candidates) >= 8:
                break

    if not candidates:
        return []

    async def _hydrate(cand: dict[str, str]) -> dict[str, str] | None:
        data_url = await _fetch_url_as_data_url(hass, cand["raw_url"])
        if not data_url:
            return None
        return {
            "title": cand["title"],
            "subtitle": cand["subtitle"],
            "source": cand["source"],
            "media_title": cand["media_title"],
            "data_url": data_url,
        }

    hydrated = await asyncio.gather(*(_hydrate(c) for c in candidates[:6]))
    return [item for item in hydrated if item is not None]


async def _search_active_player_artwork(
    hass: HomeAssistant, query: str
) -> list[dict[str, str]]:
    needle = query.lower()
    candidates: list[dict[str, str]] = []
    seen: set[str] = set()
    for st in hass.states.async_all("media_player"):
        attrs = st.attributes
        pic = attrs.get("entity_picture")
        if not pic or pic in seen:
            continue
        title = str(
            attrs.get("media_title")
            or attrs.get("media_album_name")
            or attrs.get("media_series_title")
            or ""
        ).strip()
        artist = str(attrs.get("media_artist") or attrs.get("friendly_name") or "").strip()
        if not title or (needle not in title.lower() and needle not in artist.lower()):
            continue
        seen.add(str(pic))
        candidates.append(
            {
                "title": title,
                "subtitle": artist,
                "source": "Now Playing",
                "media_title": title,
                "raw_url": str(pic),
            }
        )
        if len(candidates) >= 4:
            break

    results: list[dict[str, str]] = []
    for cand in candidates:
        data_url = await _fetch_url_as_data_url(hass, cand["raw_url"])
        if data_url:
            results.append(
                {
                    "title": cand["title"],
                    "subtitle": cand["subtitle"],
                    "source": cand["source"],
                    "media_title": cand["media_title"],
                    "data_url": data_url,
                }
            )
    return results


@websocket_api.websocket_command({vol.Required("type"): "runecast/library_list"})
@websocket_api.async_response
async def ws_runecast_library_list(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return all saved RuneShards from persistent storage."""
    library = await async_get_library(hass)
    connection.send_result(
        msg["id"],
        {
            "items": library.list_items(),
            "default_styles": library.get_default_styles(),
        },
    )


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/library_save_defaults",
        vol.Optional("default_styles"): dict,
        vol.Optional("category"): str,
        vol.Optional("style"): dict,
        vol.Optional("reset", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_runecast_library_save_defaults(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Save or reset per-category default CR80 card styles."""
    library = await async_get_library(hass)
    if msg.get("reset"):
        saved = await library.async_set_default_styles(None, reset=True)
    elif msg.get("category") and isinstance(msg.get("style"), dict):
        cat = str(msg["category"]).strip().lower()
        saved = await library.async_set_default_styles({cat: msg["style"]})
    else:
        saved = await library.async_set_default_styles(msg.get("default_styles") or {})
    connection.send_result(msg["id"], {"ok": True, "default_styles": saved})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/library_save",
        vol.Optional("item"): dict,
        vol.Optional("shard_id"): vol.Any(str, None),
        vol.Optional("title"): vol.Any(str, None),
        vol.Optional("subtitle"): vol.Any(str, None),
        vol.Optional("action_type"): str,
        vol.Optional("media"): str,
        vol.Optional("by"): vol.Any(str, None),
        vol.Optional("year"): vol.Any(int, None),
        vol.Optional("media_id"): vol.Any(str, None),
        vol.Optional("link"): vol.Any(str, None),
        vol.Optional("volume"): vol.Coerce(int),
        vol.Optional("sleep_minutes"): vol.Coerce(int),
        vol.Optional("speaker_override"): vol.Any(str, None),
        vol.Optional("uid"): vol.Any(str, None),
        vol.Optional("artwork_url"): vol.Any(str, None),
        vol.Optional("card_style"): vol.Any(dict, None),
        vol.Optional("favorite"): bool,
        vol.Optional("tags"): vol.Any(list, str),
        vol.Optional("burned_at"): vol.Any(str, None),
        vol.Optional("printed_at"): vol.Any(str, None),
    }
)
@websocket_api.async_response
async def ws_runecast_library_save(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Create or update a RuneShard in the persistent Library."""
    if isinstance(msg.get("item"), dict):
        raw_item = dict(msg["item"])
    else:
        raw_item = {k: v for k, v in msg.items() if k not in {"id", "type", "shard_id"}}
        if msg.get("shard_id"):
            raw_item["id"] = str(msg["shard_id"])

    library = await async_get_library(hass)
    uid = normalize_uid(raw_item.get("uid"))
    linked = library.find_by_uid(uid)
    if uid and _random_uid(uid):
        connection.send_error(msg["id"], "invalid_format", RANDOM_UID)
        return
    if linked is not None and linked["id"] != raw_item.get("id"):
        connection.send_error(
            msg["id"],
            "invalid_format",
            f"That shard is already linked to {linked['title'] or linked['media']}. "
            "Unlink it there first.",
        )
        return
    try:
        saved = await library.async_upsert(raw_item)
        runtime = next(iter(hass.data.get(DOMAIN, {}).get("runtimes", {}).values()), None)
        if runtime is not None and not (saved["link"] and saved["media_id"]):
            details = await runtime.async_find_details(
                shard_item_to_payload(saved), saved["link"]
            )
            if library.remember_media(saved["id"], details):
                saved = library.get_by_id(saved["id"]) or saved
    except ValueError as err:
        connection.send_error(msg["id"], "invalid_format", str(err))
        return
    connection.send_result(
        msg["id"],
        {"ok": True, "item": saved, "items": library.list_items()},
    )


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/library_delete",
        vol.Required("shard_id"): str,
    }
)
@websocket_api.async_response
async def ws_runecast_library_delete(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Delete a saved RuneShard from the Library."""
    library = await async_get_library(hass)
    deleted = await library.async_delete(msg["shard_id"])
    connection.send_result(
        msg["id"],
        {"ok": deleted, "items": library.list_items()},
    )


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/library_mark_status",
        vol.Required("shard_ids"): [str],
        vol.Optional("burned"): bool,
        vol.Optional("printed"): bool,
        vol.Optional("favorite"): bool,
    }
)
@websocket_api.async_response
async def ws_runecast_library_mark_status(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Toggle burned, printed, or favorite flags on one or more Library shards."""
    library = await async_get_library(hass)
    items = await library.async_mark_workflow(
        list(msg["shard_ids"]),
        burned=msg.get("burned"),
        printed=msg.get("printed"),
        favorite=msg.get("favorite"),
    )
    connection.send_result(msg["id"], {"ok": True, "items": items})


RANDOM_UID = (
    "This shard changes its number every time it is read, so it can't be linked."
)


def _random_uid(uid: str) -> bool:
    """Whether a card makes up a new UID each time, as phones and bank cards do."""
    return len(uid) == 8 and uid.startswith("08")


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/link_card",
        vol.Required("uid"): str,
        # Empty to unlink the card
        vol.Optional("shard_id", default=""): str,
        vol.Optional("replace", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_runecast_link_card(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Link a card to a Library shard by its UID, or unlink it."""
    library = await async_get_library(hass)
    uid, shard_id = normalize_uid(msg["uid"]), msg["shard_id"]
    if not uid or (shard_id and library.get_by_id(shard_id) is None):
        connection.send_error(msg["id"], "not_found", "That shard wasn't found")
        return
    if shard_id and _random_uid(uid):
        connection.send_error(msg["id"], "invalid_format", RANDOM_UID)
        return
    if shard_id and not msg["replace"] and (problem := library.link_problem(shard_id, uid)):
        # Nothing has changed yet: the panel asks first
        connection.send_result(msg["id"], {"ok": False, "problem": problem})
        return
    await library.async_link_card(shard_id, uid)
    for runtime in hass.data.get(DOMAIN, {}).get("runtimes", {}).values():
        await runtime.async_refresh_cards()
    async_dispatcher_send(hass, SIGNAL_LIBRARY_CHANGED)
    connection.send_result(msg["id"], {"ok": True, "items": library.list_items()})


@websocket_api.websocket_command({vol.Required("type"): "runecast/library_export"})
@websocket_api.async_response
async def ws_runecast_library_export(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Export the entire RuneShard Library as a portable JSON bundle."""
    library = await async_get_library(hass)
    connection.send_result(msg["id"], library.export_bundle())


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/library_import",
        vol.Required("bundle"): dict,
        vol.Optional("replace", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_runecast_library_import(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Import a RuneShard Library JSON backup (merge by default, or replace all)."""
    library = await async_get_library(hass)
    try:
        res = await library.async_import_bundle(
            msg["bundle"], replace=bool(msg.get("replace", False))
        )
    except ValueError as err:
        connection.send_error(msg["id"], "invalid_format", str(err))
        return
    connection.send_result(msg["id"], {"ok": True, **res})


@websocket_api.websocket_command({vol.Required("type"): "runecast/activity_log"})
@websocket_api.async_response
async def ws_runecast_activity_log(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return the persisted 30-entry NFC scan / burn activity log."""
    library = await async_get_library(hass)
    connection.send_result(msg["id"], {"entries": library.list_activity()})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "runecast/activity_clear"})
@websocket_api.async_response
async def ws_runecast_activity_clear(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Clear the persisted NFC scan / burn activity log."""
    library = await async_get_library(hass)
    await library.async_clear_activity()
    connection.send_result(msg["id"], {"ok": True, "entries": []})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/cast_shard",
        vol.Optional("shard_id"): str,
        vol.Optional("action_type"): str,
        vol.Optional("media"): str,
        vol.Optional("device_id"): vol.Any(str, None),
        vol.Optional("target_player"): vol.Any(str, None),
        vol.Optional("volume"): vol.Coerce(int),
        vol.Optional("sleep_minutes"): vol.Coerce(int),
        vol.Optional("speaker_override"): vol.Any(str, None),
    }
)
@websocket_api.async_response
async def ws_runecast_cast_shard(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Execute a saved Library shard (or ad-hoc shard) through a room's full route."""
    runtimes = hass.data.get(DOMAIN, {}).get("runtimes", {})
    runtime = next(iter(runtimes.values()), None)
    if runtime is None:
        connection.send_error(msg["id"], "not_ready", "RuneCast hub runtime is not loaded")
        return

    shard: ShardPayload | None = None
    link = ""
    shard_id = msg.get("shard_id")
    if shard_id:
        library = await async_get_library(hass)
        item = library.get_by_id(shard_id)
        if item is None:
            connection.send_error(msg["id"], "not_found", "Saved RuneShard not found")
            return
        shard = shard_item_to_payload(item)
        link = item["link"]
    else:
        action_type = str(msg.get("action_type") or "").strip().lower()
        media = str(msg.get("media") or "").strip()
        try:
            encoded = encode_shard_payload(
                action_type,
                media,
                volume=int(msg.get("volume", 0) or 0),
                sleep_minutes=int(msg.get("sleep_minutes", 0) or 0),
                speaker=msg.get("speaker_override"),
            )
        except ValueError as err:
            connection.send_error(msg["id"], "invalid_format", str(err))
            return
        shard = parse_shard_payload(encoded)

    if shard is None:
        connection.send_error(msg["id"], "invalid_format", "Could not build RuneShard payload")
        return

    device_id = str(msg.get("device_id") or "").strip() or None
    target_player = str(msg.get("target_player") or "").strip() or None
    if (
        device_id
        and not target_player
        and not shard.speaker
        and shard_group_for_type(shard.type) == "video"
        and runtime.needs_screen(runtime.resolve_device_route(device_id))
    ):
        connection.send_error(
            msg["id"], "no_screen", "This room has no screen. Choose one in its settings."
        )
        return
    await runtime.async_cast_from_library(
        shard,
        device_id=device_id,
        target_player=target_player,
        link=link,
        library_id=str(shard_id or ""),
    )
    connection.send_result(msg["id"], {"ok": True})


async def _search_book_cover_artwork(
    hass: HomeAssistant, query: str
) -> list[dict[str, str]]:
    """Search Open Library (with Google Books fallback) for original book covers."""
    variants = simplify_artwork_query(query)
    if not variants:
        return []
    session = async_get_clientsession(hass)
    timeout = aiohttp.ClientTimeout(total=8)
    book_headers = {
        "User-Agent": f"RuneCast-HomeAssistant/{PANEL_VERSION} (https://github.com/bjscuba135/runecast)",
        "Accept": "application/json",
    }

    candidates: list[dict[str, str]] = []
    seen_urls: set[str] = set()

    def _add_all(rows: list[dict[str, str]]) -> None:
        for row in rows:
            u = row.get("raw_url", "")
            if not u or u in seen_urls:
                continue
            seen_urls.add(u)
            candidates.append(row)

    for q in variants:
        encoded_q = quote(q, safe="")
        ol_url = (
            "https://openlibrary.org/search.json"
            f"?q={encoded_q}&fields=title,author_name,first_publish_year,cover_i&limit=10"
        )
        try:
            async with session.get(ol_url, headers=book_headers, timeout=timeout) as resp:
                if resp.status == 200:
                    payload = await resp.json(content_type=None)
                    _add_all(extract_openlibrary_cover_candidates(payload, limit=6))
                else:
                    _LOGGER.debug("Open Library search HTTP %s", resp.status)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, OSError) as err:
            _LOGGER.debug("Open Library search failed: %s", type(err).__name__)
        if candidates:
            break

    if len(candidates) < 4:
        encoded_q = quote(variants[0], safe="")
        gb_url = f"https://www.googleapis.com/books/v1/volumes?q={encoded_q}&maxResults=6"
        try:
            async with session.get(gb_url, headers=book_headers, timeout=timeout) as resp:
                if resp.status == 200:
                    payload = await resp.json(content_type=None)
                    _add_all(extract_google_books_cover_candidates(payload, limit=6))
                else:
                    _LOGGER.debug("Google Books search HTTP %s", resp.status)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, OSError) as err:
            _LOGGER.debug("Google Books search failed: %s", type(err).__name__)

    if not candidates:
        return []

    async def _hydrate(cand: dict[str, str]) -> dict[str, str] | None:
        data_url = await _fetch_url_as_data_url(hass, cand["raw_url"], headers=book_headers)
        if not data_url or len(data_url) < 2000:
            return None
        return {
            "title": cand["title"],
            "subtitle": cand["subtitle"],
            "source": cand["source"],
            "media_title": cand["media_title"],
            "data_url": data_url,
        }

    hydrated = await asyncio.gather(*(_hydrate(c) for c in candidates[:6]))
    return [item for item in hydrated if item is not None]


@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/search_artwork",
        vol.Required("query"): str,
        vol.Optional("action_type", default=""): str,
        vol.Optional("source", default="auto"): str,
    }
)
@websocket_api.async_response
async def ws_runecast_search_artwork(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Search Plex, Music Assistant, and Book Covers for shard artwork."""
    query = str(msg["query"] or "").strip()
    action_type = str(msg.get("action_type") or "").strip().lower()
    source = str(msg.get("source") or "auto").strip().lower()
    if source not in {"auto", "book_cover", "audiobook"}:
        source = "auto"
    if not query:
        connection.send_result(msg["id"], {"results": [], "note": ""})
        return

    is_video = action_type in {
        "plex_film",
        "plex_show",
        "plex_shuffle",
        "plex_season",
        "plex_episode",
    }
    is_audio = action_type in {
        "album",
        "playlist",
        "playlist_shuffle",
        "audiobook",
        "artist",
        "track",
        "podcast",
        "podcast_latest",
        "radio",
    }

    results: list[dict[str, str]] = []
    plex_diag: list[str] = []

    if source == "book_cover":
        results.extend(await _search_book_cover_artwork(hass, query))
    elif source == "audiobook":
        ma_items, active_items = await asyncio.gather(
            _search_music_assistant_artwork(hass, query, "audiobook"),
            _search_active_player_artwork(hass, query),
        )
        results.extend(ma_items)
        results.extend(active_items)
    elif action_type == "audiobook":
        book_items, ma_items, active_items = await asyncio.gather(
            _search_book_cover_artwork(hass, query),
            _search_music_assistant_artwork(hass, query, "audiobook"),
            _search_active_player_artwork(hass, query),
        )
        results.extend(book_items)
        results.extend(ma_items)
        results.extend(active_items)
    elif is_video:
        (plex_items, d1), active_items = await asyncio.gather(
            _search_plex_artwork(hass, query, action_type),
            _search_active_player_artwork(hass, query),
        )
        plex_diag.extend(d1)
        if not plex_items:
            plex_items, d2 = await _search_plex_artwork(hass, query, "")
            plex_diag.extend(d2)
        results.extend(plex_items)
        results.extend(active_items)
    elif is_audio:
        ma_items, active_items = await asyncio.gather(
            _search_music_assistant_artwork(hass, query, action_type),
            _search_active_player_artwork(hass, query),
        )
        results.extend(ma_items)
        if not ma_items:
            plex_items, d1 = await _search_plex_artwork(hass, query, "")
            plex_diag.extend(d1)
            results.extend(plex_items)
        results.extend(active_items)
    else:
        (plex_items, d1), ma_items, active_items = await asyncio.gather(
            _search_plex_artwork(hass, query, ""),
            _search_music_assistant_artwork(hass, query, ""),
            _search_active_player_artwork(hass, query),
        )
        plex_diag.extend(d1)
        results.extend(plex_items)
        results.extend(ma_items)
        results.extend(active_items)

    note = ""
    if not results:
        if plex_diag:
            dedup_diag: list[str] = []
            for entry in plex_diag:
                if entry not in dedup_diag:
                    dedup_diag.append(entry)
            note = "No artwork found (" + "; ".join(dedup_diag[:3]) + ")"
        elif source == "book_cover":
            note = "No matching book covers found on Open Library or Google Books."
        elif source == "audiobook":
            note = "No matching audiobook artwork found in Music Assistant."
        else:
            note = "No matching artwork found."

    connection.send_result(msg["id"], {"results": results[:12], "note": note})


async def _search_music_assistant_media(
    hass: HomeAssistant, query: str, action_type: str
) -> list[dict[str, str]]:
    """Search Music Assistant for playable items (keeps results even without art)."""
    if not hass.services.has_service("music_assistant", "search"):
        return []
    ma_entries = hass.config_entries.async_entries("music_assistant")
    if not ma_entries:
        return []

    media_types = None if action_type == "uri" else _ma_media_types_for_action(action_type)
    bucket_to_type = {
        "albums": "album",
        "audiobooks": "audiobook",
        "playlists": "playlist",
        "artists": "artist",
        "tracks": "track",
        "podcasts": "podcast",
        "radio": "radio",
    }
    candidates: list[dict[str, str]] = []
    seen_keys: set[tuple[str, str, str]] = set()
    for ma_entry in ma_entries:
        svc_data: dict[str, Any] = {
            "config_entry_id": ma_entry.entry_id,
            "name": query,
            "limit": 8,
        }
        if media_types:
            svc_data["media_type"] = media_types
        try:
            resp = await hass.services.async_call(
                "music_assistant",
                "search",
                svc_data,
                blocking=True,
                return_response=True,
            )
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Music Assistant media search failed: %s", err)
            continue
        if not isinstance(resp, dict):
            continue
        for bucket, action_hint in bucket_to_type.items():
            rows = resp.get(bucket)
            if not isinstance(rows, list):
                continue
            for row in rows:
                if not isinstance(row, dict):
                    continue
                name = str(row.get("name") or "").strip()
                if not name:
                    continue
                uri = str(row.get("uri") or "").strip()
                img_url = _extract_ma_image_url(row) or ""
                sub_parts: list[str] = []
                artists = row.get("artists")
                if isinstance(artists, list) and artists:
                    first = artists[0]
                    if isinstance(first, dict) and first.get("name"):
                        sub_parts.append(str(first["name"]))
                    elif isinstance(first, str):
                        sub_parts.append(first)
                if row.get("authors") and isinstance(row["authors"], list):
                    sub_parts.append(str(row["authors"][0]))
                if row.get("owner"):
                    sub_parts.append(str(row["owner"]))
                subtitle = " · ".join(p for p in sub_parts if p) or action_hint.title()
                key = (name.lower(), subtitle.lower(), action_hint)
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                candidates.append(
                    {
                        "title": name,
                        "subtitle": subtitle,
                        "source": "Music Assistant",
                        # The part after " | " is a subtitle, which may change
                        "media_value": main_title(name, action_hint),
                        "by": sub_parts[0]
                        if sub_parts and action_hint in {"album", "track", "audiobook"}
                        else "",
                        "year": row.get("year") or 0,
                        "uri": uri,
                        "action_type_hint": action_hint,
                        "raw_url": img_url,
                    }
                )
                if len(candidates) >= 10:
                    break
            if len(candidates) >= 10:
                break

    if not candidates:
        return []

    async def _hydrate(cand: dict[str, str]) -> dict[str, str]:
        data_url = ""
        if cand["raw_url"]:
            data_url = (await _fetch_url_as_data_url(hass, cand["raw_url"])) or ""
        return {
            "title": cand["title"],
            "subtitle": cand["subtitle"],
            "source": cand["source"],
            "media_value": cand["media_value"],
            "by": cand["by"],
            "year": cand["year"],
            "uri": cand["uri"],
            "action_type_hint": cand["action_type_hint"],
            "artwork_data_url": data_url,
        }

    hydrated = await asyncio.gather(*[_hydrate(c) for c in candidates])
    return list(hydrated)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/search_media",
        vol.Required("query"): str,
        vol.Optional("action_type", default=""): str,
    }
)
@websocket_api.async_response
async def ws_runecast_search_media(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Search Music Assistant & Plex live to auto-fill RuneShard Studio."""
    query = str(msg["query"] or "").strip()
    action_type = str(msg.get("action_type") or "").strip().lower()
    if not query:
        connection.send_result(msg["id"], {"results": [], "note": ""})
        return

    is_video = action_type in {
        "plex_film",
        "plex_show",
        "plex_shuffle",
        "plex_season",
        "plex_episode",
    }
    is_audio = action_type in {
        "album",
        "playlist",
        "playlist_shuffle",
        "audiobook",
        "artist",
        "track",
        "podcast",
        "podcast_latest",
        "radio",
        "uri",
    }

    results: list[dict[str, str]] = []
    diag: list[str] = []

    def _plex_to_media(items: list[dict[str, str]]) -> list[dict[str, str]]:
        out: list[dict[str, str]] = []
        for it in items:
            t = str(it.get("title") or "").strip()
            if not t:
                continue
            out.append(
                {
                    "title": t,
                    "subtitle": str(it.get("subtitle") or "Plex"),
                    "source": "Plex",
                    "media_value": str(it.get("media_title") or t),
                    "by": "",
                    "year": it.get("year") or 0,
                    "uri": "",
                    "action_type_hint": action_type,
                    "artwork_data_url": str(it.get("data_url") or ""),
                }
            )
        return out

    if is_video:
        plex_items, d1 = await _search_plex_artwork(hass, query, action_type)
        diag.extend(d1)
        if not plex_items:
            plex_items, d2 = await _search_plex_artwork(hass, query, "")
            diag.extend(d2)
        results.extend(_plex_to_media(plex_items))
    elif is_audio:
        results.extend(await _search_music_assistant_media(hass, query, action_type))
        if not results and not hass.services.has_service("music_assistant", "search"):
            diag.append("Music Assistant search service unavailable")
    else:
        (plex_items, d1), ma_items = await asyncio.gather(
            _search_plex_artwork(hass, query, ""),
            _search_music_assistant_media(hass, query, ""),
        )
        diag.extend(d1)
        results.extend(_plex_to_media(plex_items))
        results.extend(ma_items)

    note = ""
    if not results:
        if diag:
            dedup: list[str] = []
            for entry in diag:
                if entry not in dedup:
                    dedup.append(entry)
            note = "No matching media found (" + "; ".join(dedup[:3]) + ")"
        else:
            note = "No matching media found for that search."

    connection.send_result(msg["id"], {"results": results[:10], "note": note})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "runecast/fetch_artwork_data_url",
        vol.Required("url"): str,
    }
)
@websocket_api.async_response
async def ws_runecast_fetch_artwork_data_url(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Proxy an artwork URL server-side into a CORS-safe base64 data URL."""
    url = msg["url"].strip()
    data_url = await _fetch_url_as_data_url(
        hass, url, verify_ssl=not url.startswith("/")
    )
    if not data_url:
        connection.send_error(
            msg["id"],
            "fetch_failed",
            "Could not fetch image (check URL, image format, or 2.5 MB limit)",
        )
        return
    connection.send_result(msg["id"], {"data_url": data_url})


@websocket_api.websocket_command({vol.Required("type"): "runecast/subscribe_library"})
@callback
def ws_runecast_subscribe_library(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Tell open panels when the Library changes on the server (e.g. a card burned)."""

    @callback
    def _changed() -> None:
        connection.send_message(
            websocket_api.event_message(msg["id"], {"event": "library_changed"})
        )

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(
        hass, SIGNAL_LIBRARY_CHANGED, _changed
    )
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): "runecast/subscribe_cards"})
@callback
def ws_runecast_subscribe_cards(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Send the card on each reader now, and again whenever one changes."""

    @callback
    def _send() -> None:
        cards = hass.data.get(DOMAIN, {}).get("live_cards", {})
        connection.send_message(
            websocket_api.event_message(msg["id"], {"cards": dict(cards)})
        )

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(
        hass, SIGNAL_CARDS_CHANGED, _send
    )
    connection.send_result(msg["id"])
    _send()


async def async_register_panel_and_ws(hass: HomeAssistant) -> None:
    """Register static panel assets, WebSocket commands, and sidebar panel once."""
    store = hass.data.setdefault(DOMAIN, {})

    if not store.get("ws_registered"):
        websocket_api.async_register_command(hass, ws_runecast_overview)
        websocket_api.async_register_command(hass, ws_runecast_save_reader)
        websocket_api.async_register_command(hass, ws_runecast_save_hub)
        websocket_api.async_register_command(hass, ws_runecast_reset_reader)
        websocket_api.async_register_command(hass, ws_runecast_remove_reader)
        websocket_api.async_register_command(hass, ws_runecast_set_testing_mode)
        websocket_api.async_register_command(hass, ws_runecast_library_list)
        websocket_api.async_register_command(hass, ws_runecast_library_save)
        websocket_api.async_register_command(hass, ws_runecast_library_save_defaults)
        websocket_api.async_register_command(hass, ws_runecast_library_delete)
        websocket_api.async_register_command(hass, ws_runecast_library_mark_status)
        websocket_api.async_register_command(hass, ws_runecast_link_card)
        websocket_api.async_register_command(hass, ws_runecast_library_export)
        websocket_api.async_register_command(hass, ws_runecast_library_import)
        websocket_api.async_register_command(hass, ws_runecast_activity_log)
        websocket_api.async_register_command(hass, ws_runecast_activity_clear)
        websocket_api.async_register_command(hass, ws_runecast_cast_shard)
        websocket_api.async_register_command(hass, ws_runecast_search_artwork)
        websocket_api.async_register_command(hass, ws_runecast_search_media)
        websocket_api.async_register_command(hass, ws_runecast_fetch_artwork_data_url)
        websocket_api.async_register_command(hass, ws_runecast_subscribe_library)
        websocket_api.async_register_command(hass, ws_runecast_subscribe_cards)
        websocket_api.async_register_command(hass, ws_runecast_save_media_setup)
        websocket_api.async_register_command(hass, ws_runecast_test_media)
        store["ws_registered"] = True

    if not store.get("static_registered"):
        js_path = Path(__file__).parent / "frontend" / "runecast-panel.js"
        await hass.http.async_register_static_paths(
            [StaticPathConfig(PANEL_STATIC_URL, str(js_path), cache_headers=False)]
        )
        store["static_registered"] = True

    if not store.get("icons_static_registered"):
        icons_dir = Path(__file__).parent / "frontend" / "icons"
        await hass.http.async_register_static_paths(
            [StaticPathConfig(PANEL_ICONS_URL, str(icons_dir), cache_headers=True)]
        )
        store["icons_static_registered"] = True

    if not store.get("panel_registered"):
        await panel_custom.async_register_panel(
            hass,
            webcomponent_name="runecast-panel",
            frontend_url_path=PANEL_URL_PATH,
            sidebar_title="RuneCast",
            sidebar_icon="mdi:nfc-variant",
            module_url=f"{PANEL_STATIC_URL}?v={PANEL_VERSION}",
            embed_iframe=False,
            require_admin=False,
        )
        store["panel_registered"] = True


def async_unregister_panel(hass: HomeAssistant) -> None:
    """Remove the RuneCast sidebar panel when the last hub entry unloads."""
    store = hass.data.get(DOMAIN)
    if not isinstance(store, dict) or not store.get("panel_registered"):
        return
    try:
        frontend.async_remove_panel(hass, PANEL_URL_PATH)
    except KeyError:
        pass
    store["panel_registered"] = False
