"""Pure-Python per-reader routing resolution for RuneCast.

Kept free of Home Assistant runtime imports so unit tests can run cleanly
in any standard Python environment.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
import re
from typing import Any

from .const import (
    CONF_DEFAULT_PLAYER,
    CONF_LED_LIGHT,
    CONF_READER_AUDIO_ENABLED,
    CONF_READER_CONTROLS_ENABLED,
    CONF_READER_LED,
    CONF_READER_LED_EFFECT,
    CONF_READER_LED_FLASH_SECONDS,
    CONF_READER_LED_IDLE_ACTION,
    CONF_READER_LED_MODE,
    CONF_READER_LED_PRESETS,
    CONF_READER_QUIET_AUTO_SLEEP,
    CONF_READER_QUIET_ENABLED,
    CONF_READER_QUIET_END,
    CONF_READER_QUIET_MAX_VOLUME,
    CONF_READER_QUIET_START,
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
    CONF_READER_RUNEBOUND,
    CONF_READER_SCENES_ENABLED,
    CONF_READER_TESTING_MODE,
    CONF_READER_TV_POWER,
    CONF_READER_VIDEO_ENABLED,
    CONF_READER_VIDEO_END_TIMEOUT,
    CONF_READER_VIDEO_PLAYER,
    CONF_READER_VOLUME,
    CONF_READERS,
    CONF_RUNEBOUND_MODE,
    DEFAULT_LED_FLASH_SECONDS,
    DEFAULT_LED_IDLE_ACTION,
    DEFAULT_LED_MODE,
    DEFAULT_QUIET_AUTO_SLEEP,
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_MAX_VOLUME,
    DEFAULT_QUIET_START,
    DEFAULT_READER_VOLUME,
    DEFAULT_RUNEBOUND_MODE,
    DEFAULT_VIDEO_END_TIMEOUT,
    LED_IDLE_DIM_AMBER,
    LED_IDLE_KEEP,
    LED_IDLE_OFF,
    LED_MODE_FLASH_RESTORE,
    LED_MODE_PERSISTENT,
)

from .ndef import parse_plex_media_spec

_EMPTY_SENTINELS: frozenset[str] = frozenset({"", "unknown", "unavailable", "none"})


_VIDEO_TYPES: frozenset[str] = frozenset(
    {"plex_film", "plex_show", "plex_shuffle", "plex_season", "plex_episode"}
)


def shard_group_for_type(shard_type: str) -> str:
    """Map a shard type to its settings group."""
    stype = str(shard_type or "").strip().lower()
    if stype in _VIDEO_TYPES:
        return "video"
    if stype == "cmd":
        return "controls"
    if stype in {"scene", "script"}:
        return "scenes"
    return "audio"


def _coerce_timeout(value: Any, default: int = DEFAULT_VIDEO_END_TIMEOUT) -> int:
    if value is None or isinstance(value, bool):
        return default
    try:
        num = int(float(value))
    except (TypeError, ValueError):
        return default
    if num < 0:
        return 0
    if num > 180:
        return 180
    return num


_RGB_COLOR_MODES: frozenset[str] = frozenset({"rgb", "rgbw", "rgbww", "hs", "xy"})
_VALID_LED_MODES: frozenset[str] = frozenset({LED_MODE_PERSISTENT, LED_MODE_FLASH_RESTORE})
_VALID_IDLE_ACTIONS: frozenset[str] = frozenset({LED_IDLE_OFF, LED_IDLE_DIM_AMBER, LED_IDLE_KEEP})


def _coerce_flash_seconds(value: Any, default: int = DEFAULT_LED_FLASH_SECONDS) -> int:
    if value is None or isinstance(value, bool):
        return default
    try:
        num = int(float(value))
    except (TypeError, ValueError):
        return default
    if num < 1:
        return 1
    if num > 15:
        return 15
    return num


def light_supports_rgb(supported_color_modes: Any) -> bool:
    """Return True if a light reports any colour mode supporting RGB feedback."""
    if not supported_color_modes:
        return False
    try:
        modes = {str(m).strip().lower() for m in supported_color_modes}
    except TypeError:
        return False
    return bool(modes & _RGB_COLOR_MODES)


def build_light_turn_on_data(
    entity_id: str,
    rgb: tuple[int, int, int],
    *,
    supported_color_modes: Any = None,
    effect: str | None = None,
    effect_list: Any = None,
    brightness_pct: int | None = None,
) -> dict[str, Any]:
    """Build a safe ``light.turn_on`` payload respecting light capabilities."""
    data: dict[str, Any] = {"entity_id": entity_id}
    if supported_color_modes is None or light_supports_rgb(supported_color_modes):
        data["rgb_color"] = list(rgb)
    if brightness_pct is not None:
        only_onoff = False
        if supported_color_modes is not None:
            try:
                modes = {str(m).strip().lower() for m in supported_color_modes}
                only_onoff = modes == {"onoff"}
            except TypeError:
                only_onoff = False
        if not only_onoff:
            data["brightness_pct"] = max(1, min(100, int(brightness_pct)))
    clean_effect = _clean_str(effect)
    if clean_effect and (effect_list is None or clean_effect in effect_list):
        data["effect"] = clean_effect
    return data


def build_light_restore_call(
    entity_id: str, snapshot: dict[str, Any]
) -> tuple[str, dict[str, Any]]:
    """Build ``(service, service_data)`` to restore a light's pre-flash state."""
    if snapshot.get("state") != "on":
        return ("turn_off", {"entity_id": entity_id})

    data: dict[str, Any] = {"entity_id": entity_id}
    brightness = snapshot.get("brightness")
    if isinstance(brightness, (int, float)) and not isinstance(brightness, bool):
        data["brightness"] = int(brightness)

    color_mode = str(snapshot.get("color_mode") or "").strip().lower()
    if color_mode == "white" and "brightness" in data:
        data["white"] = data.pop("brightness")
    elif color_mode == "rgbw" and snapshot.get("rgbw_color"):
        data["rgbw_color"] = list(snapshot["rgbw_color"])
    elif color_mode == "rgbww" and snapshot.get("rgbww_color"):
        data["rgbww_color"] = list(snapshot["rgbww_color"])
    elif color_mode in {"rgb", "rgbw", "rgbww"} and snapshot.get("rgb_color"):
        data["rgb_color"] = list(snapshot["rgb_color"])
    elif color_mode == "hs" and snapshot.get("hs_color"):
        data["hs_color"] = list(snapshot["hs_color"])
    elif color_mode == "xy" and snapshot.get("xy_color"):
        data["xy_color"] = list(snapshot["xy_color"])
    elif color_mode == "color_temp" and snapshot.get("color_temp_kelvin"):
        data["color_temp_kelvin"] = int(snapshot["color_temp_kelvin"])
    elif snapshot.get("rgb_color"):
        data["rgb_color"] = list(snapshot["rgb_color"])
    elif snapshot.get("color_temp_kelvin"):
        data["color_temp_kelvin"] = int(snapshot["color_temp_kelvin"])

    effect = snapshot.get("effect")
    if isinstance(effect, str) and effect.strip():
        data["effect"] = effect.strip()

    return ("turn_on", data)


