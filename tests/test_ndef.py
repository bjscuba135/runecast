"""Unit tests for the pure-Python RuneCast NDEF parser and encoder."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import types
import unittest

# Load `const.py` and `ndef.py` directly without triggering HA runtime imports in `__init__.py`
PKG_DIR = Path(__file__).resolve().parents[1] / "custom_components" / "runecast"
fake_pkg = types.ModuleType("runecast_test_pkg")
fake_pkg.__path__ = [str(PKG_DIR)]
sys.modules["runecast_test_pkg"] = fake_pkg

const_spec = importlib.util.spec_from_file_location("runecast_test_pkg.const", PKG_DIR / "const.py")
const_mod = importlib.util.module_from_spec(const_spec)
sys.modules["runecast_test_pkg.const"] = const_mod
const_spec.loader.exec_module(const_mod)

ndef_spec = importlib.util.spec_from_file_location("runecast_test_pkg.ndef", PKG_DIR / "ndef.py")
ndef_mod = importlib.util.module_from_spec(ndef_spec)
sys.modules["runecast_test_pkg.ndef"] = ndef_mod
ndef_spec.loader.exec_module(ndef_mod)

category_rgb = ndef_mod.category_rgb
encode_shard_payload = ndef_mod.encode_shard_payload
parse_plex_media_spec = ndef_mod.parse_plex_media_spec
parse_shard_payload = ndef_mod.parse_shard_payload


class TestRuneShardNdef(unittest.TestCase):
    def test_plain_string(self) -> None:
        shard = parse_shard_payload("album: Kind of Blue")
        self.assertIsNotNone(shard)
        self.assertEqual(shard.type, "album")
        self.assertEqual(shard.media, "Kind of Blue")
        self.assertEqual(shard.volume, 0)
        self.assertEqual(shard.sleep_minutes, 0)
        self.assertIsNone(shard.speaker)

    def test_json_string(self) -> None:
        shard = parse_shard_payload(
            '{"t":"playlist_shuffle","m":"Morning Mix","v":40,"sl":15,"sp":"Kitchen"}'
        )
        self.assertIsNotNone(shard)
        self.assertEqual(shard.type, "playlist_shuffle")
        self.assertEqual(shard.media, "Morning Mix")
        self.assertEqual(shard.volume, 40)
        self.assertEqual(shard.sleep_minutes, 15)
        self.assertEqual(shard.speaker, "Kitchen")

    def test_pre_parsed_dict_ha_native_types(self) -> None:
        # Home Assistant Native Types automatically parses JSON text sensors into dicts
        shard = parse_shard_payload({"t": "plex_show", "m": "Bluey", "sl": 30})
        self.assertIsNotNone(shard)
        self.assertEqual(shard.type, "plex_show")
        self.assertEqual(shard.media, "Bluey")
        self.assertEqual(shard.sleep_minutes, 30)

    def test_round_trip_encode_plain_and_json(self) -> None:
        plain = encode_shard_payload("audiobook", "The Hobbit")
        self.assertEqual(plain, '{"t":"audiobook","m":"The Hobbit"}')
        self.assertEqual(parse_shard_payload(plain).media, "The Hobbit")

        rich = encode_shard_payload(
            "playlist", "Evening Jazz", volume=35, sleep_minutes=20, speaker="Bedroom"
        )
        self.assertTrue(rich.startswith("{"))
        decoded = parse_shard_payload(rich)
        self.assertEqual(decoded.type, "playlist")
        self.assertEqual(decoded.volume, 35)
        self.assertEqual(decoded.sleep_minutes, 20)
        self.assertEqual(decoded.speaker, "Bedroom")

    def test_rejects_invalid_and_oversized(self) -> None:
        self.assertIsNone(parse_shard_payload(""))
        self.assertIsNone(parse_shard_payload("unavailable"))
        self.assertIsNone(parse_shard_payload("bogus_type: hello"))
        self.assertIsNone(parse_shard_payload("{not-json"))
        with self.assertRaises(ValueError):
            encode_shard_payload("album", "x" * 440)
        with self.assertRaises(ValueError):
            encode_shard_payload("invalid", "Test")
        with self.assertRaises(ValueError):
            encode_shard_payload("album", "   ")

    def test_category_rgb_palette(self) -> None:
        self.assertEqual(category_rgb("album"), (245, 158, 11))
        self.assertEqual(category_rgb("audiobook"), (16, 185, 129))
        self.assertEqual(category_rgb("podcast"), (59, 130, 246))
        self.assertEqual(category_rgb("podcast_latest"), (59, 130, 246))
        self.assertEqual(category_rgb("plex_film"), (239, 68, 68))
        self.assertEqual(category_rgb("plex_show"), (139, 92, 246))
        self.assertEqual(category_rgb("plex_season"), (139, 92, 246))
        self.assertEqual(category_rgb("plex_episode"), (139, 92, 246))
        self.assertEqual(category_rgb("cmd"), (56, 189, 248))
        self.assertEqual(category_rgb("scene"), (236, 72, 153))

    def test_parse_plex_media_spec(self) -> None:
        self.assertEqual(
            parse_plex_media_spec("Stargate SG-1", "TV"),
            ("TV", "Stargate SG-1", None, None),
        )
        self.assertEqual(
            parse_plex_media_spec("Sci-Fi | Stargate SG-1", "TV"),
            ("Sci-Fi", "Stargate SG-1", None, None),
        )
        self.assertEqual(
            parse_plex_media_spec("Stargate SG-1 :: S3", "TV"),
            ("TV", "Stargate SG-1", 3, None),
        )
        self.assertEqual(
            parse_plex_media_spec("Stargate SG-1 :: Season 4", "TV"),
            ("TV", "Stargate SG-1", 4, None),
        )
        self.assertEqual(
            parse_plex_media_spec("Stargate SG-1 :: S03E06", "TV"),
            ("TV", "Stargate SG-1", 3, 6),
        )
        self.assertEqual(
            parse_plex_media_spec("Sci-Fi | Stargate SG-1 :: S2E11", "TV"),
            ("Sci-Fi", "Stargate SG-1", 2, 11),
        )
        encoded = encode_shard_payload("plex_episode", "Stargate SG-1 :: S03E06")
        decoded = parse_shard_payload(encoded)
        self.assertEqual(decoded.type, "plex_episode")
        self.assertEqual(decoded.media, "Stargate SG-1 :: S03E06")
        self.assertEqual(
            parse_shard_payload(encode_shard_payload("podcast_latest", "Daily News")).type,
            "podcast_latest",
        )

    def test_script_shards_only_accept_script_entities(self) -> None:
        shard = parse_shard_payload("script: script.goodnight")
        self.assertEqual((shard.type, shard.media), ("script", "script.goodnight"))
        self.assertEqual(
            encode_shard_payload("script", "script.goodnight"),
            '{"t":"script","m":"script.goodnight"}',
        )
        for bad in ("lock.front_door", "goodnight", "script.a, lock.b", "script."):
            self.assertIsNone(parse_shard_payload(f"script: {bad}"), bad)
            self.assertIsNone(parse_shard_payload({"type": "script", "media": bad}), bad)
            with self.assertRaises(ValueError):
                encode_shard_payload("script", bad)

    def test_firmware_version_matches_package(self) -> None:
        text = (PKG_DIR.parents[1] / "esphome/packages/runecast-reader.yaml").read_text("utf-8")
        self.assertIn(
            f'runecast_firmware_version: "{const_mod.LATEST_FIRMWARE_VERSION}"', text
        )


if __name__ == "__main__":
    unittest.main()
