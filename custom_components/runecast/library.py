"""Pure-Python RuneShard Library models, UID normalization, and filtering.

Kept free of Home Assistant runtime imports so unit tests can run cleanly
in any standard Python environment.
"""

from __future__ import annotations

from datetime import datetime, timezone
import re
from typing import Any
import uuid

from .ndef import ShardPayload, encode_shard_payload

MAX_ARTWORK_DATA_URL_CHARS = 350_000
MAX_ACTIVITY_LOG = 30
MAX_TAGS_PER_SHARD = 12
MAX_TAG_LEN = 28
VALID_CARD_LAYOUTS: frozenset[str] = frozenset({"obsidian", "poster", "cinema", "light"})
VALID_CARD_FITS: frozenset[str] = frozenset({"auto", "contain", "cover"})
STYLE_CATEGORIES: tuple[str, ...] = (
    "music",
    "audiobook",
    "podcast",
    "film",
    "tv",
    "controls",
    "scene",
)
VALID_LIBRARY_CATEGORIES: frozenset[str] = frozenset(
    {"all", *STYLE_CATEGORIES}
)

_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
_UID_SEP_RE = re.compile(r"[\s:_\-\.]+")
_IGNORE_TOKENS = frozenset({"unknown", "unavailable", "none"})


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _clamp_int(value: Any, low: int, high: int, default: int = 0) -> int:
    try:
        num = int(round(float(value)))
    except (TypeError, ValueError):
        return default
    if num < low:
        return low
    if num > high:
        return high
    return num


def _clamp_float(value: Any, low: float, high: float, default: float) -> float:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return default
    if num < low:
        return low
    if num > high:
        return high
    return round(num, 2)


def normalize_uid(raw: str | None) -> str:
    """Normalize an NFC tag UID to uppercase hex with separators stripped."""
    if raw is None:
        return ""
    text = str(raw).strip()
    if not text or text.lower() in _IGNORE_TOKENS:
        return ""
    return _UID_SEP_RE.sub("", text).upper()


def uid_cache_action_for_writer_status(status: str | None) -> str:
    """Return how a finished RuneForge session affects the UID->shard cache.

    ``"store"``: the card was written and read back, so ``card_ndef`` is current.
    ``"clear"``: the card changed (erase, format, or unverified write), so
    whatever was cached for its UID is no longer true.
    ``""``: nothing on the card changed.
    """
    text = str(status or "").strip().upper()
    if not text.startswith("DONE"):
        return ""
    if "WRITTEN" in text and "VERIFIED" in text:
        return "store"
    return "clear"


def classify_nfc_tag(
    raw_uid: str | None, hardware_tag_type: str | None = None
) -> dict[str, str]:
    """Classify an NFC tag from firmware ``tag_type`` and/or UID length."""
    uid = normalize_uid(raw_uid)
    hw_raw = str(hardware_tag_type or "").strip()
    hw = "" if hw_raw.lower() in _IGNORE_TOKENS else hw_raw

    if hw:
        hw_low = hw.lower()
        if "mifare classic" in hw_low:
            return {
                "label": "MIFARE Classic",
                "tone": "warn",
                "hint": "4-byte MIFARE Classic — may need Format Card (NDEF); NTAG215 recommended",
            }
        if "type 2" in hw_low or "ntag" in hw_low or "ultralight" in hw_low:
            if "ntag" in hw_low:
                label = hw
            elif len(uid) == 14 and uid.startswith("04"):
                label = "NTAG / Type 2 (NXP)"
            else:
                label = "NFC Forum Type 2"
            return {
                "label": label,
                "tone": "good",
                "hint": "Fast, reliable NDEF read/write",
            }
        return {"label": hw, "tone": "neutral", "hint": ""}

    if not uid:
        return {"label": "", "tone": "neutral", "hint": ""}
    if len(uid) == 14 and uid.startswith("04"):
        return {
            "label": "NTAG21x / Type 2 (7B)",
            "tone": "good",
            "hint": "NXP 7-byte UID — fast, reliable NDEF read/write",
        }
    if len(uid) == 14:
        return {
            "label": "NFC Type 2 (7B)",
            "tone": "good",
            "hint": "7-byte ISO-14443A tag",
        }
    if len(uid) == 8:
        return {
            "label": "MIFARE Classic (4B)",
            "tone": "warn",
            "hint": "4-byte UID — may need Format Card (NDEF); NTAG215 recommended",
        }
    if len(uid) == 20:
        return {"label": "ISO-14443A (10B)", "tone": "neutral", "hint": ""}
    return {"label": "NFC Tag", "tone": "neutral", "hint": ""}


