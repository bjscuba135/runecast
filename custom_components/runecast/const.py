"""Constants for the RuneCast integration."""

from __future__ import annotations

DOMAIN = "runecast"

# Web flasher & sidebar panel
FLASHER_URL = "https://bjscuba135.github.io/runecast/"
PANEL_URL_PATH = "runecast"
PANEL_STATIC_URL = "/runecast-static/runecast-panel.js"
PANEL_ICONS_URL = "/runecast-static/icons"
PANEL_VERSION = "0.1.0-beta.43"
# Reader/writer firmware this release expects. Keep in step with
# `runecast_firmware_version` in esphome/packages/runecast-reader.yaml.
LATEST_FIRMWARE_VERSION = "0.3.1"

# Config / Options keys
CONF_NAME = "name"
CONF_DEFAULT_PLAYER = "default_player"
CONF_ALLOWED_PLAYERS = "allowed_players"
CONF_SPEAKERS = "speakers"
CONF_SCREENS = "screens"
CONF_LED_LIGHT = "led_light"
CONF_RUNEBOUND_MODE = "runebound_mode"
CONF_REFUSE_MIFARE = "refuse_mifare_classic"
CONF_DEBOUNCE_SECONDS = "debounce_seconds"
CONF_PLEX_FILMS_LIBRARY = "plex_films_library"
CONF_PLEX_TV_LIBRARY = "plex_tv_library"
CONF_APPLE_TV_REMOTE = "apple_tv_remote"
CONF_PLEX_SCAN_BUTTON = "plex_scan_button"
CONF_READERS = "readers"
CONF_ENTRY_TYPE = "entry_type"
ENTRY_TYPE_HUB = "hub"
ENTRY_TYPE_READER = "reader"
CONF_HUB_ENTRY_ID = "hub_entry_id"
CONF_READER_DEVICE = "device_id"
CONF_READER_NAME = "reader_name"
CONF_READER_ROLE = "reader_role"
CONF_READER_ROLE_LABEL = "reader_role_label"
CONF_READER_AREA = "reader_area"
CONF_READER_PLAYER = "target_player"
CONF_READER_VIDEO_PLAYER = "video_player"
CONF_READER_TV_POWER = "tv_power_entity"
CONF_READER_PRE_VIDEO_ACTION = "pre_video_action"
CONF_READER_PRE_TV_ACTION = "pre_tv_action"
CONF_READER_ON_VIDEO_PAUSE = "on_video_pause_action"
CONF_READER_ON_VIDEO_END = "on_video_end_action"
CONF_READER_ON_TV_PAUSE = "on_tv_pause_action"
CONF_READER_ON_TV_END = "on_tv_end_action"
CONF_READER_VIDEO_END_TIMEOUT = "video_end_timeout"
CONF_READER_PRE_AUDIO_ACTION = "pre_audio_action"
CONF_READER_AUDIO_ENABLED = "audio_enabled"
CONF_READER_VIDEO_ENABLED = "video_enabled"
CONF_READER_CONTROLS_ENABLED = "controls_enabled"
CONF_READER_SCENES_ENABLED = "scenes_enabled"
CONF_READER_PLEX_FILMS_LIBRARY = "plex_films_library"
CONF_READER_PLEX_TV_LIBRARY = "plex_tv_library"
CONF_READER_TESTING_MODE = "testing_mode"
CONF_READER_LED = "led_light"
CONF_READER_LED_MODE = "led_mode"
CONF_READER_LED_FLASH_SECONDS = "led_flash_seconds"
CONF_READER_LED_EFFECT = "led_effect"
CONF_READER_LED_IDLE_ACTION = "led_idle_action"
CONF_READER_LED_PRESETS = "led_presets"
CONF_READER_QUIET_ENABLED = "quiet_hours_enabled"
CONF_READER_QUIET_START = "quiet_hours_start"
CONF_READER_QUIET_END = "quiet_hours_end"
CONF_READER_QUIET_MAX_VOLUME = "quiet_max_volume"
CONF_READER_QUIET_AUTO_SLEEP = "quiet_auto_sleep"
DEFAULT_QUIET_START = "19:30"
DEFAULT_QUIET_END = "07:00"
DEFAULT_QUIET_MAX_VOLUME = 30
DEFAULT_QUIET_AUTO_SLEEP = 0
LED_MODE_PERSISTENT = "persistent"
LED_MODE_FLASH_RESTORE = "flash_restore"
LED_IDLE_OFF = "off"
LED_IDLE_DIM_AMBER = "dim_amber"
LED_IDLE_KEEP = "keep"
DEFAULT_LED_MODE = LED_MODE_PERSISTENT
DEFAULT_LED_FLASH_SECONDS = 3
DEFAULT_LED_IDLE_ACTION = LED_IDLE_OFF
CONF_READER_RUNEBOUND = "runebound_mode"
CONF_READER_VOLUME = "default_volume"
CONF_READER_SPEAKER_MAP = "reader_speaker_map"
CONF_CARD_UID_MAP = "card_uid_map"

