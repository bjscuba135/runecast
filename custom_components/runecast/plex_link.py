"""Links that open a title's own page in the Plex app.

Plex's 2026 Android TV app can't be told to play something, but it still opens
a film or show from a link, even when it first asks who is watching.
"""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING
from urllib.parse import quote

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


def plex_page_link(server_id: str, rating_key: str | int, *, is_show: bool) -> str:
    """Return the link that opens a film's or show's page."""
    key = quote(f"/library/metadata/{rating_key}", safe="")
    return f"plex://libraries/{server_id}/unmatched/{'tv/' if is_show else ''}{key}"


def same_film(playing: str, wanted: str) -> bool:
    """Whether two film titles match, with or without a year at the end."""

    def _plain(title: str) -> str:
        return re.sub(r"\s*\(\d{4}\)$", "", title.strip()).casefold()

    return bool(_plain(wanted)) and _plain(playing) == _plain(wanted)


def find_plex_page(
    hass: HomeAssistant, library: str, title: str, *, is_show: bool
) -> str:
    """Look a title up in Plex and return its link. Blocking: use an executor."""
    from homeassistant.components.plex.services import process_plex_payload

    query = {"library_name": library, "title": title}
    if is_show:
        query["libtype"] = "show"
    media = process_plex_payload(
        hass,
        "show" if is_show else "movie",
        f"plex://{json.dumps(query)}",
        supports_playqueues=False,
    ).media
    if isinstance(media, list):
        media = media[0]
    return plex_page_link(
        media._server.machineIdentifier, media.ratingKey, is_show=is_show
    )