def normalize_card_style(raw: dict[str, Any] | None) -> dict[str, Any]:
    """Validate and fill defaults for CR80 Card Studio visual metadata."""
    src = raw if isinstance(raw, dict) else {}
    raw_layout = str(src.get("layout", "obsidian")).strip().lower()
    layout = raw_layout if raw_layout in VALID_CARD_LAYOUTS else "obsidian"

    raw_fit = str(src.get("fit", "auto")).strip().lower()
    fit = raw_fit if raw_fit in VALID_CARD_FITS else "auto"

    raw_accent = str(src.get("accent", "") or "").strip()
    accent = raw_accent.upper() if _HEX_COLOR_RE.match(raw_accent) else ""

    default_text_visible = layout != "cinema"
    raw_show_title = src.get("show_title")
    show_title = default_text_visible if raw_show_title is None else bool(raw_show_title)
    raw_show_sub = src.get("show_subtitle")
    show_sub = default_text_visible if raw_show_sub is None else bool(raw_show_sub)
    return {
        "layout": layout,
        "fit": fit,
        "accent": accent,
        "zoom": _clamp_float(src.get("zoom", 1.0), 0.7, 2.5, 1.0),
        "offset_x": _clamp_int(src.get("offset_x", 0), -50, 50, 0),
        "offset_y": _clamp_int(src.get("offset_y", 0), -50, 50, 0),
        "show_title": show_title,
        "show_subtitle": show_sub,
    }


def default_style_for_category(category: str) -> dict[str, Any]:
    """Return the built-in default card style for a RuneShard category."""
    cat = str(category or "").strip().lower()
    if cat in {"film", "tv"}:
        return normalize_card_style(
            {
                "layout": "cinema",
                "fit": "auto",
                "show_title": False,
                "show_subtitle": False,
            }
        )
    return normalize_card_style(
        {
            "layout": "obsidian",
            "fit": "auto",
            "show_title": True,
            "show_subtitle": True,
        }
    )


def normalize_default_styles(
    raw: dict[str, Any] | None,
) -> dict[str, dict[str, Any]]:
    """Validate and merge per-category default card styles onto built-in defaults."""
    src = raw if isinstance(raw, dict) else {}
    resolved: dict[str, dict[str, Any]] = {}
    for cat in STYLE_CATEGORIES:
        override = src.get(cat)
        if isinstance(override, dict):
            resolved[cat] = normalize_card_style(override)
        else:
            resolved[cat] = default_style_for_category(cat)
    return resolved


def simplify_artwork_query(query: str) -> list[str]:
    """Return deduplicated artwork search query variants for graceful fallbacks."""
    raw = str(query or "").strip()
    if not raw:
        return []
    # Strip RuneCast Plex season/episode suffixes (`Show :: S03E06`) and library prefixes (`TV | Show`)
    if "|" in raw:
        raw = raw.split("|", 1)[1].strip()
    if "::" in raw:
        raw = raw.rsplit("::", 1)[0].strip()
    if not raw:
        return []
    variants: list[str] = []
    seen: set[str] = set()

    def _add(val: str) -> None:
        cleaned = re.sub(r"\s+", " ", val).strip()
        if len(cleaned) < 2:
            return
        low = cleaned.lower()
        if low not in seen:
            seen.add(low)
            variants.append(cleaned)

    _add(raw)
    # Remove parenthetical content e.g. "Harry Potter (2009)" -> "Harry Potter"
    no_parens = re.sub(r"\([^)]*\)", " ", raw)
    # Replace punctuation/dashes/colons with spaces
    no_punct = re.sub(r"[:\-–—.,!?&/'\"()]+", " ", no_parens)
    _add(no_punct)
    # Prefix before colon or opening parenthesis
    prefix = re.split(r"[:(]", raw, maxsplit=1)[0]
    _add(prefix)
    return variants