VALID_ACTION_VERBS: frozenset[str] = frozenset({"on", "off", "toggle"})
_STATEFUL_ACTION_DOMAINS: frozenset[str] = frozenset(
    {"input_boolean", "switch", "light", "media_player"}
)


def parse_action_spec(
    raw: str | None, *, default_verb: str = "on"
) -> tuple[str, str] | None:
    """Parse ``<entity_id>`` or ``<entity_id>:<verb>`` into ``(entity_id, verb)``."""
    clean = _clean_str(raw)
    if not clean or "." not in clean:
        return None
    verb = default_verb if default_verb in VALID_ACTION_VERBS else "on"
    entity_id = clean
    if ":" in clean:
        head, tail = clean.rsplit(":", 1)
        candidate = tail.strip().lower()
        if candidate in VALID_ACTION_VERBS and "." in head.strip():
            entity_id = head.strip()
            verb = candidate
    domain = entity_id.split(".", 1)[0].lower()
    if domain in {"script", "scene"}:
        verb = "on"
    return (entity_id, verb)


def resolve_action_call(
    action_spec: str | None,
    *,
    default_verb: str = "on",
    force_turn_off: bool = False,
) -> tuple[str, str, str] | None:
    """Return ``(domain, service, entity_id)`` for a stateful or scene/script action."""
    parsed = parse_action_spec(action_spec, default_verb=default_verb)
    if parsed is None:
        return None
    entity_id, verb = parsed
    domain = entity_id.split(".", 1)[0].lower()
    if domain in _STATEFUL_ACTION_DOMAINS:
        if force_turn_off:
            return (domain, "turn_off", entity_id)
        svc = "turn_on" if verb == "on" else ("turn_off" if verb == "off" else "toggle")
        return (domain, svc, entity_id)
    if domain in {"script", "scene"}:
        return None if force_turn_off else (domain, "turn_on", entity_id)
    return None


