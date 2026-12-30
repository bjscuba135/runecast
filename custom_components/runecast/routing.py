"""Pure-Python per-reader routing resolution for RuneCast.

Kept free of Home Assistant runtime imports so unit tests can run cleanly
in any standard Python environment.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .const import (
    CONF_DEFAULT_PLAYER,
    CONF_LED_LIGHT,
    CONF_READER_LED,
    CONF_READER_PLAYER,
    CONF_READER_RUNEBOUND,
    CONF_READER_VOLUME,
    CONF_READERS,
    CONF_RUNEBOUND_MODE,
    DEFAULT_READER_VOLUME,
    DEFAULT_RUNEBOUND_MODE,
)

_EMPTY_SENTINELS: frozenset[str] = frozenset({"", "unknown", "unavailable", "none"})


@dataclass(frozen=True)
class ReaderRoute:
    """Resolved routing defaults for a single NFC reader device."""

    target_player: str | None = None
    led_light: str | None = None
    runebound_mode: bool = DEFAULT_RUNEBOUND_MODE
    default_volume: int = DEFAULT_READER_VOLUME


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

    return ReaderRoute(
        target_player=target_player,
        led_light=led_light,
        runebound_mode=runebound_mode,
        default_volume=default_volume,
    )


def resolve_effective_volume(
    card_volume: int | None,
    reader_volume: int | None,
    explicit_override: int | None = None,
) -> int:
    """Resolve the volume percentage to apply for a scan.

    Priority order: explicit service override -> card `v` (>0) -> reader default (>0) -> 0.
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