def extract_plex_section_keys(
    payload: dict[str, Any] | None, action_type: str = ""
) -> list[tuple[str, str]]:
    """Parse Plex ``/library/sections`` JSON into ``(key, title)`` tuples."""
    if not isinstance(payload, dict):
        return []
    mc = payload.get("MediaContainer")
    if not isinstance(mc, dict):
        return []
    directories = mc.get("Directory")
    if not isinstance(directories, list):
        return []

    act = str(action_type or "").strip().lower()
    if act == "plex_film":
        wanted_types = {"movie"}
    elif act in {"plex_show", "plex_shuffle"}:
        wanted_types = {"show"}
    else:
        wanted_types = {"movie", "show", "artist"}

    sections: list[tuple[str, str]] = []
    seen: set[str] = set()
    for sec in directories:
        if not isinstance(sec, dict):
            continue
        sec_type = str(sec.get("type") or "").strip().lower()
        if sec_type not in wanted_types:
            continue
        key = str(sec.get("key") or "").strip()
        if not key or key in seen:
            continue
        seen.add(key)
        title = str(sec.get("title") or key).strip()
        sections.append((key, title))
    return sections


def extract_plex_search_candidates(
    payload: dict[str, Any] | None, action_type: str = "", limit: int = 8
) -> list[dict[str, str]]:
    """Parse Plex ``/hubs/search``, ``/library/sections/*/all``, or ``/search`` JSON."""
    if not isinstance(payload, dict):
        return []
    mc = payload.get("MediaContainer")
    if not isinstance(mc, dict):
        return []

    act = str(action_type or "").strip().lower()
    wanted_types: set[str] | None = None
    if act == "plex_film":
        wanted_types = {"movie"}
    elif act in {"plex_show", "plex_shuffle"}:
        wanted_types = {"show"}
    allowed_types = {"movie", "show", "season", "album", "artist"}

    raw_items: list[tuple[dict[str, Any], str]] = []

    def _collect(container: dict[str, Any], fallback_type: str = "") -> None:
        for list_key in ("Metadata", "Video", "Directory"):
            rows = container.get(list_key)
            if isinstance(rows, list):
                for row in rows:
                    if isinstance(row, dict):
                        raw_items.append((row, fallback_type))

    hubs = mc.get("Hub")
    if isinstance(hubs, list):
        for hub in hubs:
            if not isinstance(hub, dict):
                continue
            hub_type = str(hub.get("type") or "").strip().lower()
            _collect(hub, hub_type)
    _collect(mc, "")

    candidates: list[dict[str, str]] = []
    seen_keys: set[tuple[str, str]] = set()
    for item, fallback_type in raw_items:
        item_type = str(item.get("type") or fallback_type or "").strip().lower()
        if wanted_types is not None and item_type not in wanted_types:
            continue
        if item_type not in allowed_types:
            continue
        title = str(item.get("title") or "").strip()
        if not title:
            continue
        year = item.get("year")
        lib_title = str(item.get("librarySectionTitle") or "").strip()
        subtitle = " · ".join(p for p in (str(year) if year else "", lib_title) if p)
        key = (title.lower(), subtitle.lower())
        if key in seen_keys:
            continue
        thumb_path = str(
            item.get("thumb")
            or item.get("parentThumb")
            or item.get("grandparentThumb")
            or ""
        ).strip()
        if not thumb_path:
            continue
        seen_keys.add(key)
        candidates.append(
            {
                "title": title,
                "subtitle": subtitle,
                "source": "Plex",
                "media_title": title,
                "thumb_path": thumb_path,
            }
        )
        if len(candidates) >= limit:
            break
    return candidates


