"""Pure-Python rules for deciding which media item a RuneShard means.

Kept free of Home Assistant runtime imports so unit tests can run cleanly
in any standard Python environment.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any
import unicodedata

from .ndef import MEDIA_ID_SOURCES, PLEX_TYPES, ShardPayload

FOUND = "found"
NOT_FOUND = "not_found"
AMBIGUOUS = "ambiguous"

# A different ID from these sources always means a different film or show. Albums
# and books can have several valid IDs, so theirs are only used to confirm.
_STRICT_SOURCES = frozenset({"imdb", "tmdb", "tvdb"})
# Several editions by the same artist or station are the same thing to a listener
_EDITIONS_OK = frozenset({"album", "track", "artist", "radio"})
_QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})


@dataclass(frozen=True)
class Candidate:
    """A media item that might be the one a card means."""

    title: str
    link: str
    by: tuple[str, ...] = ()
    year: int = 0
    ids: Mapping[str, frozenset[str]] = field(default_factory=dict)
    narrators: tuple[str, ...] = ()
    item: Any = None

    @property
    def label(self) -> str:
        """Describe this item to a person."""
        extra = ", ".join(p for p in (" & ".join(self.by), str(self.year or "")) if p)
        return f"{self.title} ({extra})" if extra else self.title


@dataclass(frozen=True)
class Match:
    """The outcome of looking for a card's media."""

    status: str
    candidate: Candidate | None = None
    detail: str = ""


def fold(text: Any) -> str:
    """Normalise text so that case, spacing and quote style don't matter."""
    plain = unicodedata.normalize("NFKC", str(text or "")).translate(_QUOTES)
    return " ".join(plain.casefold().split())


def main_title(title: str, shard_type: str) -> str:
    """Drop the subtitle Music Assistant adds to audiobook names."""
    return title.split(" | ", 1)[0].strip() if shard_type == "audiobook" else title


def same_title(one: str, two: str, shard_type: str) -> bool:
    """Whether two titles name the same thing."""
    return fold(main_title(one, shard_type)) == fold(main_title(two, shard_type))


def has_id(candidate: Candidate, media_id: str) -> bool:
    """Whether an item carries this ``source:value`` ID."""
    source, _, value = media_id.partition(":")
    return bool(value) and value.casefold() in {
        known.casefold() for known in candidate.ids.get(source, ())
    }


def _prefer(items: list[Candidate], known: Any, matches: Any) -> list[Candidate]:
    """Keep items that match a detail, or else those that don't give it."""
    return [c for c in items if known(c) and matches(c)] or [
        c for c in items if not known(c)
    ]


def _describe(shard: ShardPayload, title: str) -> str:
    extra = ", ".join(p for p in (shard.by, str(shard.year or "")) if p)
    return f"{title} ({extra})" if extra else title


def choose(
    shard: ShardPayload, title: str, candidates: Iterable[Candidate]
) -> Match:
    """Pick the item a card means, or explain why there isn't exactly one."""
    named = [c for c in candidates if same_title(c.title, title, shard.type)]
    source = shard.media_id.partition(":")[0]
    if shard.media_id:
        if confirmed := [c for c in named if has_id(c, shard.media_id)]:
            return Match(FOUND, confirmed[0])
        if source in _STRICT_SOURCES:
            named = [c for c in named if not c.ids.get(source)]
    if shard.by:
        wanted = fold(shard.by)
        named = _prefer(
            named,
            lambda c: bool(c.by),
            lambda c: wanted in {fold(name) for name in c.by}
            or wanted == fold(", ".join(c.by)),
        )
    if shard.year:
        exact = _prefer(named, lambda c: bool(c.year), lambda c: c.year == shard.year)
        # Reissues often carry a different year, but a remake is a different film
        named = exact if shard.type in PLEX_TYPES else exact or named

    if not named:
        return Match(NOT_FOUND, detail=f"Couldn't find {_describe(shard, title)}")
    if len({_identity(c, shard.type) for c in named}) > 1:
        options = "; ".join(list(dict.fromkeys(c.label for c in named))[:4])
        return Match(
            AMBIGUOUS,
            detail=f"More than one match for {_describe(shard, title)}: {options}. "
            "Pick the right one in the Studio and reforge the shard.",
        )
    return Match(FOUND, named[0])


def _identity(candidate: Candidate, shard_type: str) -> tuple[Any, ...]:
    """Items that share this are the same thing as far as a card is concerned."""
    by = tuple(sorted(fold(name) for name in candidate.by))
    if shard_type in _EDITIONS_OK:
        return (by,)
    if shard_type == "audiobook":
        return (by, tuple(sorted(fold(name) for name in candidate.narrators)))
    if shard_type in PLEX_TYPES:
        ids = candidate.ids.get("imdb") or candidate.ids.get("tmdb") or frozenset()
        return (candidate.year, tuple(sorted(ids)))
    if shard_type in {"podcast", "podcast_latest"}:
        return (by,)
    return (candidate.link,)