SIGNAL_SHARD_SCANNED = f"{DOMAIN}_shard_scanned"
SIGNAL_READERS_CHANGED = f"{DOMAIN}_readers_changed"
SIGNAL_CARDS_CHANGED = f"{DOMAIN}_cards_changed"
SIGNAL_LIBRARY_CHANGED = f"{DOMAIN}_library_changed"
EVENT_SHARD_SCANNED = "runecast_shard_scanned"

# Defaults
DEFAULT_NAME = "RuneCast"
DEFAULT_RUNEBOUND_MODE = False
DEFAULT_DEBOUNCE_SECONDS = 4
# A lifted card carries on, instead of starting again, if it is back within this time
CARD_RESUME_SECONDS = 600
# How long a speaker may take to start playing after a card is read
AUDIO_START_SECONDS = 30
DEFAULT_READER_VOLUME = 0
DEFAULT_VIDEO_END_TIMEOUT = 10
DEFAULT_PLEX_FILMS_LIBRARY = "Films"
DEFAULT_PLEX_TV_LIBRARY = "TV programmes"

# Card format v1 (docs: RuneShard Format v1). Raise CARD_FORMAT_VERSION only when an
# older RuneCast would do the wrong thing with a new card.
CARD_FORMAT_VERSION = 1
# The largest action that fits an NTAG215 beside the header
MAX_ACTION_BYTES = 446
# The version of the messages exchanged with readers and RuneForges
READER_PROTOCOL = 1
EVENT_CARD_SCAN = "esphome.runecast_scan"
EVENT_WRITE_RESULT = "esphome.runecast_write_result"
# Longest a burn can take before its result is treated as unknown
WRITE_RESULT_SECONDS = 90
# Long enough to choose an Apple TV user and then a Plex user
APPLE_TV_WAIT_SECONDS = 180
PLEX_ANDROID_APP = "com.plexapp.android"
# Opening the app by its ID makes many TVs drop the connection; this link works
PLEX_ANDROID_LINK = "plex://"
# How long an Android TV's Plex app gets to offer remote control once it is open
PLEX_CONNECT_SECONDS = 20
SPEAKER_TEST_SECONDS = 12
APPLE_TV_POLL_SECONDS = 2

# Service names
SERVICE_PLAY_SHARD = "play_shard"
SERVICE_WRITE_SHARD = "write_shard"

ATTR_PAYLOAD = "payload"
ATTR_TARGET_PLAYER = "target_player"
ATTR_VOLUME = "volume"
ATTR_SLEEP_MINUTES = "sleep_minutes"
ATTR_DEVICE_ID = "device_id"
ATTR_SHARD_ID = "shard_id"
ATTR_BY = "by"
ATTR_YEAR = "year"
ATTR_MEDIA_ID = "media_id"
ATTR_ACTION_TYPE = "action_type"
ATTR_MEDIA = "media"
ATTR_SPEAKER_OVERRIDE = "speaker_override"

