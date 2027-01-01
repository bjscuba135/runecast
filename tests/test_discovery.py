"""Unit tests for pure-Python RuneCast device discovery and room matching."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import types
import unittest

# Load `discovery.py` directly without triggering HA runtime imports in `__init__.py`
PKG_DIR = Path(__file__).resolve().parents[1] / "custom_components" / "runecast"
fake_pkg = types.ModuleType("runecast_discovery_test_pkg")
fake_pkg.__path__ = [str(PKG_DIR)]
sys.modules["runecast_discovery_test_pkg"] = fake_pkg

disc_spec = importlib.util.spec_from_file_location(
    "runecast_discovery_test_pkg.discovery", PKG_DIR / "discovery.py"
)
disc_mod = importlib.util.module_from_spec(disc_spec)
sys.modules["runecast_discovery_test_pkg.discovery"] = disc_mod
disc_spec.loader.exec_module(disc_mod)

ROLE_RUNEBOX = disc_mod.ROLE_RUNEBOX
ROLE_RUNEFORGE = disc_mod.ROLE_RUNEFORGE
ROLE_RUNETAP = disc_mod.ROLE_RUNETAP
DiscoveredRuneDevice = disc_mod.DiscoveredRuneDevice
classify_rune_device = disc_mod.classify_rune_device
detect_device_led = disc_mod.detect_device_led
format_reader_title = disc_mod.format_reader_title
group_discovered_devices = disc_mod.group_discovered_devices
suggest_area_player = disc_mod.suggest_area_player


class TestRuneCastDiscovery(unittest.TestCase):
    def test_existing_writer_board_classified_as_runeforge_without_reflash(self) -> None:
        entities = [
            "update.office_nfc_reader_firmware",
            "binary_sensor.office_office_nfc_reader_card_present",
            "sensor.office_office_nfc_reader_current_card",
            "sensor.office_office_nfc_reader_card_ndef",
            "button.office_office_nfc_reader_write_next_card",
            "sensor.office_office_nfc_reader_writer_status",
            "select.office_office_nfc_reader_card_action",
        ]
        self.assertEqual(
            classify_rune_device(entities, model="esp32", sw_version="2026.12.2"),
            ROLE_RUNEFORGE,
        )

    def test_existing_reader_board_classified_as_runebox_without_reflash(self) -> None:
        entities = [
            "update.sunroom_bluetooth_proxy_firmware",
            "binary_sensor.sunroom_sunroom_bluetooth_proxy_card_present",
            "sensor.sunroom_sunroom_bluetooth_proxy_current_card",
            "sensor.sunroom_sunroom_bluetooth_proxy_card_ndef",
            "select.sunroom_sunroom_bluetooth_proxy_target_speaker",
        ]
        self.assertEqual(
            classify_rune_device(entities, model="esp32", sw_version="2026.12.2"),
            ROLE_RUNEBOX,
        )

    def test_v1_firmware_recognised_by_its_own_entities(self) -> None:
        self.assertEqual(
            classify_rune_device(["sensor.den_reader_runecast_protocol"], model="esp32"),
            ROLE_RUNEBOX,
        )

    def test_explicit_project_metadata_takes_priority(self) -> None:
        self.assertEqual(
            classify_rune_device([], project_name="runecast.runetap"),
            ROLE_RUNETAP,
        )
        self.assertEqual(
            classify_rune_device([], model="runecast.runebox"),
            ROLE_RUNEBOX,
        )
        self.assertEqual(
            classify_rune_device([], sw_version="runecast.runeforge 0.1.0"),
            ROLE_RUNEFORGE,
        )
        self.assertEqual(
            classify_rune_device(
                ["sensor.desk_current_card", "sensor.desk_writer_status"],
                project_name="runecast.custom",
            ),
            ROLE_RUNEFORGE,
        )
        self.assertEqual(
            classify_rune_device(
                ["sensor.hall_current_card"],
                project_name="runecast.custom",
            ),
            ROLE_RUNEBOX,
        )

    def test_home_assistant_split_project_metadata(self) -> None:
        entities = ["sensor.kitchen_current_card"]
        for model, role in (
            ("runetap", ROLE_RUNETAP),
            ("runebox", ROLE_RUNEBOX),
            ("runeforge", ROLE_RUNEFORGE),
        ):
            self.assertEqual(
                classify_rune_device(
                    entities,
                    model=model,
                    sw_version="0.1.0 (ESPHome 2026.12.3)",
                    manufacturer="runecast",
                ),
                role,
            )
        # RuneCast's own hub device is not a reader
        self.assertIsNone(
            classify_rune_device([], model="RuneCast Hub", manufacturer="RuneCast")
        )

    def test_non_runecast_devices_ignored(self) -> None:
        smart_plug = ["switch.kitchen_plug", "sensor.kitchen_plug_power"]
        plain_ble_proxy = [
            "update.hall_bluetooth_proxy_firmware",
            "button.hall_bluetooth_proxy_safe_mode_boot",
        ]
        self.assertIsNone(classify_rune_device(smart_plug, model="ESP32"))
        self.assertIsNone(classify_rune_device(plain_ble_proxy, model="esp32"))

    def test_detect_device_led_prefers_rune_ring(self) -> None:
        entities = [
            "light.kitchen_status_led",
            "light.kitchen_rune_ring",
            "sensor.kitchen_card_ndef",
        ]
        self.assertEqual(detect_device_led(entities), "light.kitchen_rune_ring")
        self.assertEqual(
            detect_device_led(["light.office_strip", "sensor.office_card_ndef"]),
            "light.office_strip",
        )
        self.assertIsNone(detect_device_led(["sensor.office_card_ndef"]))

    def test_suggest_area_player_prefers_non_plex_speaker(self) -> None:
        area_players = {
            "office": [
                "media_player.plex_plex_for_apple_tv_office",
                "media_player.office_speaker",
                "media_player.office_soundbar",
            ]
        }
        self.assertEqual(
            suggest_area_player("office", area_players, fallback_player="media_player.hub"),
            "media_player.office_soundbar",
        )
        self.assertEqual(
            suggest_area_player("kitchen", area_players, fallback_player="media_player.hub"),
            "media_player.hub",
        )
        self.assertIsNone(suggest_area_player(None, area_players))

    def test_display_label_formatting(self) -> None:
        unrouted = DiscoveredRuneDevice(
            device_id="dev-1",
            name="office-nfc-reader",
            role=ROLE_RUNEFORGE,
            role_label="RuneForge",
            area_id="office",
            area_name="Office",
            has_writer=True,
        )
        self.assertEqual(unrouted.display_label, "office-nfc-reader — RuneForge (Office)")

        routed = DiscoveredRuneDevice(
            device_id="dev-2",
            name="sunroom-reader",
            role=ROLE_RUNEBOX,
            role_label="RuneBox",
            area_id="sunroom",
            area_name="Sunroom",
            is_configured=True,
            configured_player="media_player.sunroom_speaker",
        )
        self.assertEqual(
            routed.display_label,
            "sunroom-reader — RuneBox (Sunroom) [routed -> media_player.sunroom_speaker]",
        )

    def test_format_reader_title_and_grouping(self) -> None:
        self.assertEqual(format_reader_title("RuneBox", "Hallway"), "RuneBox · Hallway")
        self.assertEqual(format_reader_title("RuneForge", "Desk"), "RuneForge · Desk")

        devices = [
            DiscoveredRuneDevice("1", "Zebra Box", ROLE_RUNEBOX, "RuneBox"),
            DiscoveredRuneDevice("2", "Alpha Box", ROLE_RUNEBOX, "RuneBox"),
            DiscoveredRuneDevice("3", "Kitchen Pad", ROLE_RUNETAP, "RuneTap"),
            DiscoveredRuneDevice("4", "Desk Writer", ROLE_RUNEFORGE, "RuneForge", has_writer=True),
        ]
        grouped = group_discovered_devices(devices)
        self.assertEqual([d.name for d in grouped["runeboxes"]], ["Alpha Box", "Zebra Box"])
        self.assertEqual([d.name for d in grouped["runetaps"]], ["Kitchen Pad"])
        self.assertEqual([d.name for d in grouped["runeforges"]], ["Desk Writer"])


if __name__ == "__main__":
    unittest.main()
