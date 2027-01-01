"""Live Home Assistant registry scanner for RuneCast devices and players."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.helpers.device_registry import DeviceInfo

from .const import (
    CONF_HUB_ENTRY_ID,
    CONF_READER_DEVICE,
    CONF_READER_PLAYER,
    CONF_READER_ROLE_LABEL,
    DOMAIN,
)
from .discovery import (
    ROLE_LABELS,
    ROLE_RUNEFORGE,
    DiscoveredRuneDevice,
    classify_rune_device,
    detect_device_led,
    suggest_area_player,
)
from .routing import classify_media_player, filter_media_players


def _iter_devices(dev_reg: dr.DeviceRegistry) -> Iterator[dr.DeviceEntry]:
    """Iterate DeviceEntry objects without triggering HA 2027.9 mapping deprecation."""
    entries = getattr(dev_reg, "devices", ())
    try:
        # HA 2026+: iterating DeviceRegistry.devices directly yields DeviceEntry values
        for item in entries:
            if isinstance(item, str):
                dev = dev_reg.async_get(item)
                if dev is not None:
                    yield dev
            else:
                yield item
    except TypeError:
        for dev in entries.values():
            yield dev


def find_wled_selects(
    hass: HomeAssistant, light_entity: str | None
) -> tuple[str | None, str | None]:
    """Return ``(preset_select, palette_select)`` for a WLED light, if it has them."""
    ent_reg = er.async_get(hass)
    light = ent_reg.async_get(light_entity) if light_entity else None
    if light is None or light.platform != "wled" or not light.device_id:
        return None, None
    preset: str | None = None
    palette: str | None = None
    for ent in er.async_entries_for_device(ent_reg, light.device_id):
        if ent.domain != "select" or ent.platform != "wled":
            continue
        uid = str(ent.unique_id or "")
        if uid.endswith("_preset"):
            preset = ent.entity_id
        elif uid.endswith("_palette_0"):
            palette = ent.entity_id
    return preset, palette


def get_filtered_media_players(
    hass: HomeAssistant,
    allowed_players: list[str] | None = None,
    include_entity_id: str | None = None,
) -> list[dict[str, str]]:
    """Return filtered, sorted media players for RuneCast dropdowns."""
    ent_reg = er.async_get(hass)
    raw_players: list[dict[str, Any]] = []
    for st in hass.states.async_all("media_player"):
        ent = ent_reg.async_get(st.entity_id)
        platform = ent.platform if ent is not None else None
        raw_players.append(
            {
                "entity_id": st.entity_id,
                "name": str(st.attributes.get("friendly_name") or st.entity_id),
                "platform": platform,
                "attributes": dict(st.attributes),
                "state": st.state,
            }
        )
    return filter_media_players(
        raw_players,
        allowed_players=allowed_players,
        include_entity_id=include_entity_id,
    )


def describe_media_players(hass: HomeAssistant) -> list[dict[str, str]]:
    """Describe every media player well enough to suggest speakers and screens."""
    ent_reg = er.async_get(hass)
    dev_reg = dr.async_get(hass)
    players: list[dict[str, str]] = []
    for st in hass.states.async_all("media_player"):
        ent = ent_reg.async_get(st.entity_id)
        if ent is not None and ent.hidden_by is not None:
            continue
        platform = ent.platform if ent is not None else ""
        device = (
            dev_reg.async_get(ent.device_id)
            if ent is not None and ent.device_id
            else None
        )
        friendly = str(st.attributes.get("friendly_name") or st.entity_id)
        name = (ent.name if ent is not None else None) or friendly
        if device is not None and platform != "plex" and not ent.name:
            name = device.name_by_user or device.name or friendly
        remote = ""
        if device is not None and platform in {"apple_tv", "androidtv_remote"}:
            remote = next(
                (
                    item.entity_id
                    for item in er.async_entries_for_device(ent_reg, device.id)
                    if item.domain == "remote"
                ),
                "",
            )
        players.append(
            {
                "entity_id": st.entity_id,
                "name": str(name),
                "platform": platform,
                "model": str((device.model if device is not None else None) or ""),
                "area_id": str(
                    (ent.area_id if ent is not None else None)
                    or (device.area_id if device is not None else None)
                    or ""
                ),
                "device_class": str(st.attributes.get("device_class") or ""),
                "state": st.state,
                "remote": remote,
            }
        )
    return players


def discover_rune_devices(
    hass: HomeAssistant,
    configured_readers: dict[str, Any] | None = None,
    hub_default_player: str | None = None,
) -> list[DiscoveredRuneDevice]:
    """Scan HA registries and return all detected RuneCast devices."""
    area_reg = ar.async_get(hass)
    dev_reg = dr.async_get(hass)
    ent_reg = er.async_get(hass)

    readers_map = configured_readers if isinstance(configured_readers, dict) else {}

    device_entities: dict[str, list[str]] = {}
    area_ma_players: dict[str, list[str]] = {}
    area_all_players: dict[str, list[str]] = {}

    for ent in ent_reg.entities.values():
        if ent.disabled_by is not None:
            continue
        if ent.device_id:
            device_entities.setdefault(ent.device_id, []).append(ent.entity_id)

        if ent.domain == "media_player":
            area_id = ent.area_id
            if not area_id and ent.device_id:
                parent_dev = dev_reg.async_get(ent.device_id)
                if parent_dev is not None:
                    area_id = parent_dev.area_id
            if area_id:
                area_all_players.setdefault(area_id, []).append(ent.entity_id)
                st = hass.states.get(ent.entity_id)
                attrs = dict(st.attributes) if st is not None else {}
                kind = classify_media_player(
                    ent.entity_id,
                    platform=ent.platform,
                    attributes=attrs,
                    state=st.state if st is not None else None,
                )
                if kind == "music_assistant":
                    area_ma_players.setdefault(area_id, []).append(ent.entity_id)

    discovered: list[DiscoveredRuneDevice] = []
    for device in _iter_devices(dev_reg):
        if device.disabled_by is not None:
            continue
        ent_ids = device_entities.get(device.id, [])
        role = classify_rune_device(
            ent_ids,
            model=device.model,
            sw_version=device.sw_version,
            manufacturer=device.manufacturer,
        )
        if role is None:
            continue

        display_name = (device.name_by_user or device.name or device.id).strip() or device.id
        area_name: str | None = None
        if device.area_id:
            area = area_reg.async_get_area(device.area_id)
            if area is not None:
                area_name = area.name

        has_writer = role == ROLE_RUNEFORGE or any(
            e.lower().endswith("_writer_status") for e in ent_ids
        )
        detected_led = detect_device_led(ent_ids)
        preferred_map = (
            area_ma_players
            if device.area_id and area_ma_players.get(device.area_id)
            else area_all_players
        )
        suggested_player = suggest_area_player(
            device.area_id,
            preferred_map,
            fallback_player=hub_default_player,
        )

        reader_cfg = readers_map.get(device.id)
        is_configured = isinstance(reader_cfg, dict)
        configured_player = (
            reader_cfg.get(CONF_READER_PLAYER) if is_configured else None
        )

        discovered.append(
            DiscoveredRuneDevice(
                device_id=device.id,
                name=display_name,
                role=role,
                role_label=ROLE_LABELS.get(role, role.title()),
                area_id=device.area_id,
                area_name=area_name,
                suggested_player=suggested_player,
                detected_led=detected_led,
                has_writer=has_writer,
                is_configured=is_configured,
                configured_player=configured_player,
            )
        )

    discovered.sort(key=lambda item: item.name.lower())
    return discovered


def build_reader_device_info(hass: HomeAssistant, entry: ConfigEntry) -> DeviceInfo:
    """Attach RuneCast reader entities directly to the matching physical device.

    When the source device exposes network connections (e.g. ESPHome Wi-Fi MAC),
    Home Assistant merges RuneCast's entities into that single unified device.
    """
    source_device_id = str(entry.data[CONF_READER_DEVICE])
    dev_reg = dr.async_get(hass)
    source_dev = dev_reg.async_get(source_device_id)
    if source_dev is not None and source_dev.connections:
        return DeviceInfo(connections=set(source_dev.connections))

    hub_entry_id = entry.data.get(CONF_HUB_ENTRY_ID)
    role_label = str(entry.data.get(CONF_READER_ROLE_LABEL, "RuneBox"))
    return DeviceInfo(
        identifiers={(DOMAIN, f"reader_{source_device_id}")},
        name=entry.title,
        manufacturer="RuneCast",
        model=role_label,
        via_device=(DOMAIN, str(hub_entry_id)) if hub_entry_id else None,
    )


def device_action(hass: HomeAssistant, device_id: str | None, name: str) -> str | None:
    """Return the ``esphome`` action a reader offers for ``name``, if it has one."""
    device = dr.async_get(hass).async_get(device_id) if device_id else None
    if device is None:
        return None
    # From Home Assistant 2026.8 a device has one entry, and asking for a list logs a
    # warning. Older versions, and devices restored from them, can still have several.
    entry_ids = [getattr(device, "config_entry_id", None)]
    if entry_ids[0] is None or getattr(device, "is_composite_device", False):
        entry_ids = list(device.config_entries)
    for entry_id in entry_ids:
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != "esphome":
            continue
        info = getattr(getattr(entry, "runtime_data", None), "device_info", None)
        node = getattr(info, "name", None) or entry.data.get("device_name")
        action = f"{str(node or '').replace('-', '_')}_{name}"
        if node and hass.services.has_service("esphome", action):
            return action
    return None


def find_device_entity(
    hass: HomeAssistant, device_id: str, domain: str, suffix: str
) -> str | None:
    """Find a device's entity by ID ending, whatever its prefix is."""
    ent_reg = er.async_get(hass)
    for ent in er.async_entries_for_device(ent_reg, device_id):
        if ent.entity_id.startswith(f"{domain}.") and ent.entity_id.endswith(suffix):
            return ent.entity_id
    return None
