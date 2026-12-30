"""Select platform for RuneCast per-reader target speaker routing."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_ENTRY_TYPE,
    CONF_READER_PLAYER,
    ENTRY_TYPE_HUB,
    ENTRY_TYPE_READER,
    SIGNAL_READERS_CHANGED,
)
from .registry import build_reader_device_info, get_filtered_media_players
from .routing import build_player_option_map


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RuneCast target speaker selector for Reader entries."""
    if entry.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB) != ENTRY_TYPE_READER:
        return
    async_add_entities([RuneCastTargetSpeakerSelect(hass, entry)])


class RuneCastTargetSpeakerSelect(SelectEntity):
    """Selects which media_player a RuneCast reader plays to by default."""

    _attr_has_entity_name = True
    _attr_translation_key = "target_speaker"
    _attr_icon = "mdi:speaker"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_target_speaker"
        self._attr_device_info = build_reader_device_info(hass, entry)

    def _current_entity_id(self) -> str | None:
        merged = {**self._entry.data, **self._entry.options}
        val = merged.get(CONF_READER_PLAYER)
        return str(val) if val else None

    def _option_maps(self) -> tuple[dict[str, str], dict[str, str]]:
        from . import get_hub_allowed_players

        filtered = get_filtered_media_players(
            self.hass,
            allowed_players=get_hub_allowed_players(self.hass),
            include_entity_id=self._current_entity_id(),
        )
        return build_player_option_map(filtered)

    @property
    def current_option(self) -> str | None:
        eid = self._current_entity_id()
        if not eid:
            return None
        _label_to_eid, eid_to_label = self._option_maps()
        return eid_to_label.get(eid, eid)

    @property
    def options(self) -> list[str]:
        label_to_eid, _eid_to_label = self._option_maps()
        return list(label_to_eid.keys()) or ["Unassigned"]

    async def async_select_option(self, option: str) -> None:
        """Persist the chosen default target media_player."""
        if option.lower() == "unassigned":
            return
        from . import async_update_reader_settings

        label_to_eid, _eid_to_label = self._option_maps()
        target = label_to_eid.get(option, option)
        async_update_reader_settings(
            self.hass,
            self._entry,
            {CONF_READER_PLAYER: target},
        )

    async def async_added_to_hass(self) -> None:
        """Refresh options and state when readers or media players change."""

        @callback
        def _handle_update(_event: Event | None = None) -> None:
            if (
                self.hass is None
                or not self.entity_id
                or er.async_get(self.hass).async_get(self.entity_id) is None
            ):
                return
            self.async_write_ha_state()

        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, SIGNAL_READERS_CHANGED, _handle_update
            )
        )
        self.async_on_remove(
            self.hass.bus.async_listen(
                er.EVENT_ENTITY_REGISTRY_UPDATED, _handle_update
            )
        )
