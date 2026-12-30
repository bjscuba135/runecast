"""Live Home Assistant registry scanner for RuneCast devices."""

from __future__ import annotations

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
    area_players: dict[str, list[str]] = {}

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
                area_players.setdefault(area_id, []).append(ent.entity_id)

    discovered: list[DiscoveredRuneDevice] = []
    for device in dev_reg.devices.values():
        if device.disabled_by is not None:
            continue
        ent_ids = device_entities.get(device.id, [])
        role = classify_rune_device(
            ent_ids,
            model=device.model,
            sw_version=device.sw_version,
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
            e.lower().endswith("_write_next_card")
            or e.lower().endswith("_writer_status")
            for e in ent_ids
        )
        detected_led = detect_device_led(ent_ids)
        suggested_player = suggest_area_player(
            device.area_id,
            area_players,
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
