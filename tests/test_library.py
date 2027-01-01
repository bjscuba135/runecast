"""Unit tests for the pure-Python RuneShard Library helpers."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import types
import unittest

PKG_DIR = Path(__file__).resolve().parents[1] / "custom_components" / "runecast"
fake_pkg = types.ModuleType("runecast_lib_test_pkg")
fake_pkg.__path__ = [str(PKG_DIR)]
sys.modules["runecast_lib_test_pkg"] = fake_pkg

for _name in ("const", "ndef", "library"):
    _spec = importlib.util.spec_from_file_location(
        f"runecast_lib_test_pkg.{_name}", PKG_DIR / f"{_name}.py"
    )
    _mod = importlib.util.module_from_spec(_spec)
    sys.modules[f"runecast_lib_test_pkg.{_name}"] = _mod
    _spec.loader.exec_module(_mod)

lib_mod = sys.modules["runecast_lib_test_pkg.library"]
MAX_ARTWORK_DATA_URL_CHARS = lib_mod.MAX_ARTWORK_DATA_URL_CHARS
classify_nfc_tag = lib_mod.classify_nfc_tag
default_style_for_category = lib_mod.default_style_for_category
delete_shard_item = lib_mod.delete_shard_item
extract_google_books_cover_candidates = lib_mod.extract_google_books_cover_candidates
extract_openlibrary_cover_candidates = lib_mod.extract_openlibrary_cover_candidates
extract_plex_search_candidates = lib_mod.extract_plex_search_candidates
extract_plex_section_keys = lib_mod.extract_plex_section_keys
filter_shard_items = lib_mod.filter_shard_items
find_shard_by_uid = lib_mod.find_shard_by_uid
library_category_for_type = lib_mod.library_category_for_type
normalize_card_style = lib_mod.normalize_card_style
normalize_default_styles = lib_mod.normalize_default_styles
normalize_shard_item = lib_mod.normalize_shard_item
normalize_uid = lib_mod.normalize_uid
shard_item_to_ndef_string = lib_mod.shard_item_to_ndef_string
shard_item_to_payload = lib_mod.shard_item_to_payload
simplify_artwork_query = lib_mod.simplify_artwork_query
upsert_shard_item = lib_mod.upsert_shard_item


class TestRuneShardLibrary(unittest.TestCase):
    def test_normalize_uid(self) -> None:
        self.assertEqual(normalize_uid("a9:e7-a2 e6"), "A9E7A2E6")
        self.assertEqual(normalize_uid("04.ab_cd:ef"), "04ABCDEF")
        self.assertEqual(normalize_uid(None), "")
        self.assertEqual(normalize_uid("   "), "")
        self.assertEqual(normalize_uid("unknown"), "")
        self.assertEqual(normalize_uid("UNAVAILABLE"), "")
        self.assertEqual(normalize_uid("none"), "")

    def test_normalize_card_style(self) -> None:
        defaults = normalize_card_style(None)
        self.assertEqual(
            defaults,
            {
                "layout": "obsidian",
                "fit": "auto",
                "accent": "",
                "zoom": 1.0,
                "offset_x": 0,
                "offset_y": 0,
                "show_title": True,
                "show_subtitle": True,
            },
        )
        cinema = normalize_card_style({"layout": "cinema"})
        self.assertEqual(cinema["layout"], "cinema")
        self.assertFalse(cinema["show_title"])
        self.assertFalse(cinema["show_subtitle"])

        cinema_override = normalize_card_style(
            {"layout": "cinema", "show_title": True, "show_subtitle": False}
        )
        self.assertTrue(cinema_override["show_title"])
        self.assertFalse(cinema_override["show_subtitle"])

        custom = normalize_card_style(
            {
                "layout": "POSTER",
                "fit": "CONTAIN",
                "accent": "#ff55aa",
                "zoom": 4.2,
                "offset_x": -99,
                "offset_y": 75,
                "show_title": False,
                "show_subtitle": False,
            }
        )
        self.assertEqual(custom["layout"], "poster")
        self.assertEqual(custom["fit"], "contain")
        self.assertEqual(custom["accent"], "#FF55AA")
        self.assertEqual(custom["zoom"], 2.5)
        self.assertEqual(custom["offset_x"], -50)
        self.assertEqual(custom["offset_y"], 50)
        self.assertFalse(custom["show_title"])
        self.assertFalse(custom["show_subtitle"])

        zoomed_out = normalize_card_style({"fit": "cover", "zoom": 0.75})
        self.assertEqual(zoomed_out["fit"], "cover")
        self.assertEqual(zoomed_out["zoom"], 0.75)

        invalid = normalize_card_style({"layout": "neon", "fit": "stretch", "accent": "red", "zoom": 0.2})
        self.assertEqual(invalid["layout"], "obsidian")
        self.assertEqual(invalid["fit"], "auto")
        self.assertEqual(invalid["accent"], "")
        self.assertEqual(invalid["zoom"], 0.7)
        self.assertTrue(invalid["show_title"])

    def test_default_styles_per_category(self) -> None:
        defaults = normalize_default_styles(None)
        self.assertEqual(
            set(defaults.keys()),
            {"music", "audiobook", "podcast", "film", "tv", "controls", "scene"},
        )
        self.assertEqual(defaults["film"]["layout"], "cinema")
        self.assertFalse(defaults["film"]["show_title"])
        self.assertFalse(defaults["film"]["show_subtitle"])
        self.assertEqual(defaults["tv"]["layout"], "cinema")
        self.assertEqual(defaults["music"]["layout"], "obsidian")
        self.assertEqual(defaults["podcast"]["layout"], "obsidian")
        self.assertTrue(defaults["music"]["show_title"])
        self.assertEqual(default_style_for_category("audiobook")["layout"], "obsidian")
        self.assertEqual(default_style_for_category("podcast")["layout"], "obsidian")

        custom = normalize_default_styles(
            {
                "music": {"layout": "light", "fit": "cover", "show_title": True, "show_subtitle": False},
                "film": {"layout": "obsidian", "fit": "contain", "show_title": True, "accent": "#112233"},
                "bogus": {"layout": "poster"},
            }
        )
        self.assertNotIn("bogus", custom)
        self.assertEqual(custom["music"]["layout"], "light")
        self.assertEqual(custom["music"]["fit"], "cover")
        self.assertFalse(custom["music"]["show_subtitle"])
        self.assertEqual(custom["film"]["layout"], "obsidian")
        self.assertEqual(custom["film"]["accent"], "#112233")
        self.assertEqual(custom["tv"]["layout"], "cinema")

    def test_normalize_shard_item_and_validation(self) -> None:
        item = normalize_shard_item(
            {
                "action_type": "PLEX_FILM",
                "media": "The Fellowship of the Ring",
                "volume": 45,
                "sleep_minutes": 90,
                "uid": "aa-bb-cc-dd",
            },
            now_iso="2026-12-30T12:00:00+00:00",
        )
        self.assertEqual(item["title"], "The Fellowship of the Ring")
        self.assertEqual(item["action_type"], "plex_film")
        self.assertEqual(item["uid"], "AABBCCDD")
        self.assertEqual(item["created_at"], "2026-12-30T12:00:00+00:00")
        self.assertEqual(item["updated_at"], "2026-12-30T12:00:00+00:00")

        with self.assertRaises(ValueError):
            normalize_shard_item({"action_type": "bad_type", "media": "Test"})
        with self.assertRaises(ValueError):
            normalize_shard_item({"action_type": "album", "media": "   "})
        with self.assertRaises(ValueError):
            normalize_shard_item({"action_type": "album", "media": "x" * 440})
        with self.assertRaises(ValueError):
            normalize_shard_item(
                {
                    "action_type": "album",
                    "media": "OK",
                    "artwork_url": "a" * (MAX_ARTWORK_DATA_URL_CHARS + 1),
                }
            )

    def test_upsert_preserves_created_at_and_deduplicates_uid(self) -> None:
        items, first = upsert_shard_item(
            [],
            {
                "id": "card1",
                "action_type": "album",
                "media": "Kind of Blue",
                "uid": "04:11:22:33",
            },
            now_iso="2026-12-30T10:00:00+00:00",
        )
        self.assertEqual(len(items), 1)
        self.assertEqual(first["uid"], "04112233")

        # Update card1 preserves created_at
        items, updated = upsert_shard_item(
            items,
            {
                "id": "card1",
                "action_type": "album",
                "media": "Kind of Blue",
                "title": "Kind of Blue (Remaster)",
                "uid": "04-11-22-33",
            },
            now_iso="2026-12-30T11:00:00+00:00",
        )
        self.assertEqual(len(items), 1)
        self.assertEqual(updated["created_at"], "2026-12-30T10:00:00+00:00")
        self.assertEqual(updated["updated_at"], "2026-12-30T11:00:00+00:00")

        # Adding card2 with the same UID steals UID from card1 cleanly
        items, second = upsert_shard_item(
            items,
            {
                "id": "card2",
                "action_type": "plex_show",
                "media": "Bluey",
                "uid": "04 11 22 33",
            },
            now_iso="2026-12-30T12:00:00+00:00",
        )
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["id"], "card2")
        self.assertEqual(second["uid"], "04112233")
        old_card = next(it for it in items if it["id"] == "card1")
        self.assertEqual(old_card["uid"], "")

    def test_find_filter_delete_and_payload_roundtrip(self) -> None:
        items, a = upsert_shard_item(
            [],
            {"id": "a", "action_type": "plex_film", "media": "Dune", "subtitle": "2021", "uid": "AA-BB-CC-DD"},
        )
        items, _ = upsert_shard_item(
            items,
            {"id": "b", "action_type": "audiobook", "media": "The Hobbit", "volume": 30, "sleep_minutes": 15},
        )
        items, _ = upsert_shard_item(
            items,
            {"id": "c", "action_type": "cmd", "media": "pause"},
        )

        self.assertEqual(library_category_for_type("plex_film"), "film")
        self.assertEqual(library_category_for_type("plex_shuffle"), "tv")
        self.assertEqual(library_category_for_type("plex_season"), "tv")
        self.assertEqual(library_category_for_type("plex_episode"), "tv")
        self.assertEqual(library_category_for_type("podcast"), "podcast")
        self.assertEqual(library_category_for_type("podcast_latest"), "podcast")
        self.assertEqual(library_category_for_type("audiobook"), "audiobook")
        self.assertEqual(library_category_for_type("cmd"), "controls")
        self.assertEqual(library_category_for_type("scene"), "scene")
        self.assertEqual(library_category_for_type("playlist_shuffle"), "music")

        found = find_shard_by_uid(items, "aa:bb cc:dd")
        self.assertIsNotNone(found)
        self.assertEqual(found["id"], a["id"])
        self.assertIsNone(find_shard_by_uid(items, "unavailable"))

        self.assertEqual(len(filter_shard_items(items, category="film")), 1)
        self.assertEqual(len(filter_shard_items(items, query="hobbit")), 1)
        self.assertEqual(len(filter_shard_items(items, query="aabbccdd")), 1)
        self.assertEqual(len(filter_shard_items(items, category="tv", query="dune")), 0)

        hobbit = next(it for it in items if it["id"] == "b")
        payload = shard_item_to_payload(hobbit)
        self.assertEqual(payload.type, "audiobook")
        self.assertEqual(payload.media, "The Hobbit")
        self.assertEqual(payload.volume, 30)
        self.assertEqual(payload.sleep_minutes, 15)
        self.assertTrue(shard_item_to_ndef_string(hobbit).startswith("{"))

        remaining, deleted = delete_shard_item(items, "b")
        self.assertTrue(deleted)
        self.assertEqual(len(remaining), 2)
        remaining2, deleted2 = delete_shard_item(remaining, "missing")
        self.assertFalse(deleted2)
        self.assertEqual(len(remaining2), 2)

    def test_link_problem(self) -> None:
        items = [
            {"id": "a", "title": "Blue", "uid": "A9E7A2E6"},
            {"id": "b", "title": "Dune", "uid": ""},
        ]
        self.assertEqual(lib_mod.link_problem(items, "a", "A9-E7-A2-E6"), "")
        self.assertEqual(lib_mod.link_problem(items, "b", "11223344"), "")
        self.assertIn("already linked to Blue", lib_mod.link_problem(items, "b", "A9:E7:A2:E6"))
        self.assertIn("another shard", lib_mod.link_problem(items, "a", "11223344"))

    def test_classify_nfc_tag(self) -> None:
        mc_hw = classify_nfc_tag("A9-26-9B-E6", "Mifare Classic")
        self.assertEqual(mc_hw["label"], "MIFARE Classic")
        self.assertEqual(mc_hw["tone"], "warn")

        nxp_hw = classify_nfc_tag("04:11:22:33:44:55:66", "NFC Forum Type 2")
        self.assertEqual(nxp_hw["label"], "NTAG / Type 2 (NXP)")
        self.assertEqual(nxp_hw["tone"], "good")

        t2_hw = classify_nfc_tag("08-11-22-33-44-55-66", "NFC Forum Type 2")
        self.assertEqual(t2_hw["label"], "NFC Forum Type 2")
        self.assertEqual(t2_hw["tone"], "good")

        exact_hw = classify_nfc_tag("04-AA-BB-CC-DD-EE-FF", "NTAG215")
        self.assertEqual(exact_hw["label"], "NTAG215")
        self.assertEqual(exact_hw["tone"], "good")

        # UID-only fallbacks
        self.assertEqual(classify_nfc_tag("04:AA:BB:CC:DD:EE:FF")["label"], "NTAG21x / Type 2 (7B)")
        self.assertEqual(classify_nfc_tag("04:AA:BB:CC:DD:EE:FF")["tone"], "good")
        self.assertEqual(classify_nfc_tag("12:34:56:78:9A:BC:DE")["label"], "NFC Type 2 (7B)")
        self.assertEqual(classify_nfc_tag("A9-E7-A2-E6")["label"], "MIFARE Classic (4B)")
        self.assertEqual(classify_nfc_tag("A9-E7-A2-E6")["tone"], "warn")
        # The readers call every 4-byte card MIFARE Classic, even if they say otherwise
        self.assertEqual(classify_nfc_tag("A9E7A2E6", "Error")["label"], "MIFARE Classic")
        self.assertTrue(lib_mod.is_mifare_classic("A9E7A2E6"))
        self.assertTrue(lib_mod.is_mifare_classic("04AABBCCDDEEFF", "Mifare Classic"))
        self.assertFalse(lib_mod.is_mifare_classic("04AABBCCDDEEFF", "NFC Forum Type 2"))
        self.assertEqual(classify_nfc_tag("0102030405060708090A")["label"], "ISO-14443A (10B)")
        self.assertEqual(classify_nfc_tag("unknown")["label"], "")
        self.assertEqual(classify_nfc_tag("")["label"], "")

    def test_simplify_artwork_query(self) -> None:
        self.assertEqual(simplify_artwork_query("   "), [])
        self.assertEqual(simplify_artwork_query("Dune"), ["Dune"])
        self.assertEqual(
            simplify_artwork_query("Dune: Part Three"),
            ["Dune: Part Three", "Dune Part Three", "Dune"],
        )
        self.assertEqual(
            simplify_artwork_query("Harry Potter (2009)"),
            ["Harry Potter (2009)", "Harry Potter"],
        )
        self.assertEqual(
            simplify_artwork_query("Sci-Fi | Stargate SG-1 :: S03E06"),
            ["Stargate SG-1", "Stargate SG 1"],
        )

    def test_extract_plex_search_candidates(self) -> None:
        hubs_payload = {
            "MediaContainer": {
                "Hub": [
                    {
                        "type": "movie",
                        "Metadata": [
                            {
                                "type": "movie",
                                "title": "Dune",
                                "year": 2021,
                                "librarySectionTitle": "Films",
                                "thumb": "/library/metadata/101/thumb/123",
                            },
                            {
                                # Duplicate should be skipped
                                "type": "movie",
                                "title": "Dune",
                                "year": 2021,
                                "librarySectionTitle": "Films",
                                "thumb": "/library/metadata/101/thumb/123",
                            },
                        ],
                    },
                    {
                        "type": "show",
                        "Metadata": [
                            {
                                "type": "show",
                                "title": "Bluey",
                                "year": 2018,
                                "librarySectionTitle": "TV Shows",
                                "parentThumb": "/library/metadata/202/thumb/456",
                            },
                            {
                                "type": "episode",
                                "title": "Keepy Uppy",
                                "grandparentThumb": "/library/metadata/202/thumb/456",
                            },
                        ],
                    },
                ]
            }
        }

        films = extract_plex_search_candidates(hubs_payload, "plex_film")
        self.assertEqual(len(films), 1)
        self.assertEqual(films[0]["title"], "Dune")
        self.assertEqual(films[0]["subtitle"], "2021 · Films")
        self.assertEqual(films[0]["thumb_path"], "/library/metadata/101/thumb/123")

        shows = extract_plex_search_candidates(hubs_payload, "plex_show")
        self.assertEqual(len(shows), 1)
        self.assertEqual(shows[0]["title"], "Bluey")
        self.assertEqual(shows[0]["thumb_path"], "/library/metadata/202/thumb/456")

        shuffle_shows = extract_plex_search_candidates(hubs_payload, "plex_shuffle")
        self.assertEqual(len(shuffle_shows), 1)

        search_payload = {
            "MediaContainer": {
                "Metadata": [
                    {
                        "type": "season",
                        "title": "Season 1",
                        "librarySectionTitle": "TV Shows",
                        "grandparentThumb": "/library/metadata/303/thumb/789",
                    },
                    {
                        "type": "movie",
                        "title": "No Thumb Movie",
                    },
                ]
            }
        }
        any_hits = extract_plex_search_candidates(search_payload, "")
        self.assertEqual(len(any_hits), 1)
        self.assertEqual(any_hits[0]["thumb_path"], "/library/metadata/303/thumb/789")

        # Directory / Video lists and Hub.type fallback
        alt_payload = {
            "MediaContainer": {
                "Hub": [
                    {
                        "type": "movie",
                        "Video": [
                            {
                                "title": "Arrival",
                                "year": 2016,
                                "thumb": "/library/metadata/404/thumb/111",
                            }
                        ],
                    },
                    {
                        "type": "show",
                        "Directory": [
                            {
                                "title": "Andor",
                                "year": 2022,
                                "thumb": "/library/metadata/505/thumb/222",
                            }
                        ],
                    },
                ]
            }
        }
        self.assertEqual(
            extract_plex_search_candidates(alt_payload, "plex_film")[0]["title"],
            "Arrival",
        )
        self.assertEqual(
            extract_plex_search_candidates(alt_payload, "plex_show")[0]["title"],
            "Andor",
        )

    def test_extract_plex_section_keys(self) -> None:
        sections_payload = {
            "MediaContainer": {
                "Directory": [
                    {"key": "1", "type": "movie", "title": "Films"},
                    {"key": "2", "type": "show", "title": "TV Shows"},
                    {"key": "3", "type": "artist", "title": "Music"},
                    {"key": "4", "type": "photo", "title": "Photos"},
                ]
            }
        }
        self.assertEqual(
            extract_plex_section_keys(sections_payload, "plex_film"),
            [("1", "Films")],
        )
        self.assertEqual(
            extract_plex_section_keys(sections_payload, "plex_show"),
            [("2", "TV Shows")],
        )
        self.assertEqual(
            extract_plex_section_keys(sections_payload, "plex_shuffle"),
            [("2", "TV Shows")],
        )
        self.assertEqual(
            extract_plex_section_keys(sections_payload, ""),
            [("1", "Films"), ("2", "TV Shows"), ("3", "Music")],
        )

    def test_extract_book_cover_candidates(self) -> None:
        ol_payload = {
            "docs": [
                {
                    "title": "Yumi and the Nightmare Painter",
                    "author_name": ["Brandon Sanderson"],
                    "first_publish_year": 2023,
                    "cover_i": 12345678,
                },
                {
                    # Duplicate title + cover_i
                    "title": "Yumi and the Nightmare Painter",
                    "author_name": ["Brandon Sanderson"],
                    "cover_i": 12345678,
                },
                {
                    # Missing cover_i skipped
                    "title": "No Cover Book",
                    "author_name": ["Unknown"],
                },
                {
                    # Invalid cover_i skipped
                    "title": "Bad Cover Book",
                    "cover_i": 0,
                },
            ]
        }
        ol_hits = extract_openlibrary_cover_candidates(ol_payload)
        self.assertEqual(len(ol_hits), 1)
        self.assertEqual(ol_hits[0]["title"], "Yumi and the Nightmare Painter")
        self.assertEqual(ol_hits[0]["subtitle"], "Brandon Sanderson · 2023")
        self.assertEqual(ol_hits[0]["source"], "Book Cover")
        self.assertEqual(
            ol_hits[0]["raw_url"],
            "https://covers.openlibrary.org/b/id/12345678-L.jpg?default=false",
        )

        gb_payload = {
            "items": [
                {
                    "volumeInfo": {
                        "title": "The Hobbit",
                        "authors": ["J. R. R. Tolkien"],
                        "publishedDate": "1937-09-21",
                        "imageLinks": {
                            "thumbnail": "http://books.google.com/books/content?id=abc&zoom=1&edge=curl"
                        },
                    }
                },
                {
                    "volumeInfo": {
                        "title": "Missing Images",
                        "authors": ["Nobody"],
                    }
                },
            ]
        }
        gb_hits = extract_google_books_cover_candidates(gb_payload)
        self.assertEqual(len(gb_hits), 1)
        self.assertEqual(gb_hits[0]["title"], "The Hobbit")
        self.assertEqual(gb_hits[0]["subtitle"], "J. R. R. Tolkien · 1937")
        self.assertEqual(gb_hits[0]["source"], "Book Cover")
        self.assertEqual(
            gb_hits[0]["raw_url"],
            "https://books.google.com/books/content?id=abc&zoom=2",
        )

    def test_wave2_workflow_tags_seen_preservation(self) -> None:
        self.assertEqual(
            lib_mod.normalize_tags(" #Kids, bedtime, kids ,  Movie Night ,"),
            ["Kids", "bedtime", "Movie Night"],
        )
        items, saved = upsert_shard_item(
            [],
            {
                "action_type": "album",
                "media": "Kind of Blue",
                "title": "Kind of Blue",
                "favorite": True,
                "tags": "Jazz, Classic",
                "burned_at": "2026-12-30T10:00:00+00:00",
                "printed_at": "2026-12-30T11:00:00+00:00",
                "last_seen_at": "2026-12-31T09:00:00+00:00",
                "last_seen_room": "Lounge",
                "last_seen_device_id": "dev-123",
            },
            now_iso="2026-12-31T10:00:00+00:00",
        )
        # Updating only title in Studio must preserve workflow & last_seen fields
        items, updated = upsert_shard_item(
            items,
            {
                "id": saved["id"],
                "action_type": "album",
                "media": "Kind of Blue",
                "title": "Kind of Blue (Remastered)",
            },
            now_iso="2026-12-31T12:00:00+00:00",
        )
        self.assertTrue(updated["favorite"])
        self.assertEqual(updated["tags"], ["Jazz", "Classic"])
        self.assertEqual(updated["burned_at"], "2026-12-30T10:00:00+00:00")
        self.assertEqual(updated["printed_at"], "2026-12-30T11:00:00+00:00")
        self.assertEqual(updated["last_seen_room"], "Lounge")
        self.assertEqual(updated["last_seen_device_id"], "dev-123")

    def test_wave2_import_merge_and_replace(self) -> None:
        base, _ = upsert_shard_item(
            [],
            {"id": "a1", "action_type": "album", "media": "Album One", "title": "Album One"},
        )
        merged, stats = lib_mod.merge_library_import(
            base,
            [
                {"id": "a1", "action_type": "album", "media": "Album One", "title": "Album One Edited"},
                {"id": "a2", "action_type": "plex_film", "media": "Dune", "title": "Dune"},
                {"action_type": "invalid_type", "media": "Bad"},
            ],
            replace=False,
        )
        self.assertEqual(stats, {"added": 1, "updated": 1, "skipped": 1})
        self.assertEqual(len(merged), 2)
        self.assertEqual(next(it for it in merged if it["id"] == "a1")["title"], "Album One Edited")

        replaced, rstats = lib_mod.merge_library_import(
            merged,
            [{"id": "b1", "action_type": "track", "media": "Song", "title": "Song"}],
            replace=True,
        )
        self.assertEqual(rstats, {"added": 1, "updated": 0, "skipped": 0})
        self.assertEqual([it["id"] for it in replaced], ["b1"])

    def test_wave2_activity_log_cap_and_firmware_check(self) -> None:
        entries = []
        for i in range(35):
            entries = lib_mod.append_activity_entry(
                entries,
                {"title": f"Card {i}", "room": "Study", "status": "played"},
                max_entries=30,
            )
        self.assertEqual(len(entries), 30)
        self.assertEqual(entries[0]["title"], "Card 34")
        self.assertEqual(entries[-1]["title"], "Card 5")

        check = lib_mod.check_firmware_update
        # Firmware from before readers reported a version is always out of date
        old_build = check(None, "0.2.0", reports_version=False)
        self.assertTrue(old_build["update_available"])
        self.assertEqual(old_build["installed"], "older build")
        self.assertTrue(check("0.1.9", "0.2.0")["update_available"])
        self.assertTrue(check("0.9.0", "0.10.0")["update_available"])
        for current in ("0.2.0", "0.3.0", "unavailable", "", None):
            self.assertFalse(check(current, "0.2.0")["update_available"], current)

    def test_stored_items_are_never_dropped_for_new_rules(self) -> None:
        # Saved by an earlier version, which didn't need a season number
        season = {"id": "old", "action_type": "plex_season", "media": "Stargate SG-1"}
        with self.assertRaises(ValueError):
            normalize_shard_item(season)
        self.assertEqual(normalize_shard_item(season, stored=True)["id"], "old")

    def test_media_details_last_only_as_long_as_the_media(self) -> None:
        items, film = upsert_shard_item(
            [],
            {
                "id": "f",
                "action_type": "plex_film",
                "media": "Dune",
                "year": 2021,
                "media_id": "IMDB:TT1160419",
                "link": "plex://server/12",
            },
        )
        self.assertEqual((film["year"], film["media_id"]), (2021, "imdb:tt1160419"))
        items, film = upsert_shard_item(
            items, {"id": "f", "action_type": "plex_film", "media": "Dune", "volume": 20}
        )
        self.assertEqual((film["year"], film["link"]), (2021, "plex://server/12"))
        items, film = upsert_shard_item(
            items, {"id": "f", "action_type": "plex_film", "media": "Arrival"}
        )
        self.assertEqual((film["year"], film["media_id"], film["link"]), (0, "", ""))

    def test_find_shard_for_card(self) -> None:
        items: list = []
        for raw in (
            {"id": "old", "action_type": "plex_film", "media": "Dune", "year": 1984},
            {"id": "new", "action_type": "plex_film", "media": "Dune", "year": 2021, "uid": "AABB"},
            {"id": "tv", "action_type": "plex_episode", "media": "TV | Firefly :: S01E02"},
        ):
            items, _ = upsert_shard_item(items, raw)

        def find(card, **kwargs):
            hit = lib_mod.find_shard_for_card(items, card, **kwargs)
            return hit and hit["id"]

        payload = lib_mod.ShardPayload
        dune = payload("plex_film", "Dune")
        # The ID on the card wins, even over a UID link
        self.assertEqual(find(dune, shard_id="old", uid="AABB"), "old")
        self.assertEqual(find(dune, uid="AABB"), "new")
        self.assertEqual(find(payload("plex_film", "Dune", year=2021)), "new")
        self.assertIsNone(find(payload("plex_film", "Dune", year=1999)))
        # A UID link to something else must not relabel what the card plays
        self.assertIsNone(find(payload("album", "Blue"), uid="AABB"))
        self.assertEqual(
            find(payload("plex_episode", "x", plex=("TV", "Firefly", 1, 2))), "tv"
        )


if __name__ == "__main__":
    unittest.main()
