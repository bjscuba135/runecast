"""Unit tests for finding the exact media a card means."""

from __future__ import annotations

import asyncio
import importlib.util
from pathlib import Path
import sys
import types
from types import SimpleNamespace as NS
import unittest
from unittest import mock

PKG_DIR = Path(__file__).resolve().parents[1] / "custom_components" / "runecast"
fake_pkg = types.ModuleType("runecast_find_test_pkg")
fake_pkg.__path__ = [str(PKG_DIR)]
sys.modules["runecast_find_test_pkg"] = fake_pkg
if importlib.util.find_spec("homeassistant") is None:
    # Only used for type hints
    sys.modules["homeassistant"] = types.ModuleType("homeassistant")
    sys.modules["homeassistant.core"] = types.ModuleType("homeassistant.core")
    sys.modules["homeassistant.core"].HomeAssistant = object
for _name in ("const", "ndef", "resolver", "finder"):
    _spec = importlib.util.spec_from_file_location(
        f"runecast_find_test_pkg.{_name}", PKG_DIR / f"{_name}.py"
    )
    _mod = importlib.util.module_from_spec(_spec)
    sys.modules[f"runecast_find_test_pkg.{_name}"] = _mod
    _spec.loader.exec_module(_mod)
finder = sys.modules["runecast_find_test_pkg.finder"]
Shard = sys.modules["runecast_find_test_pkg.ndef"].ShardPayload


def film(key, title, year=0, imdb="", kind="movie", episodes=()):
    return NS(
        ratingKey=key,
        title=title,
        year=year or None,
        type=kind,
        guids=[NS(id=f"imdb://{imdb}")] if imdb else [],
        episodes=lambda: list(episodes),
    )


class FakePlex:
    """Just enough of plexapi, with a search that matches loosely as Plex does."""

    machineIdentifier = "srv"

    def __init__(self, *items, kind="movie", library="Films"):
        self.items = items
        section = NS(
            title=library,
            type=kind,
            search=lambda title: [i for i in items if title.lower()[:4] in i.title.lower()],
            getGuid=self.guid,
        )
        self.library = NS(sections=lambda: [section])

    def guid(self, wanted):
        return next(i for i in self.items if any(g.id == wanted for g in i.guids))

    def fetchItem(self, key):  # noqa: N802 - plexapi's name
        return next(i for i in self.items if i.ratingKey == key)


def plex(api, shard, link="", library="Films"):
    return finder.find_in_plex([api], shard, library, link)


