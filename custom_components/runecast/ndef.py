"""Pure-Python RuneShard card format v1: encoder, decoder and payload parser.

Kept free of Home Assistant runtime imports so unit tests can run cleanly
in any standard Python environment.
"""

from __future__ import annotations

import base64
import binascii
from collections.abc import Mapping
from dataclasses import dataclass, replace
import json
import re
from typing import Any

from .const import (
    CARD_FORMAT_VERSION,
    CATEGORY_RGB,
    DEFAULT_RGB,
    MAX_ACTION_BYTES,
    VALID_COMMANDS,
    VALID_TYPES,
)

PLEX_TV_TYPES: frozenset[str] = frozenset(
    {"plex_show", "plex_shuffle", "plex_season", "plex_episode"}
)
PLEX_TYPES: frozenset[str] = PLEX_TV_TYPES | {"plex_film"}
_VIDEO_IDS = ("imdb", "tmdb", "tvdb")
# Media ID sources each shard type understands, best first
MEDIA_ID_SOURCES: dict[str, tuple[str, ...]] = {
    **{t: _VIDEO_IDS for t in PLEX_TYPES},
    "album": ("mbid",),
    "artist": ("mbid",),
    "track": ("mbid",),
    "audiobook": ("asin", "isbn"),
    "podcast": ("itunes", "feed"),
    "podcast_latest": ("itunes", "feed"),
}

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
    by: str = ""
    year: int = 0
    media_id: str = ""
    # (library, title, season, episode) when a card gives them separately
    plex: tuple[str, str, int | None, int | None] | None = None

    @property
    def key(self) -> str:
        """Identify what this shard plays, ignoring volume and similar options."""
        return "|".join((self.type, self.media, self.by, str(self.year), self.media_id))

    def plex_spec(self, default_library: str) -> tuple[str, str, int | None, int | None]:
        """Return ``(library, title, season, episode)`` for a Plex shard."""
        if self.plex is not None:
            library, title, season, episode = self.plex
            return library or default_library, title, season, episode
        library, title, season, episode = parse_plex_media_spec(
            self.media, default_library
        )
        if self.type not in {"plex_season", "plex_episode"}:
            season = None
        return library, title, season, episode if self.type == "plex_episode" else None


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


def clean_media_id(shard_type: str, raw: Any) -> str:
    """Return ``source:value`` if this shard type can use it, else ``""``."""
    if not isinstance(raw, str) or ":" not in raw:
        return ""
    source, value = (part.strip() for part in raw.split(":", 1))
    source = source.lower()
    if not value or source not in MEDIA_ID_SOURCES.get(shard_type, ()):
        return ""
    if source == "isbn":
        value = value.replace("-", "").replace(" ", "")
    elif source == "asin":
        value = value.upper()
    elif source in {"imdb", "mbid"}:
        value = value.lower()
    return f"{source}:{value}"


def pack_plex_spec(
    library: str, title: str, season: int | None, episode: int | None
) -> str:
    """Build the ``Library | Title :: S03E06`` text used in the Library and panel."""
    text = f"{library} | {title}" if library else title
    if season is None:
        return text
    if episode is None:
        return f"{text} :: S{season}"
    return f"{text} :: S{season:02d}E{episode:02d}"


