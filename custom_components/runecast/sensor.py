"""Sensor platform for RuneCast hub discovery and per-reader devices."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_DEFAULT_PLAYER,
    CONF_ENTRY_TYPE,
    CONF_HUB_ENTRY_ID,
    CONF_READER_AREA,
    CONF_READER_DEVICE,
    CONF_READER_LED,
    CONF_READER_PLAYER,
    CONF_READER_ROLE,
    CONF_READER_ROLE_LABEL,
    CONF_READER_RUNEBOUND,
    CONF_READER_VOLUME,
    DEFAULT_READER_VOLUME,
    DEFAULT_RUNEBOUND_MODE,
    DOMAIN,
    ENTRY_TYPE_HUB,
    ENTRY_TYPE_READER,
    SIGNAL_READERS_CHANGED,
    SIGNAL_SHARD_SCANNED,
)
from .discovery import (
    ROLE_RUNEBOX,
    ROLE_RUNEFORGE,
    ROLE_RUNETAP,
    DiscoveredRuneDevice,
)
from .registry import discover_rune_devices


def _reader_device_info(entry: ConfigEntry) -> DeviceInfo:
    source_device_id = str(entry.data[CONF_READER_DEVICE])
    hub_entry_id = entry.data.get(CONF_HUB_ENTRY_ID)
    role_label = str(entry.data.get(CONF_READER_ROLE_LABEL, "RuneBox"))
    return DeviceInfo(
        identifiers={(DOMAIN, f"reader_{source_device_id}")},
        name=entry.title,
        manufacturer="RuneCast",
        model=role_label,
        via_device=(DOMAIN, str(hub_entry_id)) if hub_entry_id else None,
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RuneCast hub or per-reader sensor entities."""
    if entry.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB) == ENTRY_TYPE_READER:
        async_add_entities(
            [
                RuneCastReaderLastShardSensor(hass, entry),
                RuneCastReaderTargetSpeakerSensor(hass, entry),
            ]
        )
        return

    async_add_entities([RuneCastDetectedDevicesSensor(hass, entry)])


class RuneCastDetectedDevicesSensor(SensorEntity):
    """Reports the count and details of auto-detected RuneCast devices."""

    _attr_has_entity_name = True
    _attr_translation_key = "detected_devices"
    _attr_icon = "mdi:nfc-variant"
    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_detected_devices"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="RuneCast",
            model="RuneCast Hub",
            entry_type=DeviceEntryType.SERVICE,
        )
        self._devices: list[DiscoveredRuneDevice] = []

    def _refresh(self) -> None:
        from . import get_all_configured_readers

        merged: dict[str, Any] = {**self._entry.data, **self._entry.options}
        self._devices = discover_rune_devices(
            self.hass,
            configured_readers=get_all_configured_readers(self.hass, self._entry),
            hub_default_player=merged.get(CONF_DEFAULT_PLAYER),
        )

    @property
    def native_value(self) -> int:
        return len(self._devices)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "runeforge_count": sum(1 for d in self._devices if d.role == ROLE_RUNEFORGE),
            "runebox_count": sum(1 for d in self._devices if d.role == ROLE_RUNEBOX),
            "runetap_count": sum(1 for d in self._devices if d.role == ROLE_RUNETAP),
            "devices": [
                {
                    "device_id": d.device_id,
                    "name": d.name,
                    "role": d.role,
                    "role_label": d.role_label,
                    "area": d.area_name,
                    "has_writer": d.has_writer,
                    "configured": d.is_configured,
                    "target_player": d.configured_player,
                    "suggested_player": d.suggested_player,
                    "led_light": d.detected_led,
                }
                for d in self._devices
            ],
        }

    async def async_added_to_hass(self) -> None:
        """Scan registries on startup and re-scan whenever registries change."""
        self._refresh()

        @callback
        def _handle_registry_update(_event: Event) -> None:
            self._refresh()
            self.async_write_ha_state()

        @callback
        def _handle_readers_changed() -> None:
            self._refresh()
            self.async_write_ha_state()

        self.async_on_remove(
            self.hass.bus.async_listen(
                er.EVENT_ENTITY_REGISTRY_UPDATED, _handle_registry_update
            )
        )
        self.async_on_remove(
            self.hass.bus.async_listen(
                dr.EVENT_DEVICE_REGISTRY_UPDATED, _handle_registry_update
            )
        )
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, SIGNAL_READERS_CHANGED, _handle_readers_changed
            )
        )


class RuneCastReaderLastShardSensor(SensorEntity):
    """Shows the last RuneShard scanned on a specific RuneCast reader."""

    _attr_has_entity_name = True
    _attr_translation_key = "last_shard"
    _attr_icon = "mdi:nfc-tap"
    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry
        self._source_device_id = str(entry.data[CONF_READER_DEVICE])
        self._attr_unique_id = f"{entry.entry_id}_last_shard"
        self._attr_device_info = _reader_device_info(entry)
        self._attr_native_value = None
        self._attr_extra_state_attributes = {}

    async def async_added_to_hass(self) -> None:
        """Subscribe to shard scan updates for this reader device."""

        @callback
        def _handle_shard(info: dict[str, Any]) -> None:
            payload = str(info.get("payload", "")).strip()
            self._attr_native_value = payload[:250] if payload else None
            self._attr_extra_state_attributes = {
                "type": info.get("type"),
                "media": info.get("media"),
                "target_player": info.get("target_player"),
                "volume": info.get("volume"),
                "sleep_minutes": info.get("sleep_minutes"),
            }
            self.async_write_ha_state()

        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                f"{SIGNAL_SHARD_SCANNED}_{self._source_device_id}",
                _handle_shard,
            )
        )


class RuneCastReaderTargetSpeakerSensor(SensorEntity):
    """Displays the active speaker routing for a RuneCast reader."""

    _attr_has_entity_name = True
    _attr_translation_key = "routed_speaker"
    _attr_icon = "mdi:speaker"
    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_routed_speaker"
        self._attr_device_info = _reader_device_info(entry)

    @property
    def native_value(self) -> str:
        merged: dict[str, Any] = {**self._entry.data, **self._entry.options}
        return str(merged.get(CONF_READER_PLAYER) or "unassigned")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        merged: dict[str, Any] = {**self._entry.data, **self._entry.options}
        return {
            "runebound_mode": bool(
                merged.get(CONF_READER_RUNEBOUND, DEFAULT_RUNEBOUND_MODE)
            ),
            "default_volume": int(
                merged.get(CONF_READER_VOLUME, DEFAULT_READER_VOLUME) or 0
            ),
            "led_light": merged.get(CONF_READER_LED),
            "role": self._entry.data.get(CONF_READER_ROLE),
            "area": self._entry.data.get(CONF_READER_AREA),
            "source_device_id": self._entry.data.get(CONF_READER_DEVICE),
        }
