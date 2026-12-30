"""Diagnostic sensor platform for RuneCast auto-detected devices."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_DEFAULT_PLAYER, CONF_READERS
from .discovery import (
    ROLE_RUNEBOX,
    ROLE_RUNEFORGE,
    ROLE_RUNETAP,
    DiscoveredRuneDevice,
)
from .registry import discover_rune_devices


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RuneCast diagnostic sensor entities."""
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
        self._devices: list[DiscoveredRuneDevice] = []

    def _refresh(self) -> None:
        merged: dict[str, Any] = {**self._entry.data, **self._entry.options}
        self._devices = discover_rune_devices(
            self.hass,
            configured_readers=merged.get(CONF_READERS),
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