def extract_openlibrary_cover_candidates(
    payload: dict[str, Any] | None, limit: int = 6
) -> list[dict[str, str]]:
    """Parse Open Library ``/search.json`` payloads into portrait book cover candidates."""
    if not isinstance(payload, dict):
        return []
    docs = payload.get("docs")
    if not isinstance(docs, list):
        return []

    candidates: list[dict[str, str]] = []
    seen: set[tuple[str, int]] = set()
    for doc in docs:
        if not isinstance(doc, dict):
            continue
        raw_cover_id = doc.get("cover_i")
        try:
            cover_id = int(raw_cover_id)
        except (TypeError, ValueError):
            continue
        if cover_id <= 0:
            continue
        title = str(doc.get("title") or "").strip()
        if not title:
            continue
        key = (title.lower(), cover_id)
        if key in seen:
            continue
        seen.add(key)

        author = ""
        authors = doc.get("author_name")
        if isinstance(authors, list) and authors:
            author = str(authors[0] or "").strip()
        year_raw = doc.get("first_publish_year")
        year = str(year_raw).strip() if year_raw else ""
        subtitle = " · ".join(p for p in (author, year) if p)

        candidates.append(
            {
                "title": title,
                "subtitle": subtitle,
                "source": "Book Cover",
                "media_title": title,
                "raw_url": f"https://covers.openlibrary.org/b/id/{cover_id}-L.jpg?default=false",
            }
        )
        if len(candidates) >= limit:
            break
    return candidates


def extract_google_books_cover_candidates(
    payload: dict[str, Any] | None, limit: int = 6
) -> list[dict[str, str]]:
    """Parse Google Books ``/books/v1/volumes`` payloads into book cover candidates."""
    if not isinstance(payload, dict):
        return []
    items = payload.get("items")
    if not isinstance(items, list):
        return []

    candidates: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        info = item.get("volumeInfo")
        if not isinstance(info, dict):
            continue
        title = str(info.get("title") or "").strip()
        if not title:
            continue
        links = info.get("imageLinks")
        if not isinstance(links, dict):
            continue
        raw_url = ""
        for field in ("large", "medium", "thumbnail", "smallThumbnail"):
            val = str(links.get(field) or "").strip()
            if val:
                raw_url = val
                break
        if not raw_url:
            continue
        if raw_url.startswith("http://"):
            raw_url = "https://" + raw_url[7:]
        raw_url = re.sub(r"&edge=curl\b", "", raw_url)
        raw_url = re.sub(r"([?&])zoom=1\b", r"\1zoom=2", raw_url)

        key = (title.lower(), raw_url)
        if key in seen:
            continue
        seen.add(key)

        author = ""
        authors = info.get("authors")
        if isinstance(authors, list) and authors:
            author = str(authors[0] or "").strip()
        pub_raw = str(info.get("publishedDate") or "").strip()
        year_match = re.match(r"^(\d{4})", pub_raw)
        year = year_match.group(1) if year_match else ""
        subtitle = " · ".join(p for p in (author, year) if p)

        candidates.append(
            {
                "title": title,
                "subtitle": subtitle,
                "source": "Book Cover",
                "media_title": title,
                "raw_url": raw_url,
            }
        )
        if len(candidates) >= limit:
            break
    return candidates


def library_category_for_type(action_type: str) -> str:
    """Map a shard action_type to its Library gallery category."""
    clean = str(action_type or "").strip().lower()
    if clean == "plex_film":
        return "film"
    if clean in {"plex_show", "plex_shuffle", "plex_season", "plex_episode"}:
        return "tv"
    if clean in {"podcast", "podcast_latest"}:
        return "podcast"
    if clean == "audiobook":
        return "audiobook"
    if clean == "cmd":
        return "controls"
    if clean == "scene":
        return "scene"
    return "music"


def normalize_tags(raw: Any) -> list[str]:
    """Normalize shard tags from a list or comma-separated string."""
    if raw is None:
        return []
    if isinstance(raw, str):
        parts = [p for p in raw.split(",")]
    elif isinstance(raw, (list, tuple, set)):
        parts = [str(p) for p in raw]
    else:
        return []
    out: list[str] = []
    seen: set[str] = set()
    for part in parts:
        cleaned = re.sub(r"\s+", " ", str(part or "").strip().lstrip("#")).strip()
        if not cleaned:
            continue
        cleaned = cleaned[:MAX_TAG_LEN]
        low = cleaned.lower()
        if low in seen:
            continue
        seen.add(low)
        out.append(cleaned)
        if len(out) >= MAX_TAGS_PER_SHARD:
            break
    return out


