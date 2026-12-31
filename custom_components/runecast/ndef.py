"""Pure-Python NDEF RuneShard payload parser and encoder.

Kept free of Home Assistant runtime imports so unit tests can run cleanly
in any standard Python environment.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any

from .const import CATEGORY_RGB, DEFAULT_RGB, MAX_NDEF_BYTES, VALID_TYPES

_PLEX_SE_RE = re.compile(r"^(?:s(?:eason)?\s*(\d{1,3})\s*e(?:p(?:isode)?)?\s*(\d{1,3}))$", re.IGNORECASE)
_SCRIPT_ID_RE = re.compile(r"^script\.[a-z0-9_]+$")
_PLEX_S_RE = re.compile(r"^(?:s(?:eason)?\s*(\d{1,3}))$", re.IGNORECASE)


def parse_plex_media_spec(
    raw_media: str, default_library: str
) -> tuple[str, str, int | None, int | None]:
    """Parse ``[Library |] Title [:: S# [E#]]`` into ``(library, title, season, episode)``."""
    text = str(raw_media or "").strip()
    if "|" in text:
        lib_part, rest = (p.strip() for p in text.split("|", 1))
        library = lib_part or default_library
    else:
        library = default_library
        rest = text

    season_num: int | None = None
    episode_num: int | None = None
    title = rest
    if "::" in rest:
        head, spec = (p.strip() for p in rest.rsplit("::", 1))
        m_se = _PLEX_SE_RE.match(spec)
        m_s = _PLEX_S_RE.match(spec)
        if m_se:
            title = head or rest
            season_num = int(m_se.group(1))
            episode_num = int(m_se.group(2))
        elif m_s:
            title = head or rest
            season_num = int(m_s.group(1))
    return library, title, season_num, episode_num


@dataclass(frozen=True)
class ShardPayload:
    """Decoded RuneShard payload."""

    type: str
    media: str
    volume: int = 0
    sleep_minutes: int = 0
    speaker: str | None = None
    raw: Any = None


def _coerce_int(value: Any, low: int, high: int) -> int:
    try:
        num = int(value)
    except (TypeError, ValueError):
        return 0
    if num < low:
        return low
    if num > high:
        return high
    return num


def _media_ok(shard_type: str, media: str) -> bool:
    """Script shards may only ever name a ``script.*`` entity."""
    if shard_type == "script":
        return bool(_SCRIPT_ID_RE.match(media))
    return bool(media)


def _from_mapping(data: dict[Any, Any], raw: Any) -> ShardPayload | None:
    raw_type = data.get("t", data.get("type", ""))
    raw_media = data.get("m", data.get("media", ""))
    shard_type = str(raw_type).strip().lower()
    media = str(raw_media).strip()
    if shard_type not in VALID_TYPES or not _media_ok(shard_type, media):
        return None

    speaker_val = data.get("sp", data.get("speaker"))
    speaker = str(speaker_val).strip() if speaker_val not in (None, "") else None
    volume = _coerce_int(data.get("v", data.get("volume", 0)), 0, 100)
    sleep_minutes = _coerce_int(data.get("sl", data.get("sleep", 0)), 0, 120)

    return ShardPayload(
        type=shard_type,
        media=media,
        volume=volume,
        sleep_minutes=sleep_minutes,
        speaker=speaker,
        raw=raw,
    )


def parse_shard_payload(raw_value: Any) -> ShardPayload | None:
    """Parse a RuneShard NDEF value into a ``ShardPayload``.

    Accepts:
    - A Python ``dict`` (Home Assistant Native Types auto-deserialises JSON text
      sensors into dicts automatically).
    - A compact JSON string (e.g. ``{"t":"playlist","m":"Jazz","v":35,"sl":15}``).
    - A plain string in ``type: value`` format (e.g. ``album: Kind of Blue``).
    """
    if raw_value is None:
        return None

    # Handle HA Native Types auto-parsed dict / mapping
    if isinstance(raw_value, dict):
        return _from_mapping(raw_value, raw_value)

    if not isinstance(raw_value, str):
        return None

    text = raw_value.strip()
    if not text or text.lower() in {"unknown", "unavailable", "none"}:
        return None

    # JSON object string
    if text.startswith("{"):
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return None
        if isinstance(parsed, dict):
            return _from_mapping(parsed, raw_value)
        return None

    # Plain human-readable `type: media` format
    if ":" not in text:
        return None

    head, tail = text.split(":", 1)
    shard_type = head.strip().lower()
    media = tail.strip()
    if shard_type not in VALID_TYPES or not _media_ok(shard_type, media):
        return None

    return ShardPayload(type=shard_type, media=media, raw=raw_value)


def encode_shard_payload(
    shard_type: str,
    media: str,
    volume: int = 0,
    sleep_minutes: int = 0,
    speaker: str | None = None,
) -> str:
    """Encode a RuneShard NDEF payload, staying within ``MAX_NDEF_BYTES``."""
    clean_type = str(shard_type).strip().lower()
    clean_media = str(media).strip()
    if clean_type not in VALID_TYPES:
        raise ValueError(f"Unsupported shard type: {clean_type!r}")
    if not clean_media:
        raise ValueError("Shard media / command value must not be empty")
    if not _media_ok(clean_type, clean_media):
        raise ValueError("Script shards need a script entity, such as script.goodnight")

    vol = _coerce_int(volume, 0, 100)
    sl = _coerce_int(sleep_minutes, 0, 120)
    spk = speaker.strip() if isinstance(speaker, str) and speaker.strip() else None

    if vol == 0 and sl == 0 and spk is None:
        payload = f"{clean_type}: {clean_media}"
    else:
        obj: dict[str, Any] = {"t": clean_type, "m": clean_media}
        if vol > 0:
            obj["v"] = vol
        if sl > 0:
            obj["sl"] = sl
        if spk is not None:
            obj["sp"] = spk
        payload = json.dumps(obj, separators=(",", ":"), ensure_ascii=False)

    byte_len = len(payload.encode("utf-8"))
    if byte_len > MAX_NDEF_BYTES:
        raise ValueError(
            f"Encoded NDEF payload is {byte_len} bytes (max {MAX_NDEF_BYTES})"
        )
    return payload


def category_rgb(shard_type: str) -> tuple[int, int, int]:
    """Return the official RuneCast RGB accent colour for a shard type."""
    return CATEGORY_RGB.get(str(shard_type).strip().lower(), DEFAULT_RGB)
