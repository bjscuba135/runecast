"""Links that open a title's own page in the Plex app.

Plex's 2026 Android TV app can't be told to play something, but it still opens
a film or show from a link, even when it first asks who is watching.
"""

from __future__ import annotations

import re
from urllib.parse import quote


def plex_page_link(link: str, *, is_show: bool) -> str:
    """Return the link that opens the page of a film or show.

    ``link`` is ``plex://<server>/<key>``, as the finder and the Library store it.
    """
    server_id, _, rating_key = link.removeprefix("plex://").partition("/")
    key = quote(f"/library/metadata/{rating_key}", safe="")
    return f"plex://libraries/{server_id}/unmatched/{'tv/' if is_show else ''}{key}"


def same_film(playing: str, wanted: str) -> bool:
    """Whether two film titles match, with or without a year at the end."""

    def _plain(title: str) -> str:
        return re.sub(r"\s*\(\d{4}\)$", "", title.strip()).casefold()

    return bool(_plain(wanted)) and _plain(playing) == _plain(wanted)
