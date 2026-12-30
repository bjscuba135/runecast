"""Config flow for the RuneCast integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import device_registry as dr, selector
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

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
from .discovery import DiscoveredRuneDevice
from .registry import discover_rune_devices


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

    async def async_step_zeroconf(
        self, discovery_info: ZeroconfServiceInfo
    ) -> FlowResult:
        """Handle Zeroconf discovery of a RuneCast ESPHome board."""
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        await self.async_set_unique_id("runecast_hub")
        self._abort_if_unique_id_configured()
        instance_name = discovery_info.name.split(".", 1)[0]
        self.context["title_placeholders"] = {"name": instance_name}
        return await self.async_step_user()

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler."""
        return RuneCastOptionsFlow()


class RuneCastOptionsFlow(OptionsFlow):
    """Handle RuneCast integration options."""

    def __init__(self) -> None:
        self._selected_device: DiscoveredRuneDevice | None = None

    def _merged_config(self) -> dict[str, Any]:
        return {**self.config_entry.data, **self.config_entry.options}

    def _save_reader_config(
        self, device_id: str, user_input: dict[str, Any]
    ) -> FlowResult:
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

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Show the options menu for hub defaults and per-reader routing."""
        merged = self._merged_config()
        readers = self.config_entry.options.get(CONF_READERS) or {}
        detected = discover_rune_devices(
            self.hass,
            configured_readers=readers,
            hub_default_player=merged.get(CONF_DEFAULT_PLAYER),
        )
        menu_options = ["hub_settings"]
        if detected:
            menu_options.append("add_reader")
        menu_options.append("add_custom_reader")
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

        return self.async_show_form(
            step_id="hub_settings",
            data_schema=_build_schema(self._merged_config(), include_name=False),
        )

    async def async_step_add_reader(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Select an auto-detected RuneCast device to configure."""
        merged = self._merged_config()
        readers = self.config_entry.options.get(CONF_READERS) or {}
        detected = discover_rune_devices(
            self.hass,
            configured_readers=readers,
            hub_default_player=merged.get(CONF_DEFAULT_PLAYER),
        )
        if not detected:
            return self.async_abort(reason="no_detected_devices")

        if user_input is not None:
            chosen_id = user_input[CONF_READER_DEVICE]
            device = next((d for d in detected if d.device_id == chosen_id), None)
            if device is None:
                return self.async_abort(reason="no_detected_devices")
            self._selected_device = device
            return await self.async_step_configure_reader()

        options = [
            selector.SelectOptionDict(value=d.device_id, label=d.display_label)
            for d in detected
        ]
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
        return self.async_show_form(step_id="add_reader", data_schema=schema)

    async def async_step_configure_reader(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Configure room routing for the selected auto-detected RuneCast device."""
        device = self._selected_device
        if device is None:
            return self.async_abort(reason="no_detected_devices")

        if user_input is not None:
            return self._save_reader_config(device.device_id, user_input)

        merged = self._merged_config()
        readers = self.config_entry.options.get(CONF_READERS) or {}
        existing = readers.get(device.device_id) if isinstance(readers, dict) else {}
        if not isinstance(existing, dict):
            existing = {}

        default_player = (
            existing.get(CONF_READER_PLAYER)
            or device.suggested_player
            or merged.get(CONF_DEFAULT_PLAYER, "")
        )
        default_led = existing.get(CONF_READER_LED) or device.detected_led
        default_runebound = (
            bool(existing[CONF_READER_RUNEBOUND])
            if CONF_READER_RUNEBOUND in existing
            else bool(merged.get(CONF_RUNEBOUND_MODE, DEFAULT_RUNEBOUND_MODE))
        )
        default_volume = int(
            existing.get(CONF_READER_VOLUME, DEFAULT_READER_VOLUME) or 0
        )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_READER_PLAYER,
                    default=default_player,
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="media_player")
                ),
                vol.Optional(
                    CONF_READER_LED,
                    description={"suggested_value": default_led},
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="light")
                ),
                vol.Required(
                    CONF_READER_RUNEBOUND,
                    default=default_runebound,
                ): selector.BooleanSelector(),
                vol.Required(
                    CONF_READER_VOLUME,
                    default=default_volume,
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
        return self.async_show_form(
            step_id="configure_reader",
            data_schema=schema,
            description_placeholders={
                "device_name": device.name,
                "device_role": device.role_label,
                "area_name": device.area_name or "Unassigned",
            },
        )

    async def async_step_add_custom_reader(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Add or update room routing for any device (phones, custom readers, etc.)."""
        if user_input is not None:
            return self._save_reader_config(user_input[CONF_READER_DEVICE], user_input)

        merged = self._merged_config()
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
        return self.async_show_form(step_id="add_custom_reader", data_schema=schema)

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