# Supported NDEF shard payload types
VALID_TYPES: frozenset[str] = frozenset(
    {
        "album",
        "playlist",
        "playlist_shuffle",
        "audiobook",
        "artist",
        "track",
        "podcast",
        "podcast_latest",
        "radio",
        "folder",
        "uri",
        "plex_film",
        "plex_show",
        "plex_shuffle",
        "plex_season",
        "plex_episode",
        "scene",
        "script",
        "cmd",
    }
)

# Valid playback & utility commands for `cmd:` shards
VALID_COMMANDS: frozenset[str] = frozenset(
    {
        "pause",
        "stop",
        "play_pause",
        "next",
        "previous",
        "vol_up",
        "vol_down",
        "sleep_15",
        "sleep_30",
        "transfer",
    }
)

# RuneShard brand category RGB colours (matched to design system tokens)
CATEGORY_RGB: dict[str, tuple[int, int, int]] = {
    # Music — Amber (#F59E0B)
    "album": (245, 158, 11),
    "playlist": (245, 158, 11),
    "playlist_shuffle": (245, 158, 11),
    "artist": (245, 158, 11),
    "track": (245, 158, 11),
    "radio": (245, 158, 11),
    "folder": (245, 158, 11),
    "uri": (245, 158, 11),
    # Audiobooks — Emerald (#10B981)
    "audiobook": (16, 185, 129),
    # Podcasts — Cobalt Blue (#3B82F6)
    "podcast": (59, 130, 246),
    "podcast_latest": (59, 130, 246),
    # Films — Crimson (#EF4444)
    "plex_film": (239, 68, 68),
    # TV Series — Violet (#8B5CF6)
    "plex_show": (139, 92, 246),
    "plex_shuffle": (139, 92, 246),
    "plex_season": (139, 92, 246),
    "plex_episode": (139, 92, 246),
    # Controls & Timers — Cyan (#38BDF8)
    "cmd": (56, 189, 248),
    # Smart Scenes & Scripts — Magenta (#EC4899)
    "scene": (236, 72, 153),
    "script": (236, 72, 153),
}

DEFAULT_RGB: tuple[int, int, int] = (245, 158, 11)

# What each shard type and command is called in the panel
ACTION_LABELS: dict[str, tuple[str, str | None]] = {
    "Play Album": ("album", None),
    "Play Playlist": ("playlist", None),
    "Play Playlist (Shuffle)": ("playlist_shuffle", None),
    "Play Audiobook": ("audiobook", None),
    "Play Artist": ("artist", None),
    "Play Track": ("track", None),
    "Play Podcast": ("podcast", None),
    "Play Podcast (Most Recent)": ("podcast_latest", None),
    "Play Radio": ("radio", None),
    "Play Exact URI": ("uri", None),
    "Plex: Play Film": ("plex_film", None),
    "Plex: Next Episode": ("plex_show", None),
    "Plex: Random Episode": ("plex_shuffle", None),
    "Plex: Play Season": ("plex_season", None),
    "Plex: Play Episode": ("plex_episode", None),
    "Smart Scene": ("scene", None),
    "Smart Script": ("script", None),
    "Control: Pause": ("cmd", "pause"),
    "Control: Stop": ("cmd", "stop"),
    "Control: Play / Pause": ("cmd", "play_pause"),
    "Control: Next Track": ("cmd", "next"),
    "Control: Previous Track": ("cmd", "previous"),
    "Control: Volume Up": ("cmd", "vol_up"),
    "Control: Volume Down": ("cmd", "vol_down"),
    "Control: Sleep 15 min": ("cmd", "sleep_15"),
    "Control: Sleep 30 min": ("cmd", "sleep_30"),
    "Control: Bring Music Here": ("cmd", "transfer"),
}
