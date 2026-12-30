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
    CONF_ALLOWED_PLAYERS,
    CONF_APPLE_TV_REMOTE,
    CONF_DEBOUNCE_SECONDS,
    CONF_DEFAULT_PLAYER,
    CONF_ENTRY_TYPE,
    CONF_HUB_ENTRY_ID,
    CONF_LED_LIGHT,
    CONF_NAME,
    CONF_PLEX_FILMS_LIBRARY,
    CONF_PLEX_SCAN_BUTTON,
    CONF_PLEX_TV_LIBRARY,
    CONF_READER_AREA,
    CONF_READER_DEVICE,
    CONF_READER_LED,
    CONF_READER_NAME,
    CONF_READER_PLAYER,
    CONF_READER_ROLE,
    CONF_READER_ROLE_LABEL,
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
    ENTRY_TYPE_HUB,
    ENTRY_TYPE_READER,
)
from .discovery import (
    ROLE_RUNEBOX,
    ROLE_RUNEFORGE,
    ROLE_RUNETAP,
    DiscoveredRuneDevice,
    format_reader_title,
)
from .registry import discover_rune_devices, get_filtered_media_players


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
            CONF_ALLOWED_PLAYERS,
            description={"suggested_value": defaults.get(CONF_ALLOWED_PLAYERS, [])},
        )
    ] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="media_player", multiple=True)
    )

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

    def __init__(self) -> None:
        self._discovery_info: dict[str, Any] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial setup step."""
        if user_input is not None:
            title = user_input.get(CONF_NAME, DEFAULT_NAME).strip() or DEFAULT_NAME
            data = {**user_input, CONF_ENTRY_TYPE: ENTRY_TYPE_HUB}
            return self.async_create_entry(title=title, data=data)

        return self.async_show_form(
            step_id="user",
            data_schema=_build_schema({}, include_name=True),
        )

    async def async_step_zeroconf(
        self, discovery_info: ZeroconfServiceInfo
    ) -> FlowResult:
        """Handle Zeroconf discovery of a RuneCast ESPHome board."""
        if any(
            e.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB) == ENTRY_TYPE_HUB
            for e in self._async_current_entries()
        ):
            return self.async_abort(reason="already_configured")
        await self.async_set_unique_id("runecast_hub")
        self._abort_if_unique_id_configured()
        instance_name = discovery_info.name.split(".", 1)[0]
        self.context["title_placeholders"] = {"name": instance_name}
        return await self.async_step_user()

    async def async_step_integration_discovery(
        self, discovery_info: dict[str, Any]
    ) -> FlowResult:
        """Handle native discovery of an unconfigured RuneCast reader/writer."""
        device_id = str(discovery_info[CONF_READER_DEVICE])
        await self.async_set_unique_id(f"reader_{device_id}")
        self._abort_if_unique_id_configured()

        self._discovery_info = dict(discovery_info)
        name = str(discovery_info.get(CONF_READER_NAME, device_id))
        role_label = str(discovery_info.get(CONF_READER_ROLE_LABEL, "RuneBox"))
        title = format_reader_title(role_label, name)
        self.context["title_placeholders"] = {"name": title}
        return await self.async_step_integration_discovery_confirm()

    def _player_selector(self, include_entity_id: str | None = None) -> selector.EntitySelector:
        from . import get_hub_allowed_players

        filtered = get_filtered_media_players(
            self.hass,
            allowed_players=get_hub_allowed_players(self.hass),
            include_entity_id=include_entity_id,
        )
        if filtered:
            return selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain="media_player",
                    include_entities=[p["entity_id"] for p in filtered],
                )
            )
        return selector.EntitySelector(
            selector.EntitySelectorConfig(domain="media_player")
        )

    async def async_step_integration_discovery_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Confirm and route a newly discovered RuneCast reader/writer."""
        info = self._discovery_info
        device_id = str(info[CONF_READER_DEVICE])
        name = str(info.get(CONF_READER_NAME, device_id))
        role = str(info.get(CONF_READER_ROLE, "runebox"))
        role_label = str(info.get(CONF_READER_ROLE_LABEL, "RuneBox"))
        area_name = str(info.get(CONF_READER_AREA) or "Unassigned")

        if user_input is not None:
            entry_data: dict[str, Any] = {
                CONF_ENTRY_TYPE: ENTRY_TYPE_READER,
                CONF_HUB_ENTRY_ID: info.get(CONF_HUB_ENTRY_ID),
                CONF_READER_DEVICE: device_id,
                CONF_READER_NAME: name,
                CONF_READER_ROLE: role,
                CONF_READER_ROLE_LABEL: role_label,
                CONF_READER_AREA: area_name,
                CONF_READER_PLAYER: user_input[CONF_READER_PLAYER],
                CONF_READER_RUNEBOUND: bool(
                    user_input.get(CONF_READER_RUNEBOUND, DEFAULT_RUNEBOUND_MODE)
                ),
                CONF_READER_VOLUME: int(
                    user_input.get(CONF_READER_VOLUME, DEFAULT_READER_VOLUME) or 0
                ),
            }
            entry_data[CONF_READER_LED] = str(
                user_input.get(CONF_READER_LED) or ""
            ).strip()
            return self.async_create_entry(
                title=format_reader_title(role_label, name),
                data=entry_data,
            )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_READER_PLAYER,
                    default=info.get(CONF_READER_PLAYER, ""),
                ): self._player_selector(info.get(CONF_READER_PLAYER)),
                vol.Optional(
                    CONF_READER_LED,
                    description={"suggested_value": info.get(CONF_READER_LED) or None},
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="light")
                ),
                vol.Required(
                    CONF_READER_RUNEBOUND,
                    default=DEFAULT_RUNEBOUND_MODE,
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
        return self.async_show_form(
            step_id="integration_discovery_confirm",
            data_schema=schema,
            description_placeholders={
                "device_name": name,
                "device_role": role_label,
                "area_name": area_name,
            },
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler for a hub or Reader entry."""
        if config_entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_READER:
            return RuneCastReaderOptionsFlow()
        return RuneCastOptionsFlow()


class RuneCastReaderOptionsFlow(OptionsFlow):
    """Handle options for an individual RuneCast reader/writer entry."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Delegate to reader_options so options.step.init remains menu-only."""
        return await self.async_step_reader_options()

    async def async_step_reader_options(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Update routing options for this RuneCast reader/writer."""
        if user_input is not None:
            updated: dict[str, Any] = {
                CONF_READER_PLAYER: user_input[CONF_READER_PLAYER],
                CONF_READER_RUNEBOUND: bool(
                    user_input.get(CONF_READER_RUNEBOUND, DEFAULT_RUNEBOUND_MODE)
                ),
                CONF_READER_VOLUME: int(
                    user_input.get(CONF_READER_VOLUME, DEFAULT_READER_VOLUME) or 0
                ),
            }
            updated[CONF_READER_LED] = str(
                user_input.get(CONF_READER_LED) or ""
            ).strip()
            return self.async_create_entry(title="", data=updated)

        merged: dict[str, Any] = {**self.config_entry.data, **self.config_entry.options}
        from . import get_hub_allowed_players

        filtered = get_filtered_media_players(
            self.hass,
            allowed_players=get_hub_allowed_players(self.hass),
            include_entity_id=merged.get(CONF_READER_PLAYER),
        )
        player_sel = (
            selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain="media_player",
                    include_entities=[p["entity_id"] for p in filtered],
                )
            )
            if filtered
            else selector.EntitySelector(
                selector.EntitySelectorConfig(domain="media_player")
            )
        )
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_READER_PLAYER,
                    default=merged.get(CONF_READER_PLAYER, ""),
                ): player_sel,
                vol.Optional(
                    CONF_READER_LED,
                    description={"suggested_value": merged.get(CONF_READER_LED) or None},
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="light")
                ),
                vol.Required(
                    CONF_READER_RUNEBOUND,
                    default=bool(
                        merged.get(CONF_READER_RUNEBOUND, DEFAULT_RUNEBOUND_MODE)
                    ),
                ): selector.BooleanSelector(),
                vol.Required(
                    CONF_READER_VOLUME,
                    default=int(
                        merged.get(CONF_READER_VOLUME, DEFAULT_READER_VOLUME) or 0
                    ),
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
        return self.async_show_form(step_id="reader_options", data_schema=schema)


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
        reader_cfg[CONF_READER_LED] = str(
            user_input.get(CONF_READER_LED) or ""
        ).strip()

        readers[device_id] = reader_cfg
        updated[CONF_READERS] = readers
        return self.async_create_entry(title="", data=updated)

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Show the options menu for hub defaults and per-reader routing."""
        from . import get_all_configured_readers

        merged = self._merged_config()
        readers = self.config_entry.options.get(CONF_READERS) or {}
        detected = discover_rune_devices(
            self.hass,
            configured_readers=get_all_configured_readers(self.hass, self.config_entry),
            hub_default_player=merged.get(CONF_DEFAULT_PLAYER),
        )
        menu_options = ["hub_settings"]
        roles_present = {d.role for d in detected}
        if ROLE_RUNEBOX in roles_present:
            menu_options.append("route_runebox")
        if ROLE_RUNETAP in roles_present:
            menu_options.append("route_runetap")
        if ROLE_RUNEFORGE in roles_present:
            menu_options.append("route_runeforge")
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
            updated.setdefault(CONF_ALLOWED_PLAYERS, [])
            if CONF_READERS in self.config_entry.options:
                updated[CONF_READERS] = dict(self.config_entry.options[CONF_READERS])
            return self.async_create_entry(title="", data=updated)

        return self.async_show_form(
            step_id="hub_settings",
            data_schema=_build_schema(self._merged_config(), include_name=False),
        )

    async def _async_step_select_role(
        self,
        step_id: str,
        role: str,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Select an auto-detected RuneCast device filtered by hardware role."""
        from . import get_all_configured_readers

        merged = self._merged_config()
        detected = [
            d
            for d in discover_rune_devices(
                self.hass,
                configured_readers=get_all_configured_readers(
                    self.hass, self.config_entry
                ),
                hub_default_player=merged.get(CONF_DEFAULT_PLAYER),
            )
            if d.role == role
        ]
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
        return self.async_show_form(step_id=step_id, data_schema=schema)

    async def async_step_route_runebox(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Route a detected RuneBox."""
        return await self._async_step_select_role(
            "route_runebox", ROLE_RUNEBOX, user_input
        )

    async def async_step_route_runetap(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Route a detected RuneTap."""
        return await self._async_step_select_role(
            "route_runetap", ROLE_RUNETAP, user_input
        )

    async def async_step_route_runeforge(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Route a detected RuneForge."""
        return await self._async_step_select_role(
            "route_runeforge", ROLE_RUNEFORGE, user_input
        )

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
        filtered = get_filtered_media_players(
            self.hass,
            allowed_players=merged.get(CONF_ALLOWED_PLAYERS),
            include_entity_id=default_player,
        )
        player_sel = (
            selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain="media_player",
                    include_entities=[p["entity_id"] for p in filtered],
                )
            )
            if filtered
            else selector.EntitySelector(
                selector.EntitySelectorConfig(domain="media_player")
            )
        )
        default_led = (
            (existing.get(CONF_READER_LED) or None)
            if CONF_READER_LED in existing
            else device.detected_led
        )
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
                ): player_sel,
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
