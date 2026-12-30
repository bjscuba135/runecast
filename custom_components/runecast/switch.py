"""Switch platform for RuneCast per-reader Runebound Mode."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_ENTRY_TYPE,
    CONF_READER_RUNEBOUND,
    DEFAULT_RUNEBOUND_MODE,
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
    """Set up RuneCast Runebound Mode switch for Reader entries."""
    if entry.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB) != ENTRY_TYPE_READER:
        return
    async_add_entities([RuneCastRuneboundModeSwitch(hass, entry)])


class RuneCastRuneboundModeSwitch(SwitchEntity):
    """Toggles pausing playback when a RuneShard is removed from the reader."""

    _attr_has_entity_name = True
    _attr_translation_key = "runebound_mode"
    _attr_icon = "mdi:nfc-tap"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_runebound_mode"
        self._attr_device_info = build_reader_device_info(hass, entry)

    @property
    def is_on(self) -> bool:
        merged = {**self._entry.data, **self._entry.options}
        return bool(merged.get(CONF_READER_RUNEBOUND, DEFAULT_RUNEBOUND_MODE))

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable Runebound Mode for this reader."""
        from . import async_update_reader_settings

        async_update_reader_settings(
            self.hass,
            self._entry,
            {CONF_READER_RUNEBOUND: True},
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable Runebound Mode for this reader."""
        from . import async_update_reader_settings

        async_update_reader_settings(
            self.hass,
            self._entry,
            {CONF_READER_RUNEBOUND: False},
        )

    async def async_added_to_hass(self) -> None:
        """Keep switch state synchronized with panel and options updates."""

        @callback
        def _handle_update() -> None:
            self.async_write_ha_state()

        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, SIGNAL_READERS_CHANGED, _handle_update
            )
        )
