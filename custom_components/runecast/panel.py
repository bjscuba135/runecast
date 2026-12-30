"""Custom sidebar panel and WebSocket API for RuneCast."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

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
    CONF_PLEX_TV_LIBRARY,
    CONF_READER_AREA,
    CONF_READER_DEVICE,
    CONF_READER_LED,
    CONF_READER_NAME,
    CONF_READER_PLAYER,
    CONF_READER_ROLE,
    CONF_READER_ROLE_LABEL,
    CONF_READER_RUNEBOUND,
    CONF_READER_VOLUME,
    CONF_READERS,
    CONF_RUNEBOUND_MODE,
    DEFAULT_DEBOUNCE_SECONDS,
    DEFAULT_PLEX_FILMS_LIBRARY,
    DEFAULT_PLEX_TV_LIBRARY,
    DEFAULT_READER_VOLUME,
    DEFAULT_RUNEBOUND_MODE,
    DOMAIN,
    ENTRY_TYPE_HUB,
    ENTRY_TYPE_READER,
    FLASHER_URL,
    PANEL_STATIC_URL,
    PANEL_URL_PATH,
    PANEL_VERSION,
)
from .discovery import group_discovered_devices
from .ndef import parse_shard_payload
from .registry import discover_rune_devices, get_filtered_media_players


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


def _find_writer_prefix(hass: HomeAssistant, device_id: str) -> str | None:
    ent_reg = er.async_get(hass)
    for ent in er.async_entries_for_device(ent_reg, device_id):
        if ent.entity_id.startswith("button.") and ent.entity_id.endswith(
            "_write_next_card"
        ):
            return ent.entity_id.removeprefix("button.").removesuffix(
                "_write_next_card"
            )
    return None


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
    for ent in er.async_entries_for_device(ent_reg, device_id):
        if ent.entity_id.startswith("sensor.") and ent.entity_id.endswith("_card_ndef"):
            st = hass.states.get(ent.entity_id)
            if st and st.state not in {"unknown", "unavailable", ""}:
                parsed = parse_shard_payload(st.state)
                return st.state, parsed.type if parsed else None
    return None, None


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
    from . import get_all_configured_readers

    hub_entry = _find_hub_entry(hass)
    hub_merged: dict[str, Any] = (
        {**hub_entry.data, **hub_entry.options} if hub_entry is not None else {}
    )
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

    def _serialize_device(dev: Any) -> dict[str, Any]:
        cfg = all_readers.get(dev.device_id) if isinstance(all_readers, dict) else {}
        if not isinstance(cfg, dict):
            cfg = {}
        reader_entry = reader_entries.get(dev.device_id)
        last_shard, last_shard_type = _read_last_shard_for_device(
            hass, dev.device_id, reader_entry
        )
        has_runebound = CONF_READER_RUNEBOUND in cfg and cfg[CONF_READER_RUNEBOUND] is not None
        effective_led = (
            str(cfg.get(CONF_READER_LED) or "").strip()
            if dev.is_configured
            else str(dev.detected_led or "").strip()
        )
        return {
            "device_id": dev.device_id,
            "entry_id": reader_entry.entry_id if reader_entry else None,
            "name": dev.name,
            "role": dev.role,
            "role_label": dev.role_label,
            "area": dev.area_name or "Unassigned",
            "has_writer": dev.has_writer,
            "writer_prefix": _find_writer_prefix(hass, dev.device_id)
            if dev.has_writer
            else None,
            "configured": dev.is_configured,
            "target_player": cfg.get(CONF_READER_PLAYER)
            or dev.suggested_player
            or hub_merged.get(CONF_DEFAULT_PLAYER)
            or "",
            "suggested_player": dev.suggested_player or "",
            "led_light": effective_led,
            "runebound_mode": bool(cfg[CONF_READER_RUNEBOUND])
            if has_runebound
            else bool(hub_merged.get(CONF_RUNEBOUND_MODE, DEFAULT_RUNEBOUND_MODE)),
            "default_volume": int(
                cfg.get(CONF_READER_VOLUME, DEFAULT_READER_VOLUME) or 0
            ),
            "last_shard": last_shard,
            "last_shard_type": last_shard_type,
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
        other_devices.append(
            {
                "device_id": dev_id,
                "entry_id": reader_entry.entry_id if reader_entry else None,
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
                "writer_prefix": None,
                "configured": True,
                "target_player": cfg.get(CONF_READER_PLAYER) or "",
                "suggested_player": "",
                "led_light": cfg.get(CONF_READER_LED) or "",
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
            }
        )

    connection.send_result(
        msg["id"],
        {
            "version": PANEL_VERSION,
            "flasher_url": FLASHER_URL,
            "hub": {
                "entry_id": hub_entry.entry_id if hub_entry else None,
                "title": hub_entry.title if hub_entry else "RuneCast",
                "default_player": hub_merged.get(CONF_DEFAULT_PLAYER, ""),
                "led_light": hub_merged.get(CONF_LED_LIGHT, ""),
                "runebound_mode": bool(
                    hub_merged.get(CONF_RUNEBOUND_MODE, DEFAULT_RUNEBOUND_MODE)
                ),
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
            "media_players": get_filtered_media_players(
                hass,
                allowed_players=hub_merged.get(CONF_ALLOWED_PLAYERS),
            ),
            "lights": _list_entities_for_domain(hass, "light"),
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
        vol.Optional("led_light"): vol.Any(str, None),
        vol.Required("runebound_mode"): bool,
        vol.Required("default_volume"): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=100)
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

    reader_entries = _reader_entries_by_device(hass)
    if device_id in reader_entries:
        entry = reader_entries[device_id]
        hass.config_entries.async_update_entry(entry, options=reader_cfg)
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


async def async_register_panel_and_ws(hass: HomeAssistant) -> None:
    """Register static panel assets, WebSocket commands, and sidebar panel once."""
    store = hass.data.setdefault(DOMAIN, {})

    if not store.get("ws_registered"):
        websocket_api.async_register_command(hass, ws_runecast_overview)
        websocket_api.async_register_command(hass, ws_runecast_save_reader)
        store["ws_registered"] = True

    if not store.get("static_registered"):
        js_path = Path(__file__).parent / "frontend" / "runecast-panel.js"
        await hass.http.async_register_static_paths(
            [StaticPathConfig(PANEL_STATIC_URL, str(js_path), cache_headers=False)]
        )
        store["static_registered"] = True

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