def format_action_label(
    action_spec: str | None, *, default_verb: str = "on"
) -> str:
    """Return a concise human-readable label including the chosen verb."""
    parsed = parse_action_spec(action_spec, default_verb=default_verb)
    if parsed is None:
        return ""
    entity_id, verb = parsed
    domain = entity_id.split(".", 1)[0].lower()
    if domain in _STATEFUL_ACTION_DOMAINS:
        prefix = "turn on" if verb == "on" else ("turn off" if verb == "off" else "toggle")
        return f"{prefix} {entity_id}"
    return f"activate {entity_id}"


def action_service_for_entity(
    entity_id: str | None, *, turn_off: bool = False
) -> tuple[str, str] | None:
    """Return ``(domain, service)`` to activate or turn off an entity action."""
    resolved = resolve_action_call(entity_id, default_verb="on", force_turn_off=turn_off)
    if resolved is None:
        return None
    return (resolved[0], resolved[1])


def is_toggle_entity(entity_id: str | None) -> bool:
    """Return True for stateful toggle entities that auto-turn-off on session end."""
    parsed = parse_action_spec(entity_id)
    if parsed is None:
        return False
    return parsed[0].split(".", 1)[0].lower() in {"input_boolean", "switch"}


@dataclass(frozen=True)
class ReaderRoute:
    """Resolved routing defaults for a single NFC reader device."""

    target_player: str | None = None
    led_light: str | None = None
    led_mode: str = DEFAULT_LED_MODE
    led_flash_seconds: int = DEFAULT_LED_FLASH_SECONDS
    led_effect: str | None = None
    led_idle_action: str = DEFAULT_LED_IDLE_ACTION
    runebound_mode: bool = DEFAULT_RUNEBOUND_MODE
    default_volume: int = DEFAULT_READER_VOLUME
    video_player: str | None = None
    tv_power_entity: str | None = None
    pre_video_action: str | None = None
    pre_tv_action: str | None = None
    on_video_pause_action: str | None = None
    on_video_end_action: str | None = None
    on_tv_pause_action: str | None = None
    on_tv_end_action: str | None = None
    video_end_timeout: int = DEFAULT_VIDEO_END_TIMEOUT
    audio_enabled: bool = True
    video_enabled: bool = True
    controls_enabled: bool = True
    scenes_enabled: bool = True
    pre_audio_action: str | None = None
    plex_films_library: str | None = None
    plex_tv_library: str | None = None
    testing_mode: bool = False
    led_presets: dict[str, str] = field(default_factory=dict)
    quiet_enabled: bool = False
    quiet_start: str = DEFAULT_QUIET_START
    quiet_end: str = DEFAULT_QUIET_END
    quiet_max_volume: int = DEFAULT_QUIET_MAX_VOLUME
    quiet_auto_sleep: int = DEFAULT_QUIET_AUTO_SLEEP


def _clean_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if text.lower() in _EMPTY_SENTINELS:
        return None
    return text


def _coerce_volume(value: Any) -> int:
    if value is None or isinstance(value, bool):
        return 0
    try:
        num = int(float(value))
    except (TypeError, ValueError):
        return 0
    if num < 0:
        return 0
    if num > 100:
        return 100
    return num


