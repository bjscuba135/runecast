# RuneCast Hardware & 3D-Printable Enclosures — Coming Soon

> **Status: In final print & LED test validation.** CAD sources, pre-oriented support-free STLs, multi-material `.3mf` print profiles, wiring diagrams, and real printed build photos will be published here (and on MakerWorld / Printables) once physical bench testing wraps up.

## Planned Modular Lineup

RuneCast uses a **two-core, swappable-shell** architecture so every enclosure is **100% support-free FDM**, fits **both USB-C and Micro-USB** 30-pin ESP32 DevKit v1 boards, and ships with **both** split single-extruder STLs and combined MMU/AMS `.3mf` files:

| Tier | Form Factor | Target Envelope | Role |
|---|---|---|---|
| **`RuneBox_Standalone`** | Upright slot-in dock | `82.0 × 71.3 × 68.0 mm` | One-piece minimalist player (no outer shell needed) |
| **`RuneBox_Core`** | Slim slot-in core | `70.0 × 44.0 × 54.0 mm` | Slides into swappable **`RuneShell_Box`** themes (`58%` smaller volume, left USB-C, top hex LED portal) |
| **`RuneTap_Core`** | Low-profile flat-top core | `70.0 × 62.0 × 38.0 mm` | Smooth screw-free reading face (bottom M3 screws, rear USB-C, downward LED underglow) for **`RuneShell_Tap`** (`0°`, `45°`, `90°`) |

### Launch Flagship Shells
- **`RuneShell_Box / #01 Rune Monolith`** — matte charcoal chamfered sleeve, fluted sides, Silk Copper `R`-in-crystal faceplate, top hexagonal diffuser.
- **`RuneShell_Tap / #01 RuneForge Altar (0°)`** — stepped charcoal desk writer/player altar with 360° plinth underglow vents and Silk Copper top tablet.
- **`RuneShell_Tap / #02 Monolith Easel (45°)`** — fluted 45° art-display stand with built-in front card-rest ledge and Silk Copper deck inlay.
- **Universal Maker Cutouts** (`RuneShell_Box_Cutout.step` & `RuneShell_Tap_Cutout.step`) — boolean-subtract from any 3D model to create custom community shells *(planned under `CC BY 4.0`)*.

## Preliminary Bill of Materials (Per Unit)

| Qty | Part | Notes |
|---|---|---|
| 1× | **30-pin ESP32 DevKit v1** | USB-C or Micro-USB (`51.5 × 28.0 mm` PCB) |
| 1× | **Elechouse PN532 V3 NFC Module** | Red PCB (`42.7 × 40.4 mm`), **set DIP switches to I2C (`1=ON, 2=OFF`)** |
| 4× | **Female-to-female DuPont jumpers** | `VCC → 3V3`, `GND → GND`, `SDA → GPIO21`, `SCL → GPIO22` |
| 4× | **M3 × 8–10 mm countersunk screws** | Self-tapping into pilot bores (or M3 heat-set inserts) |
| 1× *(optional)* | **`CJMCU-2812-7` 7-LED WS2812 puck** | `Ø23–24 mm`, 3 soldered wires (`5V → VIN`, `GND → GND`, `IN → GPIO16`) |
| N× | **Blank rewritable NTAG215 CR80 PVC cards** | `85.6 × 54.0 mm`, 13.56 MHz (`504 bytes` user memory) — **RuneShards** |

*Check back soon for final tested print profiles, assembly guides, and community shell templates!*
