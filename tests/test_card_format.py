"""Unit tests for RuneShard card format v1.

These describe a permanent format. If one fails, cards people already have may stop
working, so change the code rather than the test.
"""

from __future__ import annotations

import base64
import importlib.util
import json
from pathlib import Path
import random
import sys
import types
import unittest

PKG_DIR = Path(__file__).resolve().parents[1] / "custom_components" / "runecast"
fake_pkg = types.ModuleType("runecast_card_test_pkg")
fake_pkg.__path__ = [str(PKG_DIR)]
sys.modules["runecast_card_test_pkg"] = fake_pkg
for _name in ("const", "ndef"):
    _spec = importlib.util.spec_from_file_location(
        f"runecast_card_test_pkg.{_name}", PKG_DIR / f"{_name}.py"
    )
    _mod = importlib.util.module_from_spec(_spec)
    sys.modules[f"runecast_card_test_pkg.{_name}"] = _mod
    _spec.loader.exec_module(_mod)
ndef = sys.modules["runecast_card_test_pkg.ndef"]
ShardPayload = ndef.ShardPayload
decode_card = ndef.decode_card
encode_card = ndef.encode_card


def card(*texts: str) -> bytes:
    """Build a message holding these Text records."""
    return b"".join(
        ndef._text_record(text, first=i == 0, last=i == len(texts) - 1)
        for i, text in enumerate(texts)
    )


def v1(**action) -> bytes:
    return card('{"rc":1}', json.dumps(action))


class TestWriting(unittest.TestCase):
    def test_exact_bytes(self) -> None:
        message = encode_card(ShardPayload("album", "Kind of Blue"), "a1b2c3d4e5f6")
        self.assertEqual(
            base64.b64encode(message).decode(),
            "kQEfVAJlbnsicmMiOjEsImlkIjoiYTFiMmMzZDRlNWY2In1RASNUAmVueyJ0IjoiYWxidW0iLCJtIjoi"
            "S2luZCBvZiBCbHVlIn0=",
        )
        self.assertEqual((len(message), ndef.card_space(message)), (74, 80))

    def test_everything_survives_a_round_trip(self) -> None:
        shard = ShardPayload(
            "plex_episode",
            "",
            volume=35,
            sleep_minutes=20,
            speaker="media_player.den",
            year=2005,
            media_id="imdb:tt0303461",
            plex=("Sci-Fi", "Am\u00e9lie :: S1 | caf\u00e9 \U0001f600", 0, 14),
        )
        # The media text is only for display, so give it a value to pass validation
        shard = ndef.replace(shard, media=ndef.pack_plex_spec(*shard.plex))
        read = decode_card(encode_card(shard, "abc"))
        self.assertEqual((read.status, read.shard_id), ("ok", "abc"))
        for key in ("type", "media", "volume", "sleep_minutes", "speaker", "year", "media_id", "plex"):
            self.assertEqual(getattr(read.shard, key), getattr(shard, key), key)

    def test_a_season_or_episode_card_needs_its_numbers(self) -> None:
        for kind, media in (("plex_season", "Firefly"), ("plex_episode", "Firefly :: S1")):
            with self.assertRaises(ValueError):
                encode_card(ShardPayload(kind, media))

    def test_the_biggest_card_fits_an_ntag215(self) -> None:
        media = "x" * (446 - len('{"t":"album","m":""}'))
        message = encode_card(ShardPayload("album", media), "a" * 12)
        self.assertLessEqual(ndef.card_space(message), 496)
        self.assertEqual(decode_card(message).shard.media, media)
        with self.assertRaises(ValueError):
            encode_card(ShardPayload("album", media + "x"))

    def test_details_make_way_for_the_title(self) -> None:
        shard = ShardPayload("album", "x" * 400, by="Miles Davis", media_id="mbid:" + "a" * 36)
        read = decode_card(encode_card(shard)).shard
        self.assertEqual((read.by, read.media_id), ("Miles Davis", ""))

    def test_an_id_the_type_cannot_use_is_left_out(self) -> None:
        clean = ndef.clean_media_id
        self.assertEqual(clean("audiobook", "ISBN:978-0-261-10221-7"), "isbn:9780261102217")
        self.assertEqual(clean("podcast", "feed:https://example.com/a?b"), "feed:https://example.com/a?b")
        for kind, value in (("album", "imdb:tt1"), ("plex_film", "tt1"), ("scene", "mbid:1"), ("album", 5)):
            self.assertEqual(clean(kind, value), "")