class TestPlex(unittest.TestCase):
    old = film(1, "Dune", 1984, "tt0087182")
    new = film(2, "Dune", 2021, "tt1160419")

    def test_same_title(self) -> None:
        api = FakePlex(self.old, self.new)
        found = plex(api, Shard("plex_film", "Dune", year=2021))
        self.assertEqual((found.status, found.play_id), ("found", "plex://srv/2?resume=1"))
        self.assertEqual(found.remember["media_id"], "imdb:tt1160419")
        self.assertEqual(
            plex(api, Shard("plex_film", "Dune", media_id="imdb:tt0087182")).play_id,
            "plex://srv/1?resume=1",
        )
        self.assertEqual(plex(api, Shard("plex_film", "Dune")).status, "ambiguous")

    def test_never_settles_for_something_similar(self) -> None:
        api = FakePlex(film(3, "Dune Part Two", 2024), self.old)
        self.assertEqual(plex(api, Shard("plex_film", "Dune", year=2021)).status, "not_found")
        self.assertEqual(
            plex(api, Shard("plex_film", "Dune", media_id="imdb:tt1160419")).status, "not_found"
        )
        self.assertEqual(plex(api, Shard("plex_film", "Elsewhere | Dune")).status, "not_found")

    def test_renamed_film_found_by_id(self) -> None:
        api = FakePlex(film(4, "Dune: Part One", 2021, "tt1160419"))
        self.assertEqual(
            plex(api, Shard("plex_film", "Dune", media_id="imdb:tt1160419")).play_id,
            "plex://srv/4?resume=1",
        )

    def test_saved_link(self) -> None:
        api = FakePlex(self.old, self.new)
        self.assertEqual(
            plex(api, Shard("plex_film", "Dune"), "plex://srv/2").play_id, "plex://srv/2?resume=1"
        )
        # A link that now leads somewhere else, or nowhere, is not trusted
        for link in ("plex://srv/1", "plex://srv/99", "plex://other/2", "library://album/2"):
            self.assertEqual(
                plex(api, Shard("plex_film", "Dune", year=2021), link).play_id,
                "plex://srv/2?resume=1",
                link,
            )

    def test_episodes(self) -> None:
        def ep(key, season, number, played):
            return NS(ratingKey=key, parentIndex=season, index=number, isPlayed=played)

        rows = [ep(10, 0, 1, False), ep(11, 1, 1, True), ep(12, 1, 2, False), ep(13, 2, 1, False)]
        api = FakePlex(film(5, "Firefly", kind="show", episodes=rows), kind="show", library="TV")

        def play(kind, media):
            return plex(api, Shard(kind, media), library="TV")

        self.assertEqual(play("plex_show", "Firefly").play_id, "plex://srv/12?resume=1")
        self.assertEqual(play("plex_season", "Firefly :: S2").play_id, "plex://srv/13?resume=1")
        self.assertEqual(play("plex_episode", "Firefly :: S01E01").play_id, "plex://srv/11?resume=1")
        self.assertEqual(play("plex_shuffle", "Firefly").play_id, "plex://srv/5?shuffle=1")
        self.assertEqual(play("plex_episode", "Firefly :: S09E01").status, "not_found")
        for row in rows:
            row.isPlayed = True
        self.assertEqual(play("plex_show", "Firefly").play_id, "plex://srv/11?resume=1")


def album(uri, name, artist, mbid="", **extra):
    return {
        "uri": uri,
        "name": name,
        "artists": [{"name": artist}],
        "external_ids": [["musicbrainz_releasegroupid", mbid]] if mbid else [],
        **extra,
    }


class FakeMusic:
    """Just enough of the Music Assistant client."""

    def __init__(self, library=(), streaming=(), old_server=False):
        self.library, self.streaming, self.old_server = library, streaming, old_server

    async def send_command(self, command, **kwargs):
        if command == "music/item_by_uri":
            return next(row for row in self.library if row["uri"] == kwargs["uri"])
        if command.endswith("/library_items"):
            wanted = kwargs["search"].lower()
            return [row for row in self.library if wanted in row["name"].lower()]
        if command.endswith("/get_by_external_id"):
            if self.old_server:
                raise ValueError("Invalid command")
            pair = [kwargs["external_id_type"], kwargs["external_id"]]
            return next((r for r in self.library if pair in r["external_ids"]), None)
        if command == "music/search":
            kind = kwargs["media_types"][0]
            return {"radio" if kind == "radio" else f"{kind}s": self.streaming}
        raise AssertionError(command)


def music(client, shard, link=""):
    hass = NS(config_entries=NS(async_entries=lambda _d: [NS(runtime_data=NS(mass=client))]))
    return asyncio.run(finder.async_find(hass, shard, link=link))


