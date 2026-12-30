"""Number platform for RuneCast per-reader default volume."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_ENTRY_TYPE,
    CONF_READER_VOLUME,
    DEFAULT_READER_VOLUME,
    ENTRY_TYPE_HUB,
    ENTRY_TYPE_READER,
    SIGNAL_READERS_CHANGED,
)
from .registry import build_reader_device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RuneCast default volume slider for Reader entries."""
    if entry.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB) != ENTRY_TYPE_READER:
        return
    async_add_entities([RuneCastDefaultVolumeNumber(hass, entry)])


class RuneCastDefaultVolumeNumber(NumberEntity):
    """Sets the default volume applied on scans (0 = leave volume unchanged)."""

    _attr_has_entity_name = True
    _attr_translation_key = "default_volume"
    _attr_icon = "mdi:volume-medium"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_should_poll = False
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 5
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_default_volume"
        self._attr_device_info = build_reader_device_info(hass, entry)

    @property
    def native_value(self) -> float:
        merged = {**self._entry.data, **self._entry.options}
        return float(int(merged.get(CONF_READER_VOLUME, DEFAULT_READER_VOLUME) or 0))

    async def async_set_native_value(self, value: float) -> None:
        """Persist the reader's default volume percentage."""
        from . import async_update_reader_settings

        async_update_reader_settings(
            self.hass,
            self._entry,
            {CONF_READER_VOLUME: int(round(value))},
        )

    async def async_added_to_hass(self) -> None:
        """Keep slider synchronized with panel and options updates."""

        @callback
        def _handle_update() -> None:
            self.async_write_ha_state()

        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, SIGNAL_READERS_CHANGED, _handle_update
            )
        )
