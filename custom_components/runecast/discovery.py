"""Pure-Python RuneCast device classification and room-area matching.

Kept free of Home Assistant runtime imports so unit tests can run cleanly
in any standard Python environment.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

ROLE_RUNEFORGE = "runeforge"
ROLE_RUNEBOX = "runebox"
ROLE_RUNETAP = "runetap"

ROLE_LABELS: dict[str, str] = {
    ROLE_RUNEFORGE: "RuneForge",
    ROLE_RUNEBOX: "RuneBox",
    ROLE_RUNETAP: "RuneTap",
}


@dataclass(frozen=True)
class DiscoveredRuneDevice:
    """A RuneCast NFC reader or writer discovered in Home Assistant."""

    device_id: str
    name: str
    role: str
    role_label: str
    area_id: str | None = None
    area_name: str | None = None
    suggested_player: str | None = None
    detected_led: str | None = None
    has_writer: bool = False
    is_configured: bool = False
    configured_player: str | None = None

    @property
    def display_label(self) -> str:
        """Human-readable label for Home Assistant option pickers."""
        label = f"{self.name} — {self.role_label}"
        if self.area_name:
            label = f"{label} ({self.area_name})"
        if self.is_configured:
            if self.configured_player:
                label = f"{label} [routed -> {self.configured_player}]"
            else:
                label = f"{label} [routed]"
        return label


def classify_rune_device(
    entity_ids: Iterable[str],
    model: str | None = None,
    sw_version: str | None = None,
    project_name: str | None = None,
    manufacturer: str | None = None,
) -> str | None:
    """Classify a device as RuneForge, RuneBox, RuneTap, or None.

    Checks explicit ``runecast.*`` metadata first (from ``esphome.project``),
    then falls back to ESPHome entity fingerprints for boards that define their
    own ``esphome.project``.

    Home Assistant splits ``runecast.runetap`` into manufacturer ``runecast``
    and model ``runetap``, so the two are joined again here.
    """
    model_name = str(model or "").strip().lower()
    if (
        not project_name
        and str(manufacturer or "").strip().lower() == "runecast"
        and model_name in ROLE_LABELS  # not RuneCast's own hub device
    ):
        project_name = f"runecast.{model_name}"
    ents = [str(e).lower() for e in entity_ids if e]
    has_card_present = any(e.endswith("_card_present") for e in ents)
    has_firmware = any(
        e.endswith("_runecast_protocol") or e.endswith("_runecast_firmware") for e in ents
    )
    has_writer = any(e.endswith("_writer_status") for e in ents)

    meta = " ".join(
        part.strip().lower()
        for part in (project_name, model, sw_version)
        if part
    )
    if "runecast.runeforge" in meta:
        return ROLE_RUNEFORGE
    if "runecast.runetap" in meta:
        return ROLE_RUNETAP
    if "runecast.runebox" in meta:
        return ROLE_RUNEBOX
    if "runecast." in meta:
        return ROLE_RUNEFORGE if has_writer else ROLE_RUNEBOX

    # Otherwise go by RuneCast's own entities. Boards from before the firmware entity
    # still count, so that the panel can ask for them to be reflashed.
    has_current_card = any(e.endswith("_current_card") for e in ents)
    if has_firmware or (has_card_present and (has_writer or has_current_card)):
        return ROLE_RUNEFORGE if has_writer else ROLE_RUNEBOX

    return None


def detect_device_led(entity_ids: Iterable[str]) -> str | None:
    """Return the preferred RGB Rune Ring light entity on a device, if any."""
    lights = sorted(
        e for e in entity_ids if isinstance(e, str) and e.startswith("light.")
    )
    for ent_id in lights:
        if "_rune_ring" in ent_id.lower():
            return ent_id
    return lights[0] if lights else None


def suggest_area_player(
    area_id: str | None,
    area_players: dict[str, list[str]],
    fallback_player: str | None = None,
) -> str | None:
    """Suggest the best media_player entity for a device's Home Assistant area."""
    if area_id:
        candidates = [p for p in area_players.get(area_id, []) if p]
        if candidates:
            # Prefer room speakers over transient Plex client entities
            ranked = sorted(
                candidates,
                key=lambda eid: (eid.lower().startswith("media_player.plex_"), eid.lower()),
            )
            return ranked[0]
    return fallback_player


def format_reader_title(role_label: str, name: str) -> str:
    """Format a sort-grouped Home Assistant config entry title."""
    clean_role = str(role_label or "RuneBox").strip()
    clean_name = str(name or "").strip() or "Reader"
    return f"{clean_role} · {clean_name}"


def group_discovered_devices(
    devices: Iterable[DiscoveredRuneDevice],
) -> dict[str, list[DiscoveredRuneDevice]]:
    """Group discovered RuneCast devices into Boxes, Taps, and Forges."""
    groups: dict[str, list[DiscoveredRuneDevice]] = {
        "runeboxes": [],
        "runetaps": [],
        "runeforges": [],
    }
    for dev in devices:
        if dev.role == ROLE_RUNEFORGE:
            groups["runeforges"].append(dev)
        elif dev.role == ROLE_RUNETAP:
            groups["runetaps"].append(dev)
        else:
            groups["runeboxes"].append(dev)

    for key in groups:
        groups[key].sort(key=lambda item: item.name.lower())
    return groups
