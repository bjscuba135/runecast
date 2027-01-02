"""Find the exact Plex or Music Assistant item a RuneShard means."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterable, Mapping
from dataclasses import dataclass, field
import logging
from typing import Any

from homeassistant.core import HomeAssistant

from .ndef import PLEX_TYPES, ShardPayload
from .resolver import (
    FOUND,
    MA_ID_TYPES,
    MA_TYPES,
    NOT_FOUND,
    Candidate,
    Match,
    candidate_from_music_assistant,
    candidate_from_plex,
    choose,
    details_for,
    has_id,
    pick_episode,
    same_title,
)

_LOGGER = logging.getLogger(__name__)

UNAVAILABLE = "unavailable"
SEARCH_LIMIT = 25
LIBRARY_LIMIT = 100
FIND_TIMEOUT_SECONDS = 30
# A saved link is only a shortcut, so leave time to search if it is slow
LINK_TIMEOUT_SECONDS = 5
_PLURALS = {kind: f"{kind}s" for kind in set(MA_TYPES.values())}
_PLAYLISTS = {"playlist", "playlist_shuffle"}


@dataclass(frozen=True)
class Found:
    """What to play, or why it can't be played."""

    status: str
    play_id: str = ""
    detail: str = ""
    # The film or show itself, even when an episode of it is played
    link: str = ""
    title: str = ""
    # What the Library should remember about the item
    remember: dict[str, Any] = field(default_factory=dict)


def collect_live_plex_apis(hass: HomeAssistant) -> list[Any]:
    """Collect deduplicated live ``plexapi.server.PlexServer`` instances from HA."""
    apis: list[Any] = []
    seen: set[int] = set()

    def _add(obj: Any) -> None:
        if obj is None:
            return
        api = getattr(obj, "_plex_server", None) or obj
        if not hasattr(api, "library") or id(api) in seen:
            return
        seen.add(id(api))
        apis.append(api)

    for entry in hass.config_entries.async_entries("plex"):
        _add(getattr(entry, "runtime_data", None))

    plex_data = hass.data.get("plex")
    servers = (
        plex_data.get("servers")
        if isinstance(plex_data, Mapping)
        else getattr(plex_data, "servers", None)
    )
    if isinstance(servers, Mapping):
        for plex_server in servers.values():
            _add(plex_server)

    return apis


def can_find(hass: HomeAssistant, shard: ShardPayload) -> bool:
    """Whether RuneCast looks this shard up before playing it."""
    if shard.type in PLEX_TYPES:
        return True
    return (
        shard.type in MA_TYPES
        and "://" not in shard.media
        and hass.services.has_service("music_assistant", "play_media")
    )


async def async_find(
    hass: HomeAssistant, shard: ShardPayload, *, library: str = "", link: str = ""
) -> Found:
    """Find the item a shard means. ``link`` is the Library's saved link."""
    try:
        async with asyncio.timeout(FIND_TIMEOUT_SECONDS):
            if shard.type in PLEX_TYPES:
                apis = collect_live_plex_apis(hass)
                if not apis:
                    return Found(UNAVAILABLE, detail="Plex isn't connected to Home Assistant")
                return await hass.async_add_executor_job(
                    find_in_plex, apis, shard, library, link
                )
            return await _find_in_music_assistant(hass, shard, link)
    except TimeoutError:
        return Found(UNAVAILABLE, detail="The media server took too long to answer")
    except Exception as err:  # noqa: BLE001 - both servers raise many types
        _LOGGER.debug("Media lookup failed", exc_info=True)
        return Found(UNAVAILABLE, detail=str(err) or type(err).__name__)


# --- Plex --------------------------------------------------------------------


def find_in_plex(
    apis: list[Any], shard: ShardPayload, default_library: str, link: str
) -> Found:
    """Find a film or episode. Runs in a worker thread."""
    library, title, season, number = shard.plex_spec(default_library)
    kind = "movie" if shard.type == "plex_film" else "show"

    match = _check_plex_link(apis, shard, title, kind, link)
    if match is None:
        sections = [
            (api.machineIdentifier, section)
            for api in apis
            for section in api.library.sections()
            if section.type == kind and section.title.casefold() == library.casefold()
        ]
        if not sections:
            return Found(NOT_FOUND, detail=f"Plex has no library called {library}")
        match = _search_plex(sections, shard, title)
    if match.candidate is None:
        return Found(match.status, detail=match.detail)

    chosen = match.candidate
    play_id = f"{chosen.link}?resume=1"
    if shard.type == "plex_shuffle":
        play_id = f"{chosen.link}?shuffle=1"
    elif kind == "show":
        episode = pick_episode(shard.type, chosen.item.episodes(), season, number)
        if episode is None:
            wanted = {
                "plex_season": f"season {season}",
                "plex_episode": f"season {season} episode {number}",
            }.get(shard.type, "any episodes")
            return Found(NOT_FOUND, detail=f"Plex doesn't have {wanted} of {chosen.title}")
        server = chosen.link.rsplit("/", 1)[0]
        play_id = f"{server}/{episode.ratingKey}?resume=1"
    return Found(
        FOUND,
        play_id,
        link=chosen.link,
        title=chosen.title,
        remember=details_for(chosen, shard.type),
    )


def _check_plex_link(
    apis: list[Any], shard: ShardPayload, title: str, kind: str, link: str
) -> Match | None:
    """Return the item a saved link points to, if it is still the right one."""
    server_id, _, key = link.removeprefix("plex://").partition("/")
    if not link.startswith("plex://") or not key.isdigit():
        return None
    for api in apis:
        if api.machineIdentifier != server_id:
            continue
        try:
            item = api.fetchItem(int(key))
        except Exception:  # noqa: BLE001 - deleted, or the library was rebuilt
            return None
        if getattr(item, "type", None) != kind:
            return None
        match = choose(shard, title, [candidate_from_plex(item, server_id)])
        return match if match.status == FOUND else None
    return None