_HHMM_RE = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)(?::[0-5]\d)?$")
_LED_PRESET_CATEGORIES: tuple[str, ...] = (
    "music",
    "audiobook",
    "podcast",
    "film",
    "tv",
    "controls",
    "scene",
)


def parse_hhmm(value: Any) -> int | None:
    """Return minutes after midnight for ``HH:MM`` (seconds ignored), else None."""
    match = _HHMM_RE.match(str(value or "").strip())
    return int(match.group(1)) * 60 + int(match.group(2)) if match else None


def _clean_hhmm(value: Any, default: str) -> str:
    minutes = parse_hhmm(value)
    return default if minutes is None else f"{minutes // 60:02d}:{minutes % 60:02d}"


def _bounded_int(value: Any, low: int, high: int, default: int) -> int:
    if value is None or isinstance(value, bool):
        return default
    try:
        return max(low, min(high, int(float(value))))
    except (TypeError, ValueError, OverflowError):
        return default


def normalize_quiet_and_preset_settings(raw: Any) -> dict[str, Any]:
    """Return clean Quiet Hours and WLED preset settings for a reader."""
    cfg = raw if isinstance(raw, Mapping) else {}
    raw_presets = cfg.get(CONF_READER_LED_PRESETS)
    presets = raw_presets if isinstance(raw_presets, Mapping) else {}
    return {
        CONF_READER_LED_PRESETS: {
            cat: name
            for cat in _LED_PRESET_CATEGORIES
            if (name := _clean_str(presets.get(cat)))
        },
        CONF_READER_QUIET_ENABLED: bool(cfg.get(CONF_READER_QUIET_ENABLED, False)),
        CONF_READER_QUIET_START: _clean_hhmm(
            cfg.get(CONF_READER_QUIET_START), DEFAULT_QUIET_START
        ),
        CONF_READER_QUIET_END: _clean_hhmm(
            cfg.get(CONF_READER_QUIET_END), DEFAULT_QUIET_END
        ),
        CONF_READER_QUIET_MAX_VOLUME: _bounded_int(
            cfg.get(CONF_READER_QUIET_MAX_VOLUME), 1, 100, DEFAULT_QUIET_MAX_VOLUME
        ),
        CONF_READER_QUIET_AUTO_SLEEP: _bounded_int(
            cfg.get(CONF_READER_QUIET_AUTO_SLEEP), 0, 120, DEFAULT_QUIET_AUTO_SLEEP
        ),
    }


def is_quiet_time(route: ReaderRoute | None, minutes_now: int) -> bool:
    """Return True if Quiet Hours apply now. The window may cross midnight."""
    if route is None or not route.quiet_enabled:
        return False
    start = parse_hhmm(route.quiet_start)
    end = parse_hhmm(route.quiet_end)
    if start is None or end is None or start == end:
        return False
    if start < end:
        return start <= minutes_now < end
    return minutes_now >= start or minutes_now < end


def clamp_quiet_volume(volume: int, cap: int, current_level: Any = None) -> int:
    """Limit a volume to the quiet cap. 0 means the volume can be left alone.

    When a card sets no volume, the player is turned down only if it is louder
    than the cap, or if its current level is unknown.
    """
    if volume > 0:
        return min(volume, cap)
    if isinstance(current_level, (int, float)) and not isinstance(current_level, bool):
        return cap if round(current_level * 100) > cap else 0
    return cap