def normalize_shard_item(
    raw: dict[str, Any], *, now_iso: str | None = None
) -> dict[str, Any]:
    """Validate and normalize a RuneShard Library item dictionary."""
    if not isinstance(raw, dict):
        raise ValueError("Shard item must be a dictionary")

    action_type = str(raw.get("action_type", "")).strip().lower()
    media = str(raw.get("media", "")).strip()
    volume = _clamp_int(raw.get("volume", 0), 0, 100, 0)
    sleep_minutes = _clamp_int(raw.get("sleep_minutes", 0), 0, 120, 0)
    speaker_override = str(raw.get("speaker_override") or "").strip()

    # Validate payload type, non-empty media, and 220-byte NDEF limit
    encode_shard_payload(
        action_type,
        media,
        volume=volume,
        sleep_minutes=sleep_minutes,
        speaker=speaker_override or None,
    )

    raw_id = str(raw.get("id") or "").strip()
    shard_id = raw_id if raw_id else uuid.uuid4().hex[:12]

    title = str(raw.get("title") or "").strip() or media
    subtitle = str(raw.get("subtitle") or "").strip()
    uid = normalize_uid(raw.get("uid"))

    artwork_url = str(raw.get("artwork_url") or "").strip()
    if len(artwork_url) > MAX_ARTWORK_DATA_URL_CHARS:
        raise ValueError("Artwork image is too large; please use a smaller image")

    stamp = now_iso or _utc_now_iso()
    created_at = str(raw.get("created_at") or "").strip() or stamp
    updated_at = str(now_iso or raw.get("updated_at") or stamp).strip() or stamp

    return {
        "id": shard_id,
        "title": title,
        "subtitle": subtitle,
        "action_type": action_type,
        "media": media,
        "volume": volume,
        "sleep_minutes": sleep_minutes,
        "speaker_override": speaker_override,
        "uid": uid,
        "artwork_url": artwork_url,
        "card_style": normalize_card_style(raw.get("card_style")),
        "favorite": bool(raw.get("favorite", False)),
        "tags": normalize_tags(raw.get("tags")),
        "burned_at": str(raw.get("burned_at") or "").strip(),
        "printed_at": str(raw.get("printed_at") or "").strip(),
        "last_seen_at": str(raw.get("last_seen_at") or "").strip(),
        "last_seen_room": str(raw.get("last_seen_room") or "").strip(),
        "last_seen_device_id": str(raw.get("last_seen_device_id") or "").strip(),
        "created_at": created_at,
        "updated_at": updated_at,
    }


