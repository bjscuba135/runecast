"""Config flow for the RuneCast integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import device_registry as dr, selector

from .const import (
    CONF_APPLE_TV_REMOTE,
    CONF_DEBOUNCE_SECONDS,
    CONF_DEFAULT_PLAYER,
    CONF_LED_LIGHT,
    CONF_NAME,
    CONF_PLEX_FILMS_LIBRARY,
    CONF_PLEX_SCAN_BUTTON,
    CONF_PLEX_TV_LIBRARY,
    CONF_READER_DEVICE,
    CONF_READER_LED,
    CONF_READER_PLAYER,
    CONF_READER_RUNEBOUND,
    CONF_READER_VOLUME,
    CONF_READERS,
    CONF_RUNEBOUND_MODE,
    DEFAULT_DEBOUNCE_SECONDS,
    DEFAULT_NAME,
    DEFAULT_PLEX_FILMS_LIBRARY,
    DEFAULT_PLEX_TV_LIBRARY,
    DEFAULT_READER_VOLUME,
    DEFAULT_RUNEBOUND_MODE,
    DOMAIN,
)


def _build_schema(defaults: dict[str, Any], include_name: bool = True) -> vol.Schema:
    fields: dict[Any, Any] = {}
    if include_name:
        fields[vol.Required(CONF_NAME, default=defaults.get(CONF_NAME, DEFAULT_NAME))] = (
            selector.TextSelector()
        )

    fields[
        vol.Required(
            CONF_DEFAULT_PLAYER,
            default=defaults.get(CONF_DEFAULT_PLAYER, ""),
        )
    ] = selector.EntitySelector(selector.EntitySelectorConfig(domain="media_player"))

    fields[
        vol.Optional(
            CONF_LED_LIGHT,
            description={"suggested_value": defaults.get(CONF_LED_LIGHT)},
        )
    ] = selector.EntitySelector(selector.EntitySelectorConfig(domain="light"))

    fields[
        vol.Required(
            CONF_RUNEBOUND_MODE,
            default=defaults.get(CONF_RUNEBOUND_MODE, DEFAULT_RUNEBOUND_MODE),
        )
    ] = selector.BooleanSelector()

    fields[
        vol.Required(
            CONF_DEBOUNCE_SECONDS,
            default=defaults.get(CONF_DEBOUNCE_SECONDS, DEFAULT_DEBOUNCE_SECONDS),
        )
    ] = selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=0,
            max=30,
            step=1,
            mode=selector.NumberSelectorMode.BOX,
            unit_of_measurement="s",
        )
    )

    fields[
        vol.Required(
            CONF_PLEX_FILMS_LIBRARY,
            default=defaults.get(CONF_PLEX_FILMS_LIBRARY, DEFAULT_PLEX_FILMS_LIBRARY),
        )
    ] = selector.TextSelector()

    fields[
        vol.Required(
            CONF_PLEX_TV_LIBRARY,
            default=defaults.get(CONF_PLEX_TV_LIBRARY, DEFAULT_PLEX_TV_LIBRARY),
        )
    ] = selector.TextSelector()

    fields[
        vol.Optional(
            CONF_APPLE_TV_REMOTE,
            description={"suggested_value": defaults.get(CONF_APPLE_TV_REMOTE)},
        )
    ] = selector.EntitySelector(selector.EntitySelectorConfig(domain="remote"))

    fields[
        vol.Optional(
            CONF_PLEX_SCAN_BUTTON,
            description={"suggested_value": defaults.get(CONF_PLEX_SCAN_BUTTON)},
        )
    ] = selector.EntitySelector(selector.EntitySelectorConfig(domain="button"))

    return vol.Schema(fields)


class RuneCastConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for RuneCast."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial setup step."""
        if user_input is not None:
            title = user_input.get(CONF_NAME, DEFAULT_NAME).strip() or DEFAULT_NAME
            return self.async_create_entry(title=title, data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=_build_schema({}, include_name=True),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler."""
        return RuneCastOptionsFlow()


class RuneCastOptionsFlow(OptionsFlow):
    """Handle RuneCast integration options."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Show the options menu for hub defaults and per-reader routing."""
        readers = self.config_entry.options.get(CONF_READERS) or {}
        menu_options = ["hub_settings", "add_reader"]
        if readers:
            menu_options.append("remove_reader")
        return self.async_show_menu(step_id="init", menu_options=menu_options)

    async def async_step_hub_settings(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Edit hub-level defaults while preserving per-reader routing entries."""
        if user_input is not None:
            updated: dict[str, Any] = dict(user_input)
            if CONF_READERS in self.config_entry.options:
                updated[CONF_READERS] = dict(self.config_entry.options[CONF_READERS])
            return self.async_create_entry(title="", data=updated)

        merged: dict[str, Any] = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="hub_settings",
            data_schema=_build_schema(merged, include_name=False),
        )

    async def async_step_add_reader(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Add or update room routing overrides for a specific NFC reader device."""
        if user_input is not None:
            device_id: str = user_input[CONF_READER_DEVICE]
            updated: dict[str, Any] = dict(self.config_entry.options)
            readers: dict[str, Any] = dict(updated.get(CONF_READERS) or {})

            reader_cfg: dict[str, Any] = {
                CONF_READER_PLAYER: user_input[CONF_READER_PLAYER],
                CONF_READER_RUNEBOUND: bool(
                    user_input.get(CONF_READER_RUNEBOUND, DEFAULT_RUNEBOUND_MODE)
                ),
                CONF_READER_VOLUME: int(
                    user_input.get(CONF_READER_VOLUME, DEFAULT_READER_VOLUME) or 0
                ),
            }
            if user_input.get(CONF_READER_LED):
                reader_cfg[CONF_READER_LED] = user_input[CONF_READER_LED]

            readers[device_id] = reader_cfg
            updated[CONF_READERS] = readers
            return self.async_create_entry(title="", data=updated)

        merged: dict[str, Any] = {**self.config_entry.data, **self.config_entry.options}
        schema = vol.Schema(
            {
                vol.Required(CONF_READER_DEVICE): selector.DeviceSelector(),
                vol.Required(CONF_READER_PLAYER): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="media_player")
                ),
                vol.Optional(CONF_READER_LED): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="light")
                ),
                vol.Required(
                    CONF_READER_RUNEBOUND,
                    default=bool(merged.get(CONF_RUNEBOUND_MODE, DEFAULT_RUNEBOUND_MODE)),
                ): selector.BooleanSelector(),
                vol.Required(
                    CONF_READER_VOLUME,
                    default=DEFAULT_READER_VOLUME,
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=0,
                        max=100,
                        step=5,
                        mode=selector.NumberSelectorMode.BOX,
                        unit_of_measurement="%",
                    )
                ),
            }
        )
        return self.async_show_form(step_id="add_reader", data_schema=schema)

    async def async_step_remove_reader(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Remove a saved per-reader routing override."""
        readers: dict[str, Any] = dict(
            self.config_entry.options.get(CONF_READERS) or {}
        )
        if not readers:
            return self.async_abort(reason="no_readers")

        if user_input is not None:
            chosen = user_input[CONF_READER_DEVICE]
            readers.pop(chosen, None)
            updated: dict[str, Any] = dict(self.config_entry.options)
            updated[CONF_READERS] = readers
            return self.async_create_entry(title="", data=updated)

        dev_reg = dr.async_get(self.hass)
        options: list[selector.SelectOptionDict] = []
        for dev_id, cfg in readers.items():
            device = dev_reg.async_get(dev_id)
            label = (
                (device.name_by_user or device.name) if device is not None else dev_id
            ) or dev_id
            target = cfg.get(CONF_READER_PLAYER, "") if isinstance(cfg, dict) else ""
            if target:
                label = f"{label} -> {target}"
            options.append(selector.SelectOptionDict(value=dev_id, label=label))

        schema = vol.Schema(
            {
                vol.Required(CONF_READER_DEVICE): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=options,
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                )
            }
        )
        return self.async_show_form(step_id="remove_reader", data_schema=schema)
