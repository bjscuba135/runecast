"""Config flow for the RuneCast integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector

from .const import (
    CONF_APPLE_TV_REMOTE,
    CONF_DEBOUNCE_SECONDS,
    CONF_DEFAULT_PLAYER,
    CONF_LED_LIGHT,
    CONF_NAME,
    CONF_PLEX_FILMS_LIBRARY,
    CONF_PLEX_SCAN_BUTTON,
    CONF_PLEX_TV_LIBRARY,
    CONF_RUNEBOUND_MODE,
    DEFAULT_DEBOUNCE_SECONDS,
    DEFAULT_NAME,
    DEFAULT_PLEX_FILMS_LIBRARY,
    DEFAULT_PLEX_TV_LIBRARY,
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
        """Manage RuneCast options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        merged: dict[str, Any] = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=_build_schema(merged, include_name=False),
        )