def upsert_shard_item(
    items: list[dict[str, Any]],
    payload: dict[str, Any],
    *,
    now_iso: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Insert or update a shard item, enforcing unique NFC UID assignment."""
    stamp = now_iso or _utc_now_iso()
    incoming_id = str(payload.get("id") or "").strip()
    existing_item = next(
        (it for it in items if incoming_id and it.get("id") == incoming_id),
        None,
    )

    merged_input = dict(payload)
    if existing_item is not None:
        if not merged_input.get("created_at"):
            merged_input["created_at"] = existing_item.get("created_at") or stamp
        for keep_key in (
            "favorite",
            "tags",
            "burned_at",
            "printed_at",
            "last_seen_at",
            "last_seen_room",
            "last_seen_device_id",
        ):
            if keep_key not in merged_input and keep_key in existing_item:
                merged_input[keep_key] = existing_item[keep_key]

    saved = normalize_shard_item(merged_input, now_iso=stamp)
    saved_id = saved["id"]
    saved_uid = saved["uid"]

    new_items: list[dict[str, Any]] = []
    replaced = False
    for it in items:
        item_copy = dict(it)
        if item_copy.get("id") == saved_id:
            new_items.append(saved)
            replaced = True
            continue
        if saved_uid and normalize_uid(item_copy.get("uid")) == saved_uid:
            item_copy["uid"] = ""
            item_copy["updated_at"] = stamp
        new_items.append(item_copy)

    if not replaced:
        new_items.insert(0, saved)

    return new_items, saved


def delete_shard_item(
    items: list[dict[str, Any]], shard_id: str
) -> tuple[list[dict[str, Any]], bool]:
    """Remove a shard item by ID. Returns ``(new_items, deleted)``."""
    target = str(shard_id or "").strip()
    if not target:
        return list(items), False
    filtered = [it for it in items if it.get("id") != target]
    return filtered, len(filtered) != len(items)


def find_shard_by_uid(
    items: list[dict[str, Any]], raw_uid: str | None
) -> dict[str, Any] | None:
    """Find a saved RuneShard matching a physical NFC tag UID (format-agnostic)."""
    norm = normalize_uid(raw_uid)
    if not norm:
        return None
    for it in items:
        if normalize_uid(it.get("uid")) == norm:
            return it
    return None


def find_shard_by_payload(
    items: list[dict[str, Any]], action_type: str | None, media: str | None
) -> dict[str, Any] | None:
    """Find a saved RuneShard matching ``(action_type, media)`` case-insensitively."""
    t = str(action_type or "").strip().lower()
    m = str(media or "").strip().lower()
    if not t or not m:
        return None
    for it in items:
        if (
            str(it.get("action_type") or "").strip().lower() == t
            and str(it.get("media") or "").strip().lower() == m
        ):
            return it
    return None


def merge_library_import(
    existing_items: list[dict[str, Any]],
    incoming_items: list[Any],
    *,
    replace: bool = False,
    now_iso: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Merge or replace Library items from an imported JSON backup."""
    stamp = now_iso or _utc_now_iso()
    working: list[dict[str, Any]] = [] if replace else [dict(it) for it in existing_items]
    existing_ids = {str(it.get("id") or "") for it in working}
    stats = {"added": 0, "updated": 0, "skipped": 0}
    for raw in incoming_items:
        try:
            incoming_id = str(raw.get("id") or "").strip() if isinstance(raw, dict) else ""
            was_existing = bool(incoming_id and incoming_id in existing_ids)
            working, saved = upsert_shard_item(working, raw, now_iso=stamp)
            existing_ids.add(str(saved["id"]))
            if was_existing:
                stats["updated"] += 1
            else:
                stats["added"] += 1
        except (ValueError, TypeError):
            stats["skipped"] += 1
    return working, stats


def normalize_activity_entry(
    raw: dict[str, Any], *, now_iso: str | None = None
) -> dict[str, Any]:
    """Normalize a single persisted NFC scan / burn activity log entry."""
    src = raw if isinstance(raw, dict) else {}
    stamp = str(src.get("timestamp") or now_iso or _utc_now_iso()).strip()
    return {
        "id": str(src.get("id") or uuid.uuid4().hex[:10]),
        "timestamp": stamp,
        "device_id": str(src.get("device_id") or "").strip(),
        "device_name": str(src.get("device_name") or "").strip(),
        "room": str(src.get("room") or src.get("device_name") or "Unknown").strip(),
        "action_type": str(src.get("action_type") or src.get("type") or "").strip().lower(),
        "media": str(src.get("media") or "").strip(),
        "title": str(src.get("title") or src.get("media") or "Unknown Tag").strip(),
        "uid": normalize_uid(src.get("uid") or src.get("tag_uid")),
        "tag_type": str(src.get("tag_type") or "").strip(),
        "status": str(src.get("status") or "played").strip().lower(),
        "library_id": str(src.get("library_id") or "").strip(),
    }


def append_activity_entry(
    entries: list[dict[str, Any]],
    entry: dict[str, Any],
    *,
    max_entries: int = MAX_ACTIVITY_LOG,
    now_iso: str | None = None,
) -> list[dict[str, Any]]:
    """Prepend a normalized activity log entry and cap to ``max_entries``."""
    norm = normalize_activity_entry(entry, now_iso=now_iso)
    out = [norm, *[dict(e) for e in (entries or [])]]
    return out[: max(1, int(max_entries))]


def parse_semver_tuple(raw: str | None) -> tuple[int, int, int, int, int] | None:
    """Parse ``v0.1.0-beta.34`` or ``0.1.0`` into a comparable tuple."""
    text = str(raw or "").strip().lstrip("vV")
    if not text:
        return None
    m = re.match(r"^(\d+)\.(\d+)\.(\d+)(?:-(?:beta|alpha|rc)\.?(\d+))?", text, re.I)
    if not m:
        return None
    major, minor, patch = int(m.group(1)), int(m.group(2)), int(m.group(3))
    pre_raw = m.group(4)
    if pre_raw is None:
        return (major, minor, patch, 1, 0)
    return (major, minor, patch, 0, int(pre_raw))


def parse_esphome_compile_time(sw_version: str | None) -> datetime | None:
    """Extract UTC compile datetime from ESPHome ``sw_version`` strings."""
    text = str(sw_version or "").strip()
    if not text:
        return None
    m = re.search(r"\(([A-Za-z]{3}\s+\d{1,2}\s+\d{4},\s*\d{2}:\d{2}:\d{2})\)", text)
    if not m:
        return None
    try:
        return datetime.strptime(m.group(1), "%b %d %Y, %H:%M:%S").replace(
            tzinfo=timezone.utc
        )
    except ValueError:
        return None


def _parse_iso_utc(raw: str | None) -> datetime | None:
    text = str(raw or "").strip()
    if not text:
        return None
    try:
        norm = text[:-1] + "+00:00" if text.endswith("Z") else text
        dt = datetime.fromisoformat(norm)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def check_firmware_update(
    hw_version: str | None,
    sw_version: str | None,
    latest_tag: str | None,
    latest_firmware_iso: str | None,
) -> dict[str, Any]:
    """Compare an ESPHome device's installed version/build time against latest."""
    installed_label = str(hw_version or "").strip()
    latest_label = str(latest_tag or "").strip()
    if not latest_label:
        return {
            "update_available": False,
            "installed": installed_label,
            "latest": "",
            "reason": "",
        }

    inst_ver = parse_semver_tuple(installed_label)
    lat_ver = parse_semver_tuple(latest_label)
    # Compare base major.minor.patch when comparing firmware project version vs release tag
    if inst_ver and lat_ver and inst_ver[:3] < lat_ver[:3]:
        return {
            "update_available": True,
            "installed": installed_label,
            "latest": latest_label,
            "reason": "newer_version",
        }
    if inst_ver and lat_ver and inst_ver[:3] > lat_ver[:3]:
        return {
            "update_available": False,
            "installed": installed_label,
            "latest": latest_label,
            "reason": "",
        }

    # Same base version: compare compile timestamp against latest firmware commit timestamp
    fw_dt = _parse_iso_utc(latest_firmware_iso)
    build_dt = parse_esphome_compile_time(sw_version)
    if fw_dt and build_dt:
        # 15-minute grace window so CI build/release timestamps don't self-flag
        if (fw_dt - build_dt).total_seconds() > 900:
            return {
                "update_available": True,
                "installed": installed_label or build_dt.strftime("%Y-%m-%d"),
                "latest": latest_label,
                "reason": "newer_build",
            }
    return {
        "update_available": False,
        "installed": installed_label,
        "latest": latest_label,
        "reason": "",
    }


def filter_shard_items(
    items: list[dict[str, Any]],
    *,
    query: str = "",
    category: str = "all",
) -> list[dict[str, Any]]:
    """Filter library shards by category and case-insensitive substring query."""
    cat = str(category or "all").strip().lower()
    if cat not in VALID_LIBRARY_CATEGORIES:
        cat = "all"
    needle = str(query or "").strip().lower()

    results: list[dict[str, Any]] = []
    for it in items:
        if cat != "all" and library_category_for_type(it.get("action_type", "")) != cat:
            continue
        if needle:
            haystack = " ".join(
                str(it.get(field) or "")
                for field in ("title", "subtitle", "media", "uid", "action_type")
            ).lower()
            if needle not in haystack:
                continue
        results.append(it)
    return results


def shard_item_to_payload(item: dict[str, Any]) -> ShardPayload:
    """Convert a saved Library item into an executable ``ShardPayload``."""
    speaker = str(item.get("speaker_override") or "").strip() or None
    return ShardPayload(
        type=str(item["action_type"]).strip().lower(),
        media=str(item["media"]).strip(),
        volume=_clamp_int(item.get("volume", 0), 0, 100, 0),
        sleep_minutes=_clamp_int(item.get("sleep_minutes", 0), 0, 120, 0),
        speaker=speaker,
        raw=shard_item_to_ndef_string(item),
    )


def shard_item_to_ndef_string(item: dict[str, Any]) -> str:
    """Encode a saved Library item into its compact NDEF string payload."""
    speaker = str(item.get("speaker_override") or "").strip() or None
    return encode_shard_payload(
        item["action_type"],
        item["media"],
        volume=_clamp_int(item.get("volume", 0), 0, 100, 0),
        sleep_minutes=_clamp_int(item.get("sleep_minutes", 0), 0, 120, 0),
        speaker=speaker,
    )