# --- Music Assistant ---------------------------------------------------------

# Shard type -> Music Assistant's name for that kind of item
MA_TYPES: dict[str, str] = {
    "album": "album",
    "playlist": "playlist",
    "playlist_shuffle": "playlist",
    "audiobook": "audiobook",
    "artist": "artist",
    "track": "track",
    "podcast": "podcast",
    "podcast_latest": "podcast",
    "radio": "radio",
}
# Music Assistant's name for each ID it can look up directly
MA_ID_TYPES: dict[tuple[str, str], str] = {
    ("album", "mbid"): "musicbrainz_releasegroupid",
    ("artist", "mbid"): "musicbrainz_artistid",
    ("track", "mbid"): "musicbrainz_recordingid",
}


def candidate_from_music_assistant(row: Any, shard_type: str) -> Candidate | None:
    """Turn a Music Assistant item (as a dictionary) into a candidate."""
    if not isinstance(row, Mapping):
        return None
    title, link = str(row.get("name") or "").strip(), str(row.get("uri") or "").strip()
    if not title or not link:
        return None

    def names(key: str) -> tuple[str, ...]:
        found = [
            str(entry.get("name") or "") if isinstance(entry, Mapping) else str(entry or "")
            for entry in row.get(key) or ()
        ]
        return tuple(name.strip() for name in found if name.strip())

    ids: dict[str, set[str]] = {}
    wanted = MA_ID_TYPES.get((MA_TYPES.get(shard_type, ""), "mbid"))
    for pair in row.get("external_ids") or ():
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            continue
        kind, value = str(pair[0]), str(pair[1])
        if kind == wanted:
            ids.setdefault("mbid", set()).add(value)
        elif kind in {"asin", "isbn"} and shard_type == "audiobook":
            ids.setdefault(kind, set()).add(value)
    if shard_type in {"podcast", "podcast_latest"}:
        # The iTunes and gPodder providers use the feed address as their item ID
        for mapping in row.get("provider_mappings") or ():
            item_id = str(mapping.get("item_id") or "") if isinstance(mapping, Mapping) else ""
            if item_id.startswith(("http://", "https://")):
                ids.setdefault("feed", set()).add(item_id)

    year = row.get("year")
    return Candidate(
        title=title,
        link=link,
        by=names("artists") or names("authors"),
        year=year if isinstance(year, int) else 0,
        ids={source: frozenset(values) for source, values in ids.items()},
        narrators=names("narrators"),
    )


# --- Plex --------------------------------------------------------------------


def candidate_from_plex(item: Any, server_id: str) -> Candidate:
    """Turn a ``plexapi`` film or show into a candidate."""
    ids: dict[str, set[str]] = {}
    for guid in getattr(item, "guids", None) or ():
        source, _, value = str(getattr(guid, "id", "") or "").partition("://")
        if source in _STRICT_SOURCES and value:
            ids.setdefault(source, set()).add(value)
    year = getattr(item, "year", None)
    return Candidate(
        title=str(getattr(item, "title", "") or ""),
        link=f"plex://{server_id}/{item.ratingKey}",
        year=year if isinstance(year, int) else 0,
        ids={source: frozenset(values) for source, values in ids.items()},
        item=item,
    )


def pick_episode(
    shard_type: str, episodes: Iterable[Any], season: int | None, number: int | None
) -> Any | None:
    """Choose which episode a TV card plays, or None if it isn't there."""
    rows = sorted(
        (ep for ep in episodes if isinstance(getattr(ep, "index", None), int)),
        key=lambda ep: (ep.parentIndex or 0, ep.index),
    )
    if shard_type == "plex_episode":
        return next(
            (ep for ep in rows if ep.parentIndex == season and ep.index == number), None
        )
    if shard_type == "plex_season":
        rows = [ep for ep in rows if ep.parentIndex == season]
    else:
        # Specials aren't part of the running order
        rows = [ep for ep in rows if ep.parentIndex] or rows
    unwatched = (ep for ep in rows if not getattr(ep, "isPlayed", False))
    # Once everything has been watched, start again from the beginning
    return next(unwatched, rows[0] if rows else None)


def best_media_id(candidate: Candidate, shard_type: str) -> str:
    """Return the ID to put on a card for this item, or ``""``."""
    for source in MEDIA_ID_SOURCES.get(shard_type, ()):
        if values := candidate.ids.get(source):
            return f"{source}:{sorted(values)[0]}"
    return ""


def details_for(candidate: Candidate, shard_type: str) -> dict[str, Any]:
    """Return what the Library should remember about a matched item."""
    details: dict[str, Any] = {"link": candidate.link}
    if candidate.by and shard_type in {"album", "track", "audiobook"}:
        details["by"] = candidate.by[0]
    if candidate.year:
        details["year"] = candidate.year
    if media_id := best_media_id(candidate, shard_type):
        details["media_id"] = media_id
    return details