def resolve_reader_route(
    hub_config: dict[str, Any],
    device_id: str | None,
    sibling_speaker: str | None = None,
    sibling_led: str | None = None,
    sibling_runebound: bool | None = None,
    sibling_volume: int | None = None,
) -> ReaderRoute:
    """Resolve effective routing settings for a reader device.

    Priority order (highest to lowest):
    - target_player:  UI reader override -> sibling select -> hub default
    - led_light:      UI reader override -> sibling light  -> hub default
    - runebound_mode: UI reader override -> sibling switch -> hub default (False)
    - default_volume: UI reader override (>0) -> sibling number (>0) -> 0
    """
    readers_map = hub_config.get(CONF_READERS)
    reader_cfg: dict[str, Any] = {}
    if device_id and isinstance(readers_map, dict):
        raw_cfg = readers_map.get(device_id)
        if isinstance(raw_cfg, dict):
            reader_cfg = raw_cfg

    target_player = (
        _clean_str(reader_cfg.get(CONF_READER_PLAYER))
        or _clean_str(sibling_speaker)
        or _clean_str(hub_config.get(CONF_DEFAULT_PLAYER))
    )

    if CONF_READER_LED in reader_cfg and reader_cfg[CONF_READER_LED] == "":
        led_light = None
    else:
        led_light = (
            _clean_str(reader_cfg.get(CONF_READER_LED))
            or _clean_str(sibling_led)
            or _clean_str(hub_config.get(CONF_LED_LIGHT))
        )

    if CONF_READER_RUNEBOUND in reader_cfg and reader_cfg[CONF_READER_RUNEBOUND] is not None:
        runebound_mode = bool(reader_cfg[CONF_READER_RUNEBOUND])
    elif sibling_runebound is not None:
        runebound_mode = bool(sibling_runebound)
    else:
        runebound_mode = bool(hub_config.get(CONF_RUNEBOUND_MODE, DEFAULT_RUNEBOUND_MODE))

    reader_vol = _coerce_volume(reader_cfg.get(CONF_READER_VOLUME))
    sib_vol = _coerce_volume(sibling_volume)
    if reader_vol > 0:
        default_volume = reader_vol
    elif sib_vol > 0:
        default_volume = sib_vol
    else:
        default_volume = DEFAULT_READER_VOLUME

    video_player = _clean_str(reader_cfg.get(CONF_READER_VIDEO_PLAYER))
    raw_led_mode = str(reader_cfg.get(CONF_READER_LED_MODE) or "").strip().lower()
    led_mode = raw_led_mode if raw_led_mode in _VALID_LED_MODES else DEFAULT_LED_MODE
    led_flash_seconds = _coerce_flash_seconds(reader_cfg.get(CONF_READER_LED_FLASH_SECONDS))
    led_effect = _clean_str(reader_cfg.get(CONF_READER_LED_EFFECT))
    raw_idle = str(reader_cfg.get(CONF_READER_LED_IDLE_ACTION) or "").strip().lower()
    led_idle_action = raw_idle if raw_idle in _VALID_IDLE_ACTIONS else DEFAULT_LED_IDLE_ACTION
    tv_power_entity = _clean_str(reader_cfg.get(CONF_READER_TV_POWER))
    pre_video_action = _clean_str(reader_cfg.get(CONF_READER_PRE_VIDEO_ACTION))
    pre_tv_action = _clean_str(reader_cfg.get(CONF_READER_PRE_TV_ACTION))
    on_video_pause_action = _clean_str(reader_cfg.get(CONF_READER_ON_VIDEO_PAUSE))
    on_video_end_action = _clean_str(reader_cfg.get(CONF_READER_ON_VIDEO_END))
    on_tv_pause_action = _clean_str(reader_cfg.get(CONF_READER_ON_TV_PAUSE))
    on_tv_end_action = _clean_str(reader_cfg.get(CONF_READER_ON_TV_END))
    video_end_timeout = _coerce_timeout(reader_cfg.get(CONF_READER_VIDEO_END_TIMEOUT))
    pre_audio_action = _clean_str(reader_cfg.get(CONF_READER_PRE_AUDIO_ACTION))
    plex_films_library = _clean_str(reader_cfg.get(CONF_READER_PLEX_FILMS_LIBRARY))
    plex_tv_library = _clean_str(reader_cfg.get(CONF_READER_PLEX_TV_LIBRARY))

    extra = normalize_quiet_and_preset_settings(reader_cfg)

    def _flag(key: str, default: bool) -> bool:
        val = reader_cfg.get(key)
        return default if val is None else bool(val)

    return ReaderRoute(
        target_player=target_player,
        led_light=led_light,
        led_mode=led_mode,
        led_flash_seconds=led_flash_seconds,
        led_effect=led_effect,
        led_idle_action=led_idle_action,
        runebound_mode=runebound_mode,
        default_volume=default_volume,
        video_player=video_player,
        tv_power_entity=tv_power_entity,
        pre_video_action=pre_video_action,
        pre_tv_action=pre_tv_action,
        on_video_pause_action=on_video_pause_action,
        on_video_end_action=on_video_end_action,
        on_tv_pause_action=on_tv_pause_action,
        on_tv_end_action=on_tv_end_action,
        video_end_timeout=video_end_timeout,
        audio_enabled=_flag(CONF_READER_AUDIO_ENABLED, True),
        video_enabled=_flag(CONF_READER_VIDEO_ENABLED, True),
        controls_enabled=_flag(CONF_READER_CONTROLS_ENABLED, True),
        scenes_enabled=_flag(CONF_READER_SCENES_ENABLED, True),
        pre_audio_action=pre_audio_action,
        plex_films_library=plex_films_library,
        plex_tv_library=plex_tv_library,
        testing_mode=_flag(CONF_READER_TESTING_MODE, False),
        led_presets=extra[CONF_READER_LED_PRESETS],
        quiet_enabled=extra[CONF_READER_QUIET_ENABLED],
        quiet_start=extra[CONF_READER_QUIET_START],
        quiet_end=extra[CONF_READER_QUIET_END],
        quiet_max_volume=extra[CONF_READER_QUIET_MAX_VOLUME],
        quiet_auto_sleep=extra[CONF_READER_QUIET_AUTO_SLEEP],
    )


