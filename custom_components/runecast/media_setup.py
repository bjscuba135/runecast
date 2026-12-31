"""The household's Speakers & Screens list.

Kept free of Home Assistant imports so it can be unit tested on its own.
Readers still store plain ``media_player`` entity IDs. This list gives those
entities a name and room, and tells RuneCast how each screen plays Plex.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
import re
from typing import Any

KIND_APPLE_TV = "apple_tv"
KIND_ANDROID_TV = "android_tv"
KIND_DIRECT = "direct"
SCREEN_KINDS = (KIND_APPLE_TV, KIND_ANDROID_TV, KIND_DIRECT)

# Integrations whose players can never show a film
AUDIO_ONLY_PLATFORMS = frozenset(
    {"music_assistant", "alexa_media", "sonos", "esphome", "squeezebox"}
)

_NOT_A_SPEAKER = re.compile(
    r"\b(tv|xbox|playstation|bravia|chromecast|shield|this device)\b", re.IGNORECASE
)
# Music Assistant's stand-ins for a speaker that is usually listed properly too
_STAND_IN_MODELS = {"dashboard display", "aircast", "unknown model", ""}


def _text(value: Any) -> str:
    return str(value or "").strip()


def _entity(value: Any, domain: str = "media_player") -> str:
    text = _text(value)
    return text if text.startswith(f"{domain}.") else ""


def _normalize(raw: Any, *, screens: bool) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    seen_entities: set[str] = set()
    seen_ids: set[str] = set()
    for item in raw if isinstance(raw, (list, tuple)) else []:
        if not isinstance(item, Mapping):
            continue
        entity_id = _entity(item.get("entity_id"))
        if not entity_id or entity_id in seen_entities:
            continue
        item_id = _text(item.get("id")) or entity_id
        if item_id in seen_ids:
            item_id = entity_id
        seen_entities.add(entity_id)
        seen_ids.add(item_id)
        row = {
            "id": item_id,
            "name": _text(item.get("name"))[:60] or entity_id,
            "area_id": _text(item.get("area_id")),
            "entity_id": entity_id,
        }
        if screens:
            kind = _text(item.get("kind"))
            row["kind"] = kind if kind in SCREEN_KINDS else KIND_DIRECT
            row["remote"] = _entity(item.get("remote"), "remote")
            row["plex_player"] = _entity(item.get("plex_player"))
            row["power_entity"] = _text(item.get("power_entity"))
        out.append(row)
    return out


def normalize_speakers(raw: Any) -> list[dict[str, str]]:
    """Return clean speaker rows, dropping blanks and repeats."""
    return _normalize(raw, screens=False)


def normalize_screens(raw: Any) -> list[dict[str, str]]:
    """Return clean screen rows, dropping blanks and repeats."""
    return _normalize(raw, screens=True)


def _model(player: Mapping[str, Any]) -> str:
    return _text(player.get("model")).lower()


def guess_screen_kind(player: Mapping[str, Any]) -> str | None:
    """Return how a player would show films, or None if it isn't a screen."""
    platform = _text(player.get("platform"))
    if platform == "apple_tv":
        # HomePods use the Apple TV integration too
        return None if "homepod" in _model(player) else KIND_APPLE_TV
    if platform == "androidtv_remote":
        return KIND_ANDROID_TV
    if platform == "plex":
        return KIND_DIRECT
    if platform in AUDIO_ONLY_PLATFORMS:
        return None
    if "appletv" in _text(player.get("entity_id")).lower().replace("_", ""):
        return KIND_APPLE_TV
    return None


def make_screen(
    player: Mapping[str, Any], players: Iterable[Mapping[str, Any]] = ()
) -> dict[str, str]:
    """Build a screen row for a player, with its remote and Plex app if known."""
    kind = guess_screen_kind(player) or KIND_DIRECT
    plex_player = ""
    if kind == KIND_ANDROID_TV:
        # "BRAVIA 4K VH2" matches the Plex client "... - BRAVIA VH2"
        words = _model(player).split()
        matches = [
            _text(p.get("entity_id"))
            for p in players
            if p.get("platform") == "plex"
            and words
            and words[-1] in _text(p.get("name")).lower().replace(")", " ").split()
        ]
        plex_player = matches[0] if len(matches) == 1 else ""
    return {
        "id": _text(player.get("entity_id")),
        "name": _text(player.get("name")) or _text(player.get("entity_id")),
        "area_id": _text(player.get("area_id")),
        "entity_id": _text(player.get("entity_id")),
        "kind": kind,
        "remote": _text(player.get("remote")),
        "plex_player": plex_player,
        "power_entity": "",
    }


