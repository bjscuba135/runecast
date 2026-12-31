"""Unit tests for pure-Python RuneCast per-reader room routing."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import types
import unittest

# Load `const.py` and `routing.py` directly without triggering HA runtime imports in `__init__.py`
PKG_DIR = Path(__file__).resolve().parents[1] / "custom_components" / "runecast"
fake_pkg = types.ModuleType("runecast_routing_test_pkg")
fake_pkg.__path__ = [str(PKG_DIR)]
sys.modules["runecast_routing_test_pkg"] = fake_pkg

const_spec = importlib.util.spec_from_file_location(
    "runecast_routing_test_pkg.const", PKG_DIR / "const.py"
)
const_mod = importlib.util.module_from_spec(const_spec)
sys.modules["runecast_routing_test_pkg.const"] = const_mod
const_spec.loader.exec_module(const_mod)

ndef_spec = importlib.util.spec_from_file_location(
    "runecast_routing_test_pkg.ndef", PKG_DIR / "ndef.py"
)
ndef_mod = importlib.util.module_from_spec(ndef_spec)
sys.modules["runecast_routing_test_pkg.ndef"] = ndef_mod
ndef_spec.loader.exec_module(ndef_mod)

routing_spec = importlib.util.spec_from_file_location(
    "runecast_routing_test_pkg.routing", PKG_DIR / "routing.py"
)
routing_mod = importlib.util.module_from_spec(routing_spec)
sys.modules["runecast_routing_test_pkg.routing"] = routing_mod
routing_spec.loader.exec_module(routing_mod)

action_service_for_entity = routing_mod.action_service_for_entity
build_light_restore_call = routing_mod.build_light_restore_call
build_light_turn_on_data = routing_mod.build_light_turn_on_data
build_player_option_map = routing_mod.build_player_option_map
classify_media_player = routing_mod.classify_media_player
describe_dry_run_action = routing_mod.describe_dry_run_action
filter_media_players = routing_mod.filter_media_players
is_shard_allowed = routing_mod.is_shard_allowed
is_toggle_entity = routing_mod.is_toggle_entity
light_supports_rgb = routing_mod.light_supports_rgb
merge_reader_maps = routing_mod.merge_reader_maps
parse_action_spec = routing_mod.parse_action_spec
resolve_action_call = routing_mod.resolve_action_call
resolve_effective_volume = routing_mod.resolve_effective_volume
resolve_reader_route = routing_mod.resolve_reader_route
shard_group_for_type = routing_mod.shard_group_for_type


class TestRuneCastRouting(unittest.TestCase):
    def test_hub_defaults_when_no_override_or_siblings(self) -> None:
        hub = {
            "default_player": "media_player.lounge",
            "led_light": "light.hub_ring",
            "runebound_mode": True,
        }
        route = resolve_reader_route(hub, "dev-unknown")
        self.assertEqual(route.target_player, "media_player.lounge")
        self.assertEqual(route.led_light, "light.hub_ring")
        self.assertTrue(route.runebound_mode)
        self.assertEqual(route.default_volume, 0)

    def test_sibling_entities_override_hub_defaults(self) -> None:
        hub = {
            "default_player": "media_player.lounge",
            "led_light": "light.hub_ring",
            "runebound_mode": False,
        }
        route = resolve_reader_route(
            hub,
            "dev-kitchen",
            sibling_speaker="media_player.kitchen",
            sibling_led="light.kitchen_rune_ring",
            sibling_runebound=True,
            sibling_volume=35,
        )
        self.assertEqual(route.target_player, "media_player.kitchen")
        self.assertEqual(route.led_light, "light.kitchen_rune_ring")
        self.assertTrue(route.runebound_mode)
        self.assertEqual(route.default_volume, 35)

    def test_ui_reader_override_beats_siblings_and_hub(self) -> None:
        hub = {
            "default_player": "media_player.lounge",
            "led_light": "light.hub_ring",
            "runebound_mode": True,
            "readers": {
                "dev-office": {
                    "target_player": "media_player.office",
                    "led_light": "light.office_ring",
                    "runebound_mode": False,
                    "default_volume": 45,
                }
            },
        }
        route = resolve_reader_route(
            hub,
            "dev-office",
            sibling_speaker="media_player.kitchen",
            sibling_led="light.kitchen_ring",
            sibling_runebound=True,
            sibling_volume=20,
        )
        self.assertEqual(route.target_player, "media_player.office")
        self.assertEqual(route.led_light, "light.office_ring")
        # Explicit False on reader must override both sibling True and hub True
        self.assertFalse(route.runebound_mode)
        self.assertEqual(route.default_volume, 45)

    def test_ui_partial_override_falls_back_to_siblings_then_hub(self) -> None:
        hub = {
            "default_player": "media_player.lounge",
            "led_light": "light.hub_ring",
            "runebound_mode": True,
            "readers": {
                "dev-bedroom": {
                    "target_player": "media_player.bedroom",
                    "default_volume": 0,
                }
            },
        }
        route = resolve_reader_route(
            hub,
            "dev-bedroom",
            sibling_speaker="media_player.other",
            sibling_led="light.bedroom_rune_ring",
            sibling_runebound=False,
            sibling_volume=25,
        )
        self.assertEqual(route.target_player, "media_player.bedroom")
        self.assertEqual(route.led_light, "light.bedroom_rune_ring")
        self.assertFalse(route.runebound_mode)
        self.assertEqual(route.default_volume, 25)

    def test_empty_sentinels_ignored(self) -> None:
        hub = {
            "default_player": "media_player.lounge",
            "led_light": "light.hub_ring",
            "readers": {
                "dev-hall": {
                    "target_player": "  ",
                    "led_light": "unavailable",
                }
            },
        }
        route = resolve_reader_route(
            hub,
            "dev-hall",
            sibling_speaker="unknown",
            sibling_led="none",
        )
        self.assertEqual(route.target_player, "media_player.lounge")
        self.assertEqual(route.led_light, "light.hub_ring")

    def test_explicit_empty_led_light_disables_ring(self) -> None:
        hub = {
            "default_player": "media_player.lounge",
            "led_light": "light.hub_ring",
            "readers": {
                "dev-noring": {
                    "target_player": "media_player.lounge",
                    "led_light": "",
                }
            },
        }
        route = resolve_reader_route(
            hub,
            "dev-noring",
            sibling_led="light.auto_detected_ring",
        )
        self.assertEqual(route.target_player, "media_player.lounge")
        self.assertIsNone(route.led_light)

    def test_video_player_and_pre_video_action_resolution(self) -> None:
        hub = {
            "default_player": "media_player.speaker",
            "readers": {
                "dev-cinema": {
                    "target_player": "media_player.room_speaker",
                    "video_player": "media_player.room_apple_tv",
                    "pre_video_action": "script.room_cinema_tv",
                },
                "dev-blank": {
                    "target_player": "media_player.room_speaker",
                    "video_player": "",
                    "pre_video_action": "  ",
                },
            },
        }
        cinema = resolve_reader_route(hub, "dev-cinema")
        self.assertEqual(cinema.target_player, "media_player.room_speaker")
        self.assertEqual(cinema.video_player, "media_player.room_apple_tv")
        self.assertEqual(cinema.pre_video_action, "script.room_cinema_tv")

        blank = resolve_reader_route(hub, "dev-blank")
        self.assertIsNone(blank.video_player)
        self.assertIsNone(blank.pre_video_action)

        missing = resolve_reader_route(hub, "dev-other")
        self.assertIsNone(missing.video_player)
        self.assertIsNone(missing.pre_video_action)

    def test_volume_priority_explicit_then_card_then_reader(self) -> None:
        self.assertEqual(resolve_effective_volume(40, 25, explicit_override=60), 60)
        self.assertEqual(resolve_effective_volume(40, 25, explicit_override=0), 0)
        self.assertEqual(resolve_effective_volume(40, 25), 40)
        self.assertEqual(resolve_effective_volume(0, 25), 25)
        self.assertEqual(resolve_effective_volume(None, None), 0)
        self.assertEqual(resolve_effective_volume(150, 25), 100)

    def test_merge_reader_maps_entry_overrides_hub(self) -> None:
        hub_readers = {
            "dev-a": {"target_player": "media_player.old_a", "default_volume": 20},
            "dev-b": {"target_player": "media_player.hub_b", "runebound_mode": True},
        }
        entry_readers = {
            "dev-a": {"target_player": "media_player.new_a", "default_volume": 40},
            "dev-c": {"target_player": "media_player.entry_c"},
        }
        merged = merge_reader_maps(hub_readers, entry_readers)
        self.assertEqual(merged["dev-a"]["target_player"], "media_player.new_a")
        self.assertEqual(merged["dev-a"]["default_volume"], 40)
        self.assertEqual(merged["dev-b"]["target_player"], "media_player.hub_b")
        self.assertEqual(merged["dev-c"]["target_player"], "media_player.entry_c")
        self.assertEqual(merge_reader_maps(None, None), {})

    def test_classify_and_filter_media_players(self) -> None:
        players = [
            {
                "entity_id": "media_player.raw_voice",
                "name": "Voice PE Raw",
                "platform": "esphome",
                "attributes": {},
            },
            {
                "entity_id": "media_player.ma_voice",
                "name": "Voice PE Speaker",
                "platform": "music_assistant",
                "attributes": {"mass_player_type": "player"},
            },
            {
                "entity_id": "media_player.office_speaker",
                "name": "Office Speaker",
                "platform": "cast",
                "attributes": {"app_id": "music_assistant"},
            },
            {
                "entity_id": "media_player.lounge_appletv_appletv",
                "name": "Lounge AppleTV",
                "platform": "apple_tv",
                "attributes": {},
            },
            {
                "entity_id": "media_player.playroom_tv",
                "name": "Playroom TV",
                "platform": "androidtv_remote",
                "attributes": {"device_class": "tv"},
            },
            {
                "entity_id": "media_player.plex_phone_ios",
                "name": "Plex iPhone",
                "platform": "plex",
                "attributes": {},
            },
        ]

        self.assertEqual(classify_media_player("media_player.ma_voice", "music_assistant", {}), "music_assistant")
        self.assertEqual(classify_media_player("media_player.raw_voice", "esphome", {}), None)
        self.assertEqual(classify_media_player("media_player.lounge_appletv_appletv", "apple_tv", {}), "tv")
        self.assertEqual(classify_media_player("media_player.plex_phone_ios", "plex", {}), None)

        # Smart default: MA players first, then TVs; raw Voice PE & Plex phone hidden
        smart = filter_media_players(players)
        self.assertEqual(
            [p["entity_id"] for p in smart],
            [
                "media_player.office_speaker",
                "media_player.ma_voice",
                "media_player.lounge_appletv_appletv",
                "media_player.playroom_tv",
            ],
        )
        self.assertEqual(smart[0]["kind"], "Music Assistant")
        self.assertEqual(smart[2]["kind"], "TV")

        # Keep existing assigned entity even if outside smart default
        with_existing = filter_media_players(players, include_entity_id="media_player.raw_voice")
        self.assertIn("media_player.raw_voice", [p["entity_id"] for p in with_existing])

        # Custom curated list overrides smart default
        curated = filter_media_players(players, allowed_players=["media_player.raw_voice", "media_player.playroom_tv"])
        self.assertEqual(
            [p["entity_id"] for p in curated],
            ["media_player.playroom_tv", "media_player.raw_voice"],
        )

        # Fallback to all players if home has zero MA/TV entities
        only_raw = [players[0]]
        self.assertEqual([p["entity_id"] for p in filter_media_players(only_raw)], ["media_player.raw_voice"])

    def test_build_player_option_map_disambiguates_duplicates(self) -> None:
        players = [
            {"entity_id": "media_player.room_a", "name": "Room Speaker", "kind": "Music Assistant"},
            {"entity_id": "media_player.lounge_tv", "name": "Lounge TV", "kind": "TV"},
            {"entity_id": "media_player.lounge_tv_2", "name": "lounge tv", "kind": "TV"},
        ]
        label_to_eid, eid_to_label = build_player_option_map(players)
        self.assertEqual(
            list(label_to_eid.keys()),
            [
                "Room Speaker",
                "Lounge TV (lounge_tv)",
                "lounge tv (lounge_tv_2)",
            ],
        )
        self.assertEqual(label_to_eid["Room Speaker"], "media_player.room_a")
        self.assertEqual(eid_to_label["media_player.lounge_tv"], "Lounge TV (lounge_tv)")
        self.assertEqual(eid_to_label["media_player.lounge_tv_2"], "lounge tv (lounge_tv_2)")

    def test_shard_group_and_enable_toggles(self) -> None:
        self.assertEqual(shard_group_for_type("album"), "audio")
        self.assertEqual(shard_group_for_type("audiobook"), "audio")
        self.assertEqual(shard_group_for_type("plex_film"), "video")
        self.assertEqual(shard_group_for_type("plex_show"), "video")
        self.assertEqual(shard_group_for_type("plex_shuffle"), "video")
        self.assertEqual(shard_group_for_type("plex_season"), "video")
        self.assertEqual(shard_group_for_type("plex_episode"), "video")
        self.assertEqual(shard_group_for_type("podcast"), "audio")
        self.assertEqual(shard_group_for_type("podcast_latest"), "audio")
        self.assertEqual(shard_group_for_type("cmd"), "controls")
        self.assertEqual(shard_group_for_type("scene"), "scenes")

        default_route = resolve_reader_route({"default_player": "media_player.sp"}, "dev-1")
        self.assertTrue(default_route.audio_enabled)
        self.assertTrue(default_route.video_enabled)
        self.assertTrue(default_route.controls_enabled)
        self.assertTrue(default_route.scenes_enabled)
        self.assertFalse(default_route.testing_mode)

        kids_hub = {
            "readers": {
                "dev-kids": {
                    "target_player": "media_player.kids_speaker",
                    "audio_enabled": True,
                    "video_enabled": False,
                    "controls_enabled": True,
                    "scenes_enabled": False,
                    "pre_audio_action": "script.kids_lamp",
                    "plex_films_library": "Kids Films",
                    "plex_tv_library": "Kids TV",
                    "testing_mode": True,
                }
            }
        }
        kids = resolve_reader_route(kids_hub, "dev-kids")
        self.assertTrue(is_shard_allowed(kids, "audiobook"))
        self.assertFalse(is_shard_allowed(kids, "plex_film"))
        self.assertTrue(is_shard_allowed(kids, "cmd"))
        self.assertFalse(is_shard_allowed(kids, "scene"))
        self.assertEqual(kids.pre_audio_action, "script.kids_lamp")
        self.assertEqual(kids.plex_films_library, "Kids Films")
        self.assertEqual(kids.plex_tv_library, "Kids TV")
        self.assertTrue(kids.testing_mode)

    def test_describe_dry_run_action(self) -> None:
        hub = {
            "readers": {
                "dev-cinema": {
                    "target_player": "media_player.room_speaker",
                    "video_player": "media_player.room_tv",
                    "pre_audio_action": "script.amp_on",
                    "pre_video_action": "script.cinema_on",
                    "plex_films_library": "Kids Films",
                    "scenes_enabled": False,
                    "testing_mode": True,
                }
            }
        }
        route = resolve_reader_route(hub, "dev-cinema")
        self.assertEqual(
            describe_dry_run_action(
                "album",
                "Kind of Blue",
                route,
                resolved_player="media_player.room_speaker",
                volume=30,
                sleep_minutes=15,
            ),
            "Would activate script.amp_on -> play album 'Kind of Blue' on media_player.room_speaker · Vol 30% · Sleep 15m",
        )
        self.assertEqual(
            describe_dry_run_action(
                "plex_film",
                "Paddington",
                route,
                resolved_player="media_player.room_tv",
            ),
            "Would activate script.cinema_on -> play plex_film 'Paddington' (library: Kids Films) on media_player.room_tv",
        )
        self.assertEqual(
            describe_dry_run_action("cmd", "pause", route, resolved_player="media_player.room_speaker"),
            "Would run control 'pause' on media_player.room_speaker",
        )
        self.assertEqual(
            describe_dry_run_action("plex_season", "Stargate SG-1 :: S3", route, resolved_player="media_player.room_tv"),
            "Would continue Season 3 of 'Stargate SG-1' (library: TV programmes) on media_player.room_tv",
        )
        self.assertEqual(
            describe_dry_run_action("plex_episode", "Stargate SG-1 :: S03E06", route, resolved_player="media_player.room_tv"),
            "Would play S03E06 of 'Stargate SG-1' (library: TV programmes) on media_player.room_tv",
        )
        self.assertEqual(
            describe_dry_run_action("podcast_latest", "News Briefing", route, resolved_player="media_player.room_speaker"),
            "Would activate script.amp_on -> play most recent episode of podcast 'News Briefing' on media_player.room_speaker",
        )
        self.assertEqual(
            describe_dry_run_action("scene", "scene.bedtime", route),
            "Blocked: scenes shards are disabled on this device (scene: scene.bedtime)",
        )

    def test_action_service_and_video_lifecycle_routing(self) -> None:
        self.assertEqual(action_service_for_entity("input_boolean.cinema_mode"), ("input_boolean", "turn_on"))
        self.assertEqual(action_service_for_entity("input_boolean.cinema_mode", turn_off=True), ("input_boolean", "turn_off"))
        self.assertEqual(action_service_for_entity("switch.tv_plug", turn_off=True), ("switch", "turn_off"))
        self.assertEqual(action_service_for_entity("media_player.room_tv"), ("media_player", "turn_on"))
        self.assertEqual(action_service_for_entity("script.tv_mode"), ("script", "turn_on"))
        self.assertIsNone(action_service_for_entity("script.tv_mode", turn_off=True))
        self.assertEqual(action_service_for_entity("scene.movie"), ("scene", "turn_on"))
        self.assertIsNone(action_service_for_entity("scene.movie", turn_off=True))
        self.assertTrue(is_toggle_entity("input_boolean.cinema_mode"))
        self.assertTrue(is_toggle_entity("switch.amp"))
        self.assertFalse(is_toggle_entity("script.tv_mode"))

        hub = {
            "readers": {
                "dev-lounge": {
                    "target_player": "media_player.room_speaker",
                    "video_player": "media_player.room_apple_tv",
                    "tv_power_entity": "media_player.room_tv",
                    "pre_video_action": "input_boolean.cinema_mode",
                    "pre_tv_action": "input_boolean.tv_mode",
                    "on_video_pause_action": "script.pause_lights",
                    "on_video_end_action": "script.lights_normal",
                    "video_end_timeout": 250,
                }
            }
        }
        route = resolve_reader_route(hub, "dev-lounge")
        self.assertEqual(route.tv_power_entity, "media_player.room_tv")
        self.assertEqual(route.pre_video_action, "input_boolean.cinema_mode")
        self.assertEqual(route.pre_tv_action, "input_boolean.tv_mode")
        self.assertEqual(route.on_video_pause_action, "script.pause_lights")
        self.assertEqual(route.on_video_end_action, "script.lights_normal")
        self.assertEqual(route.video_end_timeout, 180)

        film_msg = describe_dry_run_action(
            "plex_film", "Example Film", route, resolved_player="media_player.room_apple_tv"
        )
        self.assertIn("power on media_player.room_tv", film_msg)
        self.assertIn("turn on input_boolean.cinema_mode", film_msg)
        self.assertIn("on pause: activate script.pause_lights", film_msg)
        self.assertIn("auto-off input_boolean.cinema_mode after 180m pause", film_msg)
        self.assertIn("on end: activate script.lights_normal", film_msg)

        tv_msg = describe_dry_run_action(
            "plex_show", "Example Show", route, resolved_player="media_player.room_apple_tv"
        )
        self.assertIn("turn on input_boolean.tv_mode", tv_msg)
        self.assertNotIn("input_boolean.cinema_mode", tv_msg)
        self.assertNotIn("script.pause_lights", tv_msg)

    def test_smart_lighting_helpers_and_route(self) -> None:
        self.assertTrue(light_supports_rgb(["rgb"]))
        self.assertTrue(light_supports_rgb(["color_temp", "hs"]))
        self.assertFalse(light_supports_rgb(["color_temp"]))
        self.assertFalse(light_supports_rgb(["onoff"]))
        self.assertFalse(light_supports_rgb(None))

        rgb_call = build_light_turn_on_data(
            "light.wled_strip",
            (245, 158, 11),
            supported_color_modes=["rgb"],
            effect="Scan",
            effect_list=["Solid", "Scan"],
        )
        self.assertEqual(
            rgb_call,
            {"entity_id": "light.wled_strip", "rgb_color": [245, 158, 11], "effect": "Scan"},
        )

        # Non-RGB light omits rgb_color and invalid effect
        white_call = build_light_turn_on_data(
            "light.hall_bulb",
            (245, 158, 11),
            supported_color_modes=["color_temp"],
            effect="Scan",
            effect_list=["Solid"],
            brightness_pct=15,
        )
        self.assertEqual(
            white_call,
            {"entity_id": "light.hall_bulb", "brightness_pct": 15},
        )

        # onoff-only light omits brightness_pct too
        onoff_call = build_light_turn_on_data(
            "light.lamp_plug",
            (245, 158, 11),
            supported_color_modes=["onoff"],
            brightness_pct=15,
        )
        self.assertEqual(onoff_call, {"entity_id": "light.lamp_plug"})

        # Restore calls: off vs rgb+effect vs color_temp (no conflicting color keys)
        self.assertEqual(
            build_light_restore_call("light.wled_strip", {"state": "off"}),
            ("turn_off", {"entity_id": "light.wled_strip"}),
        )
        self.assertEqual(
            build_light_restore_call(
                "light.wled_strip",
                {
                    "state": "on",
                    "brightness": 180,
                    "color_mode": "rgb",
                    "rgb_color": [10, 20, 30],
                    "color_temp_kelvin": 2700,
                    "effect": "Fireplace",
                },
            ),
            (
                "turn_on",
                {
                    "entity_id": "light.wled_strip",
                    "brightness": 180,
                    "rgb_color": [10, 20, 30],
                    "effect": "Fireplace",
                },
            ),
        )
        self.assertEqual(
            build_light_restore_call(
                "light.hall_bulb",
                {
                    "state": "on",
                    "brightness": 200,
                    "color_mode": "color_temp",
                    "color_temp_kelvin": 3000,
                    "rgb_color": [255, 255, 255],
                },
            ),
            (
                "turn_on",
                {
                    "entity_id": "light.hall_bulb",
                    "brightness": 200,
                    "color_temp_kelvin": 3000,
                },
            ),
        )

        # Route normalization & dry-run LED hint
        route = resolve_reader_route(
            {
                "readers": {
                    "dev-wled": {
                        "target_player": "media_player.sp",
                        "led_light": "light.wled_strip",
                        "led_mode": "flash_restore",
                        "led_flash_seconds": 30,
                        "led_effect": "Breath",
                        "led_idle_action": "dim_amber",
                    }
                }
            },
            "dev-wled",
        )
        self.assertEqual(route.led_mode, "flash_restore")
        self.assertEqual(route.led_flash_seconds, 15)
        self.assertEqual(route.led_effect, "Breath")
        self.assertEqual(route.led_idle_action, "dim_amber")
        self.assertIn(
            "[flash light.wled_strip (Breath) for 15s & restore]",
            describe_dry_run_action("album", "Test", route, resolved_player="media_player.sp"),
        )

    def test_action_verbs_and_separate_film_tv_lifecycle(self) -> None:
        self.assertEqual(parse_action_spec("input_boolean.cinema_mode"), ("input_boolean.cinema_mode", "on"))
        self.assertEqual(parse_action_spec("input_boolean.cinema_mode:off"), ("input_boolean.cinema_mode", "off"))
        self.assertEqual(parse_action_spec("switch.lamp:TOGGLE"), ("switch.lamp", "toggle"))
        self.assertEqual(parse_action_spec("script.prep:off"), ("script.prep", "on"))
        self.assertIsNone(parse_action_spec(""))
        self.assertIsNone(parse_action_spec("unavailable"))

        self.assertEqual(
            resolve_action_call("input_boolean.cinema_mode:on"),
            ("input_boolean", "turn_on", "input_boolean.cinema_mode"),
        )
        self.assertEqual(
            resolve_action_call("input_boolean.cinema_mode:off"),
            ("input_boolean", "turn_off", "input_boolean.cinema_mode"),
        )
        self.assertEqual(
            resolve_action_call("input_boolean.cinema_mode:toggle"),
            ("input_boolean", "toggle", "input_boolean.cinema_mode"),
        )
        self.assertEqual(
            resolve_action_call("input_boolean.cinema_mode:toggle", force_turn_off=True),
            ("input_boolean", "turn_off", "input_boolean.cinema_mode"),
        )
        self.assertEqual(
            resolve_action_call("script.movie_lights"),
            ("script", "turn_on", "script.movie_lights"),
        )
        self.assertIsNone(resolve_action_call("scene.dim", force_turn_off=True))
        self.assertTrue(is_toggle_entity("input_boolean.cinema_mode:off"))

        route = resolve_reader_route(
            {
                "readers": {
                    "dev-lounge": {
                        "target_player": "media_player.lounge_sp",
                        "video_player": "media_player.apple_tv",
                        "pre_video_action": "input_boolean.cinema_mode:on",
                        "on_video_pause_action": "switch.bias_light:on",
                        "on_video_end_action": "input_boolean.cinema_mode:off",
                        "pre_tv_action": "input_boolean.tv_mode:toggle",
                        "on_tv_pause_action": "scene.tv_pause",
                        "on_tv_end_action": "input_boolean.tv_mode:off",
                        "video_end_timeout": 12,
                    }
                }
            },
            "dev-lounge",
        )
        film_desc = describe_dry_run_action(
            "plex_film", "Dune", route, resolved_player="media_player.apple_tv"
        )
        tv_desc = describe_dry_run_action(
            "plex_show", "Bluey", route, resolved_player="media_player.apple_tv"
        )
        self.assertIn("turn on input_boolean.cinema_mode", film_desc)
        self.assertIn("on pause: turn on switch.bias_light", film_desc)
        self.assertIn("auto-off input_boolean.cinema_mode after 12m pause", film_desc)
        self.assertIn("on end: turn off input_boolean.cinema_mode", film_desc)
        self.assertIn("toggle input_boolean.tv_mode", tv_desc)
        self.assertIn("on pause: activate scene.tv_pause", tv_desc)
        self.assertIn("on end: turn off input_boolean.tv_mode", tv_desc)
        self.assertNotIn("bias_light", tv_desc)

    def test_quiet_hours_window(self) -> None:
        def quiet(now: str, start: str, end: str, enabled: bool = True) -> bool:
            route = routing_mod.resolve_reader_route(
                {
                    "readers": {
                        "dev": {
                            "quiet_hours_enabled": enabled,
                            "quiet_hours_start": start,
                            "quiet_hours_end": end,
                        }
                    }
                },
                "dev",
            )
            return routing_mod.is_quiet_time(route, routing_mod.parse_hhmm(now))

        for now, expected in {
            "19:29": False, "19:30": True, "23:59": True,
            "00:00": True, "06:59": True, "07:00": False,
        }.items():
            self.assertEqual(quiet(now, "19:30", "07:00"), expected, now)
        self.assertTrue(quiet("13:30", "13:00", "14:00"))
        self.assertFalse(quiet("14:00", "13:00", "14:00"))
        self.assertFalse(quiet("13:30", "13:00", "13:00"))
        self.assertFalse(quiet("22:00", "19:30", "07:00", enabled=False))
        self.assertFalse(routing_mod.is_quiet_time(None, 0))

    def test_quiet_volume_cap(self) -> None:
        clamp = routing_mod.clamp_quiet_volume
        self.assertEqual(clamp(80, 30), 30)
        self.assertEqual(clamp(20, 30), 20)
        self.assertEqual(clamp(0, 30, 0.75), 30)  # louder than the cap: turn down
        self.assertEqual(clamp(0, 30, 0.3), 0)  # already quiet: leave alone
        self.assertEqual(clamp(0, 30, None), 30)

    def test_quiet_and_preset_settings_are_cleaned(self) -> None:
        clean = routing_mod.normalize_quiet_and_preset_settings
        defaults = clean(None)
        self.assertFalse(defaults["quiet_hours_enabled"])
        self.assertEqual(defaults["quiet_hours_start"], "19:30")
        self.assertEqual(defaults["led_presets"], {})
        got = clean(
            {
                "quiet_hours_start": "8:05:00",
                "quiet_hours_end": "25:00",
                "quiet_max_volume": 0,
                "quiet_auto_sleep": "999",
                "led_presets": {"film": " Cinema ", "music": "", "nope": "x"},
            }
        )
        self.assertEqual(got["quiet_hours_start"], "08:05")
        self.assertEqual(got["quiet_hours_end"], "07:00")
        self.assertEqual(got["quiet_max_volume"], 1)
        self.assertEqual(got["quiet_auto_sleep"], 120)
        self.assertEqual(got["led_presets"], {"film": "Cinema"})

    def test_script_uses_scene_switch_and_white_light_restores(self) -> None:
        self.assertEqual(routing_mod.shard_group_for_type("script"), "scenes")
        for mode, value in {"rgbw": [1, 2, 3, 4], "rgbww": [1, 2, 3, 4, 5]}.items():
            _svc, data = routing_mod.build_light_restore_call(
                "light.ring",
                {"state": "on", "brightness": 90, "color_mode": mode,
                 f"{mode}_color": value, "rgb_color": (9, 9, 9)},
            )
            self.assertEqual(data[f"{mode}_color"], value)
            self.assertNotIn("rgb_color", data)


if __name__ == "__main__":
    unittest.main()