def _search_plex(
    sections: list[tuple[str, Any]], shard: ShardPayload, title: str
) -> Match:
    candidates = [
        candidate_from_plex(item, server_id)
        for server_id, section in sections
        for item in section.search(title=title)
    ]
    if shard.media_id and not any(
        has_id(c, shard.media_id) and same_title(c.title, title, shard.type)
        for c in candidates
    ):
        # The title may be different on this server, so ask for the ID itself
        source, _, value = shard.media_id.partition(":")
        for server_id, section in sections:
            try:
                item = section.getGuid(f"{source}://{value}")
            except Exception:  # noqa: BLE001 - not there, or Plex couldn't look it up
                continue
            if item is not None:
                return Match(FOUND, candidate_from_plex(item, server_id))
    return choose(shard, title, candidates)


# --- Music Assistant ---------------------------------------------------------


def _music_assistant_client(hass: HomeAssistant) -> Any | None:
    """Return the Music Assistant integration's live connection, if it has one."""
    for entry in hass.config_entries.async_entries("music_assistant"):
        client = getattr(getattr(entry, "runtime_data", None), "mass", None)
        if hasattr(client, "send_command"):
            return client
    return None


def _candidates(rows: Any, shard_type: str) -> list[Candidate]:
    found = [
        candidate
        for row in (rows if isinstance(rows, Iterable) else ())
        if (candidate := candidate_from_music_assistant(row, shard_type))
    ]
    # Prefer your own library over the same item on a streaming service
    return sorted(found, key=lambda c: not c.link.startswith("library://"))


async def _find_in_music_assistant(
    hass: HomeAssistant, shard: ShardPayload, link: str
) -> Found:
    kind = MA_TYPES[shard.type]
    client = _music_assistant_client(hass)
    if client is None:
        match = choose(shard, shard.media, await _search_with_action(hass, shard, kind))
    else:
        match = await _search_music_assistant(client, shard, kind, link)
    if match.candidate is None:
        return Found(match.status, detail=match.detail)
    return Found(
        FOUND, match.candidate.link, remember=details_for(match.candidate, shard.type)
    )


async def _search_music_assistant(
    client: Any, shard: ShardPayload, kind: str, link: str
) -> Match:
    async def ask(command: str, **kwargs: Any) -> Any:
        """Ask for something that may not exist, or not on this version."""
        try:
            return await client.send_command(command, **kwargs)
        except Exception as err:  # noqa: BLE001 - includes older servers
            _LOGGER.debug("Music Assistant %s failed: %s", command, err)
            return None

    link_was_slow = False
    if link and "://" in link:
        row = None
        try:
            async with asyncio.timeout(LINK_TIMEOUT_SECONDS):
                row = await ask("music/item_by_uri", uri=link)
        except TimeoutError:
            _LOGGER.debug("Music Assistant was slow to open %s, so searching", link)
            link_was_slow = True
        if (saved := candidate_from_music_assistant(row, shard.type)) is not None:
            if shard.type in _PLAYLISTS:
                # Playlists have no lasting ID and are often renamed
                return Match(FOUND, saved)
            match = choose(shard, shard.media, [saved])
            if match.status == FOUND:
                return match

    match = await _search_for_music(client, ask, shard, kind)
    if link_was_slow and match.status != FOUND:
        # The link may still be right, so don't say the item is missing
        raise TimeoutError
    return match


async def _search_for_music(
    client: Any, ask: Callable[..., Awaitable[Any]], shard: ShardPayload, kind: str
) -> Match:
    library = _candidates(
        await client.send_command(
            f"music/{_PLURALS[kind]}/library_items",
            search=shard.media,
            limit=LIBRARY_LIMIT,
        ),
        shard.type,
    )
    source, _, value = shard.media_id.partition(":")
    if value and not any(
        has_id(c, shard.media_id) and same_title(c.title, shard.media, shard.type)
        for c in library
    ):
        if id_type := MA_ID_TYPES.get((kind, source)):
            row = await ask(
                f"music/{_PLURALS[kind]}/get_by_external_id",
                external_id=value,
                external_id_type=id_type,
            )
            if (by_id := candidate_from_music_assistant(row, shard.type)) is not None:
                return Match(FOUND, by_id)

    match = choose(shard, shard.media, library)
    if match.status != NOT_FOUND:
        return match
    # Not in the library, so try the streaming services as well
    results = await client.send_command(
        "music/search", search_query=shard.media, media_types=[kind], limit=SEARCH_LIMIT
    )
    rows = results.get("radio" if kind == "radio" else _PLURALS[kind]) if results else ()
    return choose(shard, shard.media, _candidates(rows, shard.type))


async def _search_with_action(
    hass: HomeAssistant, shard: ShardPayload, kind: str
) -> list[Candidate]:
    """Search with HA's own action, which gives less detail about each item."""
    found: list[Candidate] = []
    for entry in hass.config_entries.async_loaded_entries("music_assistant"):
        response = await hass.services.async_call(
            "music_assistant",
            "search",
            {
                "config_entry_id": entry.entry_id,
                "name": shard.media,
                "media_type": [kind],
                "limit": SEARCH_LIMIT,
            },
            blocking=True,
            return_response=True,
        )
        rows = (response or {}).get("radio" if kind == "radio" else _PLURALS[kind])
        found.extend(_candidates(rows, shard.type))
    return found