def is_shard_allowed(route: ReaderRoute, shard_type: str) -> bool:
    """Return True if the shard's group is enabled on this reader route."""
    group = shard_group_for_type(shard_type)
    if group == "video":
        return route.video_enabled
    if group == "controls":
        return route.controls_enabled
    if group == "scenes":
        return route.scenes_enabled
    return route.audio_enabled


def describe_dry_run_action(
    shard_type: str,
    media: str,
    route: ReaderRoute,
    *,
    resolved_player: str | None = None,
    volume: int = 0,
    sleep_minutes: int = 0,
    films_library: str = "Films",
    tv_library: str = "TV programmes",
    quiet: bool = False,
) -> str:
    """Build a human-readable dry-run description for Testing Mode."""
    group = shard_group_for_type(shard_type)
    if not is_shard_allowed(route, shard_type):
        return f"Blocked: {group} shards are disabled on this device ({shard_type}: {media})"

    led_note = ""
    if route.led_light:
        fx = f" ({route.led_effect})" if route.led_effect else ""
        if route.led_mode == LED_MODE_FLASH_RESTORE:
            led_note = f" [flash {route.led_light}{fx} for {route.led_flash_seconds}s & restore]"
        else:
            led_note = f" [light {route.led_light}{fx}]"

    if shard_type == "scene":
        return f"Would activate scene {media}{led_note}"
    if shard_type == "script":
        return f"Would run script {media}{led_note}"

    player_text = resolved_player or "unassigned player"
    extras = ""
    if volume > 0:
        extras += f" · Vol {volume}%"
    if sleep_minutes > 0:
        extras += f" · Sleep {sleep_minutes}m"
    if quiet:
        extras += f" · Quiet Hours (max {route.quiet_max_volume}%)"

    if shard_type == "cmd":
        return f"Would run control '{media}' on {player_text}{extras}{led_note}"

    if group == "video":
        default_lib = (
            route.plex_films_library or films_library
            if shard_type == "plex_film"
            else route.plex_tv_library or tv_library
        )
        lib, title, season_num, episode_num = parse_plex_media_spec(media, default_lib)
        is_film = shard_type == "plex_film"
        mode_action = route.pre_video_action if is_film else route.pre_tv_action
        pause_action = route.on_video_pause_action if is_film else route.on_tv_pause_action
        end_action = route.on_video_end_action if is_film else route.on_tv_end_action
        parsed_mode = parse_action_spec(mode_action, default_verb="on")
        prep: list[str] = []
        if route.tv_power_entity:
            prep.append(f"power on {route.tv_power_entity}")
        if mode_action:
            prep.append(format_action_label(mode_action, default_verb="on"))
        prefix = f"Would {' + '.join(prep)} -> " if prep else "Would "
        lifecycle: list[str] = []
        if pause_action:
            lifecycle.append(f"on pause: {format_action_label(pause_action, default_verb='on')}")
        if parsed_mode and is_toggle_entity(parsed_mode[0]) and parsed_mode[1] == "on" and route.video_end_timeout > 0:
            lifecycle.append(f"auto-off {parsed_mode[0]} after {route.video_end_timeout}m pause")
        if end_action:
            lifecycle.append(f"on end: {format_action_label(end_action, default_verb='off')}")
        tail = f" [{'; '.join(lifecycle)}]" if lifecycle else ""
        if shard_type == "plex_show":
            action_desc = f"continue / next unwatched episode of '{title}'"
        elif shard_type == "plex_shuffle":
            action_desc = f"play random episode of '{title}'"
        elif shard_type == "plex_season" and season_num is not None:
            action_desc = f"continue Season {season_num} of '{title}'"
        elif shard_type == "plex_episode" and season_num is not None and episode_num is not None:
            action_desc = f"play S{season_num:02d}E{episode_num:02d} of '{title}'"
        else:
            action_desc = f"play {shard_type} '{title}'"
        return f"{prefix}{action_desc} (library: {lib}) on {player_text}{extras}{tail}{led_note}"

    prefix = f"Would {format_action_label(route.pre_audio_action, default_verb='on')} -> " if route.pre_audio_action else "Would "
    if shard_type == "podcast":
        return f"{prefix}play next unplayed podcast '{media}' on {player_text}{extras}{led_note}"
    if shard_type == "podcast_latest":
        return f"{prefix}play most recent episode of podcast '{media}' on {player_text}{extras}{led_note}"
    return f"{prefix}play {shard_type} '{media}' on {player_text}{extras}{led_note}"