def _optional_number(value: Any, high: int, low: int = 0) -> int | None:
    """Return a clamped whole number, or None if the value is the wrong type."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if value != value or value in (float("inf"), float("-inf")):
        return None
    return max(low, min(high, int(value)))


def _from_mapping(data: Mapping[Any, Any], raw: Any) -> ShardPayload | None:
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
    by = data.get("by")

    plex: tuple[str, str, int | None, int | None] | None = None
    if shard_type in PLEX_TYPES and any(key in data for key in ("lib", "s", "e")):
        library = data.get("lib")
        is_part = shard_type in {"plex_season", "plex_episode"}
        plex = (
            library.strip() if isinstance(library, str) else "",
            media,
            _optional_number(data.get("s"), 9999) if is_part else None,
            _optional_number(data.get("e"), 99999)
            if shard_type == "plex_episode"
            else None,
        )
        media = pack_plex_spec(*plex)

    return ShardPayload(
        type=shard_type,
        media=media,
        volume=volume,
        sleep_minutes=sleep_minutes,
        speaker=speaker,
        raw=raw,
        by=by.strip() if isinstance(by, str) else "",
        year=_optional_number(data.get("y"), 9999) or 0,
        media_id=clean_media_id(shard_type, data.get("x")),
        plex=plex,
    )


def parse_shard_payload(raw_value: Any) -> ShardPayload | None:
    """Parse text given to a service, or an HA Tag name, into a ``ShardPayload``.

    Shards themselves are read with ``decode_card``.

    Accepts:
    - A Python ``dict`` (Home Assistant Native Types auto-deserialises JSON text
      sensors into dicts automatically).
    - A compact JSON string (e.g. ``{"t":"playlist","m":"Jazz","v":35,"sl":15}``).
    - A plain string in ``type: value`` format (e.g. ``album: Kind of Blue``).
    """
    if raw_value is None:
        return None

    # Handle HA Native Types auto-parsed dict / mapping
    if isinstance(raw_value, Mapping):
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
        except (ValueError, RecursionError):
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


def _json(data: dict[str, Any]) -> str:
    return json.dumps(data, separators=(",", ":"), ensure_ascii=False)


def encode_action(shard: ShardPayload) -> str:
    """Encode a shard as a v1 action record."""
    if shard.type not in VALID_TYPES:
        raise ValueError(f"Unsupported shard type: {shard.type!r}")
    if not shard.media:
        raise ValueError("Shard media / command value must not be empty")
    if not _media_ok(shard.type, shard.media):
        raise ValueError("Script shards need a script entity, such as script.goodnight")

    action: dict[str, Any] = {"t": shard.type, "m": shard.media}
    if shard.type in PLEX_TYPES:
        library, title, season, episode = shard.plex_spec("")
        if not title:
            raise ValueError("Plex shards need a title")
        action["m"] = title
        if library:
            action["lib"] = library
        if shard.type in {"plex_season", "plex_episode"}:
            if season is None:
                raise ValueError("Choose a season, such as Title :: S3")
            action["s"] = season
        if shard.type == "plex_episode":
            if episode is None:
                raise ValueError("Choose an episode, such as Title :: S03E06")
            action["e"] = episode
    if shard.by:
        action["by"] = shard.by
    if shard.year:
        action["y"] = shard.year
    if media_id := clean_media_id(shard.type, shard.media_id):
        action["x"] = media_id
    if volume := _coerce_int(shard.volume, 0, 100):
        action["v"] = volume
    if sleep := _coerce_int(shard.sleep_minutes, 0, 120):
        action["sl"] = sleep
    if shard.speaker and shard.speaker.strip():
        action["sp"] = shard.speaker.strip()

    text = _json(action)
    if (size := len(text.encode("utf-8"))) > MAX_ACTION_BYTES:
        raise ValueError(f"This shard needs {size} bytes (max {MAX_ACTION_BYTES})")
    return text


def encode_shard_payload(
    shard_type: str,
    media: str,
    volume: int = 0,
    sleep_minutes: int = 0,
    speaker: str | None = None,
    **details: Any,
) -> str:
    """Encode loose shard fields as a v1 action record."""
    return encode_action(
        ShardPayload(
            type=str(shard_type).strip().lower(),
            media=str(media).strip(),
            volume=volume,
            sleep_minutes=sleep_minutes,
            speaker=speaker,
            **details,
        )
    )


# --- NDEF messages -----------------------------------------------------------

_SHARD_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")

CARD_OK = "ok"
CARD_BLANK = "blank"
CARD_FOREIGN = "foreign"
CARD_NEWER = "newer_format"
CARD_DAMAGED = "damaged"
CARD_UNKNOWN_TYPE = "unknown_type"
CARD_OLD = "old_format"
CARD_MIFARE_OFF = "mifare_off"
CARD_UNREAD = "unread"
# A refused card must never play anything, whatever else is known about it
REFUSED_CARDS: dict[str, str] = {
    CARD_NEWER: "This shard was made by a newer RuneCast. Update RuneCast to use it.",
    CARD_DAMAGED: "This shard's data is damaged. Reforge this shard.",
    CARD_UNKNOWN_TYPE: "This shard type needs a newer RuneCast. Update RuneCast to use it.",
    CARD_OLD: "Old shard format. Reforge this shard.",
    CARD_MIFARE_OFF: "MIFARE Classic cards are turned off in Hub Settings. "
    "Use an NTAG215 card instead.",
    CARD_UNREAD: "This shard couldn't be read. Lift it off and put it back flat.",
}


@dataclass(frozen=True)
class CardRead:
    """What RuneCast found on a card."""

    status: str
    shard: ShardPayload | None = None
    shard_id: str = ""

    @property
    def refusal(self) -> str:
        """Why this card must not play, or ``""``."""
        return REFUSED_CARDS.get(self.status, "")


def _text_record(text: str, *, first: bool, last: bool) -> bytes:
    payload = b"\x02en" + text.encode("utf-8")
    flags = 0x01 | (0x80 if first else 0) | (0x40 if last else 0)
    if len(payload) < 256:
        return bytes((flags | 0x10, 1, len(payload))) + b"T" + payload
    return bytes((flags, 1)) + len(payload).to_bytes(4, "big") + b"T" + payload


def fit_details(shard: ShardPayload) -> ShardPayload:
    """Leave out optional details that would make a card too big, ID first."""
    for dropped in ({}, {"media_id": ""}, {"media_id": "", "by": "", "year": 0}):
        trimmed = replace(shard, **dropped)
        try:
            encode_action(trimmed)
        except ValueError:
            continue
        return trimmed
    return shard


def encode_card(shard: ShardPayload, shard_id: str = "") -> bytes:
    """Build the full NDEF message for a RuneShard."""
    shard = fit_details(shard)
    header: dict[str, Any] = {"rc": CARD_FORMAT_VERSION}
    if _SHARD_ID_RE.match(shard_id or ""):
        header["id"] = shard_id
    return _text_record(_json(header), first=True, last=False) + _text_record(
        encode_action(shard), first=False, last=True
    )


def card_space(message: bytes) -> int:
    """Return the tag memory an NDEF message uses, including its wrapper."""
    size = (2 if len(message) < 255 else 4) + len(message) + 1
    return size + (-size % 4)


def _read_text_records(message: bytes) -> list[str]:
    """Return the text of each readable Text record, ignoring other records."""
    texts: list[str] = []
    pos = 0
    while pos + 3 <= len(message):
        flags, type_len = message[pos], message[pos + 1]
        pos += 2
        if flags & 0x10:
            size = message[pos]
            pos += 1
        else:
            if pos + 4 > len(message):
                break
            size = int.from_bytes(message[pos : pos + 4], "big")
            pos += 4
        id_len = 0
        if flags & 0x08:
            if pos >= len(message):
                break
            id_len = message[pos]
            pos += 1
        body = pos + type_len + id_len
        if body + size > len(message):
            break
        payload = message[body : body + size]
        if flags & 0x07 == 0x01 and message[pos : pos + type_len] == b"T" and payload:
            lang_len = payload[0] & 0x3F
            encoding = "utf-16" if payload[0] & 0x80 else "utf-8"
            try:
                texts.append(payload[1 + lang_len :].decode(encoding))
            except UnicodeDecodeError:
                texts.append("")
        pos = body + size
        if flags & 0x40:
            break
    return texts


def _json_object(text: str) -> dict[str, Any] | None:
    try:
        parsed = json.loads(text)
    except (ValueError, RecursionError):
        return None
    return parsed if isinstance(parsed, dict) else None


def decode_card(message: bytes | str | None) -> CardRead:
    """Read an NDEF message (bytes, or base64 as readers send it)."""
    if isinstance(message, str):
        try:
            message = base64.b64decode(message, validate=True)
        except (binascii.Error, ValueError):
            return CardRead(CARD_DAMAGED)
    if not message:
        return CardRead(CARD_BLANK)

    texts = _read_text_records(message)
    for index, text in enumerate(texts):
        header = _json_object(text)
        if header is not None and "rc" in header:
            return _decode_action(header, texts[index + 1 :])
    if any(parse_shard_payload(text) for text in texts):
        return CardRead(CARD_OLD)
    if not any(text.strip() for text in texts) and len(message) <= 3:
        return CardRead(CARD_BLANK)
    return CardRead(CARD_FOREIGN)


def _decode_action(header: dict[str, Any], rest: list[str]) -> CardRead:
    version = header["rc"]
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        return CardRead(CARD_DAMAGED)
    raw_id = header.get("id")
    shard_id = raw_id if isinstance(raw_id, str) and _SHARD_ID_RE.match(raw_id) else ""
    if version > CARD_FORMAT_VERSION:
        return CardRead(CARD_NEWER, shard_id=shard_id)

    action = _json_object(rest[0]) if rest else None
    damaged = CardRead(CARD_DAMAGED, shard_id=shard_id)
    if action is None:
        return damaged
    shard_type, media = action.get("t"), action.get("m")
    if not isinstance(shard_type, str) or not shard_type:
        return damaged
    if shard_type not in VALID_TYPES:
        return CardRead(CARD_UNKNOWN_TYPE, shard_id=shard_id)
    if not isinstance(media, str) or not media.strip():
        return damaged
    if shard_type == "cmd" and media.strip().lower() not in VALID_COMMANDS:
        return CardRead(CARD_UNKNOWN_TYPE, shard_id=shard_id)
    needed = {"plex_season": ("s",), "plex_episode": ("s", "e")}.get(shard_type, ())
    if any(_optional_number(action.get(key), 99999) is None for key in needed):
        return damaged

    # Drop optional values of the wrong type instead of guessing what they mean
    clean = {
        key: value
        for key, value in action.items()
        if key not in {"v", "sl"} or _optional_number(value, 9999) is not None
    }
    if not isinstance(clean.get("sp"), str):
        clean.pop("sp", None)
    if shard_type in PLEX_TYPES:
        # Card titles are never packed, so don't look for symbols inside them
        clean.setdefault("lib", "")
    shard = _from_mapping(clean, rest[0])
    if shard is None:
        return damaged
    return CardRead(CARD_OK, shard=shard, shard_id=shard_id)


def same_media(one: ShardPayload, two: ShardPayload) -> bool:
    """Whether two shards mean the same thing to play.

    Artist, year and media ID only count when both have them, so filling them in
    later does not make existing cards look out of date.
    """

    def what(shard: ShardPayload) -> Any:
        return shard.plex_spec("") if shard.type in PLEX_TYPES else shard.media

    return (
        one.type == two.type
        and what(one) == what(two)
        and all(
            not mine or not theirs or mine == theirs
            for mine, theirs in (
                (one.by, two.by),
                (one.year, two.year),
                (one.media_id, two.media_id),
            )
        )
    )


def same_action(card: ShardPayload, saved: ShardPayload) -> bool:
    """Whether a card still matches its Library shard, volume and all."""

    def options(shard: ShardPayload) -> tuple[Any, ...]:
        return (
            _coerce_int(shard.volume, 0, 100),
            _coerce_int(shard.sleep_minutes, 0, 120),
            shard.speaker or "",
        )

    return same_media(card, saved) and options(card) == options(saved)


def category_rgb(shard_type: str) -> tuple[int, int, int]:
    """Return the official RuneCast RGB accent colour for a shard type."""
    return CATEGORY_RGB.get(str(shard_type).strip().lower(), DEFAULT_RGB)
