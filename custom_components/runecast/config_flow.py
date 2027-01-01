"""Config flow for the RuneCast integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector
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
    CONF_REFUSE_MIFARE,
    CONF_PLEX_TV_LIBRARY,
    CONF_READER_AREA,
    CONF_READER_AUDIO_ENABLED,
    CONF_READER_CONTROLS_ENABLED,
    CONF_READER_DEVICE,
    CONF_READER_LED,
    CONF_READER_LED_EFFECT,
    CONF_READER_LED_FLASH_SECONDS,
    CONF_READER_LED_IDLE_ACTION,
    CONF_READER_LED_MODE,
    CONF_READER_NAME,
    CONF_READER_ON_TV_END,
    CONF_READER_ON_TV_PAUSE,
    CONF_READER_ON_VIDEO_END,
    CONF_READER_ON_VIDEO_PAUSE,
    CONF_READER_PLAYER,
    CONF_READER_PLEX_FILMS_LIBRARY,
    CONF_READER_PLEX_TV_LIBRARY,
    CONF_READER_PRE_AUDIO_ACTION,
    CONF_READER_PRE_TV_ACTION,
    CONF_READER_PRE_VIDEO_ACTION,
    CONF_READER_ROLE,
    CONF_READER_ROLE_LABEL,
    CONF_READER_RUNEBOUND,
    CONF_READER_SCENES_ENABLED,
    CONF_READER_TESTING_MODE,
    CONF_READER_TV_POWER,
    CONF_READER_VIDEO_ENABLED,
    CONF_READER_VIDEO_END_TIMEOUT,
    CONF_READER_VIDEO_PLAYER,
    CONF_READER_VOLUME,
    CONF_READERS,
    CONF_SCREENS,
    CONF_SPEAKERS,
    CONF_RUNEBOUND_MODE,
    DEFAULT_DEBOUNCE_SECONDS,
    DEFAULT_LED_FLASH_SECONDS,
    DEFAULT_LED_IDLE_ACTION,
    DEFAULT_LED_MODE,
    DEFAULT_NAME,
    DEFAULT_PLEX_FILMS_LIBRARY,
    DEFAULT_PLEX_TV_LIBRARY,
    DEFAULT_READER_VOLUME,
    DEFAULT_RUNEBOUND_MODE,
    DEFAULT_VIDEO_END_TIMEOUT,
    DOMAIN,
    ENTRY_TYPE_HUB,
    ENTRY_TYPE_READER,
)
from .discovery import format_reader_title
from .registry import get_filtered_media_players
from .routing import normalize_quiet_and_preset_settings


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
            description={"suggested_value": defaults.get(CONF_LED_LIGHT) or None},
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
            description={"suggested_value": defaults.get(CONF_APPLE_TV_REMOTE) or None},
        )
    ] = selector.EntitySelector(selector.EntitySelectorConfig(domain="remote"))

    fields[
        vol.Optional(
            CONF_PLEX_SCAN_BUTTON,
            description={"suggested_value": defaults.get(CONF_PLEX_SCAN_BUTTON) or None},
        )
    ] = selector.EntitySelector(selector.EntitySelectorConfig(domain="button"))

    return vol.Schema(fields)


def _build_reader_schema(
    player_selector: selector.EntitySelector,
    defaults: dict[str, Any],
    *,
    led_suggested: str | None,
) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_READER_PLAYER,
                default=defaults.get(CONF_READER_PLAYER, ""),
            ): player_selector,
            vol.Optional(
                CONF_READER_LED,
                description={"suggested_value": led_suggested or None},
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="light")),
            vol.Optional(
                CONF_READER_VIDEO_PLAYER,
                description={"suggested_value": defaults.get(CONF_READER_VIDEO_PLAYER) or None},
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="media_player")),
            vol.Optional(
                CONF_READER_PRE_VIDEO_ACTION,
                description={"suggested_value": defaults.get(CONF_READER_PRE_VIDEO_ACTION) or None},
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain=["script", "scene"])),
            vol.Required(
                CONF_READER_RUNEBOUND,
                default=bool(defaults.get(CONF_READER_RUNEBOUND, DEFAULT_RUNEBOUND_MODE)),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_READER_VOLUME,
                default=int(defaults.get(CONF_READER_VOLUME, DEFAULT_READER_VOLUME) or 0),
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


def _make_player_selector(hass: Any, include_entity_id: str | None = None) -> selector.EntitySelector:
    from . import get_hub_allowed_players

    filtered = get_filtered_media_players(
        hass,
        allowed_players=get_hub_allowed_players(hass),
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


def _normalize_reader_options(
    user_input: dict[str, Any],
    existing: dict[str, Any] | None = None,
) -> dict[str, Any]:
    base = existing or {}
    return {
        CONF_READER_PLAYER: str(user_input[CONF_READER_PLAYER]),
        CONF_READER_LED: str(user_input.get(CONF_READER_LED) or "").strip(),
        CONF_READER_LED_MODE: str(base.get(CONF_READER_LED_MODE) or DEFAULT_LED_MODE).strip(),
        CONF_READER_LED_FLASH_SECONDS: int(
            base.get(CONF_READER_LED_FLASH_SECONDS, DEFAULT_LED_FLASH_SECONDS)
            if base.get(CONF_READER_LED_FLASH_SECONDS) is not None
            else DEFAULT_LED_FLASH_SECONDS
        ),
        CONF_READER_LED_EFFECT: str(base.get(CONF_READER_LED_EFFECT) or "").strip(),
        CONF_READER_LED_IDLE_ACTION: str(
            base.get(CONF_READER_LED_IDLE_ACTION) or DEFAULT_LED_IDLE_ACTION
        ).strip(),
        CONF_READER_VIDEO_PLAYER: str(user_input.get(CONF_READER_VIDEO_PLAYER) or "").strip(),
        CONF_READER_TV_POWER: str(base.get(CONF_READER_TV_POWER) or "").strip(),
        CONF_READER_PRE_VIDEO_ACTION: str(user_input.get(CONF_READER_PRE_VIDEO_ACTION) or "").strip(),
        CONF_READER_PRE_TV_ACTION: str(base.get(CONF_READER_PRE_TV_ACTION) or "").strip(),
        CONF_READER_ON_VIDEO_PAUSE: str(base.get(CONF_READER_ON_VIDEO_PAUSE) or "").strip(),
        CONF_READER_ON_VIDEO_END: str(base.get(CONF_READER_ON_VIDEO_END) or "").strip(),
        CONF_READER_VIDEO_END_TIMEOUT: int(
            base.get(CONF_READER_VIDEO_END_TIMEOUT, DEFAULT_VIDEO_END_TIMEOUT)
            if base.get(CONF_READER_VIDEO_END_TIMEOUT) is not None
            else DEFAULT_VIDEO_END_TIMEOUT
        ),
        CONF_READER_RUNEBOUND: bool(
            user_input.get(CONF_READER_RUNEBOUND, DEFAULT_RUNEBOUND_MODE)
        ),
        CONF_READER_VOLUME: int(
            user_input.get(CONF_READER_VOLUME, DEFAULT_READER_VOLUME) or 0
        ),
        CONF_READER_AUDIO_ENABLED: bool(base.get(CONF_READER_AUDIO_ENABLED, True)),
        CONF_READER_VIDEO_ENABLED: bool(base.get(CONF_READER_VIDEO_ENABLED, True)),
        CONF_READER_CONTROLS_ENABLED: bool(base.get(CONF_READER_CONTROLS_ENABLED, True)),
        CONF_READER_SCENES_ENABLED: bool(base.get(CONF_READER_SCENES_ENABLED, True)),
        CONF_READER_PRE_AUDIO_ACTION: str(base.get(CONF_READER_PRE_AUDIO_ACTION) or "").strip(),
        CONF_READER_PLEX_FILMS_LIBRARY: str(base.get(CONF_READER_PLEX_FILMS_LIBRARY) or "").strip(),
        CONF_READER_PLEX_TV_LIBRARY: str(base.get(CONF_READER_PLEX_TV_LIBRARY) or "").strip(),
        CONF_READER_TESTING_MODE: bool(base.get(CONF_READER_TESTING_MODE, False)),
        CONF_READER_ON_TV_PAUSE: str(base.get(CONF_READER_ON_TV_PAUSE) or "").strip(),
        CONF_READER_ON_TV_END: str(base.get(CONF_READER_ON_TV_END) or "").strip(),
        **normalize_quiet_and_preset_settings(base),
    }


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

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle native HA Reconfigure for either a Hub or a Reader entry."""
        entry = self._get_reconfigure_entry()
        if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_READER:
            return await self.async_step_reconfigure_reader(user_input)
        return await self.async_step_reconfigure_hub(user_input)

    async def async_step_reconfigure_hub(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Reconfigure hub-level defaults."""
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            updated: dict[str, Any] = dict(user_input)
            updated.setdefault(CONF_ALLOWED_PLAYERS, [])
            for key in (CONF_READERS, CONF_SPEAKERS, CONF_SCREENS, CONF_REFUSE_MIFARE):
                if key in entry.options:
                    updated[key] = entry.options[key]
            return self.async_update_reload_and_abort(entry, options=updated)

        merged: dict[str, Any] = {**entry.data, **entry.options}
        return self.async_show_form(
            step_id="reconfigure_hub",
            data_schema=_build_schema(merged, include_name=False),
        )

    async def async_step_reconfigure_reader(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Reconfigure routing for an individual RuneCast reader/writer."""
        from . import _prune_hub_reader_override

        entry = self._get_reconfigure_entry()
        merged: dict[str, Any] = {**entry.data, **entry.options}
        if user_input is not None:
            updated = _normalize_reader_options(user_input, existing=merged)
            device_id = entry.data.get(CONF_READER_DEVICE)
            if device_id:
                _prune_hub_reader_override(self.hass, str(device_id))
            return self.async_update_reload_and_abort(entry, options=updated)

        player_sel = _make_player_selector(self.hass, merged.get(CONF_READER_PLAYER))
        return self.async_show_form(
            step_id="reconfigure_reader",
            data_schema=_build_reader_schema(
                player_sel,
                merged,
                led_suggested=merged.get(CONF_READER_LED) or None,
            ),
            description_placeholders={
                "device_name": str(entry.data.get(CONF_READER_NAME, entry.title)),
                "device_role": str(entry.data.get(CONF_READER_ROLE_LABEL, "RuneBox")),
            },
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
            opts = _normalize_reader_options(user_input)
            entry_data: dict[str, Any] = {
                CONF_ENTRY_TYPE: ENTRY_TYPE_READER,
                CONF_HUB_ENTRY_ID: info.get(CONF_HUB_ENTRY_ID),
                CONF_READER_DEVICE: device_id,
                CONF_READER_NAME: name,
                CONF_READER_ROLE: role,
                CONF_READER_ROLE_LABEL: role_label,
                CONF_READER_AREA: area_name,
                **opts,
            }
            return self.async_create_entry(
                title=format_reader_title(role_label, name),
                data=entry_data,
            )

        player_sel = _make_player_selector(self.hass, info.get(CONF_READER_PLAYER))
        schema = _build_reader_schema(
            player_sel,
            {
                CONF_READER_PLAYER: info.get(CONF_READER_PLAYER, ""),
                CONF_READER_RUNEBOUND: DEFAULT_RUNEBOUND_MODE,
                CONF_READER_VOLUME: DEFAULT_READER_VOLUME,
            },
            led_suggested=info.get(CONF_READER_LED) or None,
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
        """Delegate to reader_options."""
        return await self.async_step_reader_options(user_input)

    async def async_step_reader_options(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Update routing options for this RuneCast reader/writer."""
        from . import _prune_hub_reader_override

        merged: dict[str, Any] = {**self.config_entry.data, **self.config_entry.options}
        if user_input is not None:
            updated = _normalize_reader_options(user_input, existing=merged)
            device_id = self.config_entry.data.get(CONF_READER_DEVICE)
            if device_id:
                _prune_hub_reader_override(self.hass, str(device_id))
            return self.async_create_entry(title="", data=updated)

        player_sel = _make_player_selector(self.hass, merged.get(CONF_READER_PLAYER))
        return self.async_show_form(
            step_id="reader_options",
            data_schema=_build_reader_schema(
                player_sel,
                merged,
                led_suggested=merged.get(CONF_READER_LED) or None,
            ),
        )


class RuneCastOptionsFlow(OptionsFlow):
    """Handle RuneCast hub-level defaults (per-device routing lives in the panel)."""

    def _merged_config(self) -> dict[str, Any]:
        return {**self.config_entry.data, **self.config_entry.options}

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Edit hub-level defaults directly without duplicate reader submenus."""
        if user_input is not None:
            updated: dict[str, Any] = dict(user_input)
            updated.setdefault(CONF_ALLOWED_PLAYERS, [])
            for key in (CONF_READERS, CONF_SPEAKERS, CONF_SCREENS, CONF_REFUSE_MIFARE):
                if key in self.config_entry.options:
                    updated[key] = self.config_entry.options[key]
            return self.async_create_entry(title="", data=updated)

        return self.async_show_form(
            step_id="init",
            data_schema=_build_schema(self._merged_config(), include_name=False),
        )
