"""Unit tests for the Speakers & Screens list."""

from pathlib import Path
import sys
import unittest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "custom_components" / "runecast")
)

import media_setup as ms  # noqa: E402


def player(entity_id, name, platform, model="", area_id="", **extra):
    return {
        "entity_id": f"media_player.{entity_id}",
        "name": name,
        "platform": platform,
        "model": model,
        "area_id": area_id,
        "state": "idle",
        **extra,
    }


HOME = [
    player("kitchen_cast", "Kitchen speaker", "cast", "Nest Mini", "kitchen"),
    player("kitchen", "Kitchen speaker", "music_assistant", "Nest Mini"),
    player("kitchen_2", "Kitchen Speaker", "music_assistant", "Dashboard display"),
    player("den_echo", "Den Echo", "alexa_media", "Echo Dot", "den"),
    player("homepod", "Left", "apple_tv", "HomePod Mini", "den"),
    player("den_atv", "Den Apple TV", "apple_tv", "Apple TV 4K", "den", remote="remote.den"),
    player("loft_tv", "Loft TV", "androidtv_remote", "BRAVIA 4K VH2", "loft"),
    player("loft_tv_dlna", "Loft TV", "dlna_dmr", "MediaRenderer", "loft"),
    player("loft_tv_ma", "Loft TV", "music_assistant", "Dashboard display"),
    player("plex_loft", "Plex (Plex for Android (TV) - BRAVIA VH2)", "plex"),
]


class TestSuggestions(unittest.TestCase):
    def setUp(self):
        self.found = ms.suggest_media(HOME)

    def test_one_entry_per_real_speaker(self):
        self.assertEqual(
            [s["entity_id"] for s in self.found["speakers"]], ["media_player.kitchen"]
        )

    def test_room_borrowed_from_duplicate(self):
        self.assertEqual(self.found["speakers"][0]["area_id"], "kitchen")

    def test_screens_leave_out_homepods_and_duplicates(self):
        self.assertEqual(
            {s["entity_id"]: s["kind"] for s in self.found["screens"]},
            {
                "media_player.den_atv": ms.KIND_APPLE_TV,
                "media_player.loft_tv": ms.KIND_ANDROID_TV,
            },
        )

    def test_screen_finds_its_remote_and_plex_app(self):
        by_id = {s["entity_id"]: s for s in self.found["screens"]}
        self.assertEqual(by_id["media_player.den_atv"]["remote"], "remote.den")
        self.assertEqual(
            by_id["media_player.loft_tv"]["plex_player"], "media_player.plex_loft"
        )


class TestStartingList(unittest.TestCase):
    def test_built_from_readers_filter_and_hub(self):
        start = ms.starting_media(
            HOME,
            [
                {
                    "target_player": "media_player.kitchen",
                    "video_player": "media_player.den_atv",
                    "tv_power_entity": "switch.den_tv",
                },
                {"target_player": "media_player.kitchen", "video_player": ""},
            ],
            default_player="media_player.den_echo",
            allowed_players=["media_player.loft_tv", "media_player.kitchen"],
        )
        self.assertEqual(
            [s["entity_id"] for s in start["speakers"]],
            ["media_player.kitchen", "media_player.den_echo"],
        )
        self.assertEqual(
            [(s["entity_id"], s["power_entity"]) for s in start["screens"]],
            [("media_player.den_atv", "switch.den_tv"), ("media_player.loft_tv", "")],
        )

    def test_hub_remote_only_fills_a_gap(self):
        players = [player("atv", "TV", "apple_tv", "Apple TV")]
        start = ms.starting_media(
            players, [{"video_player": "media_player.atv"}], apple_tv_remote="remote.hub"
        )
        self.assertEqual(start["screens"][0]["remote"], "remote.hub")

    def test_missing_player_is_kept(self):
        start = ms.starting_media([], [{"target_player": "media_player.gone"}])
        self.assertEqual(start["speakers"][0]["entity_id"], "media_player.gone")


class TestNormalize(unittest.TestCase):
    def test_drops_bad_rows_and_repeats(self):
        rows = ms.normalize_speakers(
            [
                {"id": "a", "name": " Den ", "entity_id": "media_player.den"},
                {"id": "b", "name": "Again", "entity_id": "media_player.den"},
                {"id": "c", "name": "Light", "entity_id": "light.den"},
                "nonsense",
            ]
        )
        self.assertEqual([(r["id"], r["name"]) for r in rows], [("a", "Den")])

    def test_unknown_screen_kind_plays_directly(self):
        rows = ms.normalize_screens([{"entity_id": "media_player.tv", "kind": "beam"}])
        self.assertEqual(rows[0]["kind"], ms.KIND_DIRECT)
        self.assertEqual(rows[0]["name"], "media_player.tv")

    def test_non_list_is_empty(self):
        self.assertEqual(ms.normalize_screens(None), [])

    def test_swapped_player_is_reported(self):
        before = ms.normalize_speakers([{"id": "a", "entity_id": "media_player.old"}])
        after = ms.normalize_speakers([{"id": "a", "entity_id": "media_player.new"}])
        self.assertEqual(
            ms.entity_changes(before, after), {"media_player.old": "media_player.new"}
        )


if __name__ == "__main__":
    unittest.main()