def make_speaker(player: Mapping[str, Any]) -> dict[str, str]:
    """Build a speaker row for a player."""
    return {
        "id": _text(player.get("entity_id")),
        "name": _text(player.get("name")) or _text(player.get("entity_id")),
        "area_id": _text(player.get("area_id")),
        "entity_id": _text(player.get("entity_id")),
    }


def _group_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()


def _speaker_score(player: Mapping[str, Any]) -> tuple[int, int, int]:
    return (
        2
        if player.get("platform") == "music_assistant"
        and _model(player) not in _STAND_IN_MODELS
        else 1
        if player.get("platform") == "music_assistant"
        else 0,
        0 if player.get("state") in {"unavailable", None} else 1,
        1 if player.get("area_id") else 0,
    )


def suggest_media(
    players: Iterable[Mapping[str, Any]],
) -> dict[str, list[dict[str, str]]]:
    """Suggest one entry per real speaker and screen from every media player."""
    everything = list(players)
    screens = [
        make_screen(p, everything)
        for p in everything
        if guess_screen_kind(p) in {KIND_APPLE_TV, KIND_ANDROID_TV}
    ]

    groups: dict[str, list[Mapping[str, Any]]] = {}
    for p in everything:
        name = _text(p.get("name"))
        platform = _text(p.get("platform"))
        if platform in {"plex", "hass_agent", "dlna_dmr"} or guess_screen_kind(p):
            continue
        if not name or _NOT_A_SPEAKER.search(f"{name} {_model(p)}"):
            continue
        if _text(p.get("device_class")) == "tv" and _model(p) != "dashboard display":
            continue
        if "apple tv" in _model(p):
            continue
        groups.setdefault(_group_key(name), []).append(p)

    speakers: list[dict[str, str]] = []
    for group in groups.values():
        best = max(group, key=_speaker_score)
        # Alexa and similar can't take RuneCast's music unless they are in
        # Music Assistant, so only suggest what can really play a card
        if best.get("platform") not in {"music_assistant", "cast", "sonos"}:
            continue
        row = make_speaker(best)
        if not row["area_id"]:
            row["area_id"] = next(
                (_text(p.get("area_id")) for p in group if p.get("area_id")), ""
            )
        speakers.append(row)

    def _order(row: dict[str, str]) -> str:
        return row["name"].lower()

    return {
        "speakers": sorted(speakers, key=_order),
        "screens": sorted(screens, key=_order),
    }


def starting_media(
    players: Iterable[Mapping[str, Any]],
    readers: Iterable[Mapping[str, Any]],
    default_player: str = "",
    allowed_players: Iterable[str] = (),
    apple_tv_remote: str = "",
) -> dict[str, list[dict[str, str]]]:
    """Build the first list from what the readers and old filter already use."""
    everything = list(players)
    by_id = {_text(p.get("entity_id")): p for p in everything}
    speakers: dict[str, dict[str, str]] = {}
    screens: dict[str, dict[str, str]] = {}

    def _player(entity_id: str) -> Mapping[str, Any]:
        return by_id.get(entity_id) or {"entity_id": entity_id, "name": entity_id}

    def _add(entity_id: str, *, as_screen: bool, power: str = "") -> None:
        if not _entity(entity_id):
            return
        if not as_screen:
            speakers.setdefault(entity_id, make_speaker(_player(entity_id)))
            return
        row = screens.get(entity_id)
        if row is None:
            row = screens[entity_id] = make_screen(_player(entity_id), everything)
            if row["kind"] == KIND_APPLE_TV and not row["remote"]:
                row["remote"] = _entity(apple_tv_remote, "remote")
        if power and not row["power_entity"]:
            row["power_entity"] = power

    for cfg in readers:
        target = _text(cfg.get("target_player"))
        _add(target, as_screen=guess_screen_kind(_player(target)) is not None)
        _add(
            _text(cfg.get("video_player")),
            as_screen=True,
            power=_text(cfg.get("tv_power_entity")),
        )
    _add(_text(default_player), as_screen=False)
    for entity_id in allowed_players or ():
        target = _text(entity_id)
        is_screen = guess_screen_kind(_player(target)) is not None
        _add(target, as_screen=is_screen)
    return {"speakers": list(speakers.values()), "screens": list(screens.values())}


def entity_changes(
    before: Iterable[Mapping[str, str]], after: Iterable[Mapping[str, str]]
) -> dict[str, str]:
    """Return ``{old entity: new entity}`` for rows pointed at another player."""
    old = {row["id"]: row["entity_id"] for row in before}
    return {
        old[row["id"]]: row["entity_id"]
        for row in after
        if row["id"] in old and old[row["id"]] != row["entity_id"]
    }
