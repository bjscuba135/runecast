<p align="center">
  <img src="docs/assets/rune_mark_icon_dark.png" width="128" height="128" alt="RuneCast logo">
</p>

<h1 align="center">RuneCast</h1>

<p align="center">
  <strong>Tactile NFC media players &amp; card writer for Home Assistant, Music Assistant, and Plex.</strong><br>
  Drop a <strong>RuneShard</strong> card onto a <strong>RuneBox</strong> or <strong>RuneTap</strong> to start albums, playlists, audiobooks, films, TV shows, or smart scenes.
</p>

---

> ### 🛠️ Hardware &amp; 3D-Printable Enclosures — Coming Soon
> Modular, 100% support-free enclosures (**`RuneBox_Core`**, **`RuneTap_Core`**, **`RuneBox_Standalone`**, swappable **`RuneShell_Box`** &amp; **`RuneShell_Tap`** shells, split STLs + combined MMU `.3mf` files, and universal maker cutout `.STEP` blanks) are currently in final print &amp; RGB LED validation.
> See [**`hardware/README.md`**](hardware/README.md) for the preliminary BOM and planned launch lineup.

---

## Features

- **Speakers & Screens:** Set up each speaker and TV once under **Hub Settings → Speakers & Screens**: give it a name and room, say how it plays films (Plex on an Apple TV, on an Android or Google TV, or a Plex player directly), and press **Test**. RuneCast spots duplicate entries for the same speaker and suggests the best one. Each device then only needs a speaker and a screen from that short list, same room first. **No screen** turns film and TV cards off for that room. Players your devices already use are listed for you, and existing cards keep working.
- **Runebound mode:** lift a card to pause, put the same card back within 10 minutes to carry on where it stopped.
- **RuneCast Sidebar Panel &amp; Unified Merged Devices:** Each ESPHome board merges automatically with its RuneCast reader via MAC address into **one unified device** with native interactive **`Target speaker`**, **`Runebound mode`**, **`Default volume`**, and **`Last RuneShard`** entities (keeping ESPHome firmware pure hardware only). Open **RuneCast** in the sidebar for every device on one page, with filter pills for RuneForges, RuneBoxes, RuneTaps and Now Playing, an inline **Forge a RuneShard** writer, and a **+ Flash Rune Device** button.
- **One-Click Web Flasher (Zero YAML):** Flash ready-to-use **RuneBox**, **RuneTap**, or **RuneForge** firmware straight from Chrome/Edge at [**bjscuba135.github.io/runecast**](https://bjscuba135.github.io/runecast/) with Improv Wi-Fi setup — no ESPHome YAML editing required.
- **Self-Contained NDEF Cards (`RuneShards`):** Store the action directly on blank NTAG215 cards — in a small, versioned format with optional one-off volume, sleep timer, and speaker overrides.
- **Music Assistant + Audiobookshelf + Plex:** Plays albums, shuffled playlists, audiobooks, podcasts, radio, films, next unwatched TV episodes (including Apple TV profile/PIN login-wait), playback commands, and HA scenes and scripts.
- **Films on Android / Google TV:** Plex's 2026 TV app can't be told to play, so a film card opens the film's page and you press OK on the remote. Lifting the card pauses the TV and putting it back carries on. TV show cards open the show's page. To skip Plex's user menu, turn on its automatic sign-in on that TV.
- **Quiet Hours:** Give a room a quiet window (it can run past midnight) with a volume limit and an optional auto sleep timer. It applies to anything RuneCast plays there; turning the speaker up by hand still works.
- **WLED Presets:** Choose a saved WLED preset for each kind of shard. In Flash & Restore mode the light goes back to how it was.
- **Category-Coded RGB Feedback:** Automatically tints an optional 7-LED **`CJMCU-2812-7`** WS2812 ring to match each card category (Amber Music · Emerald Audiobooks · Crimson Films · Violet TV · Cyan Controls · Magenta Scenes).
- **Built-In Toggleable Bluetooth Proxy:** Enabled by default on standalone RuneCast boards and switchable **ON / OFF** directly from the Home Assistant device page (just like Everything Presence sensors), so rooms that already have a BLE proxy can turn it off without reflashing.
- **Generic ESPHome Packages:** Drop-in reader, **RuneForge** desk card writer, toggleable Bluetooth Proxy, and optional RGB LED ring packages with zero hardcoded room/speaker names.

## RuneShard NDEF Format

A card holds two small JSON records: a header with the format version and Library ID, then what to play.
```json
{"rc":1,"id":"a1b2c3d4e5f6"}
{"t":"plex_film","m":"Dune","y":2021,"x":"imdb:tt1160419","v":35}
```

RuneCast finds the exact film, album or book, using its permanent ID where it has one, and never plays a near match. A card made by a newer version of RuneCast is refused with a message, not misread. Each action can be up to `446` bytes, which fits an NTAG215.

| Field | Meaning |
|---|---|
| `t` | Shard type (`album`, `playlist`, `playlist_shuffle`, `audiobook`, `artist`, `track`, `podcast`, `radio`, `folder`, `uri`, `plex_film`, `plex_show`, `plex_shuffle`, `plex_season`, `plex_episode`, `scene`, `script`, `cmd`) |
| `m` | Media title, URI, scene or script entity ID, or command (`pause`, `stop`, `play_pause`, `next`, `previous`, `vol_up`, `vol_down`, `sleep_15`, `sleep_30`, `transfer`) |
| `by` | Optional artist or author |
| `y` | Optional release year |
| `x` | Optional permanent media ID, such as `imdb:tt1160419` |
| `lib`, `s`, `e` | Plex library, season and episode |
| `v` | Optional volume override (`1–100%`) |
| `sl` | Optional sleep timer (`1–120 min`) |
| `sp` | Optional one-off `media_player` entity ID or friendly name |

Cards from before this format (plain text such as `album: Kind of Blue`) need to be burned again, and readers need the matching firmware, which requires ESPHome 2026.11.0 or newer.

### Which cards to buy

| Card | Works? | Notes |
|---|---|---|
| **NTAG215** | **Recommended** | Written and checked. Keeps working even if your Library is lost. |
| NTAG216 | Yes | Same as NTAG215, but costs more. |
| NTAG213 | Short titles only | Often too small once the artist, year and media ID are added. |
| MIFARE Classic | Link only | Nothing is written. RuneCast links the card's UID to a saved shard, so it stops working if the Library is lost. You can refuse these cards in Hub Settings. |
| Phones, bank cards | No | Many change their UID every time they are read. |

## Installation (HACS — Beta Channel)

1. Open **HACS → Integrations → ⋮ → Custom repositories**.
2. Add `https://github.com/bjscuba135/runecast` as category **Integration**.
3. Open **RuneCast** in HACS → click **Download** → toggle **Show beta versions** **ON** → select the newest beta → download & restart Home Assistant.
4. Go to **Settings → Devices &amp; Services → Add Integration → RuneCast**.

## ESPHome Setup

Copy the packages from [`esphome/packages/`](esphome/packages/) into your ESPHome `packages/` folder, then use the starter configs in [`esphome/examples/`](esphome/examples/):
- [`runebox.yaml`](esphome/examples/runebox.yaml) — room NFC reader + toggleable Bluetooth Proxy (+ optional RGB Rune Ring)
- [`runeforge.yaml`](esphome/examples/runeforge.yaml) — desk NFC card writer + reader + toggleable Bluetooth Proxy + RGB Rune Ring

*(Already running an upstream Bluetooth Proxy board? Include only `runecast-reader.yaml` and omit `runecast-bluetooth-proxy.yaml`.)*

## Services

- `runecast.play_shard` — parse and execute any RuneShard payload programmatically
- `runecast.write_shard` — arm a connected RuneForge ESPHome writer to write the next tapped card

## Roadmap Before Full Release

1. Add `brands_submission/custom_integrations/runecast/*.png` via a PR to [`home-assistant/brands`](https://github.com/home-assistant/brands).
2. Publish real print photos, `.STEP` cutouts, split STLs, and `.3mf` profiles into `hardware/` once testing completes.
3. Promote from the `v0.1.x-beta` pre-release channel to `v0.1.0` / HACS Default.

## License

Software is released under the [MIT License](LICENSE). Upcoming 3D hardware files will be released under **CC BY 4.0**.