def resolve_effective_volume(
    card_volume: int | None,
    reader_volume: int | None,
    explicit_override: int | None = None,
) -> int:
    """Resolve the volume percentage to apply for a scan.

    Priority order: explicit service override -> shard `v` (>0) -> reader default (>0) -> 0.
    """
    if explicit_override is not None:
        return _coerce_volume(explicit_override)
    card_vol = _coerce_volume(card_volume)
    if card_vol > 0:
        return card_vol
    reader_vol = _coerce_volume(reader_volume)
    if reader_vol > 0:
        return reader_vol
    return 0


def merge_reader_maps(
    hub_readers: dict[str, Any] | None,
    entry_readers: dict[str, Any] | None,
) -> dict[str, Any]:
    """Merge legacy hub-option readers with dedicated Reader ConfigEntries.

    Dedicated Reader entries take precedence over hub-level dictionary entries.
    """
    merged: dict[str, Any] = {}
    if isinstance(hub_readers, dict):
        for dev_id, cfg in hub_readers.items():
            if isinstance(cfg, dict):
                merged[dev_id] = dict(cfg)
    if isinstance(entry_readers, dict):
        for dev_id, cfg in entry_readers.items():
            if isinstance(cfg, dict):
                merged[dev_id] = dict(cfg)
    return merged


_TV_PLATFORMS: frozenset[str] = frozenset(
    {
        "apple_tv",
        "androidtv",
        "androidtv_remote",
        "braviatv",
        "webostv",
        "lg_netcast",
        "samsungtv",
        "roku",
        "firetv",
    }
)

KIND_LABELS: dict[str, str] = {
    "music_assistant": "Music Assistant",
    "tv": "TV",
    "other": "Media Player",
}