class TestMusic(unittest.TestCase):
    one = album("library://album/1", "Greatest Hits", "Queen", "aaa")
    two = album("library://album/2", "Greatest Hits", "ABBA", "bbb")

    def test_same_title(self) -> None:
        client = FakeMusic([self.one, self.two])
        self.assertEqual(
            music(client, Shard("album", "greatest hits", by="Abba")).play_id, "library://album/2"
        )
        self.assertEqual(
            music(client, Shard("album", "Greatest Hits", media_id="mbid:aaa")).play_id,
            "library://album/1",
        )
        self.assertEqual(music(client, Shard("album", "Greatest Hits")).status, "ambiguous")
        self.assertEqual(
            music(client, Shard("album", "Greatest Hits", by="Cher")).status, "not_found"
        )

    def test_never_plays_the_first_loose_result(self) -> None:
        client = FakeMusic(streaming=[album("spotify://album/9", "Blue Train", "John Coltrane")])
        self.assertEqual(music(client, Shard("album", "Blue")).status, "not_found")

    def test_library_first_then_streaming(self) -> None:
        streaming = [album("spotify://album/9", "Greatest Hits", "Queen")]
        shard = Shard("album", "Greatest Hits", by="Queen")
        self.assertEqual(music(FakeMusic([self.one], streaming), shard).play_id, "library://album/1")
        self.assertEqual(music(FakeMusic([], streaming), shard).play_id, "spotify://album/9")

    def test_renamed_album_found_by_id(self) -> None:
        renamed = album("library://album/1", "Greatest Hits (Remastered)", "Queen", "aaa")
        shard = Shard("album", "Greatest Hits", by="Queen", media_id="mbid:aaa")
        self.assertEqual(music(FakeMusic([renamed]), shard).play_id, "library://album/1")
        self.assertEqual(music(FakeMusic([renamed], old_server=True), shard).status, "not_found")

    def test_audiobook_subtitle_and_author(self) -> None:
        def book(key, name, author):
            return {"uri": f"library://audiobook/{key}", "name": name, "authors": [author]}

        client = FakeMusic(
            [book(1, "It | A Novel", "Stephen King"), book(2, "It", "Alexa Chung")]
        )
        self.assertEqual(
            music(client, Shard("audiobook", "It", by="Stephen King")).play_id,
            "library://audiobook/1",
        )
        self.assertEqual(music(client, Shard("audiobook", "It")).status, "ambiguous")

    def test_podcast_feed_address(self) -> None:
        def show(key, feed):
            return {
                "uri": f"library://podcast/{key}",
                "name": "The Daily",
                "provider_mappings": [{"item_id": feed}],
            }

        client = FakeMusic([show(1, "https://a.example/rss"), show(2, "https://b.example/rss")])
        found = music(
            client, Shard("podcast", "The Daily", media_id="feed:https://b.example/rss")
        )
        self.assertEqual(found.play_id, "library://podcast/2")
        self.assertEqual(found.remember["media_id"], "feed:https://b.example/rss")

    def test_renamed_playlist_still_plays_from_its_link(self) -> None:
        client = FakeMusic([{"uri": "library://playlist/3", "name": "Sunday Jazz"}])
        shard = Shard("playlist_shuffle", "Evening Jazz")
        self.assertEqual(music(client, shard, "library://playlist/3").play_id, "library://playlist/3")
        self.assertEqual(music(client, shard).status, "not_found")

    def test_slow_link_falls_back_to_a_search(self) -> None:
        class SlowLink(FakeMusic):
            async def send_command(self, command, **kwargs):
                if command == "music/item_by_uri":
                    await asyncio.sleep(60)
                return await super().send_command(command, **kwargs)

        client = SlowLink([self.one, self.two])
        link = "library://album/1"
        with mock.patch.object(finder, "LINK_TIMEOUT_SECONDS", 0.01):
            found = music(client, Shard("album", "Greatest Hits", by="Queen"), link)
            self.assertEqual(found.play_id, link)
            # Not missing, or a mix-up: the link just couldn't be checked
            for title in ("Greatest Hits", "Renamed Since"):
                self.assertEqual(music(client, Shard("album", title), link).status, "unavailable")

    def test_a_broken_server_is_not_a_missing_album(self) -> None:
        class Broken:
            async def send_command(self, *_args, **_kwargs):
                raise ConnectionError("offline")

        self.assertEqual(music(Broken(), Shard("album", "Blue")).status, "unavailable")


if __name__ == "__main__":
    unittest.main()