class TestReading(unittest.TestCase):
    def check(self, message, status) -> None:
        read = decode_card(message)
        self.assertEqual(read.status, status, message)
        self.assertEqual(read.shard is not None, status == "ok")
        self.assertEqual(bool(read.refusal), status not in {"ok", "blank", "foreign"})

    def test_refusals(self) -> None:
        action = '{"t":"album","m":"Blue"}'
        for message, status in (
            (card('{"rc":2,"id":"abc"}', action), "newer_format"),
            (card('{"rc":2}'), "newer_format"),
            (card('{"rc":0}', action), "damaged"),
            (card('{"rc":true}', action), "damaged"),
            (card('{"rc":"1"}', action), "damaged"),
            (card('{"rc":1.5}', action), "damaged"),
            (card('{"rc":1}'), "damaged"),
            (card('{"rc":1}', "not json"), "damaged"),
            (card('{"rc":1}', "[]"), "damaged"),
            (v1(m="Blue"), "damaged"),
            (v1(t="album"), "damaged"),
            (v1(t="album", m=" "), "damaged"),
            (v1(t="album", m=1989), "damaged"),
            (v1(t="script", m="lock.front_door"), "damaged"),
            (v1(t="plex_season", m="Firefly"), "damaged"),
            (v1(t="plex_episode", m="Firefly", s=1), "damaged"),
            (v1(t="hologram", m="x"), "unknown_type"),
            (v1(t="cmd", m="self_destruct"), "unknown_type"),
            (card("album: Blue"), "old_format"),
            (card(action), "old_format"),
            ("not base64!", "damaged"),
        ):
            self.check(message, status)

    def test_blank_and_foreign(self) -> None:
        for message in (b"", "", None, b"\xd0\x00\x00"):
            self.check(message, "blank")
        web_link = b"\xd1\x01\x08U\x04a.co/xy"
        self.check(web_link, "foreign")
        self.check(card("Return to the front desk"), "foreign")

    def test_a_refused_card_still_says_which_shard_it_was(self) -> None:
        self.assertEqual(decode_card(card('{"rc":2,"id":"abc"}')).shard_id, "abc")

    def test_unknown_extras_are_ignored(self) -> None:
        read = decode_card(
            card('{"rc":1,"zz":5}', '{"t":"album","m":"Blue","zz":[1]}', "something new")
        )
        self.assertEqual((read.status, read.shard.media), ("ok", "Blue"))

    def test_optional_values_of_the_wrong_type_are_ignored(self) -> None:
        shard = decode_card(v1(t="album", m="Blue", v="loud", sl=[], sp=7, by=1, y="x", x=2)).shard
        self.assertEqual(
            (shard.volume, shard.sleep_minutes, shard.speaker, shard.by, shard.year, shard.media_id),
            (0, 0, None, "", 0, ""),
        )

    def test_a_number_as_a_title_is_a_title(self) -> None:
        self.assertEqual(decode_card(v1(t="album", m="1989")).shard.media, "1989")

    def test_symbols_in_a_card_title_are_not_instructions(self) -> None:
        shard = decode_card(v1(t="plex_film", m="Face | Off :: S1")).shard
        self.assertEqual(shard.plex_spec("Films"), ("Films", "Face | Off :: S1", None, None))

    def test_a_cut_short_card_never_plays(self) -> None:
        whole = encode_card(ShardPayload("album", "Kind of Blue", by="Miles Davis"), "abc")
        for length in range(len(whole)):
            self.assertNotEqual(decode_card(whole[:length]).status, "ok", length)

    def test_any_bytes_at_all_are_safe_to_read(self) -> None:
        rng = random.Random(1)
        whole = encode_card(ShardPayload("album", "Kind of Blue"), "abc")
        for _ in range(20000):
            data = bytearray(whole)
            for _ in range(rng.randint(1, 6)):
                data[rng.randrange(len(data))] = rng.randrange(256)
            decode_card(bytes(data[: rng.randint(0, len(data))]))
        decode_card(card('{"rc":1}', "[" * 100000))
        decode_card(card("{" + '"a":{' * 100000))
        decode_card(card('{"rc":1}', '{"t":"album","m":"x","y":1e999,"v":NaN}'))
        decode_card(card('{"rc":1}', '{"t":"album","m":"x","y":' + "9" * 5000 + "}"))


class TestOutOfDate(unittest.TestCase):
    def test_same_action(self) -> None:
        saved = ShardPayload("album", "Blue", by="Joni Mitchell", year=1971)
        same = ndef.same_action
        # Details filled in after burning don't make a card out of date
        self.assertTrue(same(ShardPayload("album", "Blue"), saved))
        self.assertFalse(same(ShardPayload("album", "Blue", volume=20), saved))
        self.assertFalse(same(ShardPayload("album", "Blue", by="Someone Else"), saved))
        self.assertFalse(same(ShardPayload("playlist", "Blue"), saved))
        self.assertTrue(
            same(
                decode_card(v1(t="plex_season", m="Firefly", lib="TV", s=1)).shard,
                ShardPayload("plex_season", "TV | Firefly :: S1"),
            )
        )


if __name__ == "__main__":
    unittest.main()