def classify_media_player(
    entity_id: str,
    platform: str | None = None,
    attributes: dict[str, Any] | None = None,
    state: str | None = None,
) -> str | None:
    """Classify a media_player as ``music_assistant``, ``tv``, or ``None``.

    Used by RuneCast's smart dropdown filter so raw ESPHome voice duplicates,
    Cast duplicates, and transient mobile Plex clients stay hidden by default.
    """
    eid = str(entity_id or "").lower()
    plat = str(platform or "").lower()
    attrs = attributes if isinstance(attributes, dict) else {}

    # Exclude transient Plex clients (e.g. phones, web browsers) unless explicitly chosen
    if eid.startswith("media_player.plex_"):
        return None

    if (
        plat == "music_assistant"
        or "mass_player_type" in attrs
        or str(attrs.get("app_id") or "").lower() == "music_assistant"
    ):
        return "music_assistant"

    if (
        plat in _TV_PLATFORMS
        or str(attrs.get("device_class") or "").lower() == "tv"
        or "apple_tv" in eid
        or "appletv" in eid
    ):
        return "tv"

    return None


def filter_media_players(
    players: list[dict[str, Any]],
    allowed_players: list[str] | None = None,
    include_entity_id: str | None = None,
) -> list[dict[str, str]]:
    """Filter and sort media players for RuneCast dropdowns.

    - If ``allowed_players`` is non-empty, only those entities are returned
      (plus ``include_entity_id`` so an existing assignment is never lost).
    - Otherwise, returns only Music Assistant players and TV/Apple TV devices
      (gracefully falling back to all players if none match).
    """
    curated = {
        str(eid).strip()
        for eid in (allowed_players or [])
        if isinstance(eid, str) and eid.strip()
    }
    keep_extra = include_entity_id.strip() if isinstance(include_entity_id, str) and include_entity_id.strip() else None

    def _entry(p: dict[str, Any], kind_key: str) -> dict[str, str]:
        eid = str(p.get("entity_id", ""))
        name = str(p.get("name") or eid)
        return {
            "entity_id": eid,
            "name": name,
            "kind": KIND_LABELS.get(kind_key, "Media Player"),
            "_sort_kind": "0" if kind_key == "music_assistant" else ("1" if kind_key == "tv" else "2"),
        }

    results: list[dict[str, str]] = []
    if curated:
        for p in players:
            eid = str(p.get("entity_id", ""))
            if eid in curated or (keep_extra and eid == keep_extra):
                kind_key = classify_media_player(
                    eid, p.get("platform"), p.get("attributes"), p.get("state")
                ) or "other"
                results.append(_entry(p, kind_key))
    else:
        for p in players:
            eid = str(p.get("entity_id", ""))
            kind_key = classify_media_player(
                eid, p.get("platform"), p.get("attributes"), p.get("state")
            )
            if kind_key is not None or (keep_extra and eid == keep_extra):
                results.append(_entry(p, kind_key or "other"))

        if not results:
            for p in players:
                eid = str(p.get("entity_id", ""))
                results.append(_entry(p, "other"))

    results.sort(key=lambda item: (item["_sort_kind"], item["name"].lower(), item["entity_id"].lower()))
    return [
        {"entity_id": item["entity_id"], "name": item["name"], "kind": item["kind"]}
        for item in results
    ]


def build_player_option_map(
    players: list[dict[str, str]],
) -> tuple[dict[str, str], dict[str, str]]:
    """Build friendly display labels for HA Select entities.

    Returns ``(label_to_entity_id, entity_id_to_label)`` preserving input order.
    Colliding friendly names (case-insensitive) are disambiguated with the
    entity slug in parentheses.
    """
    counts: dict[str, int] = {}
    for p in players:
        key = str(p.get("name") or p.get("entity_id") or "").strip().lower()
        counts[key] = counts.get(key, 0) + 1

    label_to_eid: dict[str, str] = {}
    eid_to_label: dict[str, str] = {}
    for p in players:
        eid = str(p.get("entity_id") or "").strip()
        if not eid:
            continue
        raw_name = str(p.get("name") or eid).strip()
        key = raw_name.lower()
        if counts.get(key, 0) > 1:
            slug = eid.removeprefix("media_player.")
            label = f"{raw_name} ({slug})"
        else:
            label = raw_name
        label_to_eid[label] = eid
        eid_to_label[eid] = label

    return label_to_eid, eid_to_label
