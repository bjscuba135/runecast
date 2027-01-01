/**
 * RuneCast custom Home Assistant sidebar panel.
 * Tile overview -> Device Now Playing stage + Forge / Settings sub-pages
 * with per-group toggles and Testing Mode (dry-run) verification.
 */

// Official RuneCast vector paths (from docs/assets/rune_mark_transparent.svg)
const RUNE_HEX_D =
  "M 58.00 69.00 L 58.00 187.00 L 128.00 234.00 L 198.00 187.00 L 198.00 69.00 L 128.00 22.00 Z M 184.00 76.46 L 184.00 179.54 L 128.00 217.14 L 72.00 179.54 L 72.00 76.46 L 128.00 38.86 Z";
const RUNE_R_D =
  "M 97.50 182.00 L 97.50 188.00 L 112.50 188.00 L 112.50 146.37 L 150.94 181.53 L 156.47 186.60 L 166.60 175.53 L 122.34 135.04 L 171.58 108.00 L 112.50 75.56 L 112.50 74.00 L 112.50 68.00 L 97.50 68.00 L 97.50 78.08 L 97.50 84.44 L 97.50 131.56 L 97.50 137.92 Z M 112.50 92.67 L 140.42 108.00 L 112.50 123.33 Z";

const RUNE_MARK_SVG = (size = 38) => `
<svg viewBox="0 0 256 256" width="${size}" height="${size}" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <path fill="#F59E0B" fill-rule="evenodd" d="${RUNE_HEX_D}"/>
  <path fill="#FBBF24" fill-rule="evenodd" d="${RUNE_R_D}"/>
</svg>
`;

// The version in the address this page was loaded from. Home Assistant changes it on every
// update, but a page that was already open keeps running the old code until it is reloaded.
const LOADED_VERSION = new URL(import.meta.url).searchParams.get("v") || "";

const ROLE_ICONS = {
  hub: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><polygon points="12,2 20,7 20,17 12,22 4,17 4,7"/><circle cx="12" cy="12" r="3"/></svg>`,
  runebox: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="2.5"/><path d="M8 9h8"/><path d="M10 14h4"/></svg>`,
  runetap: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 16l3-8h10l3 8H4z"/><path d="M3 19h18"/><path d="M12 10v3"/></svg>`,
  runeforge: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 19h14"/><path d="M7 19l1.5-5h7L17 19"/><polygon points="12,3 16,7 12,11 8,7"/></svg>`,
  other: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M9 10a4 4 0 0 1 6 0"/><path d="M10.5 13a2 2 0 0 1 3 0"/></svg>`,
};

// Official RuneCast category accent palette
const CATEGORY_META = {
  album: { color: "#F59E0B", label: "Music · Album", icon: "music" },
  playlist: { color: "#F59E0B", label: "Music · Playlist", icon: "music" },
  playlist_shuffle: { color: "#F59E0B", label: "Music · Shuffle", icon: "music" },
  artist: { color: "#F59E0B", label: "Music · Artist", icon: "music" },
  track: { color: "#F59E0B", label: "Music · Track", icon: "music" },
  radio: { color: "#F59E0B", label: "Music · Radio", icon: "music" },
  folder: { color: "#F59E0B", label: "Music · Folder", icon: "music" },
  uri: { color: "#F59E0B", label: "Music · URI", icon: "music" },
  audiobook: { color: "#10B981", label: "Audiobook", icon: "audiobook" },
  podcast: { color: "#3B82F6", label: "Podcast · Unplayed", icon: "podcast" },
  podcast_latest: { color: "#3B82F6", label: "Podcast · Latest", icon: "podcast" },
  plex_film: { color: "#EF4444", label: "Plex · Film", icon: "film" },
  plex_show: { color: "#8B5CF6", label: "Plex · Next Ep", icon: "tv" },
  plex_shuffle: { color: "#8B5CF6", label: "Plex · Random Ep", icon: "tv" },
  plex_season: { color: "#8B5CF6", label: "Plex · Season", icon: "tv" },
  plex_episode: { color: "#8B5CF6", label: "Plex · Episode", icon: "tv" },
  cmd: { color: "#38BDF8", label: "Control", icon: "controls" },
  scene: { color: "#EC4899", label: "Smart Scene", icon: "scene" },
  script: { color: "#EC4899", label: "Smart Script", icon: "scene" },
};

// Finalized RuneCast Minimalist Monoline category icons (matching #S1–#S8 cards)
const MONOLINE_ICONS = {
  music: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M9 17V6l10-2v11"/><circle cx="6.5" cy="17" r="2.5"/><circle cx="16.5" cy="15" r="2.5"/></svg>`,
  audiobook: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 12L5 10v8l7 2 7-2v-8l-7 2z"/><path d="M12 12v8"/><path d="M8.5 7.5a5 5 0 0 1 7 0"/><path d="M6.2 5a8.5 8.5 0 0 1 11.6 0"/></svg>`,
  podcast: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="3.5" width="6" height="10.5" rx="3"/><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0"/><path d="M12 18v3M9 21h6"/></svg>`,
  film: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3.5" y="6" width="17" height="13" rx="2"/><path d="M3.5 10h17M8.5 6l-1.5 4M13.5 6l-1.5 4M18.5 6l-1.5 4"/><path d="M10.5 12.8l4 2.2-4 2.2v-4.4z"/></svg>`,
  tv: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3.5" y="8" width="17" height="11.5" rx="2.5"/><path d="M12 8L8 4M12 8l4-4"/><path d="M10.5 11.8l4 2.2-4 2.2v-4.4z"/></svg>`,
  controls: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M5.5 6.5l7.5 5.5-7.5 5.5V6.5z"/><path d="M15.5 7v10M19 7v10"/></svg>`,
  cmd_play_pause: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 6.5l7.5 5.5-7.5 5.5V6.5z"/><path d="M15.5 7v10M19.5 7v10"/></svg>`,
  cmd_pause: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="6.5" y="5" width="3.8" height="14" rx="1"/><rect x="13.7" y="5" width="3.8" height="14" rx="1"/></svg>`,
  cmd_stop: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><rect x="6" y="6" width="12" height="12" rx="2"/></svg>`,
  cmd_next: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M5 6.5l8 5.5-8 5.5V6.5z"/><path d="M17.5 6.5v11"/></svg>`,
  cmd_previous: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M19 6.5l-8 5.5 8 5.5V6.5z"/><path d="M6.5 6.5v11"/></svg>`,
  cmd_vol_up: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 9.5H8l4.5-4v13L8 14.5H4.5z"/><path d="M16 9a4 4 0 0 1 0 6"/><path d="M18.8 6.5a7.5 7.5 0 0 1 0 11"/></svg>`,
  cmd_vol_down: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 9.5H8l4.5-4v13L8 14.5H4.5z"/><path d="M16.5 12h4.5"/></svg>`,
  cmd_sleep_15: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M19 14.5A7.5 7.5 0 0 1 9.5 5a7.5 7.5 0 1 0 9.5 9.5z"/><path d="M15.5 5.5h4l-2.5 3.5"/></svg>`,
  cmd_sleep_30: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M6.5 4h11M6.5 20h11M7.5 4v3.5L12 12l4.5 4.5V20M16.5 4v3.5L12 12l-4.5 4.5V20"/></svg>`,
  cmd_transfer: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9h14l-3.5-3.5"/><path d="M20 15H6l3.5 3.5"/></svg>`,
  moon: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M19 14.5A7.5 7.5 0 0 1 9.5 5a7.5 7.5 0 1 0 9.5 9.5z"/></svg>`,
  hourglass: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M6.5 4h11M6.5 20h11M7.5 4v3.5L12 12l4.5 4.5V20M16.5 4v3.5L12 12l-4.5 4.5V20"/></svg>`,
  scene: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.9 6.6L20.5 12l-6.6 2.4L12 21l-1.9-6.6L3.5 12l6.6-2.4L12 3z"/><path d="M18.5 4v3M17 5.5h3"/></svg>`,
};

const TRANSPORT_ICONS = {
  prev: `<svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor"><path d="M6 6h2v12H6zm3.5 6l8.5 6V6z"/></svg>`,
  play: `<svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>`,
  pause: `<svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg>`,
  stop: `<svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor"><path d="M6 6h12v12H6z"/></svg>`,
  next: `<svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor"><path d="M6 18l8.5-6L6 6v12zM16 6v12h2V6h-2z"/></svg>`,
  back: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 18l-6-6 6-6"/></svg>`,
};

const VIDEO_SHARD_TYPES = new Set([
  "plex_film",
  "plex_show",
  "plex_shuffle",
  "plex_season",
  "plex_episode",
]);

const LIBRARY_CATEGORIES = [
  { id: "all", label: "All" },
  { id: "music", label: "Music" },
  { id: "audiobook", label: "Audiobooks" },
  { id: "podcast", label: "Podcasts" },
  { id: "film", label: "Films" },
  { id: "tv", label: "TV" },
  { id: "controls", label: "Controls" },
  { id: "scene", label: "Scenes & Scripts" },
];

const CR80_WIDTH = 638;
const CR80_HEIGHT = 1011;
const A4_WIDTH = 2480;
const A4_HEIGHT = 3508;

// Scene & script shards show the entity's own Home Assistant icon
function usesHaIcon(actionType) {
  return actionType === "scene" || actionType === "script";
}

function libraryCategoryForType(actionType) {
  const clean = String(actionType || "").trim().toLowerCase();
  if (clean === "plex_film") return "film";
  if (["plex_show", "plex_shuffle", "plex_season", "plex_episode"].includes(clean)) return "tv";
  if (clean === "podcast" || clean === "podcast_latest") return "podcast";
  if (clean === "audiobook") return "audiobook";
  if (clean === "cmd") return "controls";
  if (usesHaIcon(clean)) return "scene";
  return "music";
}

const STYLE_CATEGORY_META = [
  { id: "music", label: "Music", icon: "music", color: "#F59E0B" },
  { id: "audiobook", label: "Audiobooks", icon: "audiobook", color: "#10B981" },
  { id: "podcast", label: "Podcasts", icon: "podcast", color: "#3B82F6" },
  { id: "film", label: "Films", icon: "film", color: "#EF4444" },
  { id: "tv", label: "TV Shows", icon: "tv", color: "#8B5CF6" },
  { id: "controls", label: "Controls", icon: "controls", color: "#06B6D4" },
  { id: "scene", label: "Scenes", icon: "scene", color: "#EC4899" },
];

const DEFAULT_CATEGORY_STYLES = {
  music: { layout: "obsidian", fit: "auto", accent: "", zoom: 1.0, offset_x: 0, offset_y: 0, show_title: true, show_subtitle: true },
  audiobook: { layout: "obsidian", fit: "auto", accent: "", zoom: 1.0, offset_x: 0, offset_y: 0, show_title: true, show_subtitle: true },
  podcast: { layout: "obsidian", fit: "auto", accent: "", zoom: 1.0, offset_x: 0, offset_y: 0, show_title: true, show_subtitle: true },
  film: { layout: "cinema", fit: "auto", accent: "", zoom: 1.0, offset_x: 0, offset_y: 0, show_title: false, show_subtitle: false },
  tv: { layout: "cinema", fit: "auto", accent: "", zoom: 1.0, offset_x: 0, offset_y: 0, show_title: false, show_subtitle: false },
  controls: { layout: "obsidian", fit: "auto", accent: "", zoom: 1.0, offset_x: 0, offset_y: 0, show_title: true, show_subtitle: true },
  scene: { layout: "obsidian", fit: "auto", accent: "", zoom: 1.0, offset_x: 0, offset_y: 0, show_title: true, show_subtitle: true },
};

const SHARD_SUBTYPES_BY_CATEGORY = {
  music: [
    { type: "album", label: "Album", placeholder: "e.g. Dark Side of the Moon" },
    { type: "playlist", label: "Playlist", placeholder: "e.g. Morning Classics" },
    { type: "playlist_shuffle", label: "Playlist · Shuffle", placeholder: "e.g. Family Road Trip" },
    { type: "artist", label: "Artist", placeholder: "e.g. Elton John" },
    { type: "track", label: "Track", placeholder: "e.g. Rocket Man" },
    { type: "radio", label: "Radio", placeholder: "e.g. BBC Radio 6 Music" },
    { type: "uri", label: "Exact URI", placeholder: "e.g. library://album/42" },
  ],
  audiobook: [
    { type: "audiobook", label: "Audiobook", placeholder: "e.g. Yumi and the Nightmare Painter" },
  ],
  podcast: [
    { type: "podcast", label: "Next Unplayed", placeholder: "e.g. Stuff You Should Know" },
    { type: "podcast_latest", label: "Most Recent", placeholder: "e.g. The News Briefing" },
  ],
  film: [
    { type: "plex_film", label: "Plex Film", placeholder: "e.g. Harry Potter and the Half-Blood Prince" },
  ],
  tv: [
    { type: "plex_show", label: "Continue / Next Ep", placeholder: "e.g. Stargate SG-1" },
    { type: "plex_shuffle", label: "Random Episode", placeholder: "e.g. The Simpsons" },
    { type: "plex_season", label: "Specific Season", placeholder: "e.g. Stargate SG-1" },
    { type: "plex_episode", label: "Specific Episode", placeholder: "e.g. Stargate SG-1" },
  ],
  controls: [
    { type: "cmd", label: "Control Command", placeholder: "" },
  ],
  scene: [
    { type: "scene", label: "Smart Scene", placeholder: "e.g. scene.movie_night" },
    { type: "script", label: "Script", placeholder: "e.g. script.goodnight" },
  ],
};

function parsePlexSpecClient(rawMedia) {
  const text = String(rawMedia || "").trim();
  let library = "";
  let rest = text;
  if (text.includes("|")) {
    const idx = text.indexOf("|");
    library = text.slice(0, idx).trim();
    rest = text.slice(idx + 1).trim();
  }
  let show = rest;
  let season = "";
  let episode = "";
  if (rest.includes("::")) {
    const idx = rest.lastIndexOf("::");
    show = rest.slice(0, idx).trim();
    const spec = rest.slice(idx + 2).trim();
    const mSe = spec.match(/^s(?:eason)?\s*(\d{1,3})\s*e(?:p(?:isode)?)?\s*(\d{1,3})$/i);
    const mS = spec.match(/^s(?:eason)?\s*(\d{1,3})$/i);
    if (mSe) {
      season = String(Number(mSe[1]));
      episode = String(Number(mSe[2]));
    } else if (mS) {
      season = String(Number(mS[1]));
    }
  }
  return { library, show, season, episode };
}

function buildPlexSpecClient(show, season, episode, actionType, library = "") {
  const cleanShow = String(show || "").trim();
  if (!cleanShow) return "";
  const libPrefix = library ? `${String(library).trim()} | ` : "";
  const sNum = Number(season || 0);
  const eNum = Number(episode || 0);
  if (actionType === "plex_episode" && sNum > 0 && eNum > 0) {
    return `${libPrefix}${cleanShow} :: S${String(sNum).padStart(2, "0")}E${String(eNum).padStart(2, "0")}`;
  }
  if (actionType === "plex_season" && sNum > 0) {
    return `${libPrefix}${cleanShow} :: S${sNum}`;
  }
  return `${libPrefix}${cleanShow}`;
}

function iconKeyForShard(type, media = "") {
  const cleanType = String(type || "").trim().toLowerCase();
  if (cleanType === "cmd") {
    const cmd = String(media || "").trim().toLowerCase();
    const key = `cmd_${cmd}`;
    if (MONOLINE_ICONS[key]) return key;
    return "controls";
  }
  return CATEGORY_META[cleanType]?.icon || "music";
}

function actionBadgeForShard(item) {
  const t = String(item?.action_type || "").trim().toLowerCase();
  if (t === "album") return { label: "ALBUM", icon: "music" };
  if (t === "playlist") return { label: "PLAYLIST", icon: "music" };
  if (t === "playlist_shuffle") return { label: "SHUFFLE", icon: "shuffle" };
  if (t === "artist") return { label: "ARTIST", icon: "music" };
  if (t === "track") return { label: "TRACK", icon: "music" };
  if (t === "radio") return { label: "RADIO", icon: "music" };
  if (t === "uri") return { label: "URI", icon: "music" };
  if (t === "podcast") return { label: "UNPLAYED", icon: "next" };
  if (t === "podcast_latest") return { label: "LATEST", icon: "dot" };
  if (t === "plex_show") return { label: "NEXT EP", icon: "next" };
  if (t === "plex_shuffle") return { label: "RANDOM", icon: "shuffle" };
  if (t === "plex_season") {
    const parsed = parsePlexSpecClient(item?.media);
    return { label: parsed.season ? `SEASON ${parsed.season}` : "SEASON", icon: "next" };
  }
  if (t === "plex_episode") {
    const parsed = parsePlexSpecClient(item?.media);
    const label =
      parsed.season && parsed.episode
        ? `S${String(parsed.season).padStart(2, "0")}E${String(parsed.episode).padStart(2, "0")}`
        : "EPISODE";
    return { label, icon: "play" };
  }
  if (t === "script") return { label: "SCRIPT", icon: "play" };
  if (t === "cmd") {
    const cmd = String(item?.media || "").trim().toLowerCase();
    if (cmd === "sleep_15") return { label: "15 MIN", icon: "moon" };
    if (cmd === "sleep_30") return { label: "30 MIN", icon: "hourglass" };
  }
  return null;
}

const CONTROL_COMMANDS = [
  { cmd: "play_pause", label: "Play / Pause", icon: "cmd_play_pause" },
  { cmd: "pause", label: "Pause", icon: "cmd_pause" },
  { cmd: "stop", label: "Stop", icon: "cmd_stop" },
  { cmd: "next", label: "Next Track", icon: "cmd_next" },
  { cmd: "previous", label: "Prev Track", icon: "cmd_previous" },
  { cmd: "vol_up", label: "Volume +", icon: "cmd_vol_up" },
  { cmd: "vol_down", label: "Volume −", icon: "cmd_vol_down" },
  { cmd: "sleep_15", label: "Sleep 15m", icon: "cmd_sleep_15" },
  { cmd: "sleep_30", label: "Sleep 30m", icon: "cmd_sleep_30" },
  { cmd: "transfer", label: "Bring Music Here", icon: "cmd_transfer" },
];

// Card format v1: the most an action can use on a standard NTAG215, and on an NTAG213
const MAX_ACTION_BYTES = 446;
const SMALL_CARD_BYTES = 99;

function isPlexType(type) {
  return String(type || "").startsWith("plex_");
}

// The action record that will be written to the card. Mirrors encode_action in ndef.py.
function actionRecord(item) {
  const type = String(item?.action_type || "").trim().toLowerCase();
  const media = String(item?.media || "").trim();
  if (!type || !media) return "";
  const action = { t: type, m: media };
  if (isPlexType(type)) {
    const spec = parsePlexSpecClient(media);
    action.m = spec.show;
    if (spec.library) action.lib = spec.library;
    if (["plex_season", "plex_episode"].includes(type) && spec.season !== "") action.s = Number(spec.season);
    if (type === "plex_episode" && spec.episode !== "") action.e = Number(spec.episode);
  }
  if (detailsStillApply(item)) {
    if (item.by) action.by = item.by;
    if (item.year) action.y = Number(item.year);
    if (item.media_id) action.x = item.media_id;
  }
  const vol = Number(item.volume || 0);
  const sleepMin = Number(item.sleep_minutes || 0);
  const spk = String(item.speaker_override || "").trim();
  if (vol > 0) action.v = vol;
  if (sleepMin > 0) action.sl = sleepMin;
  if (spk) action.sp = spk;
  return JSON.stringify(action);
}

function computeNdefByteLen(item) {
  return new TextEncoder().encode(actionRecord(item)).length;
}

function byteLabel(n) {
  return n > SMALL_CARD_BYTES && n <= MAX_ACTION_BYTES
    ? `${n} / ${MAX_ACTION_BYTES} B · too big for NTAG213`
    : `${n} / ${MAX_ACTION_BYTES} B`;
}

// Which film, show, album… an item names, ignoring which episode or how it is played
function detailsKey(item) {
  const type = String(item?.action_type || "").trim().toLowerCase();
  const media = String(item?.media || "").trim();
  if (!isPlexType(type)) return `${type.split("_")[0]}|${media}`;
  const spec = parsePlexSpecClient(media);
  return `${type === "plex_film" ? "film" : "tv"}|${spec.library}|${spec.show}`;
}

// Artist, year, ID and link belong to the media they were found for. A draft whose
// title has been edited since must not keep them.
function detailsStillApply(item) {
  return item?.details_key === undefined || item.details_key === detailsKey(item);
}

function normalizeUidClient(raw) {
  const text = String(raw ?? "").trim();
  if (!text || ["unknown", "unavailable", "none"].includes(text.toLowerCase())) return "";
  return text.replace(/[\s:_.-]+/g, "").toUpperCase();
}

const STATEFUL_ACTION_PREFIXES = ["input_boolean.", "switch.", "light.", "media_player."];

function isActionToggleDomain(entityId) {
  const clean = String(entityId || "").trim().toLowerCase();
  return STATEFUL_ACTION_PREFIXES.some((p) => clean.startsWith(p));
}

function parseActionSpecClient(raw, defaultVerb = "on") {
  const text = String(raw || "").trim();
  if (!text || ["unknown", "unavailable", "none"].includes(text.toLowerCase()) || !text.includes(".")) {
    return { entityId: "", verb: defaultVerb };
  }
  const idx = text.lastIndexOf(":");
  if (idx > 0) {
    const head = text.slice(0, idx).trim();
    const tail = text.slice(idx + 1).trim().toLowerCase();
    if (["on", "off", "toggle"].includes(tail) && head.includes(".")) {
      return {
        entityId: head,
        verb: isActionToggleDomain(head) ? tail : "on",
      };
    }
  }
  return {
    entityId: text,
    verb: isActionToggleDomain(text) ? defaultVerb : "on",
  };
}

function formatActionSpecClient(entityId, verb = "on") {
  const eid = String(entityId || "").trim();
  if (!eid) return "";
  if (!isActionToggleDomain(eid)) return eid;
  const v = ["on", "off", "toggle"].includes(String(verb || "").toLowerCase())
    ? String(verb).toLowerCase()
    : "on";
  return `${eid}:${v}`;
}

const MIFARE_LABEL = "MIFARE Classic";
const MIFARE_WARNING =
  "MIFARE Classic cards can only be linked, not written. The link is kept in your Library, so the shard stops working if it is lost. NTAG215 cards are recommended.";

function isLinkOnly(shard) {
  return Boolean(shard?.cardPresent) && String(shard.tagTypeLabel || "").startsWith(MIFARE_LABEL);
}

function classifyNfcTagClient(rawUid, hwTagType) {
  const uid = normalizeUidClient(rawUid);
  const hwRaw = String(hwTagType ?? "").trim();
  const hw = ["unknown", "unavailable", "none"].includes(hwRaw.toLowerCase()) ? "" : hwRaw;

  if (hw) {
    const low = hw.toLowerCase();
    // The readers treat every card with a 4-byte UID as MIFARE Classic
    if (low.includes("mifare classic") || uid.length === 8) {
      return { label: MIFARE_LABEL, tone: "warn", hint: MIFARE_WARNING };
    }
    if (low.includes("type 2") || low.includes("ntag") || low.includes("ultralight")) {
      const label = low.includes("ntag")
        ? hw
        : uid.length === 14 && uid.startsWith("04")
        ? "NTAG / Type 2 (NXP)"
        : "NFC Forum Type 2";
      return {
        label,
        tone: "good",
        hint: "Fast, reliable NDEF read/write",
      };
    }
    return { label: hw, tone: "neutral", hint: "" };
  }

  if (!uid) return { label: "", tone: "neutral", hint: "" };
  if (uid.length === 14 && uid.startsWith("04")) {
    return {
      label: "NTAG21x / Type 2 (7B)",
      tone: "good",
      hint: "NXP 7-byte UID — fast, reliable NDEF read/write",
    };
  }
  if (uid.length === 14) {
    return { label: "NFC Type 2 (7B)", tone: "good", hint: "7-byte ISO-14443A tag" };
  }
  if (uid.length === 8) {
    return {
      label: `${MIFARE_LABEL} (4B)`,
      tone: "warn",
      hint: MIFARE_WARNING,
    };
  }
  if (uid.length === 20) {
    return { label: "ISO-14443A (10B)", tone: "neutral", hint: "" };
  }
  return { label: "NFC Tag", tone: "neutral", hint: "" };
}

function roundedRectPath(ctx, x, y, w, h, r) {
  const rad = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + rad, y);
  ctx.lineTo(x + w - rad, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + rad);
  ctx.lineTo(x + w, y + h - rad);
  ctx.quadraticCurveTo(x + w, y + h, x + w - rad, y + h);
  ctx.lineTo(x + rad, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - rad);
  ctx.lineTo(x, y + rad);
  ctx.quadraticCurveTo(x, y, x + rad, y);
  ctx.closePath();
}

function drawMonolineCanvasIcon(ctx, iconKey, cx, cy, size, color) {
  ctx.save();
  ctx.translate(cx - size / 2, cy - size / 2);
  ctx.scale(size / 24, size / 24);
  ctx.strokeStyle = color;
  ctx.fillStyle = "none";
  ctx.lineWidth = 2.0;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  if (iconKey === "audiobook") {
    ctx.beginPath();
    ctx.moveTo(12, 12); ctx.lineTo(5, 10); ctx.lineTo(5, 18); ctx.lineTo(12, 20);
    ctx.lineTo(19, 18); ctx.lineTo(19, 10); ctx.closePath(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(12, 12); ctx.lineTo(12, 20); ctx.stroke();
    ctx.beginPath(); ctx.arc(12, 11.2, 5.2, Math.PI * 1.18, Math.PI * 1.82); ctx.stroke();
    ctx.beginPath(); ctx.arc(12, 11.2, 8.2, Math.PI * 1.2, Math.PI * 1.8); ctx.stroke();
  } else if (iconKey === "podcast") {
    roundedRectPath(ctx, 9, 3.5, 6, 10.5, 3); ctx.stroke();
    ctx.beginPath();
    ctx.arc(12, 11.5, 6.5, 0, Math.PI);
    ctx.moveTo(12, 18); ctx.lineTo(12, 21);
    ctx.moveTo(9, 21); ctx.lineTo(15, 21);
    ctx.stroke();
  } else if (iconKey === "film") {
    roundedRectPath(ctx, 3.5, 6, 17, 13, 2); ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(3.5, 10); ctx.lineTo(20.5, 10);
    ctx.moveTo(8.5, 6); ctx.lineTo(7, 10);
    ctx.moveTo(13.5, 6); ctx.lineTo(12, 10);
    ctx.moveTo(18.5, 6); ctx.lineTo(17, 10);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(10.5, 12.6); ctx.lineTo(14.5, 14.8); ctx.lineTo(10.5, 17); ctx.closePath(); ctx.stroke();
  } else if (iconKey === "tv") {
    roundedRectPath(ctx, 3.5, 8, 17, 11.5, 2.5); ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(12, 8); ctx.lineTo(8, 4);
    ctx.moveTo(12, 8); ctx.lineTo(16, 4);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(10.5, 11.6); ctx.lineTo(14.5, 13.8); ctx.lineTo(10.5, 16); ctx.closePath(); ctx.stroke();
  } else if (iconKey === "controls" || iconKey === "cmd_play_pause") {
    ctx.beginPath();
    ctx.moveTo(4.5, 6.5); ctx.lineTo(12, 12); ctx.lineTo(4.5, 17.5); ctx.closePath(); ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(15.5, 7); ctx.lineTo(15.5, 17);
    ctx.moveTo(19.5, 7); ctx.lineTo(19.5, 17);
    ctx.stroke();
  } else if (iconKey === "cmd_pause") {
    roundedRectPath(ctx, 6.5, 5, 3.8, 14, 1); ctx.stroke();
    roundedRectPath(ctx, 13.7, 5, 3.8, 14, 1); ctx.stroke();
  } else if (iconKey === "cmd_stop") {
    roundedRectPath(ctx, 6, 6, 12, 12, 2); ctx.stroke();
  } else if (iconKey === "cmd_next") {
    ctx.beginPath();
    ctx.moveTo(5, 6.5); ctx.lineTo(13, 12); ctx.lineTo(5, 17.5); ctx.closePath(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(17.5, 6.5); ctx.lineTo(17.5, 17.5); ctx.stroke();
  } else if (iconKey === "cmd_previous") {
    ctx.beginPath();
    ctx.moveTo(19, 6.5); ctx.lineTo(11, 12); ctx.lineTo(19, 17.5); ctx.closePath(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(6.5, 6.5); ctx.lineTo(6.5, 17.5); ctx.stroke();
  } else if (iconKey === "cmd_vol_up") {
    ctx.beginPath();
    ctx.moveTo(4.5, 9.5); ctx.lineTo(8, 9.5); ctx.lineTo(12.5, 5.5); ctx.lineTo(12.5, 18.5);
    ctx.lineTo(8, 14.5); ctx.lineTo(4.5, 14.5); ctx.closePath(); ctx.stroke();
    ctx.beginPath(); ctx.arc(13, 12, 4, -0.7, 0.7); ctx.stroke();
    ctx.beginPath(); ctx.arc(13, 12, 7.2, -0.68, 0.68); ctx.stroke();
  } else if (iconKey === "cmd_vol_down") {
    ctx.beginPath();
    ctx.moveTo(4.5, 9.5); ctx.lineTo(8, 9.5); ctx.lineTo(12.5, 5.5); ctx.lineTo(12.5, 18.5);
    ctx.lineTo(8, 14.5); ctx.lineTo(4.5, 14.5); ctx.closePath(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(16.5, 12); ctx.lineTo(21, 12); ctx.stroke();
  } else if (iconKey === "cmd_sleep_15" || iconKey === "moon") {
    ctx.beginPath();
    ctx.moveTo(19, 14.5);
    ctx.arc(12, 12, 7.5, 0.35, Math.PI * 1.38, false);
    ctx.stroke();
    ctx.beginPath(); ctx.arc(12, 12, 7.5, 0, Math.PI * 2); ctx.stroke();
  } else if (iconKey === "cmd_sleep_30" || iconKey === "hourglass") {
    ctx.beginPath();
    ctx.moveTo(6.5, 4); ctx.lineTo(17.5, 4);
    ctx.moveTo(6.5, 20); ctx.lineTo(17.5, 20);
    ctx.moveTo(7.5, 4); ctx.lineTo(7.5, 7.5); ctx.lineTo(16.5, 16.5); ctx.lineTo(16.5, 20);
    ctx.moveTo(16.5, 4); ctx.lineTo(16.5, 7.5); ctx.lineTo(7.5, 16.5); ctx.lineTo(7.5, 20);
    ctx.stroke();
  } else if (iconKey === "cmd_transfer") {
    ctx.beginPath();
    ctx.moveTo(4, 9); ctx.lineTo(18, 9); ctx.lineTo(14.5, 5.5);
    ctx.moveTo(20, 15); ctx.lineTo(6, 15); ctx.lineTo(9.5, 18.5);
    ctx.stroke();
  } else if (iconKey === "scene") {
    ctx.beginPath();
    ctx.moveTo(12, 3); ctx.lineTo(13.9, 9.6); ctx.lineTo(20.5, 12); ctx.lineTo(13.9, 14.4);
    ctx.lineTo(12, 21); ctx.lineTo(10.1, 14.4); ctx.lineTo(3.5, 12); ctx.lineTo(10.1, 9.6);
    ctx.closePath(); ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(18.5, 4); ctx.lineTo(18.5, 7);
    ctx.moveTo(17, 5.5); ctx.lineTo(20, 5.5);
    ctx.stroke();
  } else {
    ctx.beginPath();
    ctx.moveTo(9, 17); ctx.lineTo(9, 6); ctx.lineTo(19, 4); ctx.lineTo(19, 15);
    ctx.stroke();
    ctx.beginPath(); ctx.arc(6.5, 17, 2.5, 0, Math.PI * 2); ctx.stroke();
    ctx.beginPath(); ctx.arc(16.5, 15, 2.5, 0, Math.PI * 2); ctx.stroke();
  }
  ctx.restore();
}

function wrapCanvasLines(ctx, text, maxWidth, maxLines = 2) {
  const words = String(text || "").trim().split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  const lines = [];
  let line = "";
  for (let i = 0; i < words.length; i += 1) {
    const candidate = line ? `${line} ${words[i]}` : words[i];
    if (ctx.measureText(candidate).width <= maxWidth) {
      line = candidate;
    } else {
      if (line) lines.push(line);
      line = words[i];
      if (lines.length === maxLines - 1) {
        const rest = [line, ...words.slice(i + 1)].join(" ");
        let trimmed = rest;
        while (trimmed.length > 1 && ctx.measureText(trimmed).width > maxWidth) {
          trimmed = `${trimmed.slice(0, -2)}…`;
        }
        lines.push(trimmed);
        return lines;
      }
    }
  }
  if (line) lines.push(line);
  return lines.slice(0, maxLines);
}

function drawBlurredAmbientBackdrop(ctx, img, dx, dy, dw, dh, s, isLight) {
  ctx.save();
  const imgRatio = img.width / Math.max(1, img.height);
  const boxRatio = dw / Math.max(1, dh);
  const overscan = 1.14;
  let bgW = dw;
  let bgH = dh;
  if (imgRatio > boxRatio) {
    bgH = dh * overscan;
    bgW = bgH * imgRatio;
  } else {
    bgW = dw * overscan;
    bgH = bgW / imgRatio;
  }
  if (typeof ctx.filter === "string") {
    ctx.filter = `blur(${Math.max(8, Math.round(18 * s))}px)`;
  }
  ctx.drawImage(img, dx + (dw - bgW) / 2, dy + (dh - bgH) / 2, bgW, bgH);
  if (typeof ctx.filter === "string") {
    ctx.filter = "none";
  }
  ctx.fillStyle = isLight ? "rgba(248,250,252,0.52)" : "rgba(11,14,20,0.44)";
  ctx.fillRect(dx, dy, dw, dh);
  ctx.restore();
}

function drawFramedImage(ctx, img, dx, dy, dw, dh, style, fitMode, isLight, s = 1, drawAmbient = true) {
  const zoom = Math.max(0.7, Math.min(2.5, Number(style?.zoom || 1.0)));
  const offX = Math.max(-50, Math.min(50, Number(style?.offset_x || 0))) / 100;
  const offY = Math.max(-50, Math.min(50, Number(style?.offset_y || 0))) / 100;
  const imgW = Math.max(1, img.width);
  const imgH = Math.max(1, img.height);
  if (fitMode === "contain") {
    if (drawAmbient) {
      drawBlurredAmbientBackdrop(ctx, img, dx, dy, dw, dh, s, isLight);
    }
    const baseScale = Math.min(dw / imgW, dh / imgH);
    const drawW = imgW * baseScale * zoom;
    const drawH = imgH * baseScale * zoom;
    const x = dx + (dw - drawW) / 2 + offX * dw;
    const y = dy + (dh - drawH) / 2 + offY * dh;
    ctx.save();
    ctx.shadowColor = "rgba(0,0,0,0.42)";
    ctx.shadowBlur = 18 * s;
    ctx.drawImage(img, x, y, drawW, drawH);
    ctx.restore();
  } else {
    const baseScale = Math.max(dw / imgW, dh / imgH);
    const drawW = imgW * baseScale * zoom;
    const drawH = imgH * baseScale * zoom;
    const x = dx + (dw - drawW) / 2 + offX * dw;
    const y = dy + (dh - drawH) / 2 + offY * dh;
    ctx.drawImage(img, x, y, drawW, drawH);
  }
}

function drawMdiPathOnCanvas(ctx, pathD, cx, cy, size, color) {
  if (!pathD || typeof Path2D === "undefined") return false;
  try {
    ctx.save();
    ctx.translate(cx - size / 2, cy - size / 2);
    ctx.scale(size / 24, size / 24);
    ctx.fillStyle = color;
    ctx.fill(new Path2D(pathD));
    ctx.restore();
    return true;
  } catch {
    return false;
  }
}

function drawCr80CardToCanvas(ctx, x, y, w, h, item, imgEl, sceneIconPath = "") {
  const meta = CATEGORY_META[item?.action_type] || { color: "#F59E0B", label: "RuneShard", icon: "music" };
  const resolvedIconKey = iconKeyForShard(item?.action_type, item?.media);
  const actionBadge = actionBadgeForShard(item);
  const useSceneMdi = usesHaIcon(item?.action_type) && Boolean(sceneIconPath);
  const style = item?.card_style || {};
  const layout = ["obsidian", "poster", "cinema", "light"].includes(style.layout) ? style.layout : "obsidian";
  const isPosterLike = layout === "poster" || layout === "cinema";
  const fitPref = ["auto", "contain", "cover"].includes(style.fit) ? style.fit : "auto";
  const imgRatio = imgEl ? imgEl.width / Math.max(1, imgEl.height) : 1;
  const accent = /^#[0-9A-Fa-f]{6}$/.test(String(style.accent || "")) ? style.accent.toUpperCase() : meta.color;
  const title = String(item?.title || item?.media || "Untitled RuneShard").trim();
  const subtitle = String(item?.subtitle || "").trim();
  const showTitle = style.show_title !== undefined ? Boolean(style.show_title) : layout !== "cinema";
  const showSub =
    (style.show_subtitle !== undefined ? Boolean(style.show_subtitle) : layout !== "cinema") &&
    Boolean(subtitle);
  const hasText = showTitle || showSub;
  const s = w / CR80_WIDTH;
  const cornerR = 36 * s;

  ctx.save();
  ctx.translate(x, y);
  roundedRectPath(ctx, 0, 0, w, h, cornerR);
  ctx.clip();

  // Base background
  if (layout === "light") {
    ctx.fillStyle = "#F8FAFC";
    ctx.fillRect(0, 0, w, h);
  } else {
    const bgGrad = ctx.createLinearGradient(0, 0, w, h);
    bgGrad.addColorStop(0, "#151A25");
    bgGrad.addColorStop(1, "#0B0E14");
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, w, h);
  }

  // Artwork area
  if (isPosterLike) {
    if (imgEl && (fitPref === "contain" || (fitPref === "auto" && imgRatio > 0.85))) {
      drawBlurredAmbientBackdrop(ctx, imgEl, 0, 0, w, h, s, false);
      const zoneX = 28 * s;
      const zoneY = 108 * s;
      const zoneW = w - 56 * s;
      const zoneH = hasText ? h - 320 * s : h - 160 * s;
      ctx.save();
      roundedRectPath(ctx, zoneX, zoneY, zoneW, zoneH, 18 * s);
      ctx.clip();
      drawFramedImage(ctx, imgEl, zoneX, zoneY, zoneW, zoneH, style, "contain", false, s, false);
      ctx.restore();
    } else if (imgEl) {
      drawFramedImage(ctx, imgEl, 0, 0, w, h, style, "cover", false, s, false);
    } else {
      const rGrad = ctx.createRadialGradient(w * 0.5, h * 0.36, 12 * s, w * 0.5, h * 0.42, w * 0.72);
      rGrad.addColorStop(0, hexToGlow(accent, 0.42));
      rGrad.addColorStop(1, "#0B0E14");
      ctx.fillStyle = rGrad;
      ctx.fillRect(0, 0, w, h);
      drawMonolineCanvasIcon(ctx, resolvedIconKey, w * 0.5, h * 0.4, 210 * s, accent);
      if (useSceneMdi) {
        // Redraw using HA's scene icon over cleared radial backdrop
        ctx.fillStyle = rGrad;
        ctx.fillRect(0, 0, w, h);
        drawMdiPathOnCanvas(ctx, sceneIconPath, w * 0.5, h * 0.4, 195 * s, accent);
      }
    }
    if (hasText) {
      const scrim = ctx.createLinearGradient(0, h * 0.56, 0, h);
      scrim.addColorStop(0, "rgba(11,14,20,0)");
      scrim.addColorStop(0.45, "rgba(11,14,20,0.68)");
      scrim.addColorStop(1, "rgba(11,14,20,0.96)");
      ctx.fillStyle = scrim;
      ctx.fillRect(0, h * 0.56, w, h * 0.44);
    }
  } else {
    // Hug-the-Art True-Ratio Frame for Obsidian Frame & Minimalist Light
    const pad = 42 * s;
    const maxW = w - pad * 2;
    const topY = 114 * s;
    const bottomLimit = !hasText
      ? h - 76 * s
      : showTitle && showSub
      ? h - 252 * s
      : h - 204 * s;
    const maxH = Math.max(240 * s, bottomLimit - topY);

    let artW = maxW;
    let artH = Math.min(maxH, 554 * s);
    let artX = pad;
    let artY = topY + (maxH - artH) / 2;
    let fitMode = "cover";

    if (imgEl && fitPref !== "cover") {
      const targetRatio = Math.max(0.55, Math.min(1.45, imgRatio));
      if (maxW / maxH > targetRatio) {
        artH = maxH;
        artW = artH * targetRatio;
      } else {
        artW = maxW;
        artH = artW / targetRatio;
      }
      artX = (w - artW) / 2;
      artY = topY + (maxH - artH) / 2;
      const boxRatio = artW / Math.max(1, artH);
      fitMode =
        fitPref === "auto"
          ? Math.abs(imgRatio - boxRatio) <= 0.08
            ? "cover"
            : "contain"
          : "contain";
    } else if (imgEl) {
      artW = maxW;
      artH = imgRatio < 0.85 ? maxH : Math.min(maxH, 554 * s);
      artX = pad;
      artY = topY + (maxH - artH) / 2;
      fitMode = "cover";
    }

    ctx.save();
    roundedRectPath(ctx, artX, artY, artW, artH, 22 * s);
    ctx.clip();
    if (imgEl) {
      drawFramedImage(ctx, imgEl, artX, artY, artW, artH, style, fitMode, layout === "light", s, true);
    } else {
      const rGrad = ctx.createRadialGradient(
        artX + artW * 0.5,
        artY + artH * 0.45,
        16 * s,
        artX + artW * 0.5,
        artY + artH * 0.45,
        artW * 0.65
      );
      rGrad.addColorStop(0, hexToGlow(accent, layout === "light" ? 0.25 : 0.36));
      rGrad.addColorStop(1, layout === "light" ? "#E2E8F0" : "#0E131D");
      ctx.fillStyle = rGrad;
      ctx.fillRect(artX, artY, artW, artH);
      if (!useSceneMdi || !drawMdiPathOnCanvas(ctx, sceneIconPath, artX + artW * 0.5, artY + artH * 0.5, 185 * s, accent)) {
        drawMonolineCanvasIcon(ctx, resolvedIconKey, artX + artW * 0.5, artY + artH * 0.5, 190 * s, accent);
      }
    }
    ctx.restore();
    ctx.strokeStyle = layout === "light" ? "rgba(15,23,42,0.12)" : hexToGlow(accent, 0.38);
    ctx.lineWidth = 3 * s;
    roundedRectPath(ctx, artX, artY, artW, artH, 22 * s);
    ctx.stroke();
  }

  // Standardised top-right subtype pill across all 4 layouts (obsidian, light, poster, cinema)
  if (actionBadge) {
    ctx.save();
    const fontPx = Math.round(22 * s);
    ctx.font = `800 ${fontPx}px Inter, Roboto, system-ui, sans-serif`;
    const labelText = actionBadge.label;
    const textW = ctx.measureText(labelText).width;
    const padX = 18 * s;
    const pillH = 44 * s;
    const pillW = textW + padX * 2;
    const pillX = w - 26 * s - pillW;
    const pillY = 24 * s;
    roundedRectPath(ctx, pillX, pillY, pillW, pillH, pillH / 2);
    if (layout === "light") {
      ctx.fillStyle = "rgba(255,255,255,0.92)";
      ctx.fill();
      ctx.strokeStyle = hexToGlow(accent, 0.85);
      ctx.lineWidth = 2.5 * s;
      ctx.stroke();
      ctx.fillStyle = "#0F172A";
    } else {
      ctx.fillStyle = "rgba(11,14,20,0.80)";
      ctx.fill();
      ctx.strokeStyle = hexToGlow(accent, 0.9);
      ctx.lineWidth = 2.5 * s;
      ctx.stroke();
      ctx.fillStyle = "#F8FAFC";
    }
    ctx.textBaseline = "middle";
    ctx.fillText(labelText, pillX + padX, pillY + pillH / 2 + 1 * s);
    ctx.restore();
  }

  // Title & subtitle block
  if (hasText) {
    const textX = 46 * s;
    const maxTextW = w - 92 * s;
    const textColor = layout === "light" ? "#0F172A" : "#F8FAFC";
    const subColor = layout === "light" ? "#475569" : "#CBD5E1";

    let titleLines = [];
    let lineH = 54 * 1.15 * s;
    if (showTitle) {
      let titleFontSize = 54 * s;
      ctx.font = `800 ${titleFontSize}px Inter, Roboto, system-ui, sans-serif`;
      if (ctx.measureText(title).width > maxTextW * 1.9) {
        titleFontSize = 44 * s;
        ctx.font = `800 ${titleFontSize}px Inter, Roboto, system-ui, sans-serif`;
      }
      titleLines = wrapCanvasLines(ctx, title, maxTextW, 2);
      lineH = titleFontSize * 1.15;
    }

    const subSpace = showSub ? 52 * s : 0;
    const titleBlockH = titleLines.length ? (titleLines.length - 1) * lineH : 0;
    const baseTextY = h - 98 * s - subSpace - titleBlockH;

    if (showTitle && titleLines.length) {
      ctx.fillStyle = textColor;
      ctx.textBaseline = "top";
      titleLines.forEach((ln, idx) => {
        ctx.fillText(ln, textX, baseTextY + idx * lineH);
      });
    }

    if (showSub) {
      ctx.fillStyle = subColor;
      ctx.textBaseline = "top";
      ctx.font = `600 ${Math.round(29 * s)}px Inter, Roboto, system-ui, sans-serif`;
      const subLines = wrapCanvasLines(ctx, subtitle, maxTextW, 1);
      if (subLines[0]) {
        const subY = showTitle && titleLines.length
          ? baseTextY + titleLines.length * lineH + 10 * s
          : h - 102 * s;
        ctx.fillText(subLines[0], textX, subY);
      }
    }
  }

  // Bottom accent strip & subtle RuneCast hex emblem (hidden on clean text-free Cinema Posters)
  if (layout !== "cinema" || hasText) {
    ctx.fillStyle = hexToGlow(accent, layout === "light" ? 0.55 : 0.7);
    ctx.fillRect(46 * s, h - 36 * s, 96 * s, 6 * s);

    const hx = w - 64 * s;
    const hy = h - 52 * s;
    const hr = 18 * s;
    ctx.beginPath();
    for (let i = 0; i < 6; i += 1) {
      const a = (Math.PI / 3) * i - Math.PI / 2;
      const px = hx + Math.cos(a) * hr;
      const py = hy + Math.sin(a) * hr;
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.closePath();
    ctx.strokeStyle = hexToGlow(accent, 0.8);
    ctx.lineWidth = 3 * s;
    ctx.stroke();
  }

  // Signature tight chamfered top-left Minimalist Monoline icon notch
  const nw = 128 * s;
  const nh = 96 * s;
  const cham = 30 * s;
  ctx.beginPath();
  ctx.moveTo(-4 * s, -4 * s);
  ctx.lineTo(nw, -4 * s);
  ctx.lineTo(nw, nh - cham);
  ctx.lineTo(nw - cham, nh);
  ctx.lineTo(-4 * s, nh);
  ctx.closePath();
  ctx.fillStyle = accent;
  ctx.fill();
  const notchColor = layout === "light" ? "#FFFFFF" : "#11151E";
  if (!useSceneMdi || !drawMdiPathOnCanvas(ctx, sceneIconPath, 68 * s, 51 * s, 72 * s, notchColor)) {
    drawMonolineCanvasIcon(ctx, resolvedIconKey, 68 * s, 51 * s, 78 * s, notchColor);
  }

  // Outer category-accent border
  const bw = 12 * s;
  ctx.strokeStyle = accent;
  ctx.lineWidth = bw;
  roundedRectPath(ctx, bw / 2, bw / 2, w - bw, h - bw, cornerR - bw / 2);
  ctx.stroke();

  ctx.restore();
}

function drawCr80BackToCanvas(ctx, x, y, w, h) {
  const s = w / CR80_WIDTH;
  const cornerR = 36 * s;

  ctx.save();
  ctx.translate(x, y);
  roundedRectPath(ctx, 0, 0, w, h, cornerR);
  ctx.clip();

  // Unified matte charcoal obsidian back (#S8)
  const bgGrad = ctx.createLinearGradient(0, 0, w, h);
  bgGrad.addColorStop(0, "#1A1E27");
  bgGrad.addColorStop(1, "#11141B");
  ctx.fillStyle = bgGrad;
  ctx.fillRect(0, 0, w, h);

  // Subtle radial warm amber halo behind the crystal mark
  const cx = w * 0.5;
  const cy = h * 0.45;
  const halo = ctx.createRadialGradient(cx, cy, 12 * s, cx, cy, 240 * s);
  halo.addColorStop(0, "rgba(245,158,11,0.22)");
  halo.addColorStop(1, "rgba(245,158,11,0)");
  ctx.fillStyle = halo;
  ctx.fillRect(0, 0, w, h);

  // Faint outer decorative hex ring
  const hr = 196 * s;
  ctx.beginPath();
  for (let i = 0; i < 6; i += 1) {
    const a = (Math.PI / 3) * i - Math.PI / 2;
    const px = cx + Math.cos(a) * hr;
    const py = cy + Math.sin(a) * hr;
    if (i === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  }
  ctx.closePath();
  ctx.strokeStyle = "rgba(245,158,11,0.26)";
  ctx.lineWidth = 3 * s;
  ctx.stroke();

  // Exact vector R-in-crystal master system mark (256x256 coordinate space)
  const ms = 290 * s;
  const sc = ms / 256;
  ctx.save();
  ctx.translate(cx - ms / 2, cy - ms / 2);
  ctx.scale(sc, sc);
  ctx.beginPath();
  ctx.moveTo(128, 22);
  ctx.lineTo(198, 69);
  ctx.lineTo(198, 187);
  ctx.lineTo(128, 234);
  ctx.lineTo(58, 187);
  ctx.lineTo(58, 69);
  ctx.closePath();
  ctx.strokeStyle = "#F59E0B";
  ctx.lineWidth = 14;
  ctx.lineJoin = "miter";
  ctx.stroke();

  // Angular Nordic R (Raido) rune
  ctx.beginPath();
  ctx.moveTo(105, 74);
  ctx.lineTo(105, 182);
  ctx.moveTo(105, 80);
  ctx.lineTo(156, 108);
  ctx.lineTo(105, 136);
  ctx.moveTo(109, 133);
  ctx.lineTo(156, 176);
  ctx.strokeStyle = "#F59E0B";
  ctx.lineWidth = 15;
  ctx.lineCap = "square";
  ctx.lineJoin = "miter";
  ctx.stroke();
  ctx.restore();

  // Unified wordmark
  ctx.fillStyle = "#F59E0B";
  ctx.font = `800 ${Math.round(40 * s)}px Inter, Roboto, system-ui, sans-serif`;
  ctx.textAlign = "center";
  ctx.textBaseline = "top";
  ctx.fillText("RUNECAST", cx, h * 0.72);
  ctx.textAlign = "left";

  // Subtle amber outer trim border
  const bw = 10 * s;
  ctx.strokeStyle = "#F59E0B";
  ctx.lineWidth = bw;
  roundedRectPath(ctx, bw / 2, bw / 2, w - bw, h - bw, cornerR - bw / 2);
  ctx.stroke();

  ctx.restore();
}

function iconForShard(type, fixedCmd = "") {
  const key = iconKeyForShard(type, fixedCmd);
  return MONOLINE_ICONS[key] || MONOLINE_ICONS.music;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function inferShardInfo(rawPayload, explicitType) {
  if (!rawPayload || rawPayload === "unknown" || rawPayload === "unavailable") {
    return { type: explicitType || null, media: "", raw: "" };
  }
  const text = String(rawPayload).trim();
  if (!text) return { type: explicitType || null, media: "", raw: "" };
  if (text.startsWith("{")) {
    try {
      const obj = JSON.parse(text);
      const t = String(obj.t || obj.type || explicitType || "").toLowerCase();
      const m = String(obj.m || obj.media || "");
      return {
        type: CATEGORY_META[t] ? t : explicitType || null,
        media: m || text,
        raw: text,
      };
    } catch {
      return { type: explicitType || null, media: text, raw: text };
    }
  }
  const idx = text.indexOf(":");
  if (idx > 0) {
    const head = text.slice(0, idx).trim().toLowerCase();
    const rest = text.slice(idx + 1).trim();
    if (CATEGORY_META[head]) {
      return { type: head, media: rest, raw: text };
    }
  }
  return { type: explicitType || null, media: text, raw: text };
}

function hexToGlow(hex, alpha = 0.24) {
  const clean = String(hex || "#F59E0B").replace("#", "");
  if (clean.length !== 6) return `rgba(245, 158, 11, ${alpha})`;
  const r = parseInt(clean.slice(0, 2), 16);
  const g = parseInt(clean.slice(2, 4), 16);
  const b = parseInt(clean.slice(4, 6), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

let _ringSeq = 0;

// Verified CSS hue-rotate + saturate filters mapping the amber catalog crystal to each RuneShard category
const SHARD_GLOW_FILTERS = {
  music: "none",
  audiobook: "hue-rotate(116deg) saturate(1.15)",
  podcast: "hue-rotate(192deg) saturate(1.25)",
  film: "hue-rotate(-32deg) saturate(1.45)",
  tv: "hue-rotate(234deg) saturate(1.2)",
  controls: "hue-rotate(165deg) saturate(1.15)",
  scene: "hue-rotate(288deg) saturate(1.25)",
};

const ROLE_ACCENTS = {
  runebox: "#F59E0B",
  runetap: "#38BDF8",
  runeforge: "#FB923C",
  other: "#94A3B8",
};

function catalogProductIconHtml(role, shard, isPlaying, { iconsUrl = "/runecast-static/icons", version = "", size = 132 } = {}) {
  const key =
    role === "runebox" || role === "runetap" || role === "runeforge"
      ? role
      : "runeshard";
  const inserted = Boolean(shard?.cardPresent && !shard?.isBlankCard && shard?.hasShardData && !shard?.blocked);
  const iconKey = CATEGORY_META[shard?.type]?.icon || "music";
  const filter = SHARD_GLOW_FILTERS[iconKey] || "none";
  const q = version ? `?v=${encodeURIComponent(version)}` : "";
  const glowColor = inserted ? shard?.color || "#F59E0B" : "transparent";
  const pulseColor = inserted ? glowColor : ROLE_ACCENTS[role] || ROLE_ACCENTS.other;
  // Keep the pulse in step when the panel redraws
  const pulseDelay = -(Date.now() % (isPlaying ? 2400 : 4800));
  return `
    <div class="product-icon-stage${inserted ? " is-lit" : ""}${isPlaying ? " is-playing" : ""}${shard?.blocked ? " is-blocked" : ""}" style="--icon-size:${size}px;--pulse-delay:${pulseDelay}ms;--pulse-color:${hexToGlow(pulseColor, 0.5)};--icon-glow:${hexToGlow(glowColor, isPlaying ? 0.42 : 0.28)}" aria-hidden="true">
      <img class="product-icon-base" src="${escapeHtml(iconsUrl)}/${key}_empty.png${q}" alt="" draggable="false" />
      <img class="product-icon-shard${inserted ? " is-lit" : ""}" src="${escapeHtml(iconsUrl)}/${key}_shard.png${q}" style="filter:${filter}" alt="" draggable="false" />
    </div>
  `;
}

function ledRingSvg(color, active, size = 42) {
  const fid = `rg${++_ringSeq}`;
  const glow = active
    ? `<defs><filter id="${fid}"><feGaussianBlur stdDeviation="2.1" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>`
    : "";
  const outer = [0, 60, 120, 180, 240, 300]
    .map((deg) => {
      const rad = (deg * Math.PI) / 180;
      const cx = (22 + Math.cos(rad) * 12).toFixed(2);
      const cy = (22 + Math.sin(rad) * 12).toFixed(2);
      return `<circle cx="${cx}" cy="${cy}" r="3.1" fill="${active ? color : "#2b3342"}" ${active ? `filter="url(#${fid})"` : ""} />`;
    })
    .join("");
  return `
    <svg class="led-ring ${active ? "is-active" : "is-idle"}" viewBox="0 0 44 44" width="${size}" height="${size}" aria-hidden="true">
      ${glow}
      <circle cx="22" cy="22" r="19" fill="#0d121c" stroke="${active ? color : "rgba(255,255,255,0.12)"}" stroke-opacity="${active ? "0.5" : "1"}" stroke-width="1.5"/>
      ${outer}
      <circle cx="22" cy="22" r="3.4" class="center-led" fill="${active ? color : "#7c5514"}"/>
    </svg>
  `;
}

function roleBadgeHtml(role, color, active, size = 42) {
  const icon = ROLE_ICONS[role] || ROLE_ICONS.other;
  return `<div class="role-badge${active ? " is-active" : ""}" style="--badge-color:${color};width:${size}px;height:${size}px" aria-hidden="true">${icon}</div>`;
}

function eqBarsHtml() {
  return `<span class="eq-bars" aria-hidden="true"><i></i><i></i><i></i></span>`;
}

class RuneCastPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._narrow = false;
    this._data = null;
    this._loading = false;
    this._error = "";
    this._toastTimer = null;
    this._renderedOnce = false;

    // Navigation & UI state
    this._view = "overview"; // "overview" | "device" | "hub" | "library" | "studio"
    this._selectedDeviceId = null;
    this._deviceTab = "now_playing"; // "now_playing" | "forge" | "settings"
    this._settingsSubTab = "general"; // "general" | "audio" | "video" | "controls" | "lighting"
    this._settingsDraft = null;
    this._settingsDirty = false;
    this._activePlayerSlot = "auto"; // "auto" | "audio" | "video"
    this._confirmRemoveId = null;
    this._lastLiveSig = "";

    // RuneShard Library & CR80 Card Studio state
    this._library = [];
    this._libraryLoaded = false;
    this._libraryLoading = false;
    this._libraryQuery = "";
    this._libraryCategory = "all";
    this._libraryCastTarget = "";
    this._librarySelectedIds = new Set();
    this._libraryDeleteConfirmId = null;
    this._studioDraft = null;
    this._studioArtworkResults = [];
    this._studioSearching = false;
    this._studioSearchQuery = "";
    this._studioSearchNote = "";
    this._studioArtSource = "auto";
    this._studioStyleTouched = false;
    this._libraryDefaultStyles = {};
    this._showDefaultStylesPanel = false;
    this._defaultStylesDraft = null;
    this._studioImageCache = new Map();
    this._mdiPathCache = new Map();
    this._studioReturnView = "library";
    this._studioForgeDeviceId = "";
    this._forgeLibQuery = "";
    this._forgeLibCategory = "all";
    this._pendingBurnConfirm = null;
    this._lastBurnTarget = null;
    this._forgePrefill = null;
    this._homeFilter = "";
    this._overviewShardItems = new Map();
    this._prevOverviewShardKeys = new Map();
    this._showPrintShop = false;
    this._printSizingMode = "bleed";
    this._printCropMarks = true;
    this._studioMediaQuery = "";
    this._studioMediaResults = [];
    this._studioMediaSearching = false;
    this._studioMediaNote = "";
    this._studioCropUnlocked = false;
    this._themePref = (() => {
      try {
        return localStorage.getItem("runecast_theme_mode") || "auto";
      } catch {
        return "auto";
      }
    })();
    this._libraryWorkflowFilter = "all";
    this._libraryTagFilter = "";
    this._showImportPanel = false;
    this._selectedShardId = null;
    this._showActivityDrawer = false;
    this._activityEntries = [];
    this._activityRoomFilter = "all";
    this._activityLoading = false;
    this._clonePayload = null;
  }

  _applyTheme() {
    const pref = this._themePref || "auto";
    const haDark = this._hass?.themes?.darkMode;
    const isLight = pref === "light" || (pref === "auto" && haDark === false);
    this.setAttribute("data-theme", isLight ? "light" : "dark");
    const themeBtn = this.shadowRoot?.getElementById("themeBtn");
    if (themeBtn) {
      themeBtn.textContent = pref === "auto" ? (isLight ? "☀ Auto" : "🌙 Auto") : pref === "light" ? "☀ Light" : "🌙 Dark";
      themeBtn.title = `Theme: ${pref === "auto" ? "Following Home Assistant" : pref} (click to cycle Auto / Dark / Light)`;
    }
  }

  set hass(hass) {
    this._hass = hass;
    this._applyTheme();
    if (!this._renderedOnce) {
      this._renderedOnce = true;
      this._renderShell();
      this._applyTheme();
      this._subscribeLibrary();
      this._loadOverview();
      return;
    }
    if (!this._data) return;

    const sig = this._computeLiveSignature();
    if (sig === this._lastLiveSig) return;
    this._lastLiveSig = sig;

    if (this._view === "library" || this._view === "studio") {
      return;
    }

    if (
      this._view === "overview" ||
      (this._view === "device" && this._deviceTab === "now_playing")
    ) {
      this._renderBody();
      return;
    }

    // On Forge tab, update live dry-run readout, altar status & writer status bar
    if (this._view === "device" && this._deviceTab === "forge") {
      const dev = this._findDevice(this._selectedDeviceId);
      if (dev) {
        const altar = this._forgeAltarState(dev);
        // If user lifted a populated card during overwrite confirmation, clear the guard cleanly
        if (
          this._pendingBurnConfirm &&
          this._pendingBurnConfirm.deviceId === dev.device_id &&
          (this._pendingBurnConfirm.linkProblem
            ? altar.status === "empty"
            : altar.status !== "populated")
        ) {
          this._pendingBurnConfirm = null;
          this._renderBody();
          return;
        }
        // Burn buttons turn into Link buttons for a card that can't be written
        if (isLinkOnly(altar.shard) !== this._forgeShowsLink) {
          this._renderBody();
          return;
        }
        const altarEl = this.shadowRoot?.querySelector("[data-altar-status-box]");
        if (altarEl) {
          altarEl.outerHTML = this._renderAltarStatusBox(dev, altar);
          this._bindWriterStatusEvents(
            this.shadowRoot.querySelector("[data-altar-status-box]")
          );
        }
        const readoutEl = this.shadowRoot?.querySelector("[data-test-readout]");
        if (readoutEl) {
          readoutEl.innerHTML = this._buildTestReadoutInner(dev, altar.shard);
        }
        const wsEl = this.shadowRoot?.querySelector("[data-writer-status-box]");
        if (wsEl) {
          const wrap = document.createElement("div");
          wrap.innerHTML = this._renderWriterStatusBox(dev, altar).trim();
          const nextWsEl = wrap.firstElementChild;
          if (nextWsEl) {
            wsEl.replaceWith(nextWsEl);
            this._bindWriterStatusEvents(nextWsEl);
          }
        }
      }
    }
  }

  set narrow(narrow) {
    this._narrow = Boolean(narrow);
    const btn = this.shadowRoot?.querySelector(".menu-btn");
    if (btn) btn.style.display = this._narrow ? "inline-flex" : "none";
  }

  _allDevices() {
    const g = this._data?.groups || {};
    return [
      ...(g.runeboxes || []),
      ...(g.runetaps || []),
      ...(g.runeforges || []),
      ...(g.other || []),
    ];
  }

  _findDevice(deviceId) {
    return this._allDevices().find((d) => d.device_id === deviceId) || null;
  }

  _initDraftForDevice(dev) {
    this._settingsDraft = {
      target_player: dev.target_player || "",
      video_player: dev.video_player || "",
      tv_power_entity: dev.tv_power_entity || "",
      pre_video_action: dev.pre_video_action || "",
      pre_tv_action: dev.pre_tv_action || "",
      on_video_pause_action: dev.on_video_pause_action || "",
      on_video_end_action: dev.on_video_end_action || "",
      on_tv_pause_action: dev.on_tv_pause_action || "",
      on_tv_end_action: dev.on_tv_end_action || "",
      video_end_timeout: dev.video_end_timeout ?? 10,
      pre_audio_action: dev.pre_audio_action || "",
      plex_films_library: dev.plex_films_library || "",
      plex_tv_library: dev.plex_tv_library || "",
      audio_enabled: dev.audio_enabled !== false,
      video_enabled: dev.video_enabled !== false,
      controls_enabled: dev.controls_enabled !== false,
      scenes_enabled: dev.scenes_enabled !== false,
      testing_mode: Boolean(dev.testing_mode),
      led_light: dev.led_light || "",
      led_mode: dev.led_mode || "persistent",
      led_flash_seconds: Number(dev.led_flash_seconds || 3),
      led_effect: dev.led_effect || "",
      led_idle_action: dev.led_idle_action || "off",
      default_volume: Number(dev.default_volume || 0),
      runebound_mode: Boolean(dev.runebound_mode),
      led_presets: { ...(dev.led_presets || {}) },
      quiet_hours_enabled: Boolean(dev.quiet_hours_enabled),
      quiet_hours_start: dev.quiet_hours_start || "19:30",
      quiet_hours_end: dev.quiet_hours_end || "07:00",
      quiet_max_volume: Number(dev.quiet_max_volume ?? 30),
      quiet_auto_sleep: Number(dev.quiet_auto_sleep || 0),
    };
    this._settingsDirty = false;
  }

  _stateObj(entityId) {
    if (!entityId || !this._hass?.states) return null;
    return this._hass.states[entityId] || null;
  }

  _playerName(entityId) {
    if (!entityId) return "Not set";
    const setup = this._mediaSetup();
    const listed = setup.saved && [...setup.speakers, ...setup.screens].find((r) => r.entity_id === entityId);
    if (listed) return listed.name;
    const st = this._stateObj(entityId);
    if (st?.attributes?.friendly_name) return String(st.attributes.friendly_name);
    const all = this._data?.all_media_players || this._data?.media_players || [];
    const hit = all.find((p) => p.entity_id === entityId);
    return hit ? hit.name : entityId;
  }

  _syncLibraryUidMap() {
    if (!this._data) return;
    const map = {};
    for (const item of this._library || []) {
      const norm = normalizeUidClient(item.uid);
      if (!norm) continue;
      map[norm] = {
        id: item.id,
        title: item.title || item.media || "",
        action_type: item.action_type || "",
        media: item.media || "",
      };
    }
    this._data.library_uid_map = map;
  }

  _lookupLibraryByUid(rawUid) {
    const norm = normalizeUidClient(rawUid);
    if (!norm) return null;
    if (this._libraryLoaded && Array.isArray(this._library)) {
      const hit = this._library.find((it) => normalizeUidClient(it.uid) === norm);
      if (hit) return hit;
    }
    return this._data?.library_uid_map?.[norm] || null;
  }

  _writerStatusInfo(dev) {
    const st = dev?.writer_status_entity ? this._stateObj(dev.writer_status_entity) : null;
    const raw = st?.state && !["unknown", "unavailable", ""].includes(st.state) ? String(st.state).trim() : "";
    const upper = raw.toUpperCase();
    const isErase = upper.includes("ERASE");

    if (!raw) {
      return {
        phase: "idle",
        step: 0,
        tone: "idle",
        badge: "Ready",
        title: "Read Mode",
        detail: "Seat a blank shard in the slot (or pick a saved shard below) to begin.",
        raw: "",
        isActive: false,
        isErase: false,
      };
    }

    // Structured firmware flow: "STEP X/4 · PHASE — detail"
    const stepMatch = raw.match(/^STEP\s+(\d)\/4\s*·\s*([A-Z]+)\s*[—–-]\s*(.+)$/i);
    if (stepMatch) {
      const stepNum = Number(stepMatch[1]);
      const phaseKey = stepMatch[2].toLowerCase();
      const detail = stepMatch[3].trim();
      const phaseMap = {
        preparing: { phase: "preparing", tone: "armed", badge: "Preparing", title: "Preparing RuneForge" },
        waiting: { phase: "waiting", tone: "armed", badge: "Step 1 · Wait", title: isErase ? "Waiting for shard to erase" : "Waiting for shard" },
        seating: { phase: "seating", tone: "busy", badge: "Step 2 · Seat", title: "Shard detected — hold steady" },
        writing: { phase: "writing", tone: "busy", badge: "Step 3 · Write", title: isErase ? "Erasing NTAG21x" : "Writing shard" },
        verifying: { phase: "verifying", tone: "busy", badge: "Step 4 · Verify", title: "Verifying written data" },
      };
      const meta = phaseMap[phaseKey] || { phase: "waiting", tone: "armed", badge: `Step ${stepNum}/4`, title: phaseKey };
      return {
        ...meta,
        step: stepNum,
        detail,
        raw,
        isActive: true,
        isErase,
      };
    }

    // Backwards-compatible legacy messages
    if (upper.startsWith("ARMED")) {
      const detail = raw.replace(/^ARMED\s*[—–-]\s*/i, "").trim() || raw;
      return {
        phase: "waiting",
        step: 1,
        tone: "armed",
        badge: "Armed",
        title: isErase ? "Waiting for shard to erase" : "Waiting for shard",
        detail,
        raw,
        isActive: true,
        isErase,
      };
    }
    if (upper.startsWith("DONE")) {
      const detail = raw.replace(/^DONE\s*[—–-]\s*/i, "").trim() || raw;
      return {
        phase: "done",
        step: 4,
        tone: "done",
        badge: "Verified",
        title: isErase ? "Shard erased" : "Shard written & verified",
        detail,
        raw,
        isActive: false,
        isErase,
      };
    }
    if (upper.startsWith("FAILED") || upper.startsWith("ERROR")) {
      const detail = raw.replace(/^(FAILED|ERROR)\s*[:—–-]\s*/i, "").trim() || raw;
      let failStep = 3;
      if (upper.includes("TIMED OUT") || /(CARD|SHARD) MOVED|READ (CARD|SHARD) HEADER/.test(upper) || upper.includes("UNKNOWN") || upper.includes("ENTER CARD")) {
        failStep = 1;
      } else if (upper.includes("VERIF")) {
        failStep = 4;
      }
      return {
        phase: "error",
        step: failStep,
        tone: "error",
        badge: "Failed",
        title: "Write did not complete",
        detail,
        raw,
        isActive: false,
        isErase,
      };
    }
    return {
      phase: "idle",
      step: 0,
      tone: "idle",
      badge: "Status",
      title: raw,
      detail: "",
      raw,
      isActive: false,
      isErase,
    };
  }

  // Which reader setting, if any, stops this kind of shard from running here
  _shardBlockFor(dev, type, allowed = true) {
    const t = String(type || "").toLowerCase();
    if (!t) return null;
    if (VIDEO_SHARD_TYPES.has(t))
      return dev.video_enabled === false
        ? { label: "Films & TV", subtab: "video" }
        : dev.needs_screen && allowed === false
        ? { label: "Films & TV", subtab: "video", noScreen: true }
        : null;
    if (t === "cmd")
      return dev.controls_enabled === false ? { label: "Controls & timers", subtab: "controls" } : null;
    if (usesHaIcon(t))
      return dev.scenes_enabled === false ? { label: "Scenes & scripts", subtab: "controls" } : null;
    return dev.audio_enabled === false ? { label: "Music & audio", subtab: "audio" } : null;
  }

  _liveShardForDevice(dev) {
    const shard = this._readLiveShard(dev);
    shard.blocked = shard.cardPresent ? this._shardBlockFor(dev, shard.type, shard.allowed) : null;
    return shard;
  }

  _readLiveShard(dev) {
    const presentSt = this._stateObj(dev.card_present_entity);
    const cardPresent = presentSt?.state === "on";
    const uidSt = this._stateObj(dev.card_uid_entity);
    const tagTypeSt = this._stateObj(dev.card_tag_type_entity);
    const lastSt = this._stateObj(dev.last_shard_entity);

    const cardUid = normalizeUidClient(uidSt?.state);
    const hwTagType = tagTypeSt?.state || "";
    const tagInfo = cardPresent
      ? classifyNfcTagClient(cardUid, hwTagType)
      : { label: "", tone: "neutral", hint: "" };
    const lastVal =
      lastSt?.state && !["unknown", "unavailable", ""].includes(lastSt.state)
        ? lastSt.state
        : dev.last_shard || "";
    const lastType = lastSt?.attributes?.type || dev.last_shard_type || null;
    const dryRun = Boolean(
      lastSt?.attributes?.dry_run ?? dev.last_dry_run ?? false
    );
    const allowed = lastSt?.attributes?.allowed !== false;
    const wouldDo =
      lastSt?.attributes?.would_do || dev.last_would_do || "";

    if (cardPresent) {
      const live = (this._liveCards || {})[dev.device_id];
      const known = live && live.uid === cardUid ? live : null;
      if (known && (known.refusal || known.action_type)) {
        const meta = known.action_type ? CATEGORY_META[known.action_type] : null;
        return {
          cardPresent: true,
          isBlankCard: false,
          isUidMapped: known.uid_mapped,
          cardUid,
          tagTypeLabel: tagInfo.label,
          tagTypeTone: tagInfo.tone,
          tagTypeHint: tagInfo.hint,
          hasShardData: !known.refusal,
          refusal: known.refusal || "",
          outOfDate: Boolean(known.out_of_date),
          libraryId: known.library_id || "",
          type: known.action_type || null,
          title: known.title || "",
          media: known.media || "",
          raw: known.raw || (known.action_type ? `${known.action_type}: ${known.media}` : ""),
          live: known,
          meta,
          color: known.refusal ? "#EF4444" : meta ? meta.color : "#F59E0B",
          dryRun,
          allowed,
          wouldDo,
        };
      }
      const uidMatch = this._lookupLibraryByUid(cardUid);
      if (uidMatch) {
        const mType = uidMatch.action_type || null;
        const meta = mType ? CATEGORY_META[mType] : null;
        return {
          cardPresent: true,
          isBlankCard: false,
          isUidMapped: true,
          cardUid,
          tagTypeLabel: tagInfo.label,
          tagTypeTone: tagInfo.tone,
          tagTypeHint: tagInfo.hint,
          hasShardData: true,
          type: mType,
          media: uidMatch.title || uidMatch.media || "",
          raw: `${uidMatch.action_type}: ${uidMatch.media}`,
          meta,
          color: meta ? meta.color : "#F59E0B",
          dryRun,
          allowed,
          wouldDo,
        };
      }
      // Physical card is on the reader, but has no NDEF payload and no Library UID binding
      return {
        cardPresent: true,
        isBlankCard: true,
        isUidMapped: false,
        cardUid,
        tagTypeLabel: tagInfo.label,
        tagTypeTone: tagInfo.tone,
        tagTypeHint: tagInfo.hint,
        hasShardData: false,
        type: null,
        media: "",
        raw: "",
        meta: null,
        color: "#94A3B8",
        dryRun,
        allowed,
        wouldDo,
      };
    }

    const info = inferShardInfo(lastVal, lastType);
    const meta = info.type ? CATEGORY_META[info.type] : null;
    return {
      cardPresent: false,
      isBlankCard: false,
      isUidMapped: false,
      cardUid,
      tagTypeLabel: "",
      tagTypeTone: "neutral",
      tagTypeHint: "",
      hasShardData: Boolean(info.raw),
      type: info.type,
      media: info.media,
      raw: info.raw,
      meta,
      color: meta ? meta.color : "#F59E0B",
      dryRun,
      allowed,
      wouldDo,
    };
  }

  _resolveActivePlayer(dev, shardInfo, preferredSlot = "auto") {
    const audioId = dev.target_player || "";
    const videoId = dev.video_player || "";
    const audioSt = this._stateObj(audioId);
    const videoSt = this._stateObj(videoId);

    const pick = (slot) => {
      if (slot === "video" && videoId)
        return { slot: "video", entityId: videoId, stateObj: videoSt };
      if (slot === "audio" && audioId)
        return { slot: "audio", entityId: audioId, stateObj: audioSt };
      return null;
    };

    if (preferredSlot === "video" || preferredSlot === "audio") {
      const explicit = pick(preferredSlot);
      if (explicit) return explicit;
    }

    if (videoSt?.state === "playing")
      return { slot: "video", entityId: videoId, stateObj: videoSt };
    if (audioSt?.state === "playing")
      return { slot: "audio", entityId: audioId, stateObj: audioSt };
    if (videoSt?.state === "paused")
      return { slot: "video", entityId: videoId, stateObj: videoSt };
    if (audioSt?.state === "paused")
      return { slot: "audio", entityId: audioId, stateObj: audioSt };
    if (!shardInfo.blocked && shardInfo.type && VIDEO_SHARD_TYPES.has(shardInfo.type) && videoId) {
      return { slot: "video", entityId: videoId, stateObj: videoSt };
    }
    if (audioId) return { slot: "audio", entityId: audioId, stateObj: audioSt };
    if (videoId) return { slot: "video", entityId: videoId, stateObj: videoSt };
    return { slot: "audio", entityId: "", stateObj: null };
  }

  _enabledGroupSummary(dev) {
    if (dev.testing_mode) return "Testing Mode · Dry Run";
    const labels = [];
    if (dev.audio_enabled !== false) labels.push("Audio");
    if (dev.video_enabled !== false) labels.push("Video");
    if (dev.controls_enabled !== false) labels.push("Controls");
    if (dev.scenes_enabled !== false) labels.push("Scenes");
    return labels.length ? labels.join(" · ") : "All shard groups paused";
  }

  _computeLiveSignature() {
    if (!this._hass?.states || !this._data) return "";
    const parts = [];
    for (const dev of this._allDevices()) {
      const ids = [
        dev.card_present_entity,
        dev.card_uid_entity,
        dev.card_tag_type_entity,
        dev.writer_status_entity,
        dev.last_shard_entity,
        dev.target_player,
        dev.video_player,
      ];
      for (const id of ids) {
        if (!id) continue;
        const st = this._hass.states[id];
        if (!st) {
          parts.push(`${id}:-`);
          continue;
        }
        const a = st.attributes || {};
        parts.push(
          `${id}:${st.state}|${a.media_title || ""}|${a.media_artist || ""}|${a.media_series_title || ""}|${a.app_name || ""}|${a.volume_level ?? ""}|${a.entity_picture || ""}|${a.dry_run ? 1 : 0}|${a.would_do || ""}`
        );
      }
    }
    parts.push(JSON.stringify(this._liveCards || {}));
    return parts.join(";");
  }

  _showToast(msg, isError = false) {
    const el = this.shadowRoot?.querySelector(".toast");
    if (el) {
      el.textContent = msg;
      el.classList.toggle("error", isError);
      el.classList.add("show");
    }
    if (this._toastTimer) clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => {
      if (el) el.classList.remove("show");
    }, 3400);
  }

  async _loadOverview() {
    if (!this._hass) return;
    this._loading = true;
    this._error = "";
    this._renderBody();
    try {
      this._data = await this._hass.callWS({ type: "runecast/overview" });
      this._showReloadNotice(this._data.version);
      this._liveCards = Object.fromEntries(
        this._allDevices().filter((d) => d.live_card).map((d) => [d.device_id, d.live_card])
      );
      if (this._view === "device") {
        const cur = this._findDevice(this._selectedDeviceId);
        if (!cur) {
          this._view = "overview";
          this._selectedDeviceId = null;
          this._settingsDraft = null;
        } else if (!this._settingsDirty) {
          this._initDraftForDevice(cur);
        }
      }
      this._lastLiveSig = this._computeLiveSignature();
    } catch (err) {
      this._error = err?.message || "Failed to load RuneCast overview.";
    } finally {
      this._loading = false;
      this._renderBody();
      // Load saved Library artwork in the background for Now Playing & Device Tiles
      if (!this._libraryLoaded && !this._libraryLoading) {
        this._loadLibrary(false);
      }
    }
  }

  _renderShell() {
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          min-height: 100vh;
          --rc-bg: #0b0e14;
          --rc-surface: #131822;
          --rc-inset: #0d121b;
          --rc-border: rgba(245, 158, 11, 0.16);
          --rc-border-subtle: rgba(var(--rc-ink), 0.08);
          --rc-text: #f3f4f6;
          --rc-muted: #94a3b8;
          --rc-amber: #f59e0b;
          --rc-amber-hi: #fbbf24;
          --rc-cyan: #38bdf8;
          --rc-emerald: #10b981;
          --rc-hero-bg: rgba(11, 14, 20, 0.88);
          --rc-card-bg: linear-gradient(170deg, rgba(22, 28, 40, 0.96), rgba(14, 18, 27, 0.96));
          --rc-tile-bg: linear-gradient(168deg, rgba(23, 30, 44, 0.96), rgba(12, 16, 25, 0.96));
          --rc-btn-bg: rgba(var(--rc-ink), 0.04);
          --rc-popover-bg: #101622;
          --rc-shadow: 0 12px 28px rgba(0, 0, 0, 0.34);
          /* Tones for coloured text: pale on dark, deep on light */
          --rc-ink: 255, 255, 255;
          --rc-well: rgba(9, 13, 20, 0.5);
          --t-amber: #fcd34d;
          --t-green: #6ee7b7;
          --t-sky: #7dd3fc;
          --t-red: #fca5a5;
          --t-violet: #c4b5fd;
          --t-slate: #cbd5e1;
          --cat-mix: 100%;
          background:
            radial-gradient(ellipse 70% 42% at 50% -10%, rgba(245, 158, 11, 0.16), transparent 65%),
            radial-gradient(circle at 92% 18%, rgba(251, 146, 60, 0.08), transparent 36%),
            radial-gradient(circle at 8% 80%, rgba(56, 189, 248, 0.06), transparent 40%),
            var(--rc-bg);
          color: var(--rc-text);
          font-family: var(--paper-font-body1_-_font-family, Inter, Roboto, system-ui, sans-serif);
        }
        :host([data-theme="light"]) {
          --rc-bg: #f6f7fa;
          --rc-surface: #ffffff;
          --rc-inset: #f1f5f9;
          --rc-border: rgba(180, 83, 9, 0.22);
          --rc-border-subtle: rgba(15, 23, 42, 0.11);
          --rc-text: #0f172a;
          --rc-muted: #475569;
          --rc-amber: #d97706;
          --rc-amber-hi: #92400e;
          --rc-cyan: #0284c7;
          --rc-emerald: #059669;
          --rc-hero-bg: rgba(255, 255, 255, 0.92);
          --rc-card-bg: linear-gradient(170deg, #ffffff, #f8fafc);
          --rc-tile-bg: linear-gradient(168deg, #ffffff, #f8fafc);
          --rc-btn-bg: rgba(15, 23, 42, 0.045);
          --rc-popover-bg: #ffffff;
          --rc-shadow: 0 10px 24px rgba(15, 23, 42, 0.09);
          --rc-ink: 15, 23, 42;
          --rc-well: rgba(15, 23, 42, 0.045);
          --t-amber: #92400e;
          --t-green: #065f46;
          --t-sky: #075985;
          --t-red: #7f1d1d;
          --t-violet: #5b21b6;
          --t-slate: #334155;
          --cat-mix: 50%;
          background:
            radial-gradient(ellipse 70% 42% at 50% -10%, rgba(245, 158, 11, 0.11), transparent 65%),
            radial-gradient(circle at 92% 18%, rgba(251, 146, 60, 0.06), transparent 36%),
            radial-gradient(circle at 8% 80%, rgba(56, 189, 248, 0.06), transparent 40%),
            var(--rc-bg);
        }
        .hex-backdrop {
          min-height: 100vh;
          background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='56' height='98' viewBox='0 0 56 98'%3E%3Cpath fill='none' stroke='%23f59e0b' stroke-opacity='0.045' stroke-width='1' d='M28 66L0 50L0 16L28 0L56 16L56 50L28 66L28 100'/%3E%3C/svg%3E");
        }
        :host([data-theme="light"]) .hex-backdrop {
          background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='56' height='98' viewBox='0 0 56 98'%3E%3Cpath fill='none' stroke='%23b45309' stroke-opacity='0.07' stroke-width='1' d='M28 66L0 50L0 16L28 0L56 16L56 50L28 66L28 100'/%3E%3C/svg%3E");
        }
        .hero {
          position: sticky;
          top: 0;
          z-index: 20;
          backdrop-filter: blur(14px);
          background: var(--rc-hero-bg);
          border-bottom: 1px solid var(--rc-border);
        }
        .hero-inner {
          max-width: 1180px;
          margin: 0 auto;
          padding: 14px 24px;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 14px;
          flex-wrap: wrap;
        }
        .brand { display: flex; align-items: center; gap: 13px; cursor: pointer; }
        .medallion {
          width: 44px;
          height: 44px;
          border-radius: 13px;
          background: linear-gradient(145deg, #1d2432, #0f141d);
          border: 1px solid rgba(245, 158, 11, 0.45);
          box-shadow: 0 0 20px rgba(245, 158, 11, 0.16), inset 0 1px 0 rgba(var(--rc-ink), 0.06);
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
        }
        .brand-text h1 {
          margin: 0;
          font-size: 19px;
          font-weight: 800;
          letter-spacing: 0.12em;
          text-transform: uppercase;
          background: linear-gradient(90deg, #fff7ed, #fbbf24 55%, #f59e0b);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          background-clip: text;
        }
        .brand-sub { margin: 1px 0 0; font-size: 11px; color: var(--rc-muted); letter-spacing: 0.03em; }
        .version-pill {
          font-size: 11px;
          font-weight: 700;
          padding: 3px 9px;
          border-radius: 999px;
          background: rgba(245, 158, 11, 0.12);
          color: var(--rc-amber-hi);
          border: 1px solid rgba(245, 158, 11, 0.35);
        }
        .actions { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; }
        .btn {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 7px;
          border-radius: 10px;
          border: 1px solid var(--rc-border-subtle);
          background: rgba(var(--rc-ink), 0.04);
          color: var(--rc-text);
          padding: 8px 13px;
          font-size: 13px;
          font-weight: 600;
          cursor: pointer;
          text-decoration: none;
          transition: border-color 0.15s ease, background 0.15s ease, transform 0.1s ease;
        }
        .btn:hover { background: rgba(245, 158, 11, 0.1); border-color: rgba(245, 158, 11, 0.42); }
        .btn:active { transform: scale(0.98); }
        .btn-sm { padding: 6px 11px; font-size: 12px; }
        .btn-primary {
          background: linear-gradient(135deg, #fbbf24 0%, #f59e0b 55%, #d97706 100%);
          border-color: #fbbf24;
          color: #0b0e14;
          font-weight: 700;
          box-shadow: 0 4px 16px rgba(245, 158, 11, 0.25);
        }
        .btn-primary:hover { background: linear-gradient(135deg, #fde68a 0%, #fbbf24 55%, #f59e0b 100%); }
        .btn-danger { background: rgba(239,68,68,0.14); border-color: rgba(239,68,68,0.42); color: var(--t-red); }
        .btn-danger:hover { background: rgba(239,68,68,0.24); border-color: #ef4444; color: var(--rc-text); }
        .btn-danger-solid { background: linear-gradient(135deg, #ef4444, #dc2626); border-color: #f87171; color: #fff; font-weight: 700; }
        .btn-row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
        .btn-row .btn-grow { flex: 1 1 140px; }
        .menu-btn { display: none; padding: 7px 10px; }
        .content { max-width: 1180px; margin: 0 auto; padding: 24px 24px 64px; display: flex; flex-direction: column; gap: 28px; }
        .filter-strip { display: flex; flex-wrap: wrap; gap: 12px; }
        .filter-pill {
          flex: 1 1 170px;
          max-width: 300px;
          display: flex;
          align-items: center;
          gap: 12px;
          padding: 12px 18px;
          border-radius: 16px;
          border: 1.5px solid var(--rc-border-subtle);
          background: var(--rc-card-bg);
          color: var(--rc-text);
          font: inherit;
          font-size: 13px;
          font-weight: 700;
          text-align: left;
          text-decoration: none;
          cursor: pointer;
          transition: border-color 0.15s ease, background 0.15s ease, box-shadow 0.15s ease;
        }
        .filter-pill svg { color: color-mix(in srgb, var(--accent) var(--cat-mix), #0f172a); flex-shrink: 0; }
        .filter-pill:hover { border-color: var(--accent); }
        .filter-pill:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
        .filter-pill.active { border-color: var(--accent); background: color-mix(in srgb, var(--accent) 15%, var(--rc-surface)); box-shadow: 0 0 18px color-mix(in srgb, var(--accent) 24%, transparent); }
        .filter-count { margin-left: auto; font-size: 20px; font-weight: 800; }
        .filter-pill.is-add { border-style: dashed; border-color: var(--accent); }
        @media (max-width: 600px) { .filter-strip { gap: 8px; } .filter-pill { flex-basis: 135px; max-width: none; padding: 10px 13px; gap: 8px; } }
        /* Tiles */
        .tile-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 16px; }
        .device-tile {
          position: relative;
          background: linear-gradient(168deg, rgba(23, 30, 44, 0.96), rgba(12, 16, 25, 0.96));
          border: 1px solid var(--rc-border-subtle);
          border-radius: 20px;
          overflow: hidden;
          display: flex;
          flex-direction: column;
          cursor: pointer;
          box-shadow: 0 12px 28px rgba(0, 0, 0, 0.34);
          transition: transform 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease;
          outline: none;
        }
        .device-tile:hover, .device-tile:focus-visible { transform: translateY(-2px); border-color: rgba(245,158,11,0.5); box-shadow: 0 16px 38px rgba(0,0,0,0.42); }
        .device-tile.is-playing { border-color: rgba(16, 185, 129, 0.48); box-shadow: 0 14px 34px rgba(0,0,0,0.36), 0 0 26px rgba(16,185,129,0.12); }
        .device-tile.is-testing { border-color: rgba(245, 158, 11, 0.5); }
        .tile-stage {
          position: relative;
          background: radial-gradient(ellipse 80% 75% at 50% 45%, var(--stage-glow, rgba(245,158,11,0.14)), rgba(10,14,22,0.94));
          border-bottom: 1px solid rgba(var(--rc-ink), 0.06);
          padding: 16px 18px 6px;
        }
        .tile-stage-top {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 8px;
          margin-bottom: 2px;
          position: relative;
          z-index: 2;
        }
        .role-pill {
          display: inline-flex;
          align-items: center;
          gap: 5px;
          font-size: 10px;
          font-weight: 800;
          letter-spacing: 0.08em;
          text-transform: uppercase;
          padding: 3px 9px;
          border-radius: 999px;
          background: rgba(11,14,20,0.75);
          border: 1px solid rgba(var(--rc-ink), 0.12);
          color: var(--rc-amber-hi);
        }
        .product-icon-wrap {
          display: flex;
          align-items: center;
          justify-content: center;
          min-height: 156px;
          gap: 0;
          padding: 10px 0;
          transition: gap 0.32s cubic-bezier(0.22, 1, 0.36, 1);
        }
        .product-icon-wrap.has-shard-card {
          gap: 16px;
        }
        .product-icon-wrap.has-shard-card .product-icon-stage {
          width: 112px;
          height: 112px;
        }
        .product-icon-wrap.has-shard-card.is-entering .product-icon-stage {
          animation: tileIconSlideLeft 0.34s cubic-bezier(0.22, 1, 0.36, 1);
        }
        .tile-shard-preview {
          width: 86px;
          height: 136px;
          aspect-ratio: 638 / 1011;
          border-radius: 10px;
          overflow: hidden;
          flex-shrink: 0;
          background: #0b0e14;
          box-shadow: 0 12px 26px rgba(0, 0, 0, 0.52), 0 0 22px var(--shard-card-glow, rgba(245, 158, 11, 0.3));
        }
        .product-icon-wrap.is-entering .tile-shard-preview {
          animation: tileShardSlideIn 0.34s cubic-bezier(0.22, 1, 0.36, 1);
        }
        .tile-shard-canvas {
          width: 100%;
          height: 100%;
          display: block;
        }
        @keyframes tileIconSlideLeft {
          from { transform: translateX(26px) scale(1.12); }
          to { transform: translateX(0) scale(1); }
        }
        @keyframes tileShardSlideIn {
          from { opacity: 0; transform: translateX(18px) scale(0.9); }
          to { opacity: 1; transform: translateX(0) scale(1); }
        }
        .product-icon-stage {
          position: relative;
          width: var(--icon-size, 132px);
          height: var(--icon-size, 132px);
          border-radius: 22%;
          flex-shrink: 0;
          box-shadow: 0 12px 26px rgba(0, 0, 0, 0.44);
          transition: box-shadow 0.25s ease, transform 0.2s ease, width 0.32s cubic-bezier(0.22, 1, 0.36, 1), height 0.32s cubic-bezier(0.22, 1, 0.36, 1);
        }
        .product-icon-stage.is-lit {
          box-shadow: 0 14px 28px rgba(0, 0, 0, 0.48), 0 0 28px var(--icon-glow, rgba(245, 158, 11, 0.3));
        }
        /* Soft breathing glow. Only opacity animates, so it stays cheap. */
        .product-icon-stage::before {
          content: "";
          position: absolute;
          inset: 4px;
          border-radius: 22%;
          box-shadow: 0 0 30px 5px var(--pulse-color, rgba(245, 158, 11, 0.5));
          opacity: 0.25;
          animation: iconBreathe 4.8s ease-in-out infinite;
          animation-delay: var(--pulse-delay, 0ms);
        }
        .product-icon-stage.is-playing::before { animation-duration: 2.4s; }
        .product-icon-stage.is-blocked::before { animation: none; opacity: 0; }
        @keyframes iconBreathe { 0%, 100% { opacity: 0.22; } 50% { opacity: 0.8; } }
        /* Cards tilt towards the pointer, like a playing card in the hand */
        .tilt-card { position: relative; transition: transform 0.28s ease, box-shadow 0.2s ease; }
        .tilt-card::after {
          content: "";
          position: absolute;
          inset: 0;
          border-radius: inherit;
          background: radial-gradient(circle at var(--mx, 50%) var(--my, 50%), rgba(255,255,255,0.3), transparent 55%);
          opacity: 0;
          transition: opacity 0.2s ease;
          pointer-events: none;
        }
        .tilt-card.is-tilting {
          transform: perspective(640px) rotateX(var(--rx, 0deg)) rotateY(var(--ry, 0deg)) scale(1.04);
          transition: transform 0.07s linear, box-shadow 0.2s ease;
          z-index: 3;
        }
        .tilt-card.is-tilting::after { opacity: 1; }
        .shard-detail-wrap { border-radius: 16px; }
        .shard-pv-notch svg { width: 24px; height: 24px; }
        /* Card on a reader that has this kind of shard turned off */
        .chip-blocked { background: rgba(239,68,68,0.14); color: var(--t-red); border: 1px solid rgba(239,68,68,0.5); }
        .is-blocked-card canvas, .np-art.is-blocked-art { filter: grayscale(0.85) brightness(0.75); }
        .is-blocked-card::before {
          content: "OFF HERE";
          position: absolute;
          z-index: 2;
          left: 50%;
          top: 50%;
          transform: translate(-50%, -50%) rotate(-14deg);
          padding: 4px 9px;
          border-radius: 7px;
          background: #b91c1c;
          color: #ffffff;
          font-size: 11px;
          font-weight: 800;
          letter-spacing: 0.06em;
          white-space: nowrap;
          pointer-events: none;
        }
        .blocked-callout {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          flex-wrap: wrap;
          padding: 14px 16px;
          border-radius: 13px;
          background: rgba(239,68,68,0.1);
          border: 1px solid rgba(239,68,68,0.45);
          font-size: 13px;
          line-height: 1.45;
          text-align: left;
        }
        .blocked-callout > div { flex: 1 1 220px; }
        .blocked-callout strong { display: block; color: var(--t-red); }
        @media (prefers-reduced-motion: reduce) {
          .product-icon-stage::before, .led-ring .center-led, .eq-bars i { animation: none !important; }
          .tilt-card.is-tilting { transform: none; }
        }
        .product-icon-base,
        .product-icon-shard {
          position: absolute;
          inset: 0;
          width: 100%;
          height: 100%;
          object-fit: contain;
          display: block;
          user-select: none;
          pointer-events: none;
        }
        .product-icon-shard {
          opacity: 0;
          transition: opacity 0.28s ease, filter 0.28s ease;
        }
        .product-icon-shard.is-lit { opacity: 1; }
        .tile-body { padding: 16px 18px 18px; display: flex; flex-direction: column; gap: 11px; }
        .tile-head-row { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
        .tile-area { font-size: 11px; color: var(--rc-muted); white-space: nowrap; }
        .tile-mini-player {
          display: flex;
          align-items: center;
          gap: 10px;
          padding: 11px 14px;
          border-radius: 12px;
          background: var(--rc-inset);
          border: 1px solid rgba(var(--rc-ink), 0.07);
        }
        .mini-transport {
          display: inline-flex;
          align-items: center;
          gap: 4px;
          flex-shrink: 0;
        }
        .mini-btn {
          width: 28px;
          height: 28px;
          border-radius: 50%;
          border: 1px solid rgba(var(--rc-ink), 0.1);
          background: rgba(var(--rc-ink), 0.04);
          color: var(--rc-text);
          display: inline-flex;
          align-items: center;
          justify-content: center;
          cursor: pointer;
          padding: 0;
        }
        .mini-btn svg { width: 14px; height: 14px; }
        .mini-btn:hover { background: rgba(245,158,11,0.18); border-color: rgba(245,158,11,0.5); }
        .mini-btn.mini-main { background: linear-gradient(135deg, #fbbf24, #f59e0b); color: #0b0e14; border-color: #fde68a; }
        .tile-top { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
        .card-id { display: flex; align-items: center; gap: 12px; min-width: 0; }
        .card-title { margin: 0; font-size: 16px; font-weight: 700; word-break: break-word; }
        .card-sub { margin: 2px 0 0; font-size: 12px; color: var(--rc-muted); }
        .chip-row { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; justify-content: flex-end; }
        .chip { display: inline-flex; align-items: center; gap: 6px; font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 999px; white-space: nowrap; }
        .chip-playing { background: rgba(16,185,129,0.16); color: var(--t-green); border: 1px solid rgba(16,185,129,0.4); }
        .chip-paused { background: rgba(245,158,11,0.16); color: var(--t-amber); border: 1px solid rgba(245,158,11,0.4); }
        .chip-shard { background: rgba(56,189,248,0.14); color: var(--t-sky); border: 1px solid rgba(56,189,248,0.35); }
        .chip-blank { background: rgba(148,163,184,0.16); color: var(--t-slate); border: 1px dashed rgba(148,163,184,0.48); }
        .tag-chip {
          display: inline-flex;
          align-items: center;
          font-size: 9px;
          font-weight: 800;
          letter-spacing: 0.04em;
          padding: 2px 7px;
          border-radius: 999px;
          white-space: nowrap;
          flex-shrink: 0;
          border: 1px solid rgba(148,163,184,0.3);
          background: rgba(148,163,184,0.12);
          color: var(--t-slate);
        }
        .tag-chip.good { border-color: rgba(16,185,129,0.45); background: rgba(16,185,129,0.14); color: var(--t-green); }
        .tag-chip.warn { border-color: rgba(245,158,11,0.48); background: rgba(245,158,11,0.14); color: var(--t-amber); }
        .tag-chip.neutral { border-color: rgba(148,163,184,0.32); background: rgba(148,163,184,0.14); color: var(--t-slate); }
        .chip-test { background: rgba(245,158,11,0.18); color: var(--t-amber); border: 1px solid rgba(245,158,11,0.5); letter-spacing: 0.04em; }
        .writer-status-box {
          display: flex;
          flex-direction: column;
          gap: 13px;
          padding: 15px 17px;
          border-radius: 15px;
          background: var(--rc-inset);
          border: 1px solid rgba(148,163,184,0.24);
          transition: border-color 0.2s ease, background 0.2s ease, box-shadow 0.2s ease;
        }
        .writer-status-box.is-armed {
          border-color: rgba(245,158,11,0.65);
          background: linear-gradient(135deg, rgba(245,158,11,0.14), rgba(251,146,60,0.06));
          box-shadow: 0 0 0 1px rgba(245,158,11,0.12), 0 8px 24px rgba(245,158,11,0.08);
        }
        .writer-status-box.is-busy {
          border-color: rgba(56,189,248,0.62);
          background: linear-gradient(135deg, rgba(56,189,248,0.14), rgba(14,165,233,0.06));
          box-shadow: 0 0 0 1px rgba(56,189,248,0.12), 0 8px 24px rgba(56,189,248,0.09);
        }
        .writer-status-box.is-done {
          border-color: rgba(16,185,129,0.58);
          background: linear-gradient(135deg, rgba(16,185,129,0.13), rgba(5,150,105,0.05));
        }
        .writer-status-box.is-error {
          border-color: rgba(239,68,68,0.62);
          background: linear-gradient(135deg, rgba(239,68,68,0.14), rgba(185,28,28,0.05));
        }
        .ws-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
        .ws-main { display: flex; align-items: flex-start; gap: 11px; min-width: 0; flex: 1; }
        .ws-copy { display: flex; flex-direction: column; gap: 3px; min-width: 0; flex: 1; }
        .ws-title-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
        .ws-title { font-size: 14px; font-weight: 800; color: var(--rc-text); }
        .ws-badge {
          font-size: 10px;
          font-weight: 800;
          text-transform: uppercase;
          letter-spacing: 0.08em;
          padding: 3px 9px;
          border-radius: 999px;
          background: rgba(148,163,184,0.18);
          color: var(--t-slate);
          white-space: nowrap;
        }
        .writer-status-box.is-armed .ws-badge { background: rgba(245,158,11,0.26); color: var(--t-amber); }
        .writer-status-box.is-busy .ws-badge { background: rgba(56,189,248,0.24); color: var(--t-sky); }
        .writer-status-box.is-done .ws-badge { background: rgba(16,185,129,0.24); color: var(--t-green); }
        .writer-status-box.is-error .ws-badge { background: rgba(239,68,68,0.28); color: var(--t-red); }
        .ws-msg { font-size: 12.5px; color: var(--rc-muted); word-break: break-word; line-height: 1.45; }
        .writer-status-box.is-armed .ws-msg,
        .writer-status-box.is-busy .ws-msg,
        .writer-status-box.is-done .ws-msg,
        .writer-status-box.is-error .ws-msg { color: var(--rc-text); }
        .forge-stepper {
          display: grid;
          grid-template-columns: repeat(4, minmax(0, 1fr));
          gap: 8px;
        }
        @media (max-width: 720px) {
          .forge-stepper { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        }
        .forge-step {
          display: flex;
          align-items: center;
          gap: 9px;
          padding: 9px 10px;
          border-radius: 10px;
          background: var(--rc-well);
          border: 1px solid rgba(148,163,184,0.16);
          min-width: 0;
        }
        .forge-step-dot {
          width: 24px;
          height: 24px;
          border-radius: 999px;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          font-size: 11px;
          font-weight: 800;
          flex-shrink: 0;
          background: rgba(148,163,184,0.14);
          color: var(--rc-muted);
          border: 1px solid rgba(148,163,184,0.28);
        }
        .forge-step-text { display: flex; flex-direction: column; min-width: 0; gap: 1px; }
        .forge-step-label { font-size: 11.5px; font-weight: 700; color: var(--rc-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .forge-step-sub { font-size: 10.5px; color: var(--rc-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .forge-step.is-done { border-color: rgba(16,185,129,0.42); background: rgba(16,185,129,0.09); }
        .forge-step.is-done .forge-step-dot { background: rgba(16,185,129,0.25); color: var(--t-green); border-color: rgba(16,185,129,0.6); }
        .forge-step.is-done .forge-step-label { color: var(--rc-text); }
        .forge-step.is-done .forge-step-sub { color: var(--t-green); }
        .forge-step.is-active { border-color: rgba(56,189,248,0.55); background: rgba(56,189,248,0.11); }
        .forge-step.is-active .forge-step-dot { background: rgba(56,189,248,0.22); color: var(--t-sky); border-color: rgba(56,189,248,0.7); }
        .forge-step.is-active .forge-step-label { color: var(--rc-text); }
        .forge-step.is-active .forge-step-sub { color: var(--t-sky); }
        .writer-status-box.is-armed .forge-step.is-active { border-color: rgba(245,158,11,0.58); background: rgba(245,158,11,0.12); }
        .writer-status-box.is-armed .forge-step.is-active .forge-step-dot { background: rgba(245,158,11,0.24); color: var(--t-amber); border-color: rgba(245,158,11,0.75); }
        .writer-status-box.is-armed .forge-step.is-active .forge-step-label { color: var(--rc-text); }
        .writer-status-box.is-armed .forge-step.is-active .forge-step-sub { color: var(--t-amber); }
        .forge-step.is-error { border-color: rgba(239,68,68,0.58); background: rgba(239,68,68,0.12); }
        .forge-step.is-error .forge-step-dot { background: rgba(239,68,68,0.28); color: var(--t-red); border-color: rgba(239,68,68,0.75); }
        .forge-step.is-error .forge-step-label { color: var(--rc-text); }
        .forge-step.is-error .forge-step-sub { color: var(--t-red); }
        .forge-spinner {
          width: 11px;
          height: 11px;
          border-radius: 50%;
          border: 2px solid currentColor;
          border-top-color: transparent;
          display: inline-block;
          animation: rcSpin 0.75s linear infinite;
        }
        @keyframes rcSpin { to { transform: rotate(360deg); } }
        .forge-flow-foot {
          font-size: 12px;
          padding: 8px 11px;
          border-radius: 9px;
          background: var(--rc-well);
          border: 1px solid rgba(148,163,184,0.16);
          color: var(--rc-muted);
          line-height: 1.4;
        }
        .forge-flow-foot.is-done { background: rgba(16,185,129,0.1); border-color: rgba(16,185,129,0.34); color: var(--t-green); }
        .forge-flow-foot.is-error { background: rgba(239,68,68,0.1); border-color: rgba(239,68,68,0.34); color: var(--t-red); }
        .forge-howto-row { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; }
        .forge-howto-chip {
          font-size: 11px;
          color: var(--rc-muted);
          padding: 4px 10px;
          border-radius: 999px;
          background: rgba(var(--rc-ink), 0.03);
          border: 1px solid rgba(148,163,184,0.16);
        }
        .blank-callout {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          flex-wrap: wrap;
          padding: 13px 16px;
          border-radius: 13px;
          background: rgba(148,163,184,0.1);
          border: 1px dashed rgba(148,163,184,0.45);
        }
        .chip-dirty { background: rgba(251,146,60,0.16); color: var(--t-amber); border: 1px solid rgba(251,146,60,0.42); }
        .chip-ready { background: rgba(148,163,184,0.1); color: var(--t-slate); border: 1px solid rgba(148,163,184,0.2); }
        .eq-bars { display: inline-flex; align-items: flex-end; gap: 2px; height: 11px; }
        .eq-bars i { display: block; width: 2.5px; border-radius: 2px; background: currentColor; animation: eqBounce 0.9s ease-in-out infinite; }
        .eq-bars i:nth-child(1) { height: 5px; animation-delay: 0s; }
        .eq-bars i:nth-child(2) { height: 10px; animation-delay: 0.2s; }
        .eq-bars i:nth-child(3) { height: 7px; animation-delay: 0.4s; }
        @keyframes eqBounce { 0%, 100% { transform: scaleY(0.45); } 50% { transform: scaleY(1); } }
        .tile-shard-row { display: flex; align-items: center; gap: 10px; padding: 11px 14px; border-radius: 11px; background: var(--rc-inset); border: 1px solid rgba(var(--rc-ink), 0.08); border-left: 3px solid var(--shard-color, rgba(148,163,184,0.35)); font-size: 12px; min-width: 0; }
        .tile-shard-icon { display: inline-flex; color: color-mix(in srgb, var(--shard-color, var(--rc-muted)) var(--cat-mix), #0f172a); flex-shrink: 0; }
        .tile-shard-text { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .tile-shard-label { font-size: 10px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em; color: color-mix(in srgb, var(--shard-color, var(--rc-muted)) var(--cat-mix), #0f172a); margin-right: 6px; }
        .tile-np-row { display: flex; align-items: center; gap: 11px; padding: 10px 12px; border-radius: 12px; background: rgba(var(--rc-ink), 0.025); border: 1px solid rgba(var(--rc-ink), 0.06); }
        .tile-thumb { width: 44px; height: 44px; border-radius: 9px; object-fit: cover; flex-shrink: 0; background: var(--rc-inset); border: 1px solid rgba(var(--rc-ink), 0.08); display: flex; align-items: center; justify-content: center; color: var(--rc-muted); }
        .tile-np-meta { min-width: 0; flex: 1; }
        .tile-np-title { font-size: 13px; font-weight: 700; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .tile-np-sub { margin-top: 2px; font-size: 11px; color: var(--rc-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .tile-foot { display: flex; align-items: center; justify-content: space-between; font-size: 11px; color: var(--rc-muted); padding-top: 2px; gap: 8px; }
        .tile-open { color: var(--rc-amber-hi); font-weight: 700; white-space: nowrap; }
        .led-ring.is-idle .center-led { animation: runePulse 3.2s ease-in-out infinite; }
        @keyframes runePulse { 0%, 100% { opacity: 0.4; } 50% { opacity: 1; } }
        .role-badge { border-radius: 12px; background: #0d121c; border: 1.5px solid rgba(var(--rc-ink), 0.12); color: var(--badge-color, var(--rc-amber)); display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
        .role-badge.is-active { border-color: var(--badge-color, var(--rc-amber)); box-shadow: 0 0 14px rgba(245,158,11,0.25); }
        /* Detail & Tabs */
        .detail-bar { display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap; padding: 16px 20px; border-radius: 18px; background: var(--rc-card-bg); border: 1px solid var(--rc-border-subtle); }
        .detail-head { display: flex; align-items: center; gap: 14px; min-width: 0; }
        .detail-head h2 { margin: 0; font-size: 22px; font-weight: 800; }
        .detail-head p { margin: 2px 0 0; font-size: 12px; color: var(--rc-muted); }
        .tab-bar { display: inline-flex; gap: 6px; padding: 5px; border-radius: 13px; background: rgba(13,18,27,0.9); border: 1px solid var(--rc-border-subtle); width: fit-content; max-width: 100%; flex-wrap: wrap; }
        .tab-btn { display: inline-flex; align-items: center; gap: 7px; border: none; background: transparent; color: var(--rc-muted); padding: 8px 15px; border-radius: 9px; font-size: 13px; font-weight: 700; cursor: pointer; transition: background 0.15s ease, color 0.15s ease; }
        .tab-btn:hover { color: var(--rc-text); background: rgba(var(--rc-ink), 0.05); }
        .tab-btn.active { background: linear-gradient(135deg, rgba(245,158,11,0.22), rgba(251,146,60,0.14)); color: var(--rc-amber-hi); box-shadow: inset 0 0 0 1px rgba(245,158,11,0.38); }
        .subtab-bar { display: flex; gap: 6px; flex-wrap: wrap; padding-bottom: 14px; border-bottom: 1px solid rgba(var(--rc-ink), 0.08); }
        .subtab-btn { display: inline-flex; align-items: center; gap: 7px; border: 1px solid rgba(var(--rc-ink), 0.08); background: var(--rc-inset); color: var(--rc-muted); padding: 7px 14px; border-radius: 999px; font-size: 12px; font-weight: 700; cursor: pointer; }
        .subtab-btn:hover { color: var(--rc-text); border-color: rgba(var(--rc-ink), 0.18); }
        .subtab-btn.active { color: var(--rc-amber-hi); border-color: rgba(245,158,11,0.48); background: rgba(245,158,11,0.12); }
        .status-dot { width: 7px; height: 7px; border-radius: 50%; background: #475569; flex-shrink: 0; }
        .status-dot.on { background: #10b981; box-shadow: 0 0 8px rgba(16,185,129,0.7); }
        .card { position: relative; background: linear-gradient(170deg, rgba(22,28,40,0.96), rgba(14,18,27,0.96)); border: 1px solid var(--rc-border-subtle); border-radius: 18px; padding: 24px; display: flex; flex-direction: column; gap: 18px; box-shadow: 0 12px 30px rgba(0,0,0,0.3); }
        /* Test mode banner */
        .test-banner {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 14px;
          flex-wrap: wrap;
          padding: 13px 16px;
          border-radius: 13px;
          background: linear-gradient(135deg, rgba(245,158,11,0.14), rgba(56,189,248,0.08));
          border: 1px solid rgba(245,158,11,0.42);
        }
        .test-banner-body { display: flex; flex-direction: column; gap: 4px; min-width: 0; flex: 1; }
        .test-banner-title { font-size: 11px; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase; color: var(--t-amber); }
        .test-banner-msg { font-size: 13px; color: var(--rc-text); word-break: break-word; }
        .test-readout-box {
          padding: 12px 14px;
          border-radius: 12px;
          background: var(--rc-inset);
          border: 1px solid rgba(245,158,11,0.3);
          font-size: 12px;
          display: flex;
          flex-direction: column;
          gap: 5px;
        }
        .test-readout-box.blocked { border-color: rgba(239,68,68,0.45); color: var(--t-red); }
        /* Now Playing Hero */
        .np-stage { display: grid; grid-template-columns: auto 1fr; gap: 24px; align-items: center; }
        @media (max-width: 780px) { .np-stage { grid-template-columns: 1fr; justify-items: center; text-align: center; } .np-visuals { justify-content: center; } .np-controls, .slot-pills { justify-content: center; } }
        .np-visuals { display: flex; align-items: center; gap: 16px; flex-wrap: wrap; }
        .np-shard-wrap { display: flex; flex-direction: column; align-items: center; gap: 6px; flex-shrink: 0; }
        .np-shard-card {
          width: 124px;
          height: 196px;
          aspect-ratio: 638 / 1011;
          border-radius: 12px;
          overflow: hidden;
          cursor: pointer;
          background: #0b0e14;
          box-shadow: 0 14px 32px rgba(0,0,0,0.48), 0 0 24px var(--shard-card-glow, rgba(245,158,11,0.32));
          transition: transform 0.16s ease, box-shadow 0.16s ease;
        }
        .np-shard-card:hover { box-shadow: 0 18px 38px rgba(0,0,0,0.56), 0 0 30px var(--shard-card-glow, rgba(245,158,11,0.45)); }
        .np-shard-canvas { width: 100%; height: 100%; display: block; }
        .np-shard-hint { font-size: 10px; font-weight: 700; color: var(--rc-muted); letter-spacing: 0.03em; }
        .np-art { width: 190px; height: 190px; border-radius: 18px; overflow: hidden; border: 1.5px solid var(--art-color, rgba(245,158,11,0.35)); box-shadow: 0 16px 38px rgba(0,0,0,0.45), 0 0 36px var(--art-glow, rgba(245,158,11,0.16)); background: radial-gradient(circle at 50% 35%, var(--art-glow, rgba(245,158,11,0.28)), transparent 68%), linear-gradient(155deg, #1a2232, #0d121c); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px; color: var(--art-color, var(--rc-amber)); }
        .np-art img { width: 100%; height: 100%; object-fit: cover; display: block; }
        .np-art-icon svg { width: 54px; height: 54px; }
        .np-art-label { font-size: 11px; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase; }
        .np-info { display: flex; flex-direction: column; gap: 12px; min-width: 0; width: 100%; }
        .slot-pills { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
        .slot-pill { border: 1px solid rgba(var(--rc-ink), 0.1); background: var(--rc-inset); color: var(--rc-muted); padding: 5px 12px; border-radius: 999px; font-size: 12px; font-weight: 600; cursor: pointer; }
        .slot-pill.active { border-color: var(--rc-amber); color: var(--rc-amber-hi); background: rgba(245,158,11,0.12); }
        .np-title { margin: 0; font-size: 26px; font-weight: 800; line-height: 1.18; word-break: break-word; }
        .np-sub { margin: 0; font-size: 14px; color: var(--rc-muted); }
        .np-controls { display: flex; align-items: center; gap: 10px; margin-top: 4px; }
        .tr-btn { width: 44px; height: 44px; border-radius: 50%; border: 1px solid rgba(var(--rc-ink), 0.12); background: rgba(var(--rc-ink), 0.05); color: var(--rc-text); display: inline-flex; align-items: center; justify-content: center; cursor: pointer; }
        .tr-btn:hover { background: rgba(245,158,11,0.14); border-color: rgba(245,158,11,0.5); }
        .tr-btn.tr-main { width: 56px; height: 56px; background: linear-gradient(135deg, #fbbf24, #f59e0b); border-color: #fde68a; color: #0b0e14; box-shadow: 0 6px 22px rgba(245,158,11,0.34); }
        .np-vol { display: flex; align-items: center; gap: 12px; max-width: 340px; }
        /* Forge & Settings */
        .forge-grid { display: grid; grid-template-columns: 1fr 1.2fr; gap: 22px; align-items: start; }
        @media (max-width: 800px) { .forge-grid { grid-template-columns: 1fr; } }
        .group-toggle-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 10px; }
        .settings-heading { margin: 0; font-size: 12px; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase; color: var(--rc-amber-hi); }
        .form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 14px; }
        .field { display: flex; flex-direction: column; gap: 5px; }
        .field label { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: var(--rc-muted); }
        .field select, .field input[type="text"], .field input[type="number"], .field input[type="time"] { width: 100%; box-sizing: border-box; padding: 9px 11px; border-radius: 9px; border: 1px solid rgba(var(--rc-ink), 0.12); background: var(--rc-inset); color: var(--rc-text); font-size: 13px; outline: none; }
        .field select:focus, .field input[type="text"]:focus, .field input[type="number"]:focus, .field input[type="time"]:focus { border-color: var(--rc-amber); box-shadow: 0 0 0 2px rgba(245,158,11,0.18); }
        .field input:disabled { opacity: 0.45; cursor: not-allowed; }
        .row { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; align-items: end; }
        .slider-head { display: flex; align-items: center; justify-content: space-between; }
        .vol-pill { font-size: 11px; font-weight: 700; color: var(--rc-amber-hi); min-width: 34px; text-align: right; }
        input[type="range"] { -webkit-appearance: none; appearance: none; width: 100%; height: 6px; border-radius: 999px; background: rgba(var(--rc-ink), 0.14); outline: none; }
        input[type="range"]::-webkit-slider-thumb { -webkit-appearance: none; appearance: none; width: 16px; height: 16px; border-radius: 50%; background: var(--rc-amber); border: 2px solid #0b0e14; box-shadow: 0 0 10px rgba(245,158,11,0.65); cursor: pointer; }
        .toggle-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 10px 13px; border-radius: 10px; background: var(--rc-inset); border: 1px solid rgba(var(--rc-ink), 0.06); cursor: pointer; font-size: 13px; }
        .toggle-switch { position: relative; width: 40px; height: 22px; flex-shrink: 0; }
        .toggle-switch input { opacity: 0; width: 0; height: 0; }
        .toggle-track { position: absolute; inset: 0; border-radius: 999px; background: rgba(var(--rc-ink), 0.3); transition: background 0.18s ease, box-shadow 0.18s ease; }
        .toggle-track::after { content: ""; position: absolute; top: 3px; left: 3px; width: 16px; height: 16px; border-radius: 50%; background: #f3f4f6; transition: transform 0.18s ease; }
        .toggle-switch input:checked + .toggle-track { background: var(--rc-amber); box-shadow: 0 0 12px rgba(245,158,11,0.45); }
        .toggle-switch input:checked + .toggle-track::after { transform: translateX(18px); background: #0b0e14; }
        .save-bar { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; padding-top: 14px; border-top: 1px solid rgba(var(--rc-ink), 0.08); }
        .shard-preview { --rc-ink: 255, 255, 255; --rc-muted: #94a3b8; --t-red: #fca5a5; --t-slate: #cbd5e1; --cat-mix: 100%; border-radius: 14px; padding: 0 16px 18px 16px; background: radial-gradient(circle at 88% 18%, var(--pv-glow, rgba(245,158,11,0.22)), transparent 58%), linear-gradient(145deg, #161c29, #0e131d); border: 1.5px solid var(--pv-color, #F59E0B); box-shadow: 0 0 24px var(--pv-glow, rgba(245,158,11,0.14)); display: flex; flex-direction: column; gap: 10px; overflow: hidden; }
        .shard-pv-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-left: -16px; }
        .shard-pv-left { display: flex; align-items: center; gap: 6px; }
        .shard-pv-notch { display: inline-flex; align-items: center; justify-content: center; width: 44px; height: 36px; background: var(--pv-color, #F59E0B); color: #16181D; clip-path: polygon(0 0, 100% 0, 100% 68%, 74% 100%, 0 100%); }
        .shard-pv-cat { font-size: 10px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.08em; color: var(--pv-color, #F59E0B); }
        .shard-pv-bytes { font-size: 10px; font-weight: 700; padding: 2px 7px; border-radius: 999px; background: rgba(var(--rc-ink), 0.06); color: var(--rc-muted); }
        .shard-pv-bytes.over { background: rgba(239,68,68,0.2); color: var(--t-red); }
        .shard-pv-title { font-size: 18px; font-weight: 700; color: #fff; word-break: break-word; }
        .shard-pv-chips { display: flex; flex-wrap: wrap; gap: 6px; }
        .pv-chip { font-size: 10px; font-weight: 700; padding: 2px 8px; border-radius: 999px; background: rgba(var(--rc-ink), 0.08); color: var(--t-slate); }
        .confirm-panel { padding: 14px 16px; border-radius: 12px; background: rgba(239,68,68,0.08); border: 1px solid rgba(239,68,68,0.4); display: flex; flex-direction: column; gap: 10px; font-size: 13px; color: var(--t-red); }
        .confirm-panel p { margin: 0; line-height: 1.45; }
        .check-line { display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--rc-text); cursor: pointer; }
        .check-line input[type="checkbox"] { accent-color: #ef4444; width: 15px; height: 15px; }
        .empty-card { background: linear-gradient(160deg, rgba(20,26,37,0.8), rgba(13,17,25,0.8)); border: 1px dashed rgba(245,158,11,0.3); border-radius: 16px; padding: 20px; display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap; color: var(--rc-muted); font-size: 13px; }
        .hint { font-size: 11px; color: var(--rc-muted); line-height: 1.4; }
        .muted-block { opacity: 0.55; }
        .toast { position: fixed; bottom: 24px; right: 24px; background: var(--rc-surface); color: var(--rc-text); border: 1px solid var(--rc-amber); box-shadow: 0 10px 30px rgba(0,0,0,0.45), 0 0 16px rgba(245,158,11,0.2); border-radius: 12px; padding: 12px 18px; font-size: 13px; font-weight: 600; opacity: 0; transform: translateY(10px); transition: opacity 0.2s ease, transform 0.2s ease; pointer-events: none; z-index: 60; }
        .toast.error { border-color: #ef4444; }
        .toast.show { opacity: 1; transform: translateY(0); }
        .btn.is-active { border-color: rgba(245,158,11,0.65); background: rgba(245,158,11,0.16); color: var(--rc-amber-hi); }
        .btn-count { font-size: 10px; font-weight: 800; padding: 1px 6px; border-radius: 999px; background: rgba(245,158,11,0.22); color: var(--rc-amber-hi); }
        /* RuneShard Library Gallery */
        .lib-toolbar { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
        .lib-search { flex: 1 1 220px; min-width: 180px; padding: 9px 13px; border-radius: 10px; border: 1px solid rgba(var(--rc-ink), 0.12); background: var(--rc-inset); color: var(--rc-text); font-size: 13px; outline: none; }
        .lib-search:focus { border-color: var(--rc-amber); box-shadow: 0 0 0 2px rgba(245,158,11,0.18); }
        .lib-cast-select { padding: 8px 11px; border-radius: 10px; border: 1px solid rgba(var(--rc-ink), 0.12); background: var(--rc-inset); color: var(--rc-text); font-size: 12px; max-width: 240px; }
        .lib-pills { display: flex; gap: 7px; flex-wrap: wrap; }
        .defaults-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 12px; }
        .defaults-card {
          background: var(--rc-inset);
          border: 1px solid rgba(var(--rc-ink), 0.08);
          border-top: 2.5px solid var(--def-color, var(--rc-amber));
          border-radius: 12px;
          padding: 13px;
          display: flex;
          flex-direction: column;
          gap: 9px;
        }
        .defaults-head { display: flex; align-items: center; gap: 8px; font-size: 12px; font-weight: 800; letter-spacing: 0.04em; text-transform: uppercase; color: color-mix(in srgb, var(--def-color, var(--rc-amber-hi)) var(--cat-mix), #0f172a); }
        .defaults-checks { display: flex; gap: 14px; flex-wrap: wrap; font-size: 12px; color: var(--rc-text); }
        .defaults-checks label { display: inline-flex; align-items: center; gap: 6px; cursor: pointer; }
        .defaults-checks input[type="checkbox"] { accent-color: var(--rc-amber); }
        .lib-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 16px; }
        .lib-card {
          background: linear-gradient(170deg, rgba(22,28,40,0.96), rgba(12,16,25,0.96));
          border: 1px solid var(--rc-border-subtle);
          border-radius: 18px;
          padding: 16px;
          display: flex;
          flex-direction: column;
          gap: 10px;
          box-shadow: 0 10px 26px rgba(0,0,0,0.32);
          transition: transform 0.14s ease, border-color 0.14s ease;
        }
        .lib-card:hover { transform: translateY(-2px); border-color: rgba(245,158,11,0.45); }
        .lib-card.is-selected { border-color: var(--rc-amber); box-shadow: 0 0 0 1px var(--rc-amber), 0 10px 26px rgba(245,158,11,0.15); }
        .lib-card-main {
          display: flex;
          align-items: stretch;
          gap: 10px;
        }
        .lib-rail {
          width: 36px;
          flex-shrink: 0;
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 6px;
        }
        .lib-select-check {
          width: 20px;
          height: 20px;
          margin: 2px 0 4px;
          accent-color: var(--rc-amber);
          cursor: pointer;
          flex-shrink: 0;
        }
        .lib-rail-actions {
          display: flex;
          flex-direction: column;
          gap: 6px;
          width: 100%;
        }
        .lib-rail-actions .btn {
          width: 36px;
          height: 34px;
          padding: 0;
          font-size: 13px;
          border-radius: 9px;
          display: inline-flex;
          align-items: center;
          justify-content: center;
        }
        .lib-face-wrap {
          flex: 1;
          min-width: 0;
          display: flex;
          align-items: center;
          justify-content: center;
          padding: 4px 2px;
        }
        .lib-face {
          position: relative;
          width: 100%;
          max-width: 176px;
          aspect-ratio: 638 / 1011;
          border-radius: 13px;
          overflow: hidden;
          cursor: pointer;
          background: #0b0e14;
          box-shadow: 0 8px 20px rgba(0,0,0,0.38);
        }
        .lib-face-canvas { width: 100%; height: 100%; display: block; }
        .lib-meta-row { display: flex; align-items: center; justify-content: space-between; gap: 6px; font-size: 10px; color: var(--rc-muted); }
        .lib-uid-pill { font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 9px; font-weight: 700; padding: 2px 6px; border-radius: 6px; background: rgba(56,189,248,0.14); border: 1px solid rgba(56,189,248,0.35); color: var(--t-sky); }
        /* CR80 Card Studio */
        .studio-grid { display: grid; grid-template-columns: 310px 1fr; gap: 24px; align-items: start; }
        @media (max-width: 860px) { .studio-grid { grid-template-columns: 1fr; } .studio-preview-col { position: static !important; } }
        .studio-preview-col { position: sticky; top: 86px; display: flex; flex-direction: column; align-items: center; gap: 12px; }
        .studio-canvas { width: 280px; height: auto; aspect-ratio: 638 / 1011; border-radius: 16px; box-shadow: 0 22px 48px rgba(0,0,0,0.52), 0 0 26px rgba(245,158,11,0.12); background: #0b0e14; display: block; touch-action: none; user-select: none; }
        :host([data-theme="light"]) .brand-text h1 {
          background: linear-gradient(90deg, #92400e, #d97706 60%, #b45309);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          background-clip: text;
        }
        :host([data-theme="light"]) .medallion {
          background: linear-gradient(145deg, #fffbeb, #fef3c7);
          border-color: rgba(217, 119, 6, 0.45);
          box-shadow: 0 4px 12px rgba(217, 119, 6, 0.16);
        }
        :host([data-theme="light"]) .device-tile,
        :host([data-theme="light"]) .card,
        :host([data-theme="light"]) .stat-card,
        :host([data-theme="light"]) .lib-card,
        :host([data-theme="light"]) .studio-section,
        :host([data-theme="light"]) .detail-bar,
        :host([data-theme="light"]) .tab-bar,
        :host([data-theme="light"]) .empty-card,
        :host([data-theme="light"]) .forge-lib-card,
        :host([data-theme="light"]) .toast {
          background: var(--rc-card-bg);
          box-shadow: var(--rc-shadow);
        }
        :host([data-theme="light"]) .tile-stage {
          background: radial-gradient(ellipse 80% 75% at 50% 45%, var(--stage-glow, rgba(245,158,11,0.16)), #f1f5f9);
          border-bottom-color: rgba(15, 23, 42, 0.08);
        }
        :host([data-theme="light"]) .role-pill {
          background: rgba(255, 255, 255, 0.88);
          border-color: rgba(15, 23, 42, 0.14);
          color: var(--rc-amber-hi);
        }
        :host([data-theme="light"]) .rc-picker-popover {
          background: #ffffff;
          box-shadow: 0 18px 40px rgba(15, 23, 42, 0.18);
        }
        :host([data-theme="light"]) .rc-picker-search,
        :host([data-theme="light"]) input,
        :host([data-theme="light"]) select,
        :host([data-theme="light"]) textarea {
          background: #ffffff;
          color: #0f172a;
          border-color: rgba(15, 23, 42, 0.18);
        }
        :host([data-theme="light"]) .subtab-btn:not(.active) {
          background: rgba(15, 23, 42, 0.04);
          color: #475569;
          border-color: rgba(15, 23, 42, 0.14);
        }
        :host([data-theme="light"]) .chip-ready {
          background: rgba(15, 23, 42, 0.06);
          color: #334155;
          border-color: rgba(15, 23, 42, 0.14);
        }
        :host([data-theme="light"]) .tile-mini-player,
        :host([data-theme="light"]) .tile-shard-row,
        :host([data-theme="light"]) .toggle-row,
        :host([data-theme="light"]) .defaults-card,
        :host([data-theme="light"]) .hub-scope-card,
        :host([data-theme="light"]) .media-browser-box {
          background: var(--rc-inset);
          border-color: rgba(15, 23, 42, 0.10);
        }
        :host([data-theme="light"]) .media-browser-row {
          background: #ffffff;
          border-color: rgba(15, 23, 42, 0.10);
        }
        .fw-update-pill {
          text-decoration: none;
          background: #f59e0b !important;
          color: #0b0e14 !important;
          border-color: #fde68a !important;
        }
        .fw-update-pill:hover { filter: brightness(1.06); }
        .studio-canvas.has-art { cursor: default; }
        .studio-canvas.is-crop-unlocked { cursor: grab; outline: 2px solid var(--rc-amber); outline-offset: 4px; }
        .studio-canvas.is-crop-unlocked.is-dragging { cursor: grabbing; }
        .lib-wf-row { display: flex; align-items: center; gap: 5px; flex-wrap: wrap; }
        .wf-badge {
          display: inline-flex;
          align-items: center;
          gap: 3px;
          font-size: 9px;
          font-weight: 800;
          letter-spacing: 0.03em;
          padding: 2px 7px;
          border-radius: 999px;
          border: 1px solid rgba(148,163,184,0.35);
          background: rgba(148,163,184,0.12);
          color: var(--rc-muted);
          cursor: pointer;
        }
        .wf-badge.is-burned { color: var(--t-green); border-color: rgba(16,185,129,0.5); background: rgba(16,185,129,0.14); }
        .wf-badge.is-unburned { color: var(--t-amber); border-color: rgba(245,158,11,0.45); background: rgba(245,158,11,0.12); }
        .wf-badge.is-printed { color: var(--t-sky); border-color: rgba(56,189,248,0.5); background: rgba(56,189,248,0.14); }
        .lib-tag-pill {
          font-size: 9px;
          font-weight: 700;
          padding: 1px 6px;
          border-radius: 999px;
          border: 1px solid var(--rc-border-subtle);
          background: var(--rc-inset);
          color: var(--rc-muted);
        }
        .lib-seen-line { font-size: 10px; color: var(--rc-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .fav-btn.is-fav { color: var(--t-amber) !important; border-color: rgba(245,158,11,0.55) !important; background: rgba(245,158,11,0.16) !important; }
        .shard-detail-grid { display: grid; grid-template-columns: 280px 1fr; gap: 24px; align-items: start; }
        @media (max-width: 820px) { .shard-detail-grid { grid-template-columns: 1fr; justify-items: center; } }
        .shard-detail-card-col { display: flex; flex-direction: column; align-items: center; gap: 12px; width: 100%; }
        .shard-detail-canvas { width: 260px; height: auto; aspect-ratio: 638 / 1011; border-radius: 16px; box-shadow: 0 20px 44px rgba(0,0,0,0.42); display: block; background: #0b0e14; }
        .shard-detail-info-col { display: flex; flex-direction: column; gap: 14px; width: 100%; min-width: 0; }
        .sd-kv-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 10px; }
        .sd-kv { padding: 10px 12px; border-radius: 10px; background: var(--rc-inset); border: 1px solid var(--rc-border-subtle); display: flex; flex-direction: column; gap: 3px; }
        .sd-k { font-size: 10px; font-weight: 800; letter-spacing: 0.06em; text-transform: uppercase; color: var(--rc-muted); }
        .sd-v { font-size: 13px; font-weight: 700; word-break: break-word; }
        .activity-drawer { max-width: 1180px; margin: 16px auto 0; padding: 0 24px; }
        .activity-list { display: flex; flex-direction: column; gap: 8px; max-height: 360px; overflow-y: auto; }
        .activity-row { display: flex; align-items: center; gap: 12px; padding: 10px 12px; border-radius: 12px; background: var(--rc-inset); border: 1px solid var(--rc-border-subtle); }
        .activity-icon { width: 34px; height: 34px; border-radius: 9px; display: flex; align-items: center; justify-content: center; background: rgba(245,158,11,0.14); color: var(--rc-amber); flex-shrink: 0; }
        .activity-icon svg { width: 17px; height: 17px; }
        .activity-meta { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 2px; }
        .activity-title { font-size: 13px; font-weight: 700; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .activity-sub { font-size: 11px; color: var(--rc-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-family: ui-monospace, SFMono-Regular, Consolas, monospace; }
        .inspector-grid { display: grid; grid-template-columns: 120px 1fr; gap: 16px; align-items: start; }
        @media (max-width: 640px) { .inspector-grid { grid-template-columns: 1fr; justify-items: center; } }
        .inspector-canvas { width: 116px; height: auto; aspect-ratio: 638 / 1011; border-radius: 11px; display: block; background: #0b0e14; box-shadow: 0 12px 26px rgba(0,0,0,0.42); }
        .ndef-bar { height: 7px; border-radius: 999px; background: rgba(148,163,184,0.22); overflow: hidden; }
        .ndef-bar-fill { height: 100%; border-radius: 999px; background: var(--rc-emerald); }
        .ndef-bar-fill.is-warn { background: var(--rc-amber); }
        .ndef-bar-fill.is-over { background: #ef4444; }
        .actions { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; }
        .crop-bar { display: flex; align-items: center; justify-content: center; gap: 8px; flex-wrap: wrap; width: 100%; }
        .media-browser-box {
          display: flex;
          flex-direction: column;
          gap: 8px;
          padding: 12px;
          border-radius: 12px;
          background: var(--rc-inset);
          border: 1px solid rgba(56,189,248,0.28);
        }
        .media-browser-list {
          display: flex;
          flex-direction: column;
          gap: 6px;
          max-height: 260px;
          overflow-y: auto;
          padding-right: 2px;
        }
        .media-browser-row {
          display: flex;
          align-items: center;
          gap: 10px;
          width: 100%;
          text-align: left;
          padding: 7px 9px;
          border-radius: 10px;
          border: 1px solid rgba(var(--rc-ink), 0.08);
          background: rgba(var(--rc-ink), 0.025);
          color: var(--rc-text);
          cursor: pointer;
          transition: border-color 0.14s ease, background 0.14s ease;
        }
        .media-browser-row:hover { border-color: var(--rc-amber); background: rgba(245,158,11,0.09); }
        .media-browser-thumb {
          width: 42px;
          height: 42px;
          border-radius: 8px;
          object-fit: cover;
          background: #0b0e14;
          flex-shrink: 0;
          display: flex;
          align-items: center;
          justify-content: center;
          color: var(--rc-amber);
          border: 1px solid rgba(var(--rc-ink), 0.08);
        }
        .media-browser-thumb svg { width: 20px; height: 20px; }
        .media-browser-meta { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 2px; }
        .media-browser-title { font-size: 13px; font-weight: 700; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .media-browser-sub { font-size: 11px; color: var(--rc-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .media-browser-src {
          font-size: 10px;
          font-weight: 800;
          padding: 2px 8px;
          border-radius: 999px;
          flex-shrink: 0;
          border: 1px solid rgba(var(--rc-ink), 0.16);
          background: rgba(var(--rc-ink), 0.05);
          color: var(--rc-muted);
        }
        .media-browser-src.is-plex { color: var(--t-violet); border-color: rgba(139,92,246,0.5); background: rgba(139,92,246,0.16); }
        .media-browser-src.is-ma { color: var(--t-amber); border-color: rgba(245,158,11,0.5); background: rgba(245,158,11,0.16); }
        .print-shop-card {
          display: flex;
          flex-direction: column;
          gap: 12px;
          padding: 16px 20px;
          border: 1px solid rgba(245,158,11,0.35);
        }
        .studio-form-col { display: flex; flex-direction: column; gap: 18px; min-width: 0; }
        .studio-section { background: linear-gradient(170deg, rgba(22,28,40,0.96), rgba(14,18,27,0.96)); border: 1px solid var(--rc-border-subtle); border-radius: 16px; padding: 18px; display: flex; flex-direction: column; gap: 12px; }
        .artwork-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(112px, 1fr)); gap: 10px; }
        .art-pick { background: var(--rc-inset); border: 1.5px solid rgba(var(--rc-ink), 0.1); border-radius: 10px; overflow: hidden; padding: 0; cursor: pointer; text-align: left; color: var(--rc-text); transition: border-color 0.14s ease, transform 0.12s ease; }
        .art-pick:hover { border-color: var(--rc-amber); transform: translateY(-1px); }
        .art-pick img { width: 100%; height: 112px; object-fit: contain; display: block; background: #0b0e14; }
        .art-pick-meta { padding: 5px 6px; font-size: 10px; line-height: 1.25; }
        .art-pick-title { font-weight: 700; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .art-pick-sub { color: var(--rc-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        /* Icon-Driven Shard Type Picker, Altar Guard & Forge Library */
        .cat-picker-grid { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 7px; }
        @media (max-width: 960px) { .cat-picker-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
        @media (max-width: 600px) { .cat-picker-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
        .cat-tile {
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          gap: 6px;
          padding: 11px 6px;
          border-radius: 12px;
          border: 1.5px solid rgba(var(--rc-ink), 0.1);
          background: var(--rc-inset);
          color: var(--rc-muted);
          font-size: 11px;
          font-weight: 700;
          cursor: pointer;
          transition: border-color 0.14s ease, background 0.14s ease, color 0.14s ease, transform 0.12s ease;
        }
        .cat-tile svg { width: 22px; height: 22px; }
        .cat-tile:hover { color: var(--rc-text); border-color: var(--tile-color, var(--rc-amber)); transform: translateY(-1px); }
        .cat-tile.active {
          color: var(--rc-text);
          border-color: var(--tile-color, var(--rc-amber));
          background: linear-gradient(155deg, var(--tile-glow, rgba(245,158,11,0.22)), var(--rc-inset));
          box-shadow: 0 0 18px var(--tile-glow, rgba(245,158,11,0.2));
        }
        .cmd-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(128px, 1fr)); gap: 7px; }
        .cmd-btn {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 7px;
          padding: 9px 10px;
          border-radius: 9px;
          border: 1px solid rgba(var(--rc-ink), 0.12);
          background: var(--rc-inset);
          color: var(--rc-text);
          font-size: 12px;
          font-weight: 700;
          cursor: pointer;
          text-align: center;
          transition: border-color 0.14s ease, background 0.14s ease;
        }
        .cmd-btn svg { width: 15px; height: 15px; flex-shrink: 0; }
        .media-link-card { flex-direction: row !important; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap; margin-bottom: 14px; }
        .media-list { display: flex; flex-direction: column; gap: 8px; }
        .media-row { border: 1px solid rgba(var(--rc-ink), 0.1); border-radius: 12px; background: var(--rc-inset); padding: 10px 12px; }
        .media-row.is-open { border-color: rgba(245,158,11,0.5); }
        .media-row-head { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
        .media-row-icon { color: var(--rc-amber-hi); display: inline-flex; }
        .media-row-text { flex: 1 1 200px; min-width: 0; display: flex; flex-direction: column; gap: 2px; overflow-wrap: anywhere; }
        .media-row-text strong { font-size: 14px; color: var(--rc-text); }
        .media-row-text span { font-size: 12px; color: var(--rc-muted); }
        .media-warn, .media-row-text .media-warn { font-size: 12px; color: var(--t-red); }
        .media-test { font-size: 12px; font-weight: 600; color: var(--t-green); }
        .media-test:not(:empty) { margin-top: 8px; }
        .media-test.is-bad { color: var(--t-red); }
        .media-row-form { margin-top: 12px; padding-top: 12px; border-top: 1px solid rgba(var(--rc-ink), 0.08); display: flex; flex-direction: column; gap: 10px; }
        .media-suggest { display: flex; flex-direction: column; gap: 10px; }
        .media-suggest-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
        .media-chips { display: flex; flex-wrap: wrap; gap: 8px; }
        .media-chip { font: inherit; font-size: 13px; font-weight: 600; text-align: left; padding: 8px 12px; border-radius: 999px; border: 1px dashed rgba(var(--rc-ink), 0.3); background: transparent; color: var(--rc-text); cursor: pointer; }
        .media-chip:hover, .media-chip:focus-visible { border-color: var(--rc-amber); background: rgba(245,158,11,0.12); }
        .media-chip span { color: var(--rc-muted); font-weight: 500; }
        .media-intro { font-size: 13px; line-height: 1.5; color: var(--rc-text); padding: 12px 14px; border-radius: 12px; background: rgba(245,158,11,0.1); border: 1px solid rgba(245,158,11,0.3); }
        .link-btn { font: inherit; font-size: 12px; font-weight: 600; align-self: flex-start; padding: 4px 0; border: none; background: none; color: var(--rc-amber-hi); text-decoration: underline; text-underline-offset: 2px; cursor: pointer; }
        .hub-grid { display: flex; flex-direction: column; gap: 14px; }
        .hub-scope-card {
          background: var(--rc-inset);
          border: 1px solid rgba(var(--rc-ink), 0.08);
          border-top: 2.5px solid var(--scope-color, var(--rc-amber));
          border-radius: 14px;
          padding: 16px;
          display: flex;
          flex-direction: column;
          gap: 13px;
        }
        .cmd-btn:hover { border-color: rgba(6,182,212,0.55); background: rgba(6,182,212,0.1); }
        .cmd-btn.active { border-color: #06B6D4; background: rgba(6,182,212,0.22); color: var(--t-sky); }
        .altar-box {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          flex-wrap: wrap;
          padding: 12px 15px;
          border-radius: 12px;
          border: 1px solid rgba(var(--rc-ink), 0.12);
          background: var(--rc-inset);
          font-size: 12px;
        }
        .altar-box.is-blank { border-color: rgba(16,185,129,0.5); background: rgba(16,185,129,0.1); }
        .altar-box.is-populated { border-color: rgba(245,158,11,0.55); background: rgba(245,158,11,0.11); }
        .altar-badge { font-size: 10px; font-weight: 800; letter-spacing: 0.06em; text-transform: uppercase; padding: 3px 8px; border-radius: 999px; background: rgba(var(--rc-ink), 0.08); color: var(--rc-text); }
        .altar-box.is-blank .altar-badge { background: rgba(16,185,129,0.25); color: var(--t-green); }
        .altar-box.is-populated .altar-badge { background: rgba(245,158,11,0.25); color: var(--t-amber); }
        .reload-notice {
          max-width: 1180px;
          margin: 16px auto 0;
          width: calc(100% - 32px);
          box-sizing: border-box;
        }
        .overwrite-guard {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          flex-wrap: wrap;
          padding: 13px 15px;
          border-radius: 12px;
          border: 1.5px solid rgba(245,158,11,0.7);
          background: linear-gradient(135deg, rgba(245,158,11,0.18), rgba(239,68,68,0.12));
          font-size: 13px;
          color: var(--rc-text);
        }
        .forge-lib-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 12px; }
        .forge-lib-card {
          display: flex;
          align-items: center;
          gap: 12px;
          padding: 14px;
          border-radius: 13px;
          border: 1px solid rgba(var(--rc-ink), 0.09);
          background: var(--rc-inset);
          transition: border-color 0.14s ease;
        }
        .forge-lib-card:hover { border-color: rgba(245,158,11,0.45); }
        .forge-lib-thumb { width: 52px; aspect-ratio: 638 / 1011; border-radius: 6px; overflow: hidden; flex-shrink: 0; background: #0b0e14; }
        .forge-lib-thumb canvas { width: 100%; height: 100%; display: block; }
        .forge-lib-info { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 3px; }
        .forge-lib-title { font-size: 12px; font-weight: 700; color: var(--rc-text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .forge-lib-sub { font-size: 10px; color: var(--rc-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .forge-lib-btns { display: flex; gap: 5px; margin-top: 4px; }
        .uid-row { display: flex; gap: 8px; align-items: stretch; }
        .uid-row input { flex: 1; font-family: ui-monospace, SFMono-Regular, Consolas, monospace; text-transform: uppercase; }
        .color-row { display: flex; align-items: center; gap: 10px; }
        .color-row input[type="color"] { width: 44px; height: 34px; border-radius: 8px; border: 1px solid rgba(var(--rc-ink), 0.2); background: var(--rc-inset); cursor: pointer; padding: 2px; }
        .layout-pills { display: flex; gap: 8px; flex-wrap: wrap; }
        .field input[type="file"] { font-size: 12px; color: var(--rc-muted); }
        /* Searchable Entity Picker */
        .rc-picker { position: relative; width: 100%; }
        .rc-picker-trigger {
          width: 100%;
          box-sizing: border-box;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 8px;
          padding: 8px 11px;
          border-radius: 9px;
          border: 1px solid rgba(var(--rc-ink), 0.12);
          background: var(--rc-inset);
          color: var(--rc-text);
          font-size: 13px;
          text-align: left;
          cursor: pointer;
          transition: border-color 0.14s ease, box-shadow 0.14s ease;
        }
        .rc-picker-trigger:hover { border-color: rgba(245,158,11,0.45); }
        .rc-picker.is-open .rc-picker-trigger { border-color: var(--rc-amber); box-shadow: 0 0 0 2px rgba(245,158,11,0.18); }
        .rc-picker-label { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 1px; }
        .rc-picker-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 600; }
        .rc-picker-sub { font-size: 10px; color: var(--rc-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .rc-picker-placeholder { color: var(--rc-muted); font-weight: 500; }
        .rc-picker-icons { display: inline-flex; align-items: center; gap: 4px; flex-shrink: 0; color: var(--rc-muted); }
        .rc-picker-clear { border: none; background: transparent; color: var(--rc-muted); cursor: pointer; font-size: 15px; line-height: 1; padding: 0 3px; }
        .rc-picker-clear:hover { color: var(--t-red); }
        .rc-picker-popover {
          display: none;
          position: absolute;
          top: calc(100% + 5px);
          left: 0;
          right: 0;
          z-index: 40;
          background: #101622;
          border: 1px solid rgba(245,158,11,0.42);
          border-radius: 11px;
          box-shadow: 0 18px 40px rgba(0,0,0,0.62);
          padding: 8px;
          flex-direction: column;
          gap: 6px;
        }
        .rc-picker.is-open .rc-picker-popover { display: flex; }
        .rc-picker-search {
          width: 100%;
          box-sizing: border-box;
          padding: 7px 10px;
          border-radius: 8px;
          border: 1px solid rgba(var(--rc-ink), 0.14);
          background: #090d14;
          color: var(--rc-text);
          font-size: 12px;
          outline: none;
        }
        .rc-picker-search:focus { border-color: var(--rc-amber); }
        .rc-picker-list { max-height: 220px; overflow-y: auto; display: flex; flex-direction: column; gap: 2px; }
        .rc-picker-opt {
          width: 100%;
          box-sizing: border-box;
          border: none;
          background: transparent;
          color: var(--rc-text);
          padding: 7px 9px;
          border-radius: 7px;
          text-align: left;
          cursor: pointer;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 8px;
        }
        .rc-picker-opt:hover { background: rgba(245,158,11,0.14); }
        .rc-picker-opt.is-selected { background: rgba(245,158,11,0.2); box-shadow: inset 0 0 0 1px rgba(245,158,11,0.45); }
        .rc-picker-opt-main { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 1px; }
        .rc-picker-opt-name { font-size: 12px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .rc-picker-opt-id { font-size: 10px; color: var(--rc-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .rc-picker-kind { font-size: 9px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.05em; padding: 2px 6px; border-radius: 999px; background: rgba(var(--rc-ink), 0.08); color: var(--t-slate); white-space: nowrap; }
        .verb-row { display: inline-flex; gap: 4px; margin-top: 5px; background: var(--rc-well); padding: 3px; border-radius: 8px; border: 1px solid rgba(var(--rc-ink), 0.08); width: fit-content; }
        .verb-btn { border: none; background: transparent; color: var(--rc-muted); font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 6px; cursor: pointer; }
        .verb-btn:hover { color: var(--rc-text); background: rgba(var(--rc-ink), 0.06); }
        .verb-btn.active { background: var(--rc-amber); color: #0b0e14; }
        /* Video & Cinema Differentiated Cards */
        .video-scope-card {
          background: var(--rc-well);
          border: 1px solid rgba(var(--rc-ink), 0.09);
          border-left: 3.5px solid var(--scope-color, var(--rc-amber));
          border-radius: 13px;
          padding: 15px 16px;
          display: flex;
          flex-direction: column;
          gap: 12px;
        }
        .video-scope-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
        .video-scope-title { display: inline-flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 800; color: var(--rc-text); }
        .video-scope-title svg { color: color-mix(in srgb, var(--scope-color, var(--rc-amber)) var(--cat-mix), #0f172a); }
        .scope-pill {
          font-size: 9px;
          font-weight: 800;
          letter-spacing: 0.08em;
          text-transform: uppercase;
          padding: 3px 9px;
          border-radius: 999px;
          color: color-mix(in srgb, var(--scope-color, var(--rc-amber)) var(--cat-mix), #0f172a);
          border: 1px solid var(--scope-color, var(--rc-amber));
          background: rgba(var(--rc-ink), 0.04);
        }
        :host(:not([data-theme="light"])) .scope-pill { color: color-mix(in srgb, var(--scope-color, var(--rc-amber)) 72%, #ffffff); }
      </style>
      <div class="hex-backdrop">
        <div class="hero">
          <div class="hero-inner">
            <div class="brand" id="brandHome">
              <button class="btn menu-btn" type="button" id="menuBtn" aria-label="Toggle menu">☰</button>
              <div class="medallion">${RUNE_MARK_SVG(32)}</div>
              <div class="brand-text">
                <h1>RuneCast</h1>
                <p class="brand-sub">Tactile NFC Media &amp; Forge Console</p>
              </div>
              <span class="version-pill" id="versionPill">Loading…</span>
            </div>
            <div class="actions">
              <button class="btn btn-sm" type="button" id="themeBtn" title="Cycle theme: Auto / Dark / Light">🌙 Auto</button>
              <button class="btn btn-sm" type="button" id="activityBtn">📋 Activity</button>
              <button class="btn" type="button" id="refreshBtn">↻ Refresh</button>
              <button class="btn" type="button" id="libraryBtn">✦ Library</button>
              <button class="btn" type="button" id="hubBtn">⚙ Hub Settings</button>
              <a class="btn btn-primary" id="flashBtn" title="Set up a new reader from your browser" href="https://bjscuba135.github.io/runecast/" target="_blank" rel="noopener noreferrer">+ Flash New Device</a>
            </div>
          </div>
        </div>
        <div id="reloadNotice" role="status"></div>
        <div class="activity-drawer" id="activityDrawer" style="display:none"></div>
        <div class="content" id="content"></div>
      </div>
      <div class="toast" id="toast"></div>
    `;

    this._bindCardTilt();
    this.shadowRoot.getElementById("brandHome").addEventListener("click", (ev) => {
      if (ev.target.closest("#menuBtn")) return;
      this._view = "overview";
      this._confirmRemoveId = null;
      this._renderBody();
    });
    this.shadowRoot.getElementById("themeBtn").addEventListener("click", () => {
      const order = ["auto", "dark", "light"];
      const next = order[(order.indexOf(this._themePref || "auto") + 1) % order.length];
      this._themePref = next;
      try {
        localStorage.setItem("runecast_theme_mode", next);
      } catch {}
      this._applyTheme();
    });
    this.shadowRoot.getElementById("activityBtn").addEventListener("click", async () => {
      this._showActivityDrawer = !this._showActivityDrawer;
      if (this._showActivityDrawer) {
        await this._loadActivityLog();
      } else {
        this._renderActivityDrawer();
      }
    });
    this.shadowRoot.getElementById("refreshBtn").addEventListener("click", () => {
      this._loadOverview();
      if (this._view === "library") this._loadLibrary(true);
    });
    this.shadowRoot.getElementById("libraryBtn").addEventListener("click", () => {
      this._view = "library";
      this._confirmRemoveId = null;
      this._loadLibrary(false);
      this._renderBody();
    });
    this.shadowRoot.getElementById("hubBtn").addEventListener("click", () => {
      this._view = this._view === "hub" ? "overview" : "hub";
      this._confirmRemoveId = null;
      this._renderBody();
    });
    this.shadowRoot.getElementById("menuBtn").addEventListener("click", () => {
      this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true }));
    });
    this.shadowRoot.querySelector(".menu-btn").style.display = this._narrow
      ? "inline-flex"
      : "none";
  }

  // One listener for every card, so it keeps working when the panel redraws
  _bindCardTilt() {
    let current = null;
    const settle = () => {
      current?.classList.remove("is-tilting");
      current = null;
    };
    this.shadowRoot.addEventListener("pointermove", (ev) => {
      if (ev.pointerType === "touch") return;
      const card = ev.target.closest?.(".tilt-card") || null;
      if (card !== current) settle();
      if (!card) return;
      current = card;
      // offsetWidth ignores the tilt itself, which would otherwise make it jitter
      const box = card.getBoundingClientRect();
      const px = Math.min(1, Math.max(0, (ev.clientX - (box.left + box.width / 2)) / card.offsetWidth + 0.5));
      const py = Math.min(1, Math.max(0, (ev.clientY - (box.top + box.height / 2)) / card.offsetHeight + 0.5));
      card.style.setProperty("--ry", `${((px - 0.5) * 24).toFixed(1)}deg`);
      card.style.setProperty("--rx", `${((0.5 - py) * 18).toFixed(1)}deg`);
      card.style.setProperty("--mx", `${(px * 100).toFixed(0)}%`);
      card.style.setProperty("--my", `${(py * 100).toFixed(0)}%`);
      card.classList.add("is-tilting");
    });
    this.shadowRoot.addEventListener("pointerleave", settle, true);
    this.addEventListener("pointerleave", settle);
  }

  _defaultStyleForCategory(category) {
    const cat = String(category || "music").toLowerCase();
    const fallback = DEFAULT_CATEGORY_STYLES[cat] || DEFAULT_CATEGORY_STYLES.music;
    const saved = this._libraryDefaultStyles?.[cat];
    const src = saved && typeof saved === "object" ? saved : fallback;
    const layout = ["obsidian", "poster", "cinema", "light"].includes(src.layout) ? src.layout : fallback.layout;
    const defaultText = layout !== "cinema";
    return {
      layout,
      fit: ["auto", "contain", "cover"].includes(src.fit) ? src.fit : "auto",
      accent: /^#[0-9A-Fa-f]{6}$/.test(String(src.accent || "")) ? String(src.accent).toUpperCase() : "",
      zoom: Number(src.zoom || 1.0),
      offset_x: Number(src.offset_x || 0),
      offset_y: Number(src.offset_y || 0),
      show_title: src.show_title !== undefined ? Boolean(src.show_title) : defaultText,
      show_subtitle: src.show_subtitle !== undefined ? Boolean(src.show_subtitle) : defaultText,
    };
  }

  _defaultStyleForActionType(actionType) {
    return this._defaultStyleForCategory(libraryCategoryForType(actionType));
  }

  _initDefaultStylesDraft() {
    const draft = {};
    for (const meta of STYLE_CATEGORY_META) {
      draft[meta.id] = { ...this._defaultStyleForCategory(meta.id) };
    }
    this._defaultStylesDraft = draft;
  }

  _newStudioDraft(prefill = {}) {
    const actionType = prefill.action_type || "album";
    const baseStyle =
      !prefill.id && !prefill.card_style
        ? this._defaultStyleForActionType(actionType)
        : prefill.card_style || this._defaultStyleForActionType(actionType);
    const layout = ["obsidian", "poster", "cinema", "light"].includes(baseStyle.layout)
      ? baseStyle.layout
      : "obsidian";
    const defaultText = layout !== "cinema";
    return {
      id: prefill.id || "",
      title: prefill.title || prefill.media || "",
      subtitle: prefill.subtitle || "",
      action_type: actionType,
      media: prefill.media || "",
      volume: Number(prefill.volume || 0),
      sleep_minutes: Number(prefill.sleep_minutes || 0),
      speaker_override: prefill.speaker_override || "",
      by: prefill.by || "",
      year: Number(prefill.year || 0),
      media_id: prefill.media_id || "",
      link: prefill.link || "",
      details_key: detailsKey({ action_type: actionType, media: prefill.media }),
      uid: normalizeUidClient(prefill.uid || ""),
      artwork_url: prefill.artwork_url || "",
      favorite: Boolean(prefill.favorite),
      tags: Array.isArray(prefill.tags)
        ? prefill.tags.join(", ")
        : String(prefill.tags || ""),
      burned_at: prefill.burned_at || "",
      printed_at: prefill.printed_at || "",
      last_seen_at: prefill.last_seen_at || "",
      last_seen_room: prefill.last_seen_room || "",
      card_style: {
        layout,
        fit: ["auto", "contain", "cover"].includes(baseStyle.fit) ? baseStyle.fit : "auto",
        accent: /^#[0-9A-Fa-f]{6}$/.test(String(baseStyle.accent || "")) ? String(baseStyle.accent).toUpperCase() : "",
        zoom: Number(baseStyle.zoom || 1.0),
        offset_x: Number(baseStyle.offset_x || 0),
        offset_y: Number(baseStyle.offset_y || 0),
        show_title: baseStyle.show_title !== undefined ? Boolean(baseStyle.show_title) : defaultText,
        show_subtitle: baseStyle.show_subtitle !== undefined ? Boolean(baseStyle.show_subtitle) : defaultText,
      },
    };
  }

  // Ask for the version again after Home Assistant restarts, as an update needs a restart.
  // RuneCast can take a while to start, so keep trying for a few minutes.
  async _checkVersion(tries = 20) {
    clearTimeout(this._versionTimer);
    try {
      const resp = await this._hass.callWS({ type: "runecast/overview" });
      this._showReloadNotice(resp?.version);
    } catch {
      if (tries > 1 && this.isConnected) {
        this._versionTimer = setTimeout(() => this._checkVersion(tries - 1), 10000);
      }
    }
  }

  _showReloadNotice(version) {
    const box = this.shadowRoot?.getElementById("reloadNotice");
    if (!box) return;
    if (!version || !LOADED_VERSION || version === LOADED_VERSION) {
      box.innerHTML = "";
      return;
    }
    const key = `runecast_reloaded_${version}`;
    let tried = false;
    try {
      tried = Boolean(sessionStorage.getItem(key));
    } catch {}
    box.innerHTML = `
      <div class="overwrite-guard reload-notice">
        <span style="flex:1;min-width:220px"><strong>RuneCast was updated to v${escapeHtml(version)}.</strong> ${
          tried
            ? "This page is still the old version. Press Ctrl+F5 (Cmd+Shift+R on a Mac). In the phone app, clear its cache."
            : "This page is still the old version. Reload it to finish the update. Anything you haven&rsquo;t saved here will be lost."
        }</span>
        <button type="button" class="btn btn-primary btn-sm" id="reloadPageBtn">↻ Reload</button>
      </div>`;
    box.querySelector("#reloadPageBtn").addEventListener("click", () => {
      try {
        sessionStorage.setItem(key, "1");
      } catch {}
      window.location.reload();
    });
  }

  connectedCallback() {
    this._subscribeLibrary();
  }

  disconnectedCallback() {
    this._libraryUnsub?.then((unsub) => unsub?.());
    this._libraryUnsub = null;
    this._cardsUnsub?.then((unsub) => unsub?.());
    this._cardsUnsub = null;
    this._conn?.removeEventListener?.("ready", this._onReconnect);
    this._conn = null;
    clearTimeout(this._versionTimer);
  }

  // The server tells us when a RuneForge has verified a card, so "Burned" shows at once
  _subscribeLibrary() {
    const conn = this._hass?.connection;
    if (this._libraryUnsub || !this.isConnected || !conn?.subscribeMessage) return;
    this._conn = conn;
    this._onReconnect = () => this._checkVersion();
    conn.addEventListener?.("ready", this._onReconnect);
    this._libraryUnsub = conn
      .subscribeMessage(() => this._refreshLibrary(), { type: "runecast/subscribe_library" })
      .catch(() => null);
    this._cardsUnsub = conn
      .subscribeMessage(
        (msg) => {
          this._liveCards = msg?.cards || {};
          // Redraw if this changes anything on screen
          this.hass = this._hass;
        },
        { type: "runecast/subscribe_cards" }
      )
      .catch(() => null);
  }

  async _refreshLibrary() {
    try {
      const resp = await this._hass.callWS({ type: "runecast/library_list" });
      this._library = Array.isArray(resp?.items) ? resp.items : [];
      this._libraryLoaded = true;
    } catch {
      return;
    }
    if (this._showActivityDrawer) this._loadActivityLog();
    // Don't redraw over a form someone may be typing in
    if (this._view === "library" || this._view === "shard_detail") this._renderBody();
  }

  async _loadLibrary(force = false) {
    if (!this._hass) return;
    if (this._libraryLoaded && !force) return;
    this._libraryLoading = true;
    if (this._view === "library") this._renderBody();
    try {
      const resp = await this._hass.callWS({ type: "runecast/library_list" });
      this._library = Array.isArray(resp?.items) ? resp.items : [];
      if (resp?.default_styles && typeof resp.default_styles === "object") {
        this._libraryDefaultStyles = resp.default_styles;
      }
      this._libraryLoaded = true;
      if (this._data) this._data.library_count = this._library.length;
    } catch (err) {
      this._showToast(`Error loading library: ${err?.message || "Failed"}`, true);
    } finally {
      this._libraryLoading = false;
      if (
        this._view === "library" ||
        this._view === "shard_detail" ||
        this._view === "overview" ||
        (this._view === "device" && (this._deviceTab === "forge" || this._deviceTab === "now_playing"))
      ) {
        this._renderBody();
      }
    }
  }

  _sceneIconFor(entityId) {
    const eid = String(entityId || "").trim();
    if (!eid) return "";
    const known = [...(this._data?.scenes || []), ...(this._data?.scripts || [])];
    const fromOverview = known.find((s) => s.entity_id === eid)?.icon;
    if (fromOverview) return String(fromOverview);
    return String(this._hass?.states?.[eid]?.attributes?.icon || "");
  }

  _resolveMdiPath(iconName) {
    const name = String(iconName || "").trim();
    if (!name || !name.includes(":")) return Promise.resolve("");
    if (this._mdiPathCache.has(name)) {
      return Promise.resolve(this._mdiPathCache.get(name));
    }
    return new Promise((resolve) => {
      try {
        const el = document.createElement("ha-icon");
        el.setAttribute("icon", name);
        el.style.cssText = "position:fixed;width:0;height:0;opacity:0;pointer-events:none;left:-9999px";
        this.shadowRoot.appendChild(el);
        let attempts = 0;
        const poll = () => {
          const path = el.shadowRoot?.querySelector("svg path")?.getAttribute("d") || "";
          if (path) {
            this._mdiPathCache.set(name, path);
            el.remove();
            resolve(path);
            return;
          }
          attempts += 1;
          if (attempts >= 12) {
            this._mdiPathCache.set(name, "");
            el.remove();
            resolve("");
            return;
          }
          setTimeout(poll, 45);
        };
        poll();
      } catch {
        resolve("");
      }
    });
  }

  _findLibraryItemForLiveShard(shard) {
    if (!shard || !this._library?.length) return null;
    if (shard.cardPresent && shard.live) {
      return this._library.find((it) => it.id === shard.libraryId) || null;
    }
    if (shard.cardUid) {
      const norm = normalizeUidClient(shard.cardUid);
      const byUid = this._library.find((it) => normalizeUidClient(it.uid) === norm);
      if (byUid) return byUid;
    }
    if (shard.type && shard.media) {
      const targetMedia = String(shard.media).trim().toLowerCase();
      const targetType = String(shard.type).trim().toLowerCase();
      const byMatch = this._library.find(
        (it) =>
          String(it.action_type || "").toLowerCase() === targetType &&
          String(it.media || "").trim().toLowerCase() === targetMedia
      );
      if (byMatch) return byMatch;
    }
    return null;
  }

  _cardItemForLiveShard(shard) {
    if (!shard || !shard.cardPresent || shard.isBlankCard || !shard.hasShardData) return null;
    const libItem = this._findLibraryItemForLiveShard(shard);
    if (libItem) return libItem;
    const type = shard.type || "album";
    const catId = libraryCategoryForType(type);
    const defStyle = this._defaultStyleForCategory(catId);
    return {
      action_type: type,
      media: shard.media || shard.raw || "",
      title: shard.media || shard.raw || "RuneShard",
      subtitle: shard.meta?.label || "",
      artwork_url: "",
      card_style: { ...defStyle, show_title: true },
    };
  }

  _downscaleImageDataUrl(dataUrl, maxDim = 640) {
    return new Promise((resolve) => {
      const img = new Image();
      img.crossOrigin = "anonymous";
      img.onload = () => {
        try {
          const scale = Math.min(1, maxDim / Math.max(img.width || 1, img.height || 1));
          const cw = Math.max(1, Math.round((img.width || maxDim) * scale));
          const ch = Math.max(1, Math.round((img.height || maxDim) * scale));
          const canvas = document.createElement("canvas");
          canvas.width = cw;
          canvas.height = ch;
          const ctx = canvas.getContext("2d");
          ctx.drawImage(img, 0, 0, cw, ch);
          resolve(canvas.toDataURL("image/jpeg", 0.86));
        } catch {
          resolve(dataUrl);
        }
      };
      img.onerror = () => resolve(dataUrl);
      img.src = dataUrl;
    });
  }

  _loadImageCached(url) {
    if (!url) return Promise.resolve(null);
    const cached = this._studioImageCache.get(url);
    if (cached) return Promise.resolve(cached);
    return new Promise((resolve) => {
      const img = new Image();
      img.crossOrigin = "anonymous";
      img.onload = () => {
        this._studioImageCache.set(url, img);
        resolve(img);
      };
      img.onerror = () => resolve(null);
      img.src = url;
    });
  }

  async _redrawStudioCanvas() {
    const canvas = this.shadowRoot?.getElementById("studioCanvas");
    if (!canvas || !this._studioDraft) return;
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const imgEl = await this._loadImageCached(this._studioDraft.artwork_url);
    const sceneIconName =
      usesHaIcon(this._studioDraft.action_type) ? this._sceneIconFor(this._studioDraft.media) : "";
    const sceneIconPath = sceneIconName ? await this._resolveMdiPath(sceneIconName) : "";
    // Guard against stale async completion after view change
    const stillCanvas = this.shadowRoot?.getElementById("studioCanvas");
    if (!stillCanvas || !this._studioDraft) return;
    drawCr80CardToCanvas(
      stillCanvas.getContext("2d"),
      0,
      0,
      CR80_WIDTH,
      CR80_HEIGHT,
      this._studioDraft,
      imgEl,
      sceneIconPath
    );
  }

  _redrawLibraryCanvases() {
    const canvases = this.shadowRoot?.querySelectorAll("canvas[data-lib-canvas-id]");
    if (!canvases || !canvases.length) return;
    const byId = new Map((this._library || []).map((it) => [it.id, it]));
    canvases.forEach((canvas) => {
      const item = byId.get(canvas.dataset.libCanvasId);
      if (!item) return;
      const ctx = canvas.getContext("2d");
      const cached = item.artwork_url ? this._studioImageCache.get(item.artwork_url) || null : null;
      const iconName = usesHaIcon(item.action_type) ? this._sceneIconFor(item.media) : "";
      const cachedIcon = iconName ? this._mdiPathCache.get(iconName) || "" : "";
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      drawCr80CardToCanvas(ctx, 0, 0, canvas.width, canvas.height, item, cached, cachedIcon);
      if ((item.artwork_url && !cached) || (iconName && !this._mdiPathCache.has(iconName))) {
        Promise.all([
          item.artwork_url ? this._loadImageCached(item.artwork_url) : Promise.resolve(cached),
          iconName ? this._resolveMdiPath(iconName) : Promise.resolve(cachedIcon),
        ]).then(([imgEl, iconPath]) => {
          if (!canvas.isConnected) return;
          const nextCtx = canvas.getContext("2d");
          nextCtx.clearRect(0, 0, canvas.width, canvas.height);
          drawCr80CardToCanvas(nextCtx, 0, 0, canvas.width, canvas.height, item, imgEl, iconPath);
        });
      }
    });
  }

  _redrawOverviewShardCanvases() {
    const canvases = this.shadowRoot?.querySelectorAll("canvas[data-tile-shard-dev]");
    if (!canvases || !canvases.length) return;
    canvases.forEach((canvas) => {
      const item = this._overviewShardItems?.get(canvas.dataset.tileShardDev);
      if (!item) return;
      const ctx = canvas.getContext("2d");
      const cached = item.artwork_url ? this._studioImageCache.get(item.artwork_url) || null : null;
      const iconName = usesHaIcon(item.action_type) ? this._sceneIconFor(item.media) : "";
      const cachedIcon = iconName ? this._mdiPathCache.get(iconName) || "" : "";
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      drawCr80CardToCanvas(ctx, 0, 0, canvas.width, canvas.height, item, cached, cachedIcon);
      if ((item.artwork_url && !cached) || (iconName && !this._mdiPathCache.has(iconName))) {
        Promise.all([
          item.artwork_url ? this._loadImageCached(item.artwork_url) : Promise.resolve(cached),
          iconName ? this._resolveMdiPath(iconName) : Promise.resolve(cachedIcon),
        ]).then(([imgEl, iconPath]) => {
          if (!canvas.isConnected) return;
          const nextCtx = canvas.getContext("2d");
          nextCtx.clearRect(0, 0, canvas.width, canvas.height);
          drawCr80CardToCanvas(nextCtx, 0, 0, canvas.width, canvas.height, item, imgEl, iconPath);
        });
      }
    });
  }

  async _exportSingleCr80Png(item) {
    const canvas = document.createElement("canvas");
    canvas.width = CR80_WIDTH;
    canvas.height = CR80_HEIGHT;
    const imgEl = await this._loadImageCached(item?.artwork_url);
    const iconName = usesHaIcon(item?.action_type) ? this._sceneIconFor(item?.media) : "";
    const sceneIconPath = iconName ? await this._resolveMdiPath(iconName) : "";
    drawCr80CardToCanvas(canvas.getContext("2d"), 0, 0, CR80_WIDTH, CR80_HEIGHT, item, imgEl, sceneIconPath);
    const slug = String(item?.title || item?.media || "runeshard")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-|-$/g, "") || "runeshard";
    const link = document.createElement("a");
    link.download = `runeshard-${slug}-cr80.png`;
    link.href = canvas.toDataURL("image/png");
    link.click();
    this._showToast("Downloaded 300 DPI CR80 card PNG");
  }

  async _exportA4SheetPng(items, options = {}) {
    const sheet = options.sheet === "backs" ? "backs" : "fronts";
    const sizing = ["bleed", "inset", "exact"].includes(options.sizing)
      ? options.sizing
      : this._printSizingMode || "bleed";
    const cropMarks =
      options.cropMarks !== undefined ? Boolean(options.cropMarks) : this._printCropMarks !== false;

    const batch =
      sheet === "backs" ? Array.from({ length: 9 }, () => ({ _back: true })) : (items || []).slice(0, 9);
    if (!batch.length) {
      this._showToast("Add or select at least one RuneShard to print", true);
      return;
    }

    const isInset = sizing === "inset";
    const bleedPx = sizing === "bleed" ? 18 : 0; // ~1.5 mm @ 300 DPI
    const cardW = isInset ? 614 : CR80_WIDTH; // inset = ~52.0 mm (-1 mm per edge)
    const cardH = isInset ? 987 : CR80_HEIGHT; // inset = ~83.6 mm (-1 mm per edge)

    const canvas = document.createElement("canvas");
    canvas.width = A4_WIDTH;
    canvas.height = A4_HEIGHT;
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#FFFFFF";
    ctx.fillRect(0, 0, A4_WIDTH, A4_HEIGHT);

    const cols = 3;
    const rows = 3;
    const gapX = bleedPx > 0 ? 114 : 96;
    const gapY = bleedPx > 0 ? 114 : 96;
    const gridW = cols * cardW + (cols - 1) * gapX;
    const gridH = rows * cardH + (rows - 1) * gapY;
    const startX = Math.round((A4_WIDTH - gridW) / 2);
    const startY = Math.round((A4_HEIGHT - gridH) / 2);

    const sizingLabel =
      sizing === "bleed"
        ? "Exact + 1.5 mm Bleed"
        : sizing === "inset"
        ? "Anti-Peel Inset (52 × 83.6 mm)"
        : "Exact CR80 (54 × 85.6 mm)";
    const sheetLabel = sheet === "backs" ? "#S8 Unified Backs (9/9)" : `Fronts (${batch.length}/9)`;

    ctx.fillStyle = "#475569";
    ctx.font = "600 22px Inter, Roboto, system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(
      `RuneCast A4 ${sheetLabel} — ${sizingLabel} — Print at 100% Scale (300 DPI)`,
      A4_WIDTH / 2,
      Math.max(46, Math.round((startY - bleedPx) / 2))
    );
    ctx.textAlign = "left";

    for (let i = 0; i < batch.length; i += 1) {
      const col = i % cols;
      const row = Math.floor(i / cols);
      const cx = startX + col * (cardW + gapX);
      const cy = startY + row * (cardH + gapY);

      if (sheet === "backs") {
        if (bleedPx > 0) {
          ctx.fillStyle = "#16181D";
          ctx.fillRect(cx - bleedPx, cy - bleedPx, cardW + bleedPx * 2, cardH + bleedPx * 2);
        }
        drawCr80BackToCanvas(ctx, cx, cy, cardW, cardH);
      } else {
        const it = batch[i];
        const meta = CATEGORY_META[it?.action_type] || { color: "#F59E0B" };
        const style = it?.card_style || {};
        const accent = /^#[0-9A-Fa-f]{6}$/.test(String(style.accent || ""))
          ? style.accent.toUpperCase()
          : meta.color;
        if (bleedPx > 0) {
          ctx.fillStyle = accent;
          ctx.fillRect(cx - bleedPx, cy - bleedPx, cardW + bleedPx * 2, cardH + bleedPx * 2);
        }
        const imgEl = await this._loadImageCached(it?.artwork_url);
        const iconName = usesHaIcon(it?.action_type) ? this._sceneIconFor(it?.media) : "";
        const sceneIconPath = iconName ? await this._resolveMdiPath(iconName) : "";
        drawCr80CardToCanvas(ctx, cx, cy, cardW, cardH, it, imgEl, sceneIconPath);
      }

      if (cropMarks) {
        ctx.strokeStyle = "#334155";
        ctx.lineWidth = 2;
        const m = 26;
        const o = bleedPx + 10;
        ctx.beginPath();
        ctx.moveTo(cx - o - m, cy); ctx.lineTo(cx - o, cy);
        ctx.moveTo(cx, cy - o - m); ctx.lineTo(cx, cy - o);
        ctx.moveTo(cx + cardW + o, cy); ctx.lineTo(cx + cardW + o + m, cy);
        ctx.moveTo(cx + cardW, cy - o - m); ctx.lineTo(cx + cardW, cy - o);
        ctx.moveTo(cx - o - m, cy + cardH); ctx.lineTo(cx - o, cy + cardH);
        ctx.moveTo(cx, cy + cardH + o); ctx.lineTo(cx, cy + cardH + o + m);
        ctx.moveTo(cx + cardW + o, cy + cardH); ctx.lineTo(cx + cardW + o + m, cy + cardH);
        ctx.moveTo(cx + cardW, cy + cardH + o); ctx.lineTo(cx + cardW, cy + cardH + o + m);
        ctx.stroke();
      }
    }

    const link = document.createElement("a");
    link.download =
      sheet === "backs"
        ? `runecast-a4-backs-s8-${sizing}.png`
        : `runecast-a4-fronts-${sizing}-${batch.length}-cards.png`;
    link.href = canvas.toDataURL("image/png");
    link.click();
    this._showToast(
      sheet === "backs"
        ? `Downloaded #S8 Backs sheet (${sizingLabel})`
        : `Downloaded Fronts sheet (${batch.length}/9 · ${sizingLabel})`
    );
  }

  _formatRelativeTime(isoStr) {
    const raw = String(isoStr || "").trim();
    if (!raw) return "";
    const ts = Date.parse(raw);
    if (!ts || Number.isNaN(ts)) return raw;
    const diffSec = Math.max(0, Math.round((Date.now() - ts) / 1000));
    if (diffSec < 45) return "Just now";
    if (diffSec < 3600) return `${Math.round(diffSec / 60)}m ago`;
    if (diffSec < 86400) return `${Math.round(diffSec / 3600)}h ago`;
    const days = Math.round(diffSec / 86400);
    if (days === 1) return "Yesterday";
    if (days < 14) return `${days}d ago`;
    return new Date(ts).toLocaleDateString();
  }

  _allLibraryTags() {
    const seen = new Map();
    for (const it of this._library || []) {
      const tags = Array.isArray(it.tags) ? it.tags : [];
      for (const t of tags) {
        const clean = String(t || "").trim();
        if (!clean) continue;
        const low = clean.toLowerCase();
        if (!seen.has(low)) seen.set(low, clean);
      }
    }
    return Array.from(seen.values()).sort((a, b) => a.localeCompare(b));
  }

  async _loadActivityLog() {
    if (!this._hass) return;
    this._activityLoading = true;
    this._renderActivityDrawer();
    try {
      const resp = await this._hass.callWS({ type: "runecast/activity_log" });
      this._activityEntries = Array.isArray(resp?.entries) ? resp.entries : [];
    } catch (err) {
      this._showToast(`Error loading activity: ${err?.message || "Failed"}`, true);
    } finally {
      this._activityLoading = false;
      this._renderActivityDrawer();
    }
  }

  _renderActivityDrawer() {
    const host = this.shadowRoot?.getElementById("activityDrawer");
    const btn = this.shadowRoot?.getElementById("activityBtn");
    if (btn) btn.classList.toggle("is-active", this._showActivityDrawer);
    if (!host) return;
    if (!this._showActivityDrawer) {
      host.style.display = "none";
      host.innerHTML = "";
      return;
    }
    host.style.display = "block";
    const entries = this._activityEntries || [];
    const rooms = Array.from(new Set(entries.map((e) => e.room).filter(Boolean)));
    const rf = this._activityRoomFilter || "all";
    const filtered = rf === "all" ? entries : entries.filter((e) => e.room === rf);

    const statusMeta = (st) => {
      if (st === "played") return { label: "Played", cls: "chip-playing" };
      if (st === "dry_run") return { label: "Dry Run", cls: "chip-test" };
      if (st === "blocked") return { label: "Blocked", cls: "chip-paused" };
      if (st === "failed") return { label: "Didn't Play", cls: "chip-paused" };
      if (st === "cancelled") return { label: "Cancelled", cls: "chip-blank" };
      if (st === "unmapped") return { label: "Unmapped", cls: "chip-blank" };
      if (st === "refused") return { label: "Can't Play", cls: "chip-blocked" };
      if (st === "burn_failed") return { label: "Forging Failed", cls: "chip-paused" };
      if (st === "burned") return { label: "Forged", cls: "chip-shard" };
      return { label: st || "Scan", cls: "chip-ready" };
    };

    const rowsHtml = this._activityLoading
      ? `<span class="hint">Loading recent scans…</span>`
      : filtered.length
      ? `
        <div class="activity-list">
          ${filtered
            .map((e) => {
              const sm = statusMeta(e.status);
              const ic = e.action_type ? iconForShard(e.action_type, e.media) : MONOLINE_ICONS.controls;
              const metaParts = [
                this._formatRelativeTime(e.timestamp),
                e.room || e.device_name || "",
                e.uid || "",
                e.tag_type || "",
              ].filter(Boolean);
              return `
                <div class="activity-row">
                  <div class="activity-icon">${ic}</div>
                  <div class="activity-meta">
                    <span class="activity-title">${escapeHtml(e.title || e.media || "Shard Scan")}</span>
                    <span class="activity-sub">${escapeHtml(metaParts.join(" · "))}</span>
                    ${e.detail ? `<span class="activity-sub">${escapeHtml(e.detail)}</span>` : ""}
                  </div>
                  <span class="chip ${sm.cls}">${escapeHtml(sm.label)}</span>
                </div>
              `;
            })
            .join("")}
        </div>
      `
      : `<span class="hint">No scan activity recorded yet.</span>`;

    host.innerHTML = `
      <div class="card" style="gap:12px;padding:16px 20px">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap">
          <div>
            <h3 class="settings-heading">Household Scan Activity Log</h3>
            <span class="hint">Persisted last 30 scans and forged shards across restarts</span>
          </div>
          <div class="btn-row">
            <button type="button" class="btn btn-sm" id="actRefreshBtn">↻</button>
            <button type="button" class="btn btn-sm btn-danger" id="actClearBtn">Clear Log</button>
            <button type="button" class="btn btn-sm" id="actCloseBtn">Close</button>
          </div>
        </div>
        ${
          rooms.length > 1
            ? `
          <div class="lib-pills">
            <button type="button" class="subtab-btn${rf === "all" ? " active" : ""}" data-act-room="all">All Rooms</button>
            ${rooms.map((rm) => `<button type="button" class="subtab-btn${rf === rm ? " active" : ""}" data-act-room="${escapeHtml(rm)}">${escapeHtml(rm)}</button>`).join("")}
          </div>
        `
            : ""
        }
        ${rowsHtml}
      </div>
    `;

    host.querySelector("#actCloseBtn")?.addEventListener("click", () => {
      this._showActivityDrawer = false;
      this._renderActivityDrawer();
    });
    host.querySelector("#actRefreshBtn")?.addEventListener("click", () => this._loadActivityLog());
    host.querySelector("#actClearBtn")?.addEventListener("click", async () => {
      try {
        await this._hass.callWS({ type: "runecast/activity_clear" });
        this._activityEntries = [];
        this._renderActivityDrawer();
        this._showToast("Cleared scan activity log");
      } catch (err) {
        this._showToast(`Error: ${err?.message || "Failed"}`, true);
      }
    });
    host.querySelectorAll("[data-act-room]").forEach((b) => {
      b.addEventListener("click", () => {
        this._activityRoomFilter = b.dataset.actRoom || "all";
        this._renderActivityDrawer();
      });
    });
  }

  _filteredLibraryItems() {
    const q = String(this._libraryQuery || "").trim().toLowerCase();
    const cat = this._libraryCategory || "all";
    const wf = this._libraryWorkflowFilter || "all";
    const tagF = String(this._libraryTagFilter || "").trim().toLowerCase();
    return (this._library || []).filter((it) => {
      if (cat !== "all" && libraryCategoryForType(it.action_type) !== cat) return false;
      if (wf === "favorites" && !it.favorite) return false;
      if (wf === "unburned" && it.burned_at) return false;
      if (wf === "unprinted" && it.printed_at) return false;
      if (tagF) {
        const hasTag = (Array.isArray(it.tags) ? it.tags : []).some((t) => String(t).toLowerCase() === tagF);
        if (!hasTag) return false;
      }
      if (q) {
        const tagsStr = Array.isArray(it.tags) ? it.tags.join(" ") : "";
        const hay = `${it.title || ""} ${it.subtitle || ""} ${it.media || ""} ${it.uid || ""} ${it.action_type || ""} ${tagsStr}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }

  _defaultForgeDevice(preferredId = "") {
    const forges = this._data?.groups?.runeforges || [];
    if (preferredId) {
      const exact = this._findDevice(preferredId);
      if (exact?.has_writer) return exact;
    }
    return forges[0] || this._allDevices().find((d) => d.has_writer) || null;
  }

  _forgeAltarState(dev) {
    const shard = this._liveShardForDevice(dev);
    if (!shard?.cardPresent) {
      return { status: "empty", shard, title: "", uid: "", tagLabel: "", tagTone: "neutral", tagHint: "" };
    }
    if (shard.isBlankCard || (!shard.hasShardData && !shard.refusal)) {
      return {
        status: "blank",
        shard,
        title: "Blank Shard",
        uid: shard.cardUid || "",
        tagLabel: shard.tagTypeLabel || "",
        tagTone: shard.tagTypeTone || "neutral",
        tagHint: shard.tagTypeHint || "",
      };
    }
    return {
      status: "populated",
      shard,
      title: shard.refusal ? "This shard" : shard.title || shard.media || shard.meta?.label || "RuneShard",
      refusal: shard.refusal || "",
      uid: shard.cardUid || "",
      tagLabel: shard.tagTypeLabel || "",
      tagTone: shard.tagTypeTone || "neutral",
      tagHint: shard.tagTypeHint || "",
    };
  }

  _renderAltarStatusBox(dev, altar) {
    const chipHtml = altar.tagLabel
      ? `<span class="tag-chip ${escapeHtml(altar.tagTone)}" title="${escapeHtml(altar.tagHint)}">${escapeHtml(altar.tagLabel)}</span>`
      : "";
    if (isLinkOnly(altar.shard) && !altar.refusal) {
      const linked = altar.status === "populated";
      return `
        <div class="altar-box is-populated" data-altar-status-box>
          <div style="display:flex;align-items:center;gap:9px;flex-wrap:wrap;min-width:0">
            <span class="altar-badge">⚠ Link-Only Shard</span>
            <span>${
              linked
                ? `Linked to <strong>${escapeHtml(altar.title)}</strong>.`
                : "Not linked yet. Pick a saved shard below and click <strong>Link</strong>."
            } ${escapeHtml(MIFARE_WARNING)}</span>
            ${chipHtml}
            ${linked ? `<button type="button" class="btn btn-sm" data-unlink-uid="${escapeHtml(altar.uid)}">Unlink Shard</button>` : ""}
          </div>
        </div>
      `;
    }
    if (altar.status === "blank") {
      return `
        <div class="altar-box is-blank" data-altar-status-box>
          <div style="display:flex;align-items:center;gap:9px;flex-wrap:wrap;min-width:0">
            <span class="altar-badge">Blank Shard Seated &amp; Ready</span>
            <span>Seated on <strong>${escapeHtml(dev.name)}</strong>${altar.uid ? ` (${escapeHtml(altar.uid)})` : ""} — pick a saved shard below and click <strong>✦ Forge</strong> to write immediately in place.</span>
            ${chipHtml}
          </div>
        </div>
      `;
    }
    if (altar.status === "populated") {
      return `
        <div class="altar-box is-populated" data-altar-status-box>
          <div style="display:flex;align-items:center;gap:9px;flex-wrap:wrap;min-width:0">
            <span class="altar-badge">Shard Seated On Altar</span>
            <span>${
              altar.refusal
                ? `${escapeHtml(altar.refusal)}${isLinkOnly(altar.shard) ? "" : " It won&rsquo;t play until then."}`
                : `<strong>${escapeHtml(altar.title)}</strong> is seated on <strong>${escapeHtml(dev.name)}</strong> — forge to overwrite in place (you&rsquo;ll be asked to confirm), or lift it off.`
            }</span>
            ${chipHtml}
          </div>
        </div>
      `;
    }
    return `
      <div class="altar-box is-empty" data-altar-status-box>
        <div style="display:flex;align-items:center;gap:9px;flex-wrap:wrap;min-width:0">
          <span class="altar-badge">Altar Empty</span>
          <span class="hint" style="font-size:12px">Seat a blank shard in <strong>${escapeHtml(dev.name)}</strong> first (writes immediately), or click <strong>✦ Forge</strong> below and insert when prompted.</span>
        </div>
      </div>
    `;
  }

  _renderWriterStatusBox(dev, altar) {
    const info = this._writerStatusInfo(dev);
    const hasRetry =
      info.phase === "error" &&
      this._lastBurnTarget &&
      this._lastBurnTarget.deviceId === dev.device_id &&
      this._lastBurnTarget.item;

    const btns = [];
    if (info.isActive && dev.cancel_write_entity) {
      btns.push(
        `<button type="button" class="btn btn-sm" data-press-button="${escapeHtml(dev.cancel_write_entity)}">Cancel</button>`
      );
    }
    if (hasRetry) {
      btns.push(
        `<button type="button" class="btn btn-primary btn-sm" id="retryLastBurnBtn">↻ Forge Again</button>`
      );
    }
    if (!info.isActive && dev.erase_card_entity && !isLinkOnly(altar?.shard)) {
      btns.push(
        `<button type="button" class="btn btn-sm" data-press-button="${escapeHtml(dev.erase_card_entity)}">Erase Shard</button>`
      );
    }
    const uidText = altar?.uid ? altar.uid : "";
    const steps = [
      {
        num: 1,
        label: "Detect Shard",
        idleSub: "Waiting for shard…",
        doneSub: uidText ? `Seated · ${uidText}` : "Shard found",
        activeSub: info.phase === "preparing" ? "Preparing…" : "Insert fully…",
      },
      {
        num: 2,
        label: "Hold Steady",
        idleSub: "Settle in slot",
        doneSub: "Seated still",
        activeSub: "Settling…",
      },
      {
        num: 3,
        label: info.isErase ? "Erase NDEF" : "Write NDEF",
        idleSub: info.isErase ? "Clear payload" : "Fast page write",
        doneSub: info.isErase ? "Erased" : "Written",
        activeSub: info.isErase ? "Erasing…" : "Writing pages…",
      },
      {
        num: 4,
        label: "Verify",
        idleSub: "Read-back check",
        doneSub: "Verified ✓",
        activeSub: "Checking…",
      },
    ];

    const stepHtml =
      info.phase !== "idle"
        ? `
          <div class="forge-stepper" role="list" aria-label="Shard write progress">
            ${steps
              .map((s) => {
                let stateCls = "";
                let dotHtml = String(s.num);
                let sub = s.idleSub;
                if (info.phase === "done") {
                  stateCls = "is-done";
                  dotHtml = "✓";
                  sub = s.doneSub;
                } else if (info.phase === "error") {
                  if (s.num < info.step) {
                    stateCls = "is-done";
                    dotHtml = "✓";
                    sub = s.doneSub;
                  } else if (s.num === info.step) {
                    stateCls = "is-error";
                    dotHtml = "✕";
                    sub = "Stopped here";
                  }
                } else {
                  if (s.num < info.step) {
                    stateCls = "is-done";
                    dotHtml = "✓";
                    sub = s.doneSub;
                  } else if (s.num === info.step) {
                    stateCls = "is-active";
                    dotHtml = `<span class="forge-spinner" aria-hidden="true"></span>`;
                    sub = s.activeSub;
                  }
                }
                return `
                  <div class="forge-step ${stateCls}" role="listitem">
                    <span class="forge-step-dot">${dotHtml}</span>
                    <div class="forge-step-text">
                      <span class="forge-step-label">${escapeHtml(s.label)}</span>
                      <span class="forge-step-sub">${escapeHtml(sub)}</span>
                    </div>
                  </div>
                `;
              })
              .join("")}
          </div>
        `
        : isLinkOnly(altar?.shard)
        ? ""
        : `
          <div class="forge-howto-row">
            <span class="forge-howto-chip">1. Seat shard in slot</span>
            <span class="forge-howto-chip">2. Click <strong>✦ Forge</strong> below</span>
            <span class="forge-howto-chip">3. Auto-writes &amp; verifies (~0.3s)</span>
          </div>
        `;

    let footHtml = "";
    if (info.phase === "done") {
      footHtml = `<div class="forge-flow-foot is-done">✓ Verified on shard! Lift it out and re-tap (or try it on a RuneBox) to test playback.</div>`;
    } else if (info.phase === "error") {
      const upper = info.raw.toUpperCase();
      let tip = "Seat the shard flat against the back of the slot and click Forge Again.";
      if (upper.includes("READ-ONLY") || upper.includes("WRITE-LOCKED")) {
        tip = "This shard appears permanently locked and cannot be overwritten. Try a fresh blank shard.";
      } else if (upper.includes("TOO LARGE")) {
        tip = "Shorten the title or remove speaker/volume overrides, or use an NTAG215 / NTAG216 tag.";
      } else if (upper.includes("MIFARE")) {
        tip = "Use an NTAG215 card, or link this one to a saved shard instead.";
      } else if (upper.includes("UNSUPPORTED")) {
        tip = "Use an NTAG213, NTAG215 or NTAG216 card.";
      }
      footHtml = `<div class="forge-flow-foot is-error">${escapeHtml(tip)}</div>`;
    }

    return `
      <div class="writer-status-box is-${escapeHtml(info.tone)}" data-writer-status-box>
        <div class="ws-top">
          <div class="ws-main">
            <span class="ws-badge" data-ws-badge>${escapeHtml(info.badge)}</span>
            <div class="ws-copy">
              <span class="ws-title">${escapeHtml(info.title)}</span>
              ${info.detail ? `<span class="ws-msg" data-ws-msg>${escapeHtml(info.detail)}</span>` : ""}
            </div>
          </div>
          ${btns.length ? `<div class="btn-row">${btns.join("")}</div>` : ""}
        </div>
        ${stepHtml}
        ${footHtml}
      </div>
    `;
  }

  _bindWriterStatusEvents(container) {
    if (!container) return;
    container.querySelectorAll("[data-press-button]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const entityId = btn.dataset.pressButton;
        if (!entityId) return;
        try {
          await this._hass.callService("button", "press", { entity_id: entityId });
          this._showToast(`Triggered ${btn.textContent.trim()}`);
        } catch (err) {
          this._showToast(`Error: ${err?.message || "Button action failed"}`, true);
        }
      });
    });
    container.querySelectorAll("[data-unlink-uid]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          const res = await this._hass.callWS({ type: "runecast/link_card", uid: btn.dataset.unlinkUid });
          this._library = res.items || this._library;
          this._syncLibraryUidMap();
          this._showToast("Shard unlinked");
          this._renderBody();
        } catch (err) {
          this._showToast(`Error: ${err?.message || "Could not unlink the shard"}`, true);
        }
      });
    });
    container.querySelector("#retryLastBurnBtn")?.addEventListener("click", async () => {
      const target = this._lastBurnTarget;
      if (!target?.item) return;
      const dev = this._defaultForgeDevice(target.deviceId);
      if (!dev) return;
      const altar = this._forgeAltarState(dev);
      await this._burnShardToForge(dev, target.item, {
        forceOverwrite: altar.status === "populated",
      });
    });
  }

  _renderPendingBurnBanner(targetDeviceId = "") {
    const pending = this._pendingBurnConfirm;
    if (!pending) return "";
    if (targetDeviceId && pending.deviceId !== targetDeviceId) return "";
    return `
      <div class="overwrite-guard" role="alert">
        <div style="flex:1;min-width:220px">
          ${
            pending.linkProblem
              ? `<strong>⚠ ${escapeHtml(pending.linkProblem)}</strong> Link it anyway?`
              : `<strong>⚠ ${escapeHtml(pending.existingTitle)}</strong> is already on <strong>${escapeHtml(pending.forgeName)}</strong>.
          Forging now will overwrite it immediately.`
          }
        </div>
        <div class="btn-row">
          <button type="button" class="btn btn-sm" id="cancelOverwriteBurnBtn">Cancel</button>
          <button type="button" class="btn btn-danger-solid btn-sm" id="confirmOverwriteBurnBtn">${pending.linkProblem ? "Link Anyway" : "Overwrite This Shard"}</button>
        </div>
      </div>
    `;
  }

  // Link the seated card to a saved shard, for cards that can't be written
  async _linkCardOnForge(dev, altar, item, { replace = false, navigateToForge = false } = {}) {
    if (altar.refusal) {
      this._showToast(altar.refusal, true);
      return false;
    }
    if (!item.id) {
      this._showToast("Save this to your Library first, then link the shard to it", true);
      return false;
    }
    this._pendingBurnConfirm = null;
    let ok = false;
    try {
      const res = await this._hass.callWS({
        type: "runecast/link_card",
        uid: altar.uid,
        shard_id: item.id,
        replace,
      });
      ok = Boolean(res?.ok);
      if (ok) {
        this._library = res.items || this._library;
        this._syncLibraryUidMap();
        this._showToast(`Shard linked to "${item.title || item.media}"`);
      } else {
        this._pendingBurnConfirm = {
          deviceId: dev.device_id,
          item,
          forgeName: dev.name,
          linkProblem: res?.problem || "This shard is already linked.",
        };
      }
    } catch (err) {
      this._showToast(`Error: ${err?.message || "Could not link the shard"}`, true);
    }
    if (navigateToForge) {
      this._selectedDeviceId = dev.device_id;
      this._view = "device";
      this._deviceTab = "forge";
      this._initDraftForDevice(dev);
    }
    this._renderBody();
    return ok;
  }

  async _burnShardToForge(dev, item, { forceOverwrite = false, navigateToForge = false } = {}) {
    if (!dev || !dev.has_writer) {
      this._showToast("No RuneForge writer device found", true);
      return false;
    }
    const actionType = String(item?.action_type || "").trim().toLowerCase();
    const media = String(item?.media || "").trim();
    if (!actionType || !media) {
      this._showToast("Choose a shard type and media/command before burning", true);
      return false;
    }
    const altar = this._forgeAltarState(dev);
    if (isLinkOnly(altar.shard)) {
      return this._linkCardOnForge(dev, altar, item, { replace: forceOverwrite, navigateToForge });
    }
    if (altar.status === "populated" && !forceOverwrite) {
      this._pendingBurnConfirm = {
        deviceId: dev.device_id,
        item,
        existingTitle: altar.title,
        forgeName: dev.name,
      };
      if (navigateToForge) {
        this._selectedDeviceId = dev.device_id;
        this._view = "device";
        this._deviceTab = "forge";
        this._initDraftForDevice(dev);
      }
      this._renderBody();
      return false;
    }

    this._pendingBurnConfirm = null;
    this._lastBurnTarget = { deviceId: dev.device_id, item };
    const serviceData = { device_id: dev.device_id };
    if (item.id) {
      serviceData.shard_id = item.id;
    } else {
      Object.assign(serviceData, {
        action_type: actionType,
        media,
        volume: Number(item.volume || 0),
        sleep_minutes: Number(item.sleep_minutes || 0),
        speaker_override: String(item.speaker_override || "").trim(),
      });
      if (detailsStillApply(item)) {
        Object.assign(serviceData, {
          by: item.by || "",
          year: Number(item.year || 0),
          media_id: item.media_id || "",
        });
      }
    }

    try {
      await this._hass.callService("runecast", "write_shard", serviceData);
      this._showToast(
        altar.status === "blank" || altar.status === "populated"
          ? `Shard seated on ${dev.name} — starting fast write for "${item.title || media}"…`
          : `${dev.name} armed for "${item.title || media}" — insert your shard fully into the slot`
      );
      if (navigateToForge) {
        this._selectedDeviceId = dev.device_id;
        this._view = "device";
        this._deviceTab = "forge";
        this._initDraftForDevice(dev);
        this._renderBody();
      }
      return true;
    } catch (err) {
      this._showToast(`Error: ${err?.message || "Write failed"}`, true);
      return false;
    }
  }

  _sendItemToForge(item) {
    const targetForge = this._defaultForgeDevice();
    if (!targetForge) {
      this._showToast("No RuneForge writer device found", true);
      return;
    }
    this._burnShardToForge(targetForge, item, { navigateToForge: true });
  }

  _openStudio(prefill = {}, returnView = "library", forgeDeviceId = "") {
    this._studioStyleTouched = Boolean(prefill?.id || prefill?.card_style);
    this._studioDraft = this._newStudioDraft(prefill);
    this._studioArtworkResults = [];
    this._studioSearching = false;
    this._studioSearchQuery = this._studioDraft.title || this._studioDraft.media || "";
    this._studioSearchNote = "";
    this._studioArtSource = "auto";
    this._studioMediaQuery = this._studioDraft.title || this._studioDraft.media || "";
    this._studioMediaResults = [];
    this._studioMediaSearching = false;
    this._studioMediaNote = "";
    this._studioCropUnlocked = !Boolean(prefill?.id);
    this._studioForgeDeviceId = forgeDeviceId || this._defaultForgeDevice()?.device_id || "";
    this._studioReturnView = returnView;
    this._pendingBurnConfirm = null;
    this._view = "studio";
    this._renderBody();
  }

  _captureLatestTagUid() {
    const candidates = [];
    for (const dev of this._allDevices()) {
      if (!dev.card_uid_entity) continue;
      const st = this._stateObj(dev.card_uid_entity);
      const norm = normalizeUidClient(st?.state);
      if (!norm) continue;
      const present = this._stateObj(dev.card_present_entity)?.state === "on";
      const ts = Date.parse(st.last_changed || st.last_updated || "") || 0;
      candidates.push({ uid: norm, name: dev.name, present, ts });
    }
    if (!candidates.length) {
      this._showToast("No scanned NFC tag UID found on any reader yet", true);
      return;
    }
    candidates.sort((a, b) => (b.present ? 1 : 0) - (a.present ? 1 : 0) || b.ts - a.ts);
    const best = candidates[0];
    this._studioDraft.uid = best.uid;
    const uidInput = this.shadowRoot?.querySelector('[data-studio-field="uid"]');
    if (uidInput) uidInput.value = best.uid;
    this._showToast(`Captured UID ${best.uid} from ${best.name}`);
  }

  _renderEntityPicker({
    pickerId,
    items,
    value = "",
    blankLabel = "None",
    draftField = "",
    studioField = "",
    formName = "",
    rerender = false,
    showVerbPicker = false,
    defaultVerb = "on",
  }) {
    const parsed = showVerbPicker
      ? parseActionSpecClient(value, defaultVerb)
      : { entityId: String(value || "").trim(), verb: defaultVerb };
    const selectedId = parsed.entityId;
    const selectedItem = items.find((it) => it.entity_id === selectedId) || null;
    const displayName = selectedItem
      ? `${selectedItem.name}${selectedItem.kind ? ` · ${selectedItem.kind}` : ""}`
      : selectedId || "";
    const displaySub = selectedItem ? selectedItem.entity_id : selectedId ? "current" : "";
    const canPickVerb = showVerbPicker && Boolean(selectedId) && isActionToggleDomain(selectedId);
    const serializedValue = canPickVerb
      ? formatActionSpecClient(selectedId, parsed.verb)
      : selectedId;

    const hiddenHtml = formName
      ? `<input type="hidden" name="${escapeHtml(formName)}" value="${escapeHtml(serializedValue)}" data-picker-hidden />`
      : "";

    const optsHtml = [
      `<button type="button" class="rc-picker-opt${!selectedId ? " is-selected" : ""}" data-picker-val="" data-search="${escapeHtml(blankLabel.toLowerCase())}">
        <span class="rc-picker-opt-main"><span class="rc-picker-opt-name" style="color:var(--rc-muted)">${escapeHtml(blankLabel)}</span></span>
      </button>`,
      ...items.map((it) => {
        const searchBlob = `${it.name || ""} ${it.entity_id || ""} ${it.kind || ""}`.toLowerCase();
        return `
          <button type="button" class="rc-picker-opt${it.entity_id === selectedId ? " is-selected" : ""}" data-picker-val="${escapeHtml(it.entity_id)}" data-search="${escapeHtml(searchBlob)}">
            <span class="rc-picker-opt-main">
              <span class="rc-picker-opt-name">${escapeHtml(it.name)}</span>
              <span class="rc-picker-opt-id">${escapeHtml(it.entity_id)}</span>
            </span>
            ${it.kind ? `<span class="rc-picker-kind">${escapeHtml(it.kind)}</span>` : ""}
          </button>
        `;
      }),
    ].join("");

    const verbHtml = canPickVerb
      ? `
        <div class="verb-row" data-verb-bar="${escapeHtml(draftField || pickerId)}">
          <button type="button" class="verb-btn${parsed.verb === "on" ? " active" : ""}" data-verb-choice="on" data-verb-field="${escapeHtml(draftField)}" data-verb-entity="${escapeHtml(selectedId)}">Turn On</button>
          <button type="button" class="verb-btn${parsed.verb === "off" ? " active" : ""}" data-verb-choice="off" data-verb-field="${escapeHtml(draftField)}" data-verb-entity="${escapeHtml(selectedId)}">Turn Off</button>
          <button type="button" class="verb-btn${parsed.verb === "toggle" ? " active" : ""}" data-verb-choice="toggle" data-verb-field="${escapeHtml(draftField)}" data-verb-entity="${escapeHtml(selectedId)}">Toggle</button>
        </div>
      `
      : "";

    return `
      <div class="rc-picker" data-picker-id="${escapeHtml(pickerId)}" data-draft-field="${escapeHtml(draftField)}" data-studio-picker-field="${escapeHtml(studioField)}" data-rerender="${rerender ? "1" : ""}" data-show-verb="${showVerbPicker ? "1" : ""}" data-default-verb="${escapeHtml(defaultVerb)}">
        ${hiddenHtml}
        <button type="button" class="rc-picker-trigger" data-picker-toggle>
          <span class="rc-picker-label">
            ${
              displayName
                ? `<span class="rc-picker-name">${escapeHtml(displayName)}</span><span class="rc-picker-sub">${escapeHtml(displaySub)}</span>`
                : `<span class="rc-picker-placeholder">${escapeHtml(blankLabel)}</span>`
            }
          </span>
          <span class="rc-picker-icons">
            ${selectedId ? `<span class="rc-picker-clear" data-picker-clear title="Clear">×</span>` : ""}
            <span aria-hidden="true">▾</span>
          </span>
        </button>
        <div class="rc-picker-popover">
          <input type="text" class="rc-picker-search" placeholder="Search name, entity ID, or type…" autocomplete="off" />
          <div class="rc-picker-list">${optsHtml}</div>
        </div>
        ${verbHtml}
      </div>
    `;
  }

  _bindEntityPickers() {
    const allPickers = Array.from(this.shadowRoot.querySelectorAll(".rc-picker"));
    const closeAll = (except = null) => {
      for (const p of allPickers) {
        if (p !== except) p.classList.remove("is-open");
      }
    };

    allPickers.forEach((picker) => {
      const trigger = picker.querySelector("[data-picker-toggle]");
      const search = picker.querySelector(".rc-picker-search");
      const opts = Array.from(picker.querySelectorAll(".rc-picker-opt"));
      const clearBtn = picker.querySelector("[data-picker-clear]");
      const hidden = picker.querySelector("[data-picker-hidden]");
      const draftField = picker.dataset.draftField || "";
      const studioField = picker.dataset.studioPickerField || "";
      const rerender = picker.dataset.rerender === "1";
      const showVerb = picker.dataset.showVerb === "1";
      const defaultVerb = picker.dataset.defaultVerb || "on";

      const applyValue = (rawEntityId) => {
        const nextVal = showVerb
          ? formatActionSpecClient(rawEntityId, defaultVerb)
          : String(rawEntityId || "").trim();
        if (hidden) hidden.value = nextVal;
        if (draftField === "video_player" && this._settingsDraft) {
          // No screen means no films or TV in this room
          this._settingsDraft.video_enabled = Boolean(nextVal);
        }
        if (draftField && this._settingsDraft) {
          this._settingsDraft[draftField] = nextVal;
          this._settingsDirty = true;
        }
        if (studioField && this._studioDraft) {
          this._studioDraft[studioField] = nextVal;
          if (studioField === "media" && nextVal && !this._studioDraft.title) {
            const matchedOpt = opts.find((o) => o.dataset.pickerVal === nextVal);
            const label = matchedOpt?.querySelector(".rc-picker-opt-name")?.textContent?.trim();
            if (label) this._studioDraft.title = label;
          }
        }
        closeAll();
        hidden?.dispatchEvent(new Event("change"));
        if (rerender || showVerb || draftField || studioField) {
          this._renderBody();
        }
      };

      trigger?.addEventListener("click", (ev) => {
        if (ev.target.closest("[data-picker-clear]")) return;
        const willOpen = !picker.classList.contains("is-open");
        closeAll(picker);
        picker.classList.toggle("is-open", willOpen);
        if (willOpen && search) {
          search.value = "";
          opts.forEach((o) => {
            o.style.display = "flex";
          });
          setTimeout(() => search.focus(), 10);
        }
      });

      clearBtn?.addEventListener("click", (ev) => {
        ev.stopPropagation();
        applyValue("");
      });

      search?.addEventListener("click", (ev) => ev.stopPropagation());
      search?.addEventListener("input", () => {
        const q = search.value.trim().toLowerCase();
        opts.forEach((o) => {
          const hay = o.dataset.search || "";
          o.style.display = !q || hay.includes(q) ? "flex" : "none";
        });
      });

      opts.forEach((opt) => {
        opt.addEventListener("click", (ev) => {
          ev.stopPropagation();
          applyValue(opt.dataset.pickerVal || "");
        });
      });
    });

    this.shadowRoot.querySelectorAll("[data-verb-choice]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const field = btn.dataset.verbField;
        const entityId = btn.dataset.verbEntity;
        const verb = btn.dataset.verbChoice;
        if (!field || !entityId || !this._settingsDraft) return;
        this._settingsDraft[field] = formatActionSpecClient(entityId, verb);
        this._settingsDirty = true;
        this._renderBody();
      });
    });
  }

  _buildOptions(items, selected, includeBlankLabel = null) {
    let html = includeBlankLabel
      ? `<option value="">${escapeHtml(includeBlankLabel)}</option>`
      : "";
    let found = false;
    for (const item of items) {
      const sel = item.entity_id === selected ? " selected" : "";
      if (sel) found = true;
      const tag = item.kind ? ` · ${item.kind}` : "";
      html += `<option value="${escapeHtml(item.entity_id)}"${sel}>${escapeHtml(item.name)}${escapeHtml(tag)} — ${escapeHtml(item.entity_id)}</option>`;
    }
    if (selected && !found) {
      html += `<option value="${escapeHtml(selected)}" selected>${escapeHtml(selected)} (current)</option>`;
    }
    return html;
  }

  _statusChip(playerState, shard, testingMode = false) {
    const { cardPresent, isBlankCard, blocked } = shard;
    const testBadge = testingMode ? `<span class="chip chip-test">TEST MODE</span>` : "";
    let main = `<span class="chip chip-ready">Ready</span>`;
    if (shard.refusal) {
      main = `<span class="chip chip-blocked" title="${escapeHtml(shard.refusal)}">Can&rsquo;t play</span>`;
    } else if (blocked) {
      main = `<span class="chip chip-blocked" title="${escapeHtml(blocked.label)} shards are turned off on this reader">${escapeHtml(blocked.label)} off</span>`;
    } else if (playerState === "playing") {
      main = `<span class="chip chip-playing">${eqBarsHtml()} Playing</span>`;
    } else if (playerState === "paused") {
      main = `<span class="chip chip-paused">Paused</span>`;
    } else if (cardPresent && isBlankCard) {
      main = `<span class="chip chip-blank">Blank Shard</span>`;
    } else if (cardPresent) {
      main = `<span class="chip chip-shard">Shard In</span>`;
    }
    const stale = shard.outOfDate
      ? `<span class="chip chip-paused" title="The Library has changed since this shard was forged">Out of date, reforge?</span>`
      : "";
    const linkOnly =
      isLinkOnly(shard) && !shard.refusal
        ? `<span class="chip chip-paused" title="${escapeHtml(MIFARE_WARNING)}">⚠ Link-only shard</span>`
        : "";
    return `<div class="chip-row">${testBadge}${stale}${linkOnly}${main}</div>`;
  }

  _buildTestReadoutInner(dev, shard) {
    const title = shard.wouldDo
      ? escapeHtml(shard.wouldDo)
      : dev.testing_mode
      ? "Testing Mode active — tap any RuneShard to see what it would do without running playback, TV, or scenes."
      : "Turn on Testing Mode to preview shard actions safely before using them in a room.";
    const lastLabel = shard.hasShardData
      ? `Last scanned: ${escapeHtml(shard.raw)}`
      : "No scans recorded yet";
    const chipHtml =
      shard.cardPresent && shard.tagTypeLabel
        ? ` <span class="tag-chip ${escapeHtml(shard.tagTypeTone)}" title="${escapeHtml(shard.tagTypeHint)}">${escapeHtml(shard.tagTypeLabel)}</span>`
        : "";
    return `
      <span class="test-banner-title">${dev.testing_mode ? "Dry-Run Verification · Active" : "Dry-Run Verification"}${chipHtml}</span>
      <span class="test-banner-msg">${title}</span>
      <span class="hint">${lastLabel}</span>
    `;
  }

  _flasherUrl() {
    return this._data?.flasher_url || "https://bjscuba135.github.io/runecast/";
  }

  // Readers set up in ESPHome must be updated there. The web flasher would replace their
  // name, Wi-Fi details and encryption key with the generic version.
  _firmwareLink(dev, cls, label) {
    const versions = `Installed: ${dev.firmware_version || "unknown"} · Latest: ${dev.firmware_latest || "unknown"}`;
    return dev.esphome_url
      ? `<a class="${cls}" href="${escapeHtml(dev.esphome_url)}" data-ha-link data-stop-tile title="${escapeHtml(versions)} — click to open ESPHome">${label}</a>`
      : `<a class="${cls}" href="${escapeHtml(this._flasherUrl())}" target="_blank" rel="noopener noreferrer" data-stop-tile title="${escapeHtml(versions)} — click to open the Web Flasher">${label}</a>`;
  }

  _renderFirmwareNotice(dev) {
    if (!dev.firmware_update_available && !dev.needs_reflash) return "";
    const flasher = escapeHtml(this._flasherUrl());
    return `
      <div class="overwrite-guard">
        <span style="flex:1;min-width:220px"><strong>${
          dev.needs_reflash
            ? "This reader won&rsquo;t work until it is reflashed."
            : `Firmware ${escapeHtml(dev.firmware_latest || "")} is available.`
        }</strong> ${
          dev.esphome_url
            ? "It is set up in ESPHome, so choose <strong>Install</strong> there. The web flasher would replace its name, Wi-Fi details and encryption key."
            : "Plug it into your computer and use the web flasher. If you manage it in ESPHome on another machine, install it from there instead."
        }</span>
        <div class="btn-row">
          ${this._firmwareLink(dev, "btn btn-primary btn-sm", dev.esphome_url ? "Open ESPHome" : "Open Web Flasher ↗")}
          ${dev.esphome_url ? `<a class="btn btn-sm" href="${flasher}" target="_blank" rel="noopener noreferrer">Web Flasher ↗</a>` : ""}
        </div>
      </div>`;
  }

  _renderDeviceTile(dev, accentColor) {
    const shard = this._liveShardForDevice(dev);
    const active = this._resolveActivePlayer(dev, shard, "auto");
    const st = active.stateObj;
    const pState = st?.state || "off";
    const attrs = st?.attributes || {};
    const playerName = this._playerName(active.entityId);

    const isActiveVisual = pState === "playing" || shard.cardPresent;
    const ringColor = shard.meta ? shard.color : accentColor;
    const visualHtml = dev.led_light
      ? ledRingSvg(ringColor, isActiveVisual, 42)
      : roleBadgeHtml(dev.role, ringColor, isActiveVisual, 42);

    const shardLabel = shard.refusal
      ? "Can't play"
      : shard.isBlankCard
      ? "Blank or unreadable"
      : shard.blocked
      ? "Won't play here"
      : shard.cardPresent
      ? shard.meta ? shard.meta.label : "Shard Inserted"
      : shard.hasShardData ? "Last" : "Empty";
    const shardText = shard.refusal
      ? shard.refusal
      : shard.isBlankCard
      ? shard.cardUid
        ? `Blank, not linked · ${shard.cardUid}`
        : "Blank, not linked"
      : shard.hasShardData
      ? shard.title || shard.media || shard.raw
      : "No shard inserted";

    const mediaTitle = attrs.media_title || attrs.media_series_title || "";
    const mediaSub = [attrs.media_artist || attrs.app_name || "", playerName]
      .filter(Boolean)
      .join(" · ");
    const isMediaActive = pState === "playing" || pState === "paused";
    const liveCardItem = this._cardItemForLiveShard(shard);
    const shardKey = liveCardItem
      ? `${liveCardItem.id || ""}|${liveCardItem.action_type || ""}|${liveCardItem.media || ""}|${liveCardItem.artwork_url || ""}`
      : "";
    const prevKey = this._prevOverviewShardKeys.get(dev.device_id) || "";
    const isEntering =
      Boolean(liveCardItem) &&
      shardKey !== prevKey &&
      this._prevOverviewShardKeys.has(dev.device_id);
    this._prevOverviewShardKeys.set(dev.device_id, shardKey);
    if (liveCardItem) {
      this._overviewShardItems.set(dev.device_id, liveCardItem);
    }
    const effectiveThumb = attrs.entity_picture || "";
    const thumbHtml = effectiveThumb
      ? `<img class="tile-thumb" src="${escapeHtml(effectiveThumb)}" alt="" />`
      : `<div class="tile-thumb">${shard.hasShardData ? iconForShard(shard.type, shard.media) : ROLE_ICONS[dev.role] || ROLE_ICONS.other}</div>`;

    const npTitle = mediaTitle || (pState === "playing" ? "Playing" : "Paused");
    const npSub = mediaTitle ? mediaSub : playerName;
    const stageGlow =
      shard.cardPresent && !shard.isBlankCard && shard.hasShardData && !shard.blocked
        ? hexToGlow(shard.color, 0.28)
        : hexToGlow(accentColor, 0.14);

    const miniControls = active.entityId && isMediaActive
      ? `
        <div class="mini-transport">
          <button type="button" class="mini-btn" data-tile-mp-action="media_previous_track" data-tile-player="${escapeHtml(active.entityId)}" title="Previous">${TRANSPORT_ICONS.prev}</button>
          <button type="button" class="mini-btn mini-main" data-tile-mp-action="media_play_pause" data-tile-player="${escapeHtml(active.entityId)}" title="Play / Pause">${pState === "playing" ? TRANSPORT_ICONS.pause : TRANSPORT_ICONS.play}</button>
          <button type="button" class="mini-btn" data-tile-mp-action="media_next_track" data-tile-player="${escapeHtml(active.entityId)}" title="Next">${TRANSPORT_ICONS.next}</button>
        </div>
      `
      : "";
    const miniPlayerHtml = isMediaActive
      ? `
          <div class="tile-mini-player">
            ${thumbHtml}
            <div class="tile-np-meta">
              <div class="tile-np-title">${escapeHtml(npTitle)}</div>
              <div class="tile-np-sub">${escapeHtml(npSub)}</div>
            </div>
            ${miniControls}
          </div>
      `
      : "";

    return `
      <div class="device-tile${pState === "playing" ? " is-playing" : ""}${dev.testing_mode ? " is-testing" : ""}" style="--accent:${accentColor};--stage-glow:${stageGlow}" role="button" tabindex="0" data-open-device="${escapeHtml(dev.device_id)}">
        <div class="tile-stage">
          <div class="tile-stage-top">
            <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
              <span class="role-pill">${escapeHtml(dev.role_label)}</span>
              ${
                dev.firmware_update_available || dev.needs_reflash
                  ? this._firmwareLink(dev, "role-pill fw-update-pill", `⬆ ${dev.needs_reflash ? "Reflash this reader" : "Firmware update"}`)
                  : ""
              }
            </div>
            ${this._statusChip(pState, shard, dev.testing_mode)}
          </div>
          <div class="product-icon-wrap${liveCardItem ? " has-shard-card" : ""}${isEntering ? " is-entering" : ""}">
            ${catalogProductIconHtml(dev.role, shard, pState === "playing", {
              iconsUrl: this._data?.icons_url || "/runecast-static/icons",
              version: this._data?.version || "",
              size: 134,
            })}
            ${
              liveCardItem
                ? `<div class="tile-shard-preview tilt-card${shard.blocked ? " is-blocked-card" : ""}" style="--shard-card-glow:${hexToGlow(shard.color, 0.34)}"><canvas class="tile-shard-canvas" width="256" height="406" data-tile-shard-dev="${escapeHtml(dev.device_id)}"></canvas></div>`
                : ""
            }
          </div>
        </div>
        <div class="tile-body">
          <div class="tile-head-row">
            <h3 class="card-title">${escapeHtml(dev.name)}</h3>
            <span class="tile-area">${escapeHtml(dev.area)}</span>
          </div>
          <div class="tile-shard-row" style="--shard-color:${shard.cardPresent || shard.hasShardData ? shard.color : "var(--rc-muted)"};justify-content:space-between">
            <div style="display:flex;align-items:center;gap:9px;min-width:0;flex:1">
              <span class="tile-shard-icon">${shard.hasShardData ? iconForShard(shard.type, shard.media) : ROLE_ICONS[dev.role] || ROLE_ICONS.other}</span>
              <span class="tile-shard-text">
                <span class="tile-shard-label">${escapeHtml(shardLabel)}</span>
                ${escapeHtml(shardText)}
              </span>
            </div>
            ${
              shard.cardPresent && shard.tagTypeLabel
                ? `<span class="tag-chip ${escapeHtml(shard.tagTypeTone)}" title="${escapeHtml(shard.tagTypeHint)}">${escapeHtml(shard.tagTypeLabel)}</span>`
                : ""
            }
          </div>
          ${miniPlayerHtml}
          <div class="tile-foot">
            <span>${escapeHtml(this._enabledGroupSummary(dev))}</span>
            <span class="tile-open">Details →</span>
          </div>
        </div>
      </div>
    `;
  }

  _isDevicePlaying(dev) {
    return this._resolveActivePlayer(dev, this._liveShardForDevice(dev), "auto").stateObj?.state === "playing";
  }

  _renderOverview() {
    this._overviewShardItems.clear();
    const groups = this._data.groups || {};
    const flasherUrl = escapeHtml(this._data?.flasher_url || "https://bjscuba135.github.io/runecast/");
    // Forges first: they are the ones you come here to use
    const kinds = [
      { id: "runeforge", label: "RuneForges", devices: groups.runeforges || [], icon: ROLE_ICONS.runeforge },
      { id: "runebox", label: "RuneBoxes", devices: groups.runeboxes || [], icon: ROLE_ICONS.runebox },
      { id: "runetap", label: "RuneTaps", devices: groups.runetaps || [], icon: ROLE_ICONS.runetap },
      { id: "other", label: "Other Readers", devices: groups.other || [], icon: ROLE_ICONS.other },
    ].map((k) => ({ ...k, accent: ROLE_ACCENTS[k.id] }));
    const playing = {
      id: "playing",
      label: "Now Playing",
      devices: this._allDevices().filter((d) => this._isDevicePlaying(d)),
      icon: MONOLINE_ICONS.music,
      accent: "#10B981",
    };
    const pills = [...kinds.filter((k) => k.devices.length), playing];
    const active = pills.find((p) => p.id === this._homeFilter) || null;

    const pillsHtml = pills
      .map(
        (p) => `
        <button type="button" class="filter-pill${active === p ? " active" : ""}" style="--accent:${p.accent}" data-home-filter="${p.id}" aria-pressed="${active === p}">
          ${p.icon}<span>${p.label}</span><span class="filter-count">${p.devices.length}</span>
        </button>`
      )
      .join("");
    const addForgeHtml = kinds[0].devices.length
      ? ""
      : `<a class="filter-pill is-add" style="--accent:${ROLE_ACCENTS.runeforge}" href="${flasherUrl}" target="_blank" rel="noopener noreferrer">${ROLE_ICONS.runeforge}<span>+ Add a RuneForge</span></a>`;

    const shown = new Set((active ? active.devices : this._allDevices()).map((d) => d.device_id));
    const tilesHtml = kinds
      .flatMap((k) => k.devices.filter((d) => shown.has(d.device_id)).map((d) => this._renderDeviceTile(d, k.accent)))
      .join("");
    const emptyHtml = active
      ? `<div class="empty-card"><span>Nothing is playing right now.</span><button type="button" class="btn" data-home-filter="${active.id}">Show all devices</button></div>`
      : `<div class="empty-card"><span>No RuneCast devices found yet. Flash one from your browser to get started.</span><a class="btn btn-primary" href="${flasherUrl}" target="_blank" rel="noopener noreferrer">+ Flash New Device</a></div>`;

    return `
      <div class="filter-strip" role="group" aria-label="Filter devices">${pillsHtml}${addForgeHtml}</div>
      ${tilesHtml ? `<div class="tile-grid">${tilesHtml}</div>` : emptyHtml}
    `;
  }

  _renderNowPlayingTab(dev, shard) {
    const active = this._resolveActivePlayer(dev, shard, this._activePlayerSlot);
    const st = active.stateObj;
    const pState = st?.state || "off";
    const attrs = st?.attributes || {};
    const volPct = typeof attrs.volume_level === "number" ? Math.round(attrs.volume_level * 100) : 0;
    const playerName = this._playerName(active.entityId);

    const isMediaActive = pState === "playing" || pState === "paused";
    const liveCardItem = this._cardItemForLiveShard(shard);
    if (liveCardItem) {
      this._overviewShardItems.set(dev.device_id, liveCardItem);
    }
    const blocked = shard.blocked;
    const heroArtUrl = attrs.entity_picture || "";
    const artColor = shard.hasShardData ? shard.color : "#F59E0B";
    const artHtml = heroArtUrl
      ? `<div class="np-art" style="--art-color:${artColor};--art-glow:${hexToGlow(artColor)}"><img src="${escapeHtml(heroArtUrl)}" alt="" /></div>`
      : `<div class="np-art${blocked ? " is-blocked-art" : ""}" style="--art-color:${artColor};--art-glow:${hexToGlow(artColor)}"><span class="np-art-icon">${shard.hasShardData ? iconForShard(shard.type, shard.media) : ROLE_ICONS[dev.role] || ROLE_ICONS.other}</span><span class="np-art-label">${escapeHtml(shard.meta ? shard.meta.label : dev.role_label)}</span></div>`;
    const npVisualHtml = liveCardItem
      ? `
        <div class="np-visuals">
          <div class="np-shard-wrap">
            <div class="np-shard-card tilt-card${shard.blocked ? " is-blocked-card" : ""}" id="npEditShardBtn" style="--shard-card-glow:${hexToGlow(shard.color, 0.34)}" title="Click to edit this RuneShard in Shard Studio">
              <canvas class="np-shard-canvas" width="256" height="406" data-tile-shard-dev="${escapeHtml(dev.device_id)}"></canvas>
            </div>
            <span class="np-shard-hint">Edit in Studio ↗</span>
          </div>
          ${artHtml}
        </div>
      `
      : artHtml;

    const slotPills = dev.video_player
      ? `
        <div class="slot-pills">
          <button type="button" class="slot-pill${active.slot === "audio" ? " active" : ""}" data-player-slot="audio">Audio · ${escapeHtml(this._playerName(dev.target_player))}</button>
          <button type="button" class="slot-pill${active.slot === "video" ? " active" : ""}" data-player-slot="video">Video · ${escapeHtml(this._playerName(dev.video_player))}</button>
        </div>
      `
      : `<div class="slot-pills"><span class="slot-pill active">${escapeHtml(playerName)}</span></div>`;

    const title = attrs.media_title || attrs.media_series_title || (pState === "playing" ? "Playing media" : shard.cardPresent ? shard.media || "RuneShard inserted" : "Nothing playing");
    const blockedBanner = blocked
      ? `
        <div class="blocked-callout" role="status">
          <div><strong>${blocked.noScreen ? `No screen is chosen for ${escapeHtml(dev.name)}` : `${escapeHtml(blocked.label)} shards are turned off on ${escapeHtml(dev.name)}`}</strong>This shard was read, but it won't do anything here.</div>
          <button type="button" class="btn btn-sm" data-open-subtab="${escapeHtml(blocked.subtab)}">Open Settings</button>
        </div>
      `
      : "";
    const subParts = blocked && !isMediaActive ? ["Not played"] : [
      attrs.media_artist || attrs.app_name || "",
      pState ? pState.charAt(0).toUpperCase() + pState.slice(1) : "",
    ].filter(Boolean);

    const tagChipHtml =
      shard.cardPresent && shard.tagTypeLabel
        ? ` <span class="tag-chip ${escapeHtml(shard.tagTypeTone)}" title="${escapeHtml(shard.tagTypeHint)}">${escapeHtml(shard.tagTypeLabel)}</span>`
        : "";
    const shardBanner = shard.isBlankCard
      ? `
        <div class="blank-callout">
          <div style="display:flex;flex-direction:column;gap:3px;min-width:0;flex:1">
            <span class="test-banner-title" style="color:var(--t-slate)">Blank / Unlinked Shard Detected${tagChipHtml}</span>
            ${isLinkOnly(shard) ? `<span class="hint" style="font-size:12px">⚠ ${escapeHtml(MIFARE_WARNING)}</span>` : ""}
            <span class="hint" style="font-size:12px">This shard${shard.cardUid ? ` (UID: <strong>${escapeHtml(shard.cardUid)}</strong>)` : ""} has no RuneShard data and isn't linked in your Library yet.</span>
          </div>
          <div class="btn-row">
            ${shard.cardUid ? `<button type="button" class="btn btn-sm btn-primary" id="bindBlankUidBtn">Bind UID in Shard Studio</button>` : ""}
            ${dev.has_writer ? `<button type="button" class="btn btn-sm" id="jumpToForgeBtn">${isLinkOnly(shard) ? "Link to a saved shard" : "✦ Forge on RuneForge"}</button>` : ""}
          </div>
        </div>
      `
      : shard.hasShardData
      ? `
        <div class="tile-shard-row" style="--shard-color:${shard.color};justify-content:space-between">
          <div style="display:flex;align-items:center;gap:9px;min-width:0;flex:1">
            <span class="tile-shard-icon">${iconForShard(shard.type)}</span>
            <span class="tile-shard-text">
              <span class="tile-shard-label">${shard.cardPresent ? (shard.isUidMapped ? "UID Linked" : "Inserted") : "Last Shard"} · ${escapeHtml(shard.meta ? shard.meta.label : "Shard")}</span>
              ${escapeHtml(shard.title || shard.media || shard.raw)}${tagChipHtml}
            </span>
          </div>
          <button type="button" class="btn btn-sm" id="saveScannedToLibBtn">+ Save to Library</button>
        </div>
      `
      : "";

    const testBanner =
      dev.testing_mode || shard.dryRun
        ? `
          <div class="test-banner">
            <div class="test-banner-body">
              <span class="test-banner-title">${dev.testing_mode ? "Testing Mode (Dry Run) Active" : "Last Scan Was a Dry Run"}</span>
              <span class="test-banner-msg">${escapeHtml(shard.wouldDo || "Tap any RuneShard to see what it would do without triggering playback, TV, or scenes.")}</span>
            </div>
            ${
              dev.testing_mode
                ? `<button type="button" class="btn btn-sm" data-set-testing="false" data-device-id="${escapeHtml(dev.device_id)}">Turn Off Testing Mode</button>`
                : ""
            }
          </div>
        `
        : "";

    const controlsHtml = !active.entityId
      ? `<p class="hint">Assign a Target Speaker in Settings → Audio to enable playback controls.</p>`
      : isMediaActive
      ? `
        <div class="np-controls" data-control-player="${escapeHtml(active.entityId)}">
          <button type="button" class="tr-btn" data-mp-action="media_previous_track" title="Previous">${TRANSPORT_ICONS.prev}</button>
          <button type="button" class="tr-btn tr-main" data-mp-action="media_play_pause" title="Play / Pause">${pState === "playing" ? TRANSPORT_ICONS.pause : TRANSPORT_ICONS.play}</button>
          <button type="button" class="tr-btn" data-mp-action="media_stop" title="Stop">${TRANSPORT_ICONS.stop}</button>
          <button type="button" class="tr-btn" data-mp-action="media_next_track" title="Next">${TRANSPORT_ICONS.next}</button>
        </div>
        <div class="np-vol">
          <span style="font-size:11px;font-weight:700;color:var(--rc-muted);text-transform:uppercase;letter-spacing:0.06em">Vol</span>
          <input type="range" min="0" max="100" step="2" value="${volPct}" data-mp-volume="${escapeHtml(active.entityId)}" />
          <span class="vol-pill" data-mp-vol-readout>${volPct}%</span>
        </div>
      `
      : blocked
      ? ""
      : `<p class="hint">Nothing playing right now — tap a RuneShard or cast from your Library to start playback.</p>`;

    return `
      ${testBanner}
      <div class="card">
        <div class="np-stage">
          ${npVisualHtml}
          <div class="np-info">
            ${slotPills}
            <h3 class="np-title">${escapeHtml(title)}</h3>
            <p class="np-sub">${escapeHtml(subParts.join(" · "))}</p>
            ${blockedBanner}
            ${shardBanner}
            ${controlsHtml}
          </div>
        </div>
      </div>
    `;
  }

  _renderForgeTab(dev, shard) {
    if (!this._libraryLoaded && !this._libraryLoading) {
      this._loadLibrary(false);
    }
    const altar = this._forgeAltarState(dev);

    const fq = String(this._forgeLibQuery || "").trim().toLowerCase();
    const fcat = this._forgeLibCategory || "all";
    const forgeItems = (this._library || []).filter((it) => {
      if (fcat !== "all" && libraryCategoryForType(it.action_type) !== fcat) return false;
      if (fq) {
        const hay = `${it.title || ""} ${it.subtitle || ""} ${it.media || ""} ${it.uid || ""} ${it.action_type || ""}`.toLowerCase();
        if (!hay.includes(fq)) return false;
      }
      return true;
    });

    const libGridHtml = this._libraryLoading && !this._libraryLoaded
      ? `<span class="hint">Loading saved RuneShards…</span>`
      : forgeItems.length
      ? `
        <div class="forge-lib-grid">
          ${forgeItems
            .map((it) => {
              const meta = CATEGORY_META[it.action_type] || { color: "#F59E0B", label: it.action_type };
              return `
                <div class="forge-lib-card">
                  <div class="forge-lib-thumb tilt-card">
                    <canvas width="104" height="165" data-lib-canvas-id="${escapeHtml(it.id)}"></canvas>
                  </div>
                  <div class="forge-lib-info">
                    <div class="forge-lib-title" title="${escapeHtml(it.title || it.media)}">${escapeHtml(it.title || it.media)}</div>
                    <div class="forge-lib-sub">${escapeHtml(meta.label)}${it.uid ? ` · ${escapeHtml(it.uid)}` : ""}</div>
                    <div class="forge-lib-btns">
                      <button type="button" class="btn btn-primary btn-sm" data-forge-burn-id="${escapeHtml(it.id)}">${isLinkOnly(altar.shard) ? "Link" : "✦ Forge"}</button>
                      <button type="button" class="btn btn-sm" data-forge-edit-id="${escapeHtml(it.id)}" title="Edit in Studio">🎨</button>
                    </div>
                  </div>
                </div>
              `;
            })
            .join("")}
        </div>
      `
      : `<div class="empty-card"><span>${this._library.length ? "No saved shards match your search." : "No saved RuneShards yet. Create your first shard in the unified Studio."}</span></div>`;

    const cloneBannerHtml = this._clonePayload
      ? `
        <div class="overwrite-guard" style="border-color:rgba(56,189,248,0.65);background:linear-gradient(135deg,rgba(56,189,248,0.16),rgba(16,185,129,0.12));color:var(--rc-text)">
          <div style="flex:1;min-width:220px">
            <strong>✦ Clone Ready: ${escapeHtml(this._clonePayload.title || this._clonePayload.media || "RuneShard")}</strong>
            <div class="hint" style="font-family:ui-monospace,SFMono-Regular,Consolas,monospace;margin-top:2px">${escapeHtml(this._clonePayload.raw || "")}</div>
            <div class="hint" style="margin-top:3px">${
              altar.status === "blank"
                ? "Blank shard detected on altar — ready to forge!"
                : altar.status === "populated"
                ? "Remove the source shard, place a blank shard on the Forge, then forge (or overwrite this one)."
                : "Place a blank shard on the Forge, then click Forge Clone Now."
            }</div>
          </div>
          <div class="btn-row">
            <button type="button" class="btn btn-sm" id="forgeCancelCloneBtn">Cancel</button>
            <button type="button" class="btn btn-primary btn-sm" id="forgeBurnCloneBtn">✦ Forge Clone Now</button>
          </div>
        </div>
      `
      : "";

    let inspectorHtml = "";
    if (altar.status === "populated" && !altar.refusal) {
      const matched = this._findLibraryItemForLiveShard(altar.shard);
      const previewItem = matched || this._cardItemForLiveShard(altar.shard);
      if (previewItem) {
        this._overviewShardItems.set(dev.device_id, previewItem);
      }
      const rawNdef = altar.shard.raw || "";
      const byteLen = new TextEncoder().encode(rawNdef).length;
      const pct = Math.min(100, Math.round((byteLen / MAX_ACTION_BYTES) * 100));
      const barCls = byteLen > MAX_ACTION_BYTES ? "is-over" : byteLen > MAX_ACTION_BYTES * 0.8 ? "is-warn" : "";
      const insMeta = CATEGORY_META[altar.shard.type] || { label: altar.shard.type || "Shard" };
      inspectorHtml = `
        <div class="card" style="gap:14px">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap">
            <h3 class="settings-heading">Shard Inspector</h3>
            <div class="btn-row" style="gap:6px">
              ${altar.tagLabel ? `<span class="tag-chip ${escapeHtml(altar.tagTone || "neutral")}" title="${escapeHtml(altar.tagHint || "")}">${escapeHtml(altar.tagLabel)}</span>` : ""}
              ${altar.uid ? `<span class="lib-uid-pill">${escapeHtml(altar.uid)}</span>` : ""}
              <span class="chip ${matched ? "chip-playing" : "chip-ready"}">${matched ? "✓ In Library" : "Not in Library"}</span>
            </div>
          </div>
          <div class="inspector-grid">
            ${
              previewItem
                ? `<canvas class="inspector-canvas" width="256" height="406" data-tile-shard-dev="${escapeHtml(dev.device_id)}"></canvas>`
                : `<div class="inspector-canvas" style="display:flex;align-items:center;justify-content:center;color:var(--rc-muted);font-size:11px">No preview</div>`
            }
            <div style="display:flex;flex-direction:column;gap:10px;min-width:0;width:100%">
              <div>
                <div style="font-size:16px;font-weight:800">${escapeHtml(matched?.title || altar.title || altar.shard.media || "RuneShard")}</div>
                <div class="hint">${escapeHtml(insMeta.label)}${altar.shard.isUidMapped ? " · Linked via NFC UID" : ""}</div>
              </div>
              ${altar.shard.outOfDate ? `<div class="hint">⚠ This shard is out of date. It plays what is written on it, not the changes you have since made in the Library. Reforge it to update it.</div>` : ""}
              <div style="display:${isLinkOnly(altar.shard) ? "none" : "flex"};flex-direction:column;gap:4px">
                <div style="display:flex;justify-content:space-between;font-size:11px;color:var(--rc-muted)">
                  <span>Shard Data</span>
                  <span><strong>${byteLen}</strong> / ${MAX_ACTION_BYTES} B</span>
                </div>
                <div class="ndef-bar"><div class="ndef-bar-fill ${barCls}" style="width:${pct}%"></div></div>
                <code style="font-size:11px;padding:7px 9px;border-radius:8px;background:var(--rc-inset);border:1px solid var(--rc-border-subtle);word-break:break-all;display:block">${escapeHtml(rawNdef || "(empty)")}</code>
              </div>
              <div class="btn-row">
                <button type="button" class="btn btn-primary btn-sm" id="forgeCloneCardBtn">✦ Clone to Blank Shard</button>
                ${
                  matched
                    ? `<button type="button" class="btn btn-sm" id="forgeInspectEditBtn" data-forge-edit-id="${escapeHtml(matched.id)}">✎ Edit in Studio</button>`
                    : `<button type="button" class="btn btn-sm" id="forgeInspectSaveBtn">+ Save to Library</button>`
                }
                ${
                  dev.erase_card_entity && !isLinkOnly(altar.shard)
                    ? `<button type="button" class="btn btn-sm btn-danger" data-press-button="${escapeHtml(dev.erase_card_entity)}">Wipe Shard</button>`
                    : ""
                }
              </div>
            </div>
          </div>
        </div>
      `;
    }

    this._forgeShowsLink = isLinkOnly(altar.shard);
    return `
      ${this._renderAltarStatusBox(dev, altar)}
      ${this._renderWriterStatusBox(dev, altar)}
      ${this._renderPendingBurnBanner(dev.device_id)}
      ${cloneBannerHtml}
      ${inspectorHtml}
      <div class="card" style="gap:16px">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap">
          <div>
            <h3 class="settings-heading">Forge a RuneShard</h3>
            <span class="hint">Create a new shard in the unified Studio, or forge any saved shard from your Library in one click.</span>
          </div>
          <button type="button" class="btn btn-primary" id="forgeNewShardBtn">+ Create New Shard</button>
        </div>
        <div class="lib-toolbar">
          <input type="text" class="lib-search" id="forgeLibSearch" placeholder="Filter saved shards to reflash…" value="${escapeHtml(this._forgeLibQuery)}" />
        </div>
        <div class="lib-pills">
          ${LIBRARY_CATEGORIES.map(
            (c) =>
              `<button type="button" class="subtab-btn${fcat === c.id ? " active" : ""}" data-forge-lib-cat="${escapeHtml(c.id)}">${escapeHtml(c.label)}</button>`
          ).join("")}
        </div>
        ${libGridHtml}
      </div>
      <div class="test-banner">
        <div class="test-banner-body">
          <span class="test-banner-title">Testing Mode (Dry Run)</span>
          <span class="test-banner-msg">When enabled, tapping a shard on <strong>${escapeHtml(dev.name)}</strong> reports what it would do instead of running playback, TV, or scenes.</span>
        </div>
        <label class="toggle-switch" title="Toggle Testing Mode">
          <input type="checkbox" data-toggle-testing="${escapeHtml(dev.device_id)}" ${dev.testing_mode ? "checked" : ""} />
          <span class="toggle-track"></span>
        </label>
      </div>
      <div class="test-readout-box${!shard.allowed ? " blocked" : ""}" data-test-readout>
        ${this._buildTestReadoutInner(dev, shard)}
      </div>
    `;
  }

  _renderSettingsTab(dev) {
    if (!this._settingsDraft) this._initDraftForDevice(dev);
    const d = this._settingsDraft;
    const hub = this._data?.hub || {};
    const lights = this._data?.lights || [];
    const preActions = this._data?.pre_video_actions || [];
    const volText = Number(d.default_volume || 0) > 0 ? `${d.default_volume}%` : "Off";

    const subTabs = [
      { id: "general", label: "General", dot: null },
      { id: "audio", label: "Audio", dot: d.audio_enabled },
      { id: "video", label: "Video & Cinema", dot: d.video_enabled },
      { id: "controls", label: "Controls & Scenes", dot: d.controls_enabled || d.scenes_enabled },
      { id: "lighting", label: "Lighting", dot: Boolean(d.led_light) },
    ];

    let bodyHtml = "";
    if (this._settingsSubTab === "general") {
      bodyHtml = `
        <h3 class="settings-heading">Enabled Shard Groups</h3>
        <div class="group-toggle-grid">
          <label class="toggle-row">
            <span>${MONOLINE_ICONS.music} &nbsp;Audio</span>
            <span class="toggle-switch"><input type="checkbox" data-draft-bool="audio_enabled" ${d.audio_enabled ? "checked" : ""} /><span class="toggle-track"></span></span>
          </label>
          <label class="toggle-row">
            <span>${MONOLINE_ICONS.film} &nbsp;Video &amp; TV</span>
            <span class="toggle-switch"><input type="checkbox" data-draft-bool="video_enabled" ${d.video_enabled ? "checked" : ""} /><span class="toggle-track"></span></span>
          </label>
          <label class="toggle-row">
            <span>${MONOLINE_ICONS.controls} &nbsp;Controls &amp; Timers</span>
            <span class="toggle-switch"><input type="checkbox" data-draft-bool="controls_enabled" ${d.controls_enabled ? "checked" : ""} /><span class="toggle-track"></span></span>
          </label>
          <label class="toggle-row">
            <span>${MONOLINE_ICONS.scene} &nbsp;Scenes &amp; Scripts</span>
            <span class="toggle-switch"><input type="checkbox" data-draft-bool="scenes_enabled" ${d.scenes_enabled ? "checked" : ""} /><span class="toggle-track"></span></span>
          </label>
        </div>
        <h3 class="settings-heading">Device Behaviour</h3>
        <label class="toggle-row">
          <span>Testing Mode (Dry Run) <span style="color:var(--rc-muted);font-size:11px">(report what shards would do without executing)</span></span>
          <span class="toggle-switch"><input type="checkbox" data-draft-bool="testing_mode" ${d.testing_mode ? "checked" : ""} /><span class="toggle-track"></span></span>
        </label>
        <label class="toggle-row">
          <span>Runebound Mode <span style="color:var(--rc-muted);font-size:11px">(pause playback when shard is lifted)</span></span>
          <span class="toggle-switch"><input type="checkbox" data-draft-bool="runebound_mode" ${d.runebound_mode ? "checked" : ""} /><span class="toggle-track"></span></span>
        </label>
        <h3 class="settings-heading" style="margin-top:4px">Quiet Hours</h3>
        <label class="toggle-row">
          <span>Quiet Hours <span style="color:var(--rc-muted);font-size:11px">(keep shards quiet in this room overnight)</span></span>
          <span class="toggle-switch"><input type="checkbox" data-draft-bool="quiet_hours_enabled" ${d.quiet_hours_enabled ? "checked" : ""} /><span class="toggle-track"></span></span>
        </label>
        ${
          d.quiet_hours_enabled
            ? `
          <div class="form-grid" style="grid-template-columns:repeat(auto-fit,minmax(150px,1fr))">
            <div class="field"><label for="quietStart">From</label><input id="quietStart" type="time" data-draft-str="quiet_hours_start" value="${escapeHtml(d.quiet_hours_start)}" /></div>
            <div class="field"><label for="quietEnd">Until</label><input id="quietEnd" type="time" data-draft-str="quiet_hours_end" value="${escapeHtml(d.quiet_hours_end)}" /></div>
            <div class="field"><label for="quietMax">Maximum volume (%)</label><input id="quietMax" type="number" min="1" max="100" step="1" data-draft-num="quiet_max_volume" value="${escapeHtml(d.quiet_max_volume)}" /></div>
            <div class="field"><label for="quietSleep">Auto sleep (minutes, 0 = off)</label><input id="quietSleep" type="number" min="0" max="120" step="5" data-draft-num="quiet_auto_sleep" value="${escapeHtml(d.quiet_auto_sleep)}" /></div>
          </div>
          <span class="hint">Applies to anything RuneCast plays in this room, from a shard or cast from the Library. Turning the speaker up by hand still works. Auto sleep pauses music and audiobooks, not films or TV.</span>
        `
            : ""
        }
        <h3 class="settings-heading" style="margin-top:4px">Device Lifecycle</h3>
        <div class="btn-row">
          <button class="btn" type="button" data-reset-id="${escapeHtml(dev.device_id)}" data-device-name="${escapeHtml(dev.name)}">Reset Defaults</button>
          <button class="btn btn-danger" type="button" data-open-remove="${escapeHtml(dev.device_id)}">Remove Device</button>
        </div>
        ${
          this._confirmRemoveId === dev.device_id
            ? `
          <div class="confirm-panel" data-remove-panel="${escapeHtml(dev.device_id)}">
            <p>Remove <strong>${escapeHtml(dev.name)}</strong> from RuneCast? Its routing settings and RuneCast entities will be cleared.</p>
            ${
              dev.esphome_entry_id
                ? `<label class="check-line"><input type="checkbox" data-remove-esphome /><span>Also remove underlying ESPHome device from Home Assistant</span></label>`
                : ""
            }
            <div class="btn-row">
              <button class="btn btn-danger-solid" type="button" data-confirm-remove="${escapeHtml(dev.device_id)}" data-device-name="${escapeHtml(dev.name)}">Confirm Remove</button>
              <button class="btn" type="button" data-cancel-remove>Cancel</button>
            </div>
          </div>
        `
            : ""
        }
      `;
    } else if (this._settingsSubTab === "audio") {
      bodyHtml = `
        <label class="toggle-row">
          <span>Enable Audio Shards <span style="color:var(--rc-muted);font-size:11px">(music, albums, playlists, audiobooks, podcasts, radio)</span></span>
          <span class="toggle-switch"><input type="checkbox" data-draft-bool="audio_enabled" ${d.audio_enabled ? "checked" : ""} /><span class="toggle-track"></span></span>
        </label>
        <div class="form-grid${d.audio_enabled ? "" : " muted-block"}">
          <div class="field">
            <label>Speaker</label>
            ${this._renderEntityPicker({
              pickerId: "audio_target_player",
              items: this._roomMediaItems("speakers", dev, d.target_player),
              value: d.target_player,
              blankLabel: "Choose a speaker…",
              draftField: "target_player",
            })}
            <button type="button" class="link-btn" data-open-media-setup="device">Manage speakers &amp; screens</button>
          </div>
          <div class="field">
            <div class="slider-head">
              <label>Default Volume</label>
              <span class="vol-pill" data-vol-readout>${escapeHtml(volText)}</span>
            </div>
            <input type="range" min="0" max="100" step="5" value="${escapeHtml(d.default_volume)}" data-draft-num="default_volume" />
          </div>
          <div class="field">
            <label>Before Audio Action (Optional)</label>
            ${this._renderEntityPicker({
              pickerId: "pre_audio_action",
              items: preActions,
              value: d.pre_audio_action,
              blankLabel: "None",
              draftField: "pre_audio_action",
              showVerbPicker: true,
              defaultVerb: "on",
            })}
          </div>
        </div>
        <span class="hint">When Audio shards are disabled, music/audiobook shards tapped on this device are safely ignored.</span>
      `;
    } else if (this._settingsSubTab === "video") {
      const tvPowers = this._data?.tv_power_entities || [];
      const setup = this._mediaSetup();
      const noScreen = d.video_enabled && !d.video_player && (dev.needs_screen || Boolean(dev.video_player));
      // A screen in the saved list has its own "Also turn on" setting
      const screenListed = !d.video_player || (setup.saved && setup.screens.some((r) => r.entity_id === d.video_player));
      bodyHtml = `
        <label class="toggle-row">
          <span>Enable Video &amp; TV Shards <span style="color:var(--rc-muted);font-size:11px">(Plex films, next episode, random episode)</span></span>
          <span class="toggle-switch"><input type="checkbox" data-draft-bool="video_enabled" ${d.video_enabled ? "checked" : ""} /><span class="toggle-track"></span></span>
        </label>
        <div style="display:flex;flex-direction:column;gap:14px" class="${d.video_enabled ? "" : "muted-block"}">
          <div class="video-scope-card" style="--scope-color:#F59E0B">
            <div class="video-scope-head">
              <span class="video-scope-title">${MONOLINE_ICONS.controls} Screen &amp; Timeout</span>
              <span class="scope-pill">Both Films &amp; TV</span>
            </div>
            <div class="form-grid">
              <div class="field">
                <label>Screen</label>
                ${this._renderEntityPicker({
                  pickerId: "video_player",
                  items: this._roomMediaItems("screens", dev, d.video_player),
                  value: d.video_player,
                  blankLabel: "No screen (films & TV off)",
                  draftField: "video_player",
                })}
                ${noScreen ? `<span class="media-warn" role="status">Choose a screen, or film and TV shards won't play here.</span>` : ""}
                <button type="button" class="link-btn" data-open-media-setup="device">Manage speakers &amp; screens</button>
              </div>
              ${
                screenListed
                  ? ""
                  : `
              <div class="field">
                <label>TV Power Entity (Optional)</label>
                ${this._renderEntityPicker({
                  pickerId: "tv_power_entity",
                  items: tvPowers,
                  value: d.tv_power_entity,
                  blankLabel: "None (rely on HDMI-CEC)",
                  draftField: "tv_power_entity",
                })}
              </div>`
              }
              <div class="field">
                <label>Pause Timeout before Auto-Off (min, 0 = never)</label>
                <input type="number" min="0" max="180" step="1" data-draft-num="video_end_timeout" value="${escapeHtml(d.video_end_timeout)}" />
              </div>
            </div>
          </div>

          <div class="video-scope-card" style="--scope-color:#EF4444">
            <div class="video-scope-head">
              <span class="video-scope-title">${MONOLINE_ICONS.film} Film Mode &amp; Lifecycle</span>
              <span class="scope-pill">Films Only</span>
            </div>
            <div class="form-grid">
              <div class="field">
                <label>Before Film / Film Mode</label>
                ${this._renderEntityPicker({
                  pickerId: "pre_video_action",
                  items: preActions,
                  value: d.pre_video_action,
                  blankLabel: "None",
                  draftField: "pre_video_action",
                  showVerbPicker: true,
                  defaultVerb: "on",
                })}
              </div>
              <div class="field">
                <label>On Film Pause / Shard Removed</label>
                ${this._renderEntityPicker({
                  pickerId: "on_video_pause_action",
                  items: preActions,
                  value: d.on_video_pause_action,
                  blankLabel: "None",
                  draftField: "on_video_pause_action",
                  showVerbPicker: true,
                  defaultVerb: "on",
                })}
              </div>
              <div class="field">
                <label>On Film Finish / Auto-Off</label>
                ${this._renderEntityPicker({
                  pickerId: "on_video_end_action",
                  items: preActions,
                  value: d.on_video_end_action,
                  blankLabel: "None",
                  draftField: "on_video_end_action",
                  showVerbPicker: true,
                  defaultVerb: "off",
                })}
              </div>
              <div class="field">
                <label>Plex Films Library Override</label>
                <input type="text" data-draft-str="plex_films_library" value="${escapeHtml(d.plex_films_library)}" placeholder="Hub default: ${escapeHtml(hub.plex_films_library || "Films")}" />
              </div>
            </div>
          </div>

          <div class="video-scope-card" style="--scope-color:#8B5CF6">
            <div class="video-scope-head">
              <span class="video-scope-title">${MONOLINE_ICONS.tv} TV Show Mode &amp; Lifecycle</span>
              <span class="scope-pill">TV Shows Only</span>
            </div>
            <div class="form-grid">
              <div class="field">
                <label>Before TV Show / TV Mode</label>
                ${this._renderEntityPicker({
                  pickerId: "pre_tv_action",
                  items: preActions,
                  value: d.pre_tv_action,
                  blankLabel: "None",
                  draftField: "pre_tv_action",
                  showVerbPicker: true,
                  defaultVerb: "on",
                })}
              </div>
              <div class="field">
                <label>On TV Pause / Shard Removed</label>
                ${this._renderEntityPicker({
                  pickerId: "on_tv_pause_action",
                  items: preActions,
                  value: d.on_tv_pause_action,
                  blankLabel: "None",
                  draftField: "on_tv_pause_action",
                  showVerbPicker: true,
                  defaultVerb: "on",
                })}
              </div>
              <div class="field">
                <label>On TV Finish / Auto-Off</label>
                ${this._renderEntityPicker({
                  pickerId: "on_tv_end_action",
                  items: preActions,
                  value: d.on_tv_end_action,
                  blankLabel: "None",
                  draftField: "on_tv_end_action",
                  showVerbPicker: true,
                  defaultVerb: "off",
                })}
              </div>
              <div class="field">
                <label>Plex TV Library Override</label>
                <input type="text" data-draft-str="plex_tv_library" value="${escapeHtml(d.plex_tv_library)}" placeholder="Hub default: ${escapeHtml(hub.plex_tv_library || "TV programmes")}" />
              </div>
            </div>
          </div>

          <span class="hint">When a <strong>Before Film</strong> or <strong>Before TV Show</strong> toggle is set to <strong>Turn On</strong>, it automatically turns back <strong>OFF</strong> when playback stops or after the pause timeout — and turns back <strong>ON</strong> if you resume before timeout. Choose <strong>Turn On</strong>, <strong>Turn Off</strong>, or <strong>Toggle</strong> explicitly on any switch/helper.</span>
        </div>
      `;
    } else if (this._settingsSubTab === "lighting") {
      const selectedLightObj = lights.find((l) => l.entity_id === d.led_light) || null;
      const effectList = Array.isArray(selectedLightObj?.effect_list)
        ? selectedLightObj.effect_list
        : [];
      const presetList = selectedLightObj?.presets || [];
      const nonRgb = Boolean(selectedLightObj && selectedLightObj.supports_rgb === false);
      const isFlash = d.led_mode === "flash_restore";

      bodyHtml = `
        <div class="field" style="max-width:480px">
          <label>Status Light (Rune Ring, WLED Strip, or Room Lamp)</label>
          ${this._renderEntityPicker({
            pickerId: "led_light",
            items: lights,
            value: d.led_light,
            blankLabel: "None (no status light)",
            draftField: "led_light",
            rerender: true,
          })}
        </div>
        ${
          d.led_light
            ? `
          ${
            nonRgb
              ? `<div class="test-readout-box"><span class="hint" style="color:var(--t-amber)">This light doesn't report RGB colour support — RuneCast will flash/toggle it safely without sending colour values.</span></div>`
              : ""
          }
          <div class="field" style="max-width:480px">
            <label>Lighting Mode</label>
            <select data-draft-str="led_mode" data-draft-rerender="1">
              <option value="persistent"${!isFlash ? " selected" : ""}>Persistent (stays lit while shard is inserted — best for Rune Rings)</option>
              <option value="flash_restore"${isFlash ? " selected" : ""}>Flash &amp; Restore (pulses colour then restores exact previous state — best for WLED &amp; lamps)</option>
            </select>
          </div>
          <div class="form-grid">
            ${
              isFlash
                ? `
              <div class="field">
                <label>Flash Duration (seconds, 1–15)</label>
                <input type="number" min="1" max="15" step="1" data-draft-num="led_flash_seconds" value="${escapeHtml(d.led_flash_seconds)}" />
              </div>
            `
                : `
              <div class="field">
                <label>When Shard is Removed</label>
                <select data-draft-str="led_idle_action">
                  <option value="off"${d.led_idle_action === "off" ? " selected" : ""}>Turn off</option>
                  <option value="dim_amber"${d.led_idle_action === "dim_amber" ? " selected" : ""}>Dim warm amber glow</option>
                  <option value="keep"${d.led_idle_action === "keep" ? " selected" : ""}>Leave unchanged</option>
                </select>
              </div>
            `
            }
            ${
              effectList.length
                ? `
              <div class="field">
                <label>Optional Light / WLED Effect</label>
                <select data-draft-str="led_effect">
                  <option value=""${!d.led_effect ? " selected" : ""}>None (solid colour)</option>
                  ${effectList
                    .map(
                      (fx) =>
                        `<option value="${escapeHtml(fx)}"${d.led_effect === fx ? " selected" : ""}>${escapeHtml(fx)}</option>`
                    )
                    .join("")}
                </select>
              </div>
            `
                : ""
            }
          </div>
          ${
            presetList.length
              ? `
            <h3 class="settings-heading">WLED Presets</h3>
            <div class="form-grid">
              ${STYLE_CATEGORY_META.map((cat) => {
                const cur = d.led_presets?.[cat.id] || "";
                const names = cur && !presetList.includes(cur) ? [cur, ...presetList] : presetList;
                return `
              <div class="field">
                <label>${escapeHtml(cat.id === "scene" ? "Scenes & Scripts" : cat.label)}</label>
                <select data-led-preset="${cat.id}">
                  <option value="">Category colour</option>
                  ${names.map((p) => `<option value="${escapeHtml(p)}"${p === cur ? " selected" : ""}>${escapeHtml(p)}</option>`).join("")}
                </select>
              </div>`;
              }).join("")}
            </div>
            <span class="hint">Pick a preset saved on your WLED light to use it for that kind of shard instead of the plain colour.</span>
          `
              : ""
          }
          <span class="hint">${
            isFlash
              ? "In <strong>Flash &amp; Restore</strong> mode, RuneCast snapshots brightness, colour, power state, and WLED effect before pulsing — then restores everything exactly how it was."
              : "In <strong>Persistent</strong> mode, the light glows in each RuneShard's category colour (Amber Music, Emerald Audiobook, Crimson Film, Violet TV, Cyan Control, Magenta Scene)."
          }</span>
        `
            : `<span class="hint">Pick a dedicated Rune Ring, WLED strip, or room lamp to give visual scan feedback.</span>`
        }
      `;
    } else {
      bodyHtml = `
        <label class="toggle-row">
          <span>Enable Control &amp; Timer Shards <span style="color:var(--rc-muted);font-size:11px">(Pause, Stop, Play/Pause, Next/Prev, Vol +/-, Sleep 15/30)</span></span>
          <span class="toggle-switch"><input type="checkbox" data-draft-bool="controls_enabled" ${d.controls_enabled ? "checked" : ""} /><span class="toggle-track"></span></span>
        </label>
        <label class="toggle-row">
          <span>Enable Scene &amp; Script Shards <span style="color:var(--rc-muted);font-size:11px">(allow scene.* and script.* shards on this device)</span></span>
          <span class="toggle-switch"><input type="checkbox" data-draft-bool="scenes_enabled" ${d.scenes_enabled ? "checked" : ""} /><span class="toggle-track"></span></span>
        </label>
        <span class="hint">Turn this off on kids' devices so house scenes and scripts can't be triggered by accident.</span>
      `;
    }

    return `
      <div class="card">
        <div class="subtab-bar" role="tablist">
          ${subTabs
            .map(
              (st) => `
            <button type="button" role="tab" class="subtab-btn${this._settingsSubTab === st.id ? " active" : ""}" data-subtab="${escapeHtml(st.id)}">
              ${st.dot === null ? "" : `<span class="status-dot${st.dot ? " on" : ""}"></span>`}
              <span>${escapeHtml(st.label)}</span>
            </button>`
            )
            .join("")}
        </div>
        <div style="display:flex;flex-direction:column;gap:14px">
          ${bodyHtml}
        </div>
        <div class="save-bar">
          <div>${this._settingsDirty ? `<span class="chip chip-dirty">Unsaved changes</span>` : `<span class="hint">All changes synced</span>`}</div>
          <div class="btn-row">
            ${this._settingsDirty ? `<button class="btn" type="button" id="discardDraftBtn">Discard</button>` : ""}
            <button class="btn btn-primary" type="button" id="saveSettingsBtn" data-device-id="${escapeHtml(dev.device_id)}">Save Settings</button>
          </div>
        </div>
      </div>
    `;
  }

  _renderDeviceDetail() {
    const dev = this._findDevice(this._selectedDeviceId);
    if (!dev) return this._renderOverview();

    const shard = this._liveShardForDevice(dev);
    const active = this._resolveActivePlayer(dev, shard, this._activePlayerSlot);
    const visualHtml = catalogProductIconHtml(
      dev.role,
      shard,
      active.stateObj?.state === "playing",
      {
        iconsUrl: this._data?.icons_url || "/runecast-static/icons",
        version: this._data?.version || "",
        size: 56,
      }
    );

    const tabs = [
      { id: "now_playing", label: "Now Playing" },
      ...(dev.has_writer ? [{ id: "forge", label: "Forge Shard" }] : []),
      { id: "settings", label: "Settings" },
    ];
    if (!tabs.some((t) => t.id === this._deviceTab)) this._deviceTab = "now_playing";

    const tabBody =
      this._deviceTab === "forge"
        ? this._renderForgeTab(dev, shard)
        : this._deviceTab === "settings"
        ? this._renderSettingsTab(dev)
        : this._renderNowPlayingTab(dev, shard);

    return `
      <div class="detail-bar">
        <div class="detail-head">
          <button type="button" class="btn" id="backOverviewBtn">${TRANSPORT_ICONS.back} All Devices</button>
          ${visualHtml}
          <div style="min-width:0">
            <h2>${escapeHtml(dev.name)}</h2>
            <p>${escapeHtml(dev.role_label)} · Area: ${escapeHtml(dev.area)}</p>
          </div>
        </div>
        <div class="btn-row">
          <a class="btn btn-sm" id="openHaDeviceLink" data-ha-link href="/config/devices/device/${escapeHtml(dev.device_id)}" title="Open this device in Home Assistant (Wi-Fi, Bluetooth Proxy, ESPHome diagnostics)">HA Device ↗</a>
          ${this._statusChip(active.stateObj?.state || "off", shard, dev.testing_mode)}
        </div>
      </div>
      <div class="tab-bar" role="tablist">
        ${tabs
          .map(
            (t) =>
              `<button type="button" role="tab" class="tab-btn${this._deviceTab === t.id ? " active" : ""}" data-tab="${escapeHtml(t.id)}">${escapeHtml(t.label)}</button>`
          )
          .join("")}
      </div>
      ${this._renderFirmwareNotice(dev)}
      ${tabBody}
    `;
  }

  // ---- Speakers & Screens -------------------------------------------------

  _mediaSetup() {
    return this._data?.media_setup || { saved: false, speakers: [], screens: [], suggested: {}, areas: [] };
  }

  _areaName(areaId) {
    return (this._mediaSetup().areas || []).find((a) => a.id === areaId)?.name || "";
  }

  // Short dropdown list for a reader: its own room first, then the rest by name
  _roomMediaItems(role, dev, current) {
    const setup = this._mediaSetup();
    const rows = [...(setup[role] || [])];
    if (!setup.saved && !setup.filtered) rows.push(...(setup.suggested?.[role] || []));
    if (current && !rows.some((r) => r.entity_id === current)) {
      rows.push({ entity_id: current, name: this._playerName(current), area_id: "", unlisted: true });
    }
    const here = (r) => Boolean(dev?.area_id && r.area_id === dev.area_id);
    return rows
      .sort((a, b) => here(b) - here(a) || a.name.localeCompare(b.name))
      .map((r) => ({
        entity_id: r.entity_id,
        name: r.name,
        kind: r.unlisted && setup.saved ? "Not in your list" : here(r) ? "This room" : this._areaName(r.area_id),
      }));
  }

  _openMediaSetup(returnTo) {
    const setup = this._mediaSetup();
    if (!this._mediaDirty || !this._mediaDraft) {
      this._mediaDraft = structuredClone({ speakers: setup.speakers || [], screens: setup.screens || [] });
      this._mediaDirty = false;
      this._mediaOpenRow = "";
    }
    this._mediaTests = {};
    this._mediaReturn = returnTo;
    this._view = "media";
    this._renderBody();
  }

  _mediaUsers(role, id) {
    const saved = (this._mediaSetup()[role] || []).find((r) => r.id === id);
    if (!saved) return [];
    const field = role === "speakers" ? "target_player" : "video_player";
    return this._allDevices().filter((d) => d[field] === saved.entity_id).map((d) => d.name);
  }

  _renderMediaRow(role, row, idx) {
    const key = `${role}:${row.id}`;
    const open = this._mediaOpenRow === key;
    const isScreen = role === "screens";
    const test = this._mediaTests?.[key];
    const users = this._mediaUsers(role, row.id);
    const field = (name) => `media:${role}:${idx}:${name}`;
    const kinds = { apple_tv: "Apple TV", android_tv: "Android / Google TV", direct: "Plex directly" };
    const sub = [
      this._areaName(row.area_id) || "No room",
      isScreen ? kinds[row.kind] : "",
      users.length ? `Used by ${users.join(", ")}` : "Not used yet",
    ].filter(Boolean);
    const areas = this._mediaSetup().areas || [];
    const players = this._data.all_media_players || [];
    const missing = !this._stateObj(row.entity_id);

    const form = !open
      ? ""
      : `
      <div class="media-row-form">
        <div class="form-grid">
          <div class="field">
            <label for="${escapeHtml(field("name"))}">Name</label>
            <input type="text" id="${escapeHtml(field("name"))}" name="${escapeHtml(field("name"))}" maxlength="60" value="${escapeHtml(row.name)}" />
          </div>
          <div class="field">
            <label for="${escapeHtml(field("area_id"))}">Room</label>
            <select id="${escapeHtml(field("area_id"))}" name="${escapeHtml(field("area_id"))}">
              <option value="">No room</option>
              ${areas.map((a) => `<option value="${escapeHtml(a.id)}"${a.id === row.area_id ? " selected" : ""}>${escapeHtml(a.name)}</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label>${isScreen ? "TV or box" : "Player"}</label>
            ${this._renderEntityPicker({
              pickerId: field("entity_id"),
              items: players,
              value: row.entity_id,
              blankLabel: "Choose a player…",
              formName: field("entity_id"),
            })}
          </div>
          ${
            !isScreen
              ? ""
              : `
          <div class="field">
            <label for="${escapeHtml(field("kind"))}">How it plays films</label>
            <select id="${escapeHtml(field("kind"))}" name="${escapeHtml(field("kind"))}">
              <option value="apple_tv"${row.kind === "apple_tv" ? " selected" : ""}>Plex on an Apple TV</option>
              <option value="android_tv"${row.kind === "android_tv" ? " selected" : ""}>Plex on an Android or Google TV</option>
              <option value="direct"${row.kind === "direct" ? " selected" : ""}>This player is Plex already</option>
            </select>
          </div>
          ${
            row.kind === "direct"
              ? ""
              : `
          <div class="field">
            <label>Remote</label>
            ${this._renderEntityPicker({
              pickerId: field("remote"),
              items: this._data.remotes || [],
              value: row.remote,
              blankLabel: "Find automatically",
              formName: field("remote"),
            })}
          </div>
          <div class="field">
            <label>Plex app on this screen</label>
            ${this._renderEntityPicker({
              pickerId: field("plex_player"),
              items: this._mediaSetup().plex_players || [],
              value: row.plex_player,
              blankLabel: "Find automatically",
              formName: field("plex_player"),
            })}
          </div>`
          }
          <div class="field">
            <label>Also turn on (optional)</label>
            ${this._renderEntityPicker({
              pickerId: field("power_entity"),
              items: this._data.tv_power_entities || [],
              value: row.power_entity,
              blankLabel: "Nothing",
              formName: field("power_entity"),
            })}
          </div>`
          }
        </div>
        ${
          isScreen && row.kind !== "direct"
            ? `<span class="hint">If you have more than one ${row.kind === "apple_tv" ? "Apple TV" : "Android TV"}, choose the Plex app too, so films start on the right one.</span>`
            : ""
        }
      </div>`;

    return `
      <div class="media-row${open ? " is-open" : ""}" data-media-row="${escapeHtml(key)}">
        <div class="media-row-head">
          <span class="media-row-icon">${isScreen ? MONOLINE_ICONS.tv : MONOLINE_ICONS.music}</span>
          <div class="media-row-text">
            <strong>${escapeHtml(row.name)}</strong>
            <span>${escapeHtml(sub.join(" · "))}</span>
            ${missing ? `<span class="media-warn">Home Assistant can't find this player. Edit it to choose another.</span>` : ""}
          </div>
          <div class="btn-row">
            <button type="button" class="btn btn-sm" data-media-test="${escapeHtml(key)}" ${test?.busy ? "disabled" : ""} aria-label="Test ${escapeHtml(row.name)}">${test?.busy ? "Testing…" : "Test"}</button>
            <button type="button" class="btn btn-sm" data-media-edit="${escapeHtml(key)}" aria-expanded="${open}" aria-label="${open ? "Close" : "Edit"} ${escapeHtml(row.name)}">${open ? "Close" : "Edit"}</button>
            <button type="button" class="btn btn-sm btn-danger" data-media-remove="${escapeHtml(key)}" aria-label="Remove ${escapeHtml(row.name)}">Remove</button>
          </div>
        </div>
        <div class="media-test${test?.ok === false ? " is-bad" : ""}" role="status">${escapeHtml(test?.message || "")}</div>
        ${form}
      </div>`;
  }

  _renderMediaSection(role) {
    const isScreen = role === "screens";
    const rows = this._mediaDraft[role];
    const used = new Set(rows.map((r) => r.entity_id));
    const setup = this._mediaSetup();
    // After a save, anything removed is offered again
    const suggestions = (setup.suggested?.[role] || []).filter((r) => !used.has(r.entity_id));
    const noun = isScreen ? "screen" : "speaker";
    const others = (this._data.all_media_players || []).filter((p) => !used.has(p.entity_id));
    return `
      <div class="hub-scope-card" style="--scope-color:${isScreen ? "#8B5CF6" : "#F59E0B"}">
        <div class="video-scope-head">
          <span class="video-scope-title">${isScreen ? MONOLINE_ICONS.tv : MONOLINE_ICONS.music} ${isScreen ? "Screens" : "Speakers"}</span>
          <span class="scope-pill">${rows.length} in your list</span>
        </div>
        ${rows.length ? `<div class="media-list">${rows.map((r, i) => this._renderMediaRow(role, r, i)).join("")}</div>` : `<span class="hint">No ${noun}s yet. Add one below.</span>`}
        ${
          suggestions.length
            ? `
        <div class="media-suggest">
          <div class="media-suggest-head">
            <h3 class="settings-heading">Suggested</h3>
            ${suggestions.length > 1 ? `<button type="button" class="btn btn-sm" data-media-add-all="${role}">Add all ${suggestions.length}</button>` : ""}
          </div>
          <div class="media-chips">
            ${suggestions
              .map((r) => {
                const room = this._areaName(r.area_id);
                return `<button type="button" class="media-chip" data-media-add="${role}" data-entity="${escapeHtml(r.entity_id)}">+ ${escapeHtml(r.name)}${room ? ` <span>${escapeHtml(room)}</span>` : ""}</button>`;
              })
              .join("")}
          </div>
        </div>`
            : ""
        }
        <div class="field">
          <label>Add another ${noun}</label>
          ${this._renderEntityPicker({
            pickerId: `media_new_${role}`,
            items: others,
            value: "",
            blankLabel: "Search every player in Home Assistant…",
            formName: `media-new:${role}`,
          })}
        </div>
      </div>`;
  }

  _renderMediaView() {
    const setup = this._mediaSetup();
    return `
      <div class="detail-bar">
        <div class="detail-head">
          <button type="button" class="btn" id="mediaBackBtn">${TRANSPORT_ICONS.back} ${this._mediaReturn === "device" ? "Device" : "Hub Settings"}</button>
          <div>
            <h2>Speakers &amp; Screens</h2>
            <p>Set each one up once, then pick it from a short list on every device</p>
          </div>
        </div>
      </div>
      <div class="hub-grid">
        ${setup.saved ? "" : `<div class="media-intro">Your devices already use the players listed here. Add any others you want, rename them if you like, then save.</div>`}
        ${this._renderMediaSection("speakers")}
        ${this._renderMediaSection("screens")}
        <div class="save-bar" style="padding:14px 18px;border-radius:14px;background:var(--rc-surface);border:1px solid var(--rc-border-subtle)">
          <div>${this._mediaDirty ? `<span class="chip chip-dirty">Unsaved changes</span>` : `<span class="hint">${setup.saved ? "Saved" : "Not saved yet"}</span>`}</div>
          <div class="btn-row">
            <button class="btn" type="button" id="mediaCancelBtn">Cancel</button>
            <button class="btn btn-primary" type="button" id="mediaSaveBtn">Save list</button>
          </div>
        </div>
      </div>`;
  }

  _bindMediaView() {
    const root = this.shadowRoot;
    root.querySelectorAll("[data-open-media-setup]").forEach((btn) => {
      btn.addEventListener("click", () => this._openMediaSetup(btn.dataset.openMediaSetup));
    });
    if (this._view !== "media" || !this._mediaDraft) return;

    const find = (key) => {
      const [role, ...rest] = key.split(":");
      const id = rest.join(":");
      return { role, id, row: this._mediaDraft[role].find((r) => r.id === id) };
    };
    const changed = () => {
      this._mediaDirty = true;
      this._renderBody();
    };
    const add = (role, entityId) => {
      const known = (this._mediaSetup().suggested?.[role] || []).find((r) => r.entity_id === entityId);
      const info = (this._data.all_media_players || []).find((p) => p.entity_id === entityId);
      const list = this._mediaDraft[role];
      const id = list.some((r) => r.id === entityId) ? `${entityId}#${Date.now()}` : entityId;
      list.push(
        known
          ? { ...known, id }
          : {
              id,
              entity_id: entityId,
              name: info?.name || entityId,
              area_id: info?.area_id || "",
              ...(role === "screens"
                ? {
                    kind: info?.screen_kind || "direct",
                    remote: "",
                    plex_player: "",
                    power_entity: "",
                  }
                : {}),
            }
      );
      return `${role}:${id}`;
    };
    const leave = () => {
      this._mediaDirty = false;
      this._mediaDraft = null;
      this._view = this._mediaReturn === "device" && this._findDevice(this._selectedDeviceId) ? "device" : "hub";
      this._renderBody();
    };

    root.getElementById("mediaBackBtn")?.addEventListener("click", () => {
      if (this._mediaDirty && !confirm("Leave without saving your changes?")) return;
      leave();
    });
    root.getElementById("mediaCancelBtn")?.addEventListener("click", leave);
    root.querySelectorAll("[data-media-edit]").forEach((btn) =>
      btn.addEventListener("click", () => {
        const key = btn.dataset.mediaEdit;
        this._mediaOpenRow = this._mediaOpenRow === key ? "" : key;
        this._renderBody();
        this.shadowRoot.querySelector(`[data-media-edit="${CSS.escape(key)}"]`)?.focus();
      })
    );
    root.querySelectorAll("[data-media-remove]").forEach((btn) =>
      btn.addEventListener("click", () => {
        const { role, id, row } = find(btn.dataset.mediaRemove);
        const users = this._mediaUsers(role, id);
        if (users.length) {
          this._showToast(`${row.name} is used by ${users.join(", ")}. Choose another there first.`, true);
          return;
        }
        this._mediaDraft[role] = this._mediaDraft[role].filter((r) => r !== row);
        changed();
      })
    );
    root.querySelectorAll("[data-media-add]").forEach((btn) =>
      btn.addEventListener("click", () => {
        add(btn.dataset.mediaAdd, btn.dataset.entity);
        changed();
      })
    );
    root.querySelectorAll("[data-media-add-all]").forEach((btn) =>
      btn.addEventListener("click", () => {
        const role = btn.dataset.mediaAddAll;
        const used = new Set(this._mediaDraft[role].map((r) => r.entity_id));
        for (const r of this._mediaSetup().suggested?.[role] || []) {
          if (!used.has(r.entity_id)) add(role, r.entity_id);
        }
        changed();
      })
    );
    root.querySelectorAll('[name^="media-new:"]').forEach((el) =>
      el.addEventListener("change", () => {
        if (!el.value) return;
        this._mediaOpenRow = add(el.name.split(":")[1], el.value);
        changed();
      })
    );
    root.querySelectorAll('[name^="media:"]').forEach((el) => {
      const [, role, idx, name] = el.name.split(":");
      const row = this._mediaDraft[role][Number(idx)];
      if (name === "name") {
        el.addEventListener("input", () => {
          row.name = el.value;
          this._mediaDirty = true;
          const bar = root.querySelector(".save-bar > div:first-child");
          if (bar) bar.innerHTML = `<span class="chip chip-dirty">Unsaved changes</span>`;
        });
        return;
      }
      el.addEventListener("change", () => {
        if (name === "entity_id") {
          const clash = this._mediaDraft[role].some((r) => r !== row && r.entity_id === el.value);
          if (!el.value || clash) {
            if (clash) this._showToast("That player is already in your list", true);
            this._renderBody();
            return;
          }
          // These belonged to the old player
          if (role === "screens") {
            const info = (this._data.all_media_players || []).find((p) => p.entity_id === el.value);
            Object.assign(row, { remote: "", plex_player: "", kind: info?.screen_kind || "direct" });
          }
        }
        row[name] = el.value;
        changed();
      });
    });
    root.querySelectorAll("[data-media-test]").forEach((btn) =>
      btn.addEventListener("click", async () => {
        const key = btn.dataset.mediaTest;
        const { role, row } = find(key);
        const isScreen = role === "screens";
        const tests = this._mediaTests;
        tests[key] = {
          busy: true,
          message: !isScreen ? "Playing a short sound…" : row.kind === "direct" ? "Checking…" : "Opening Plex. This can take up to 3 minutes…",
        };
        this._renderBody();
        try {
          const res = await this._hass.callWS({ type: "runecast/test_media", role: isScreen ? "screen" : "speaker", item: row });
          tests[key] = { ok: res.ok, message: res.message };
        } catch (err) {
          tests[key] = { ok: false, message: err?.message || "The test didn't work" };
        }
        // Only touch the result, so typing elsewhere on the page isn't interrupted
        const host = this.shadowRoot.querySelector(`[data-media-row="${CSS.escape(key)}"]`);
        if (this._view !== "media" || !host) return;
        const out = host.querySelector(".media-test");
        out.textContent = tests[key].message;
        out.classList.toggle("is-bad", !tests[key].ok);
        const testBtn = host.querySelector("[data-media-test]");
        testBtn.disabled = false;
        testBtn.textContent = "Test";
      })
    );
    root.getElementById("mediaSaveBtn")?.addEventListener("click", async (ev) => {
      const blank = [...this._mediaDraft.speakers, ...this._mediaDraft.screens].find((r) => !r.name.trim());
      if (blank) {
        this._showToast("Every speaker and screen needs a name", true);
        return;
      }
      ev.currentTarget.disabled = true;
      try {
        await this._hass.callWS({ type: "runecast/save_media_setup", ...this._mediaDraft });
        // Keep unsaved device settings pointing at a player that was swapped
        for (const [role, field] of [["speakers", "target_player"], ["screens", "video_player"]]) {
          const old = (this._mediaSetup()[role] || []).find((r) => r.entity_id === this._settingsDraft?.[field]);
          const now = old && this._mediaDraft[role].find((r) => r.id === old.id);
          if (now) this._settingsDraft[field] = now.entity_id;
        }
        this._showToast("Speakers & Screens saved");
        leave();
        await this._loadOverview();
      } catch (err) {
        this._showToast(`Error: ${err?.message || "Save failed"}`, true);
        this._renderBody();
      }
    });
  }

  _renderHubView() {
    const hub = this._data.hub;
    const lights = this._data.lights || [];
    const buttons = this._data.buttons || [];
    const setup = this._mediaSetup();

    return `
      <div class="detail-bar">
        <div class="detail-head">
          <button type="button" class="btn" id="backOverviewBtn">${TRANSPORT_ICONS.back} All Devices</button>
          <div>
            <h2>Hub Settings</h2>
            <p>${escapeHtml(hub.title)} — system-wide defaults &amp; integrations</p>
          </div>
        </div>
        <button type="button" class="btn" id="hubOpenDefaultsBtn">🎨 Default Shard Styles</button>
      </div>
      <div class="hub-scope-card media-link-card" style="--scope-color:#22C55E">
        <div class="media-row-text">
          <strong>Speakers &amp; Screens</strong>
          <span>${setup.saved ? `${setup.speakers.length} speaker${setup.speakers.length === 1 ? "" : "s"} and ${setup.screens.length} screen${setup.screens.length === 1 ? "" : "s"} set up` : "Choose the speakers and TVs your shards can play on, and test them"}</span>
        </div>
        <button type="button" class="btn${setup.saved ? "" : " btn-primary"}" data-open-media-setup="hub">${setup.saved ? "Manage" : "Set up"}</button>
      </div>
      <form id="hubSettingsForm" class="hub-grid">
        <div class="hub-scope-card" style="--scope-color:#F59E0B">
          <div class="video-scope-head">
            <span class="video-scope-title">${MONOLINE_ICONS.music} Audio Defaults</span>
            <span class="scope-pill">System Default</span>
          </div>
          <div class="form-grid">
            <div class="field">
              <label>Default Speaker</label>
              ${this._renderEntityPicker({
                pickerId: "hub_default_player",
                items: this._roomMediaItems("speakers", null, hub.default_player),
                value: hub.default_player,
                blankLabel: "Select a media player…",
                formName: "default_player",
              })}
            </div>
            <div class="field">
              <label>Scan Debounce (seconds)</label>
              <input type="number" name="debounce_seconds" min="0" max="30" step="1" value="${escapeHtml(hub.debounce_seconds)}" />
            </div>
          </div>
          <label class="toggle-row">
            <span>Default Runebound Mode <span style="color:var(--rc-muted);font-size:11px">(pause when RuneShard is lifted)</span></span>
            <span class="toggle-switch">
              <input type="checkbox" name="runebound_mode" ${hub.runebound_mode ? "checked" : ""} />
              <span class="toggle-track"></span>
            </span>
          </label>
          <label class="toggle-row">
            <span>Refuse MIFARE Classic Cards <span style="color:var(--rc-muted);font-size:11px">(they can only be linked, not written; when on, they won&rsquo;t play on any reader)</span></span>
            <span class="toggle-switch">
              <input type="checkbox" name="refuse_mifare_classic" ${hub.refuse_mifare_classic ? "checked" : ""} />
              <span class="toggle-track"></span>
            </span>
          </label>
        </div>

        <div class="hub-scope-card" style="--scope-color:#8B5CF6">
          <div class="video-scope-head">
            <span class="video-scope-title">${MONOLINE_ICONS.film} Video &amp; Plex Integration</span>
            <span class="scope-pill">Films &amp; TV</span>
          </div>
          <div class="form-grid">
            <div class="field">
              <label>Plex Films Library</label>
              <input type="text" name="plex_films_library" value="${escapeHtml(hub.plex_films_library)}" />
            </div>
            <div class="field">
              <label>Plex TV Library</label>
              <input type="text" name="plex_tv_library" value="${escapeHtml(hub.plex_tv_library)}" />
            </div>
            <div class="field">
              <label>Plex Scan Clients Button</label>
              ${this._renderEntityPicker({
                pickerId: "hub_plex_scan_button",
                items: buttons,
                value: hub.plex_scan_button,
                blankLabel: "None",
                formName: "plex_scan_button",
              })}
            </div>
          </div>
        </div>

        <div class="hub-scope-card" style="--scope-color:#06B6D4">
          <div class="video-scope-head">
            <span class="video-scope-title">${MONOLINE_ICONS.scene} Hardware &amp; Lighting Defaults</span>
            <span class="scope-pill">Status Rings</span>
          </div>
          <div class="form-grid">
            <div class="field">
              <label>Default RGB Rune Ring / Status Light</label>
              ${this._renderEntityPicker({
                pickerId: "hub_led_light",
                items: lights,
                value: hub.led_light,
                blankLabel: "None",
                formName: "led_light",
              })}
            </div>
          </div>
          <span class="hint">Per-device settings in each RuneBox, RuneTap, or RuneForge override these defaults whenever set.</span>
        </div>

        <div class="save-bar" style="padding:14px 18px;border-radius:14px;background:var(--rc-surface);border:1px solid var(--rc-border-subtle)">
          <span class="hint">Changes apply immediately across RuneCast</span>
          <div class="btn-row">
            <button class="btn" type="button" id="cancelHubEditBtn">Cancel</button>
            <button class="btn btn-primary" type="submit">Save Hub Settings</button>
          </div>
        </div>
      </form>
    `;
  }

  _renderLibraryView() {
    const items = this._filteredLibraryItems();
    const devices = this._allDevices();
    if (!this._libraryCastTarget && devices.length) {
      this._libraryCastTarget = `device:${devices[0].device_id}`;
    }
    const players = this._data?.media_players || [];
    const castOpts = [
      ...devices.map(
        (d) =>
          `<option value="device:${escapeHtml(d.device_id)}"${this._libraryCastTarget === `device:${d.device_id}` ? " selected" : ""}>Room: ${escapeHtml(d.name)}</option>`
      ),
      ...players.map(
        (p) =>
          `<option value="player:${escapeHtml(p.entity_id)}"${this._libraryCastTarget === `player:${p.entity_id}` ? " selected" : ""}>Player: ${escapeHtml(p.name)}</option>`
      ),
    ].join("");

    const selectedCount = this._librarySelectedIds.size;
    const printLabel = selectedCount > 0 ? `🖨 Print A4 (${selectedCount})` : `🖨 Print A4 (Up to 9)`;

    const allTags = this._allLibraryTags();
    const cardsHtml = items.length
      ? `<div class="lib-grid">${items
          .map((item) => {
            const meta = CATEGORY_META[item.action_type] || { color: "#F59E0B", label: item.action_type };
            const isSel = this._librarySelectedIds.has(item.id);
            const confirmingDel = this._libraryDeleteConfirmId === item.id;
            const itemTags = Array.isArray(item.tags) ? item.tags.slice(0, 4) : [];
            return `
              <div class="lib-card${isSel ? " is-selected" : ""}">
                <div class="lib-card-main">
                  <div class="lib-rail">
                    <input type="checkbox" class="lib-select-check" data-select-shard="${escapeHtml(item.id)}" ${isSel ? "checked" : ""} title="Select for A4 print sheet" />
                    <div class="lib-rail-actions">
                      <button type="button" class="btn fav-btn${item.favorite ? " is-fav" : ""}" data-fav-shard="${escapeHtml(item.id)}" title="${item.favorite ? "Remove from Favourites" : "Add to Favourites"}">${item.favorite ? "★" : "☆"}</button>
                      <button type="button" class="btn btn-primary" data-cast-shard="${escapeHtml(item.id)}" title="Cast to selected room">▶</button>
                      <button type="button" class="btn" data-forge-shard="${escapeHtml(item.id)}" title="Reforge on RuneForge">✦</button>
                      <button type="button" class="btn" data-edit-shard="${escapeHtml(item.id)}" title="Edit in Shard Studio">🎨</button>
                      <button type="button" class="btn btn-danger" data-ask-del-shard="${escapeHtml(item.id)}" title="Delete from Library">🗑</button>
                    </div>
                  </div>
                  <div class="lib-face-wrap">
                    <div class="lib-face tilt-card" data-open-shard="${escapeHtml(item.id)}" title="Open Shard Info">
                      <canvas class="lib-face-canvas" width="319" height="506" data-lib-canvas-id="${escapeHtml(item.id)}"></canvas>
                    </div>
                  </div>
                </div>
                ${
                  confirmingDel
                    ? `
                  <div class="btn-row">
                    <button type="button" class="btn btn-danger-solid btn-sm btn-grow" data-confirm-del-shard="${escapeHtml(item.id)}">Confirm Delete</button>
                    <button type="button" class="btn btn-sm" data-cancel-del-shard>Cancel</button>
                  </div>
                `
                    : ""
                }
                <div class="lib-meta-row">
                  <span>${escapeHtml(meta.label)}</span>
                  ${item.uid ? `<span class="lib-uid-pill" title="Bound read-only NFC UID">${escapeHtml(item.uid)}</span>` : ""}
                </div>
                <div class="lib-wf-row">
                  <button type="button" class="wf-badge ${item.burned_at ? "is-burned" : "is-unburned"}" data-toggle-burned="${escapeHtml(item.id)}" title="${item.burned_at ? `Forged ${item.burned_at} — click to clear` : "Click to mark forged"}">${item.burned_at ? "✓ Forged" : "● Not Forged"}</button>
                  <button type="button" class="wf-badge ${item.printed_at ? "is-printed" : ""}" data-toggle-printed="${escapeHtml(item.id)}" title="${item.printed_at ? `Printed ${item.printed_at} — click to clear` : "Click to mark printed"}">${item.printed_at ? "🖨 Printed" : "Print Queue"}</button>
                  ${itemTags.map((t) => `<span class="lib-tag-pill">#${escapeHtml(t)}</span>`).join("")}
                </div>
                ${
                  item.last_seen_at
                    ? `<div class="lib-seen-line" title="${escapeHtml(item.last_seen_at)}">📍 Last seen: ${escapeHtml(item.last_seen_room || "Room")} · ${escapeHtml(this._formatRelativeTime(item.last_seen_at))}</div>`
                    : ""
                }
              </div>
            `;
          })
          .join("")}</div>`
      : this._libraryLoading
      ? `<div class="empty-card">Loading RuneShard Library…</div>`
      : `
        <div class="empty-card">
          <span>${this._library.length ? "No shards match your current search or filter." : "Your RuneShard Library is empty. Save shards from RuneForge, scan one, or design a printable one now."}</span>
          <button class="btn btn-primary" type="button" id="libEmptyNewBtn">+ Create Your First RuneShard</button>
        </div>
      `;

    const defaultsPanelHtml = this._showDefaultStylesPanel
      ? (() => {
          if (!this._defaultStylesDraft) this._initDefaultStylesDraft();
          const draft = this._defaultStylesDraft;
          return `
            <div class="card" style="gap:14px;padding:18px 20px">
              <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap">
                <div>
                  <h3 class="settings-heading">Default Shard Style per Type</h3>
                  <span class="hint">Applied automatically whenever you create a new RuneShard of each category.</span>
                </div>
                <button type="button" class="btn btn-sm" id="libDefaultsCloseBtn">Close</button>
              </div>
              <div class="defaults-grid">
                ${STYLE_CATEGORY_META.map((cat) => {
                  const s = draft[cat.id] || this._defaultStyleForCategory(cat.id);
                  const effAccent = s.accent || cat.color;
                  return `
                    <div class="defaults-card" style="--def-color:${escapeHtml(cat.color)}">
                      <div class="defaults-head">${MONOLINE_ICONS[cat.icon] || ""}<span>${escapeHtml(cat.label)}</span></div>
                      <div class="field">
                        <label>Layout</label>
                        <select data-def-cat="${escapeHtml(cat.id)}" data-def-key="layout">
                          <option value="obsidian"${s.layout === "obsidian" ? " selected" : ""}>Obsidian Frame</option>
                          <option value="cinema"${s.layout === "cinema" ? " selected" : ""}>Cinema Poster</option>
                          <option value="poster"${s.layout === "poster" ? " selected" : ""}>Full-Bleed Poster</option>
                          <option value="light"${s.layout === "light" ? " selected" : ""}>Minimalist Light</option>
                        </select>
                      </div>
                      <div class="field">
                        <label>Artwork Fit</label>
                        <select data-def-cat="${escapeHtml(cat.id)}" data-def-key="fit">
                          <option value="auto"${s.fit === "auto" ? " selected" : ""}>Auto (Smart)</option>
                          <option value="contain"${s.fit === "contain" ? " selected" : ""}>Fit Full Art</option>
                          <option value="cover"${s.fit === "cover" ? " selected" : ""}>Fill / Crop</option>
                        </select>
                      </div>
                      <div class="defaults-checks">
                        <label><input type="checkbox" data-def-cat="${escapeHtml(cat.id)}" data-def-bool="show_title" ${s.show_title ? "checked" : ""} /> Title</label>
                        <label><input type="checkbox" data-def-cat="${escapeHtml(cat.id)}" data-def-bool="show_subtitle" ${s.show_subtitle ? "checked" : ""} /> Subtitle</label>
                      </div>
                      <div class="color-row">
                        <input type="color" data-def-cat="${escapeHtml(cat.id)}" data-def-color="accent" value="${escapeHtml(effAccent)}" />
                        <button type="button" class="btn btn-sm" data-def-accent-auto="${escapeHtml(cat.id)}">${s.accent ? "Reset Auto" : "Auto Colour"}</button>
                      </div>
                    </div>
                  `;
                }).join("")}
              </div>
              <div class="save-bar" style="padding-top:12px">
                <button type="button" class="btn btn-sm" id="libDefaultsResetBtn">Reset Built-In Defaults</button>
                <button type="button" class="btn btn-primary btn-sm" id="libDefaultsSaveBtn">Save Default Styles</button>
              </div>
            </div>
          `;
        })()
      : "";

    return `
      <div class="detail-bar">
        <div class="detail-head">
          <button type="button" class="btn" id="backOverviewBtn">${TRANSPORT_ICONS.back} All Devices</button>
          <div>
            <h2>RuneShard Library</h2>
            <p>${this._library.length} saved shard${this._library.length === 1 ? "" : "s"} · Ready to cast, reforge, UID-bind &amp; print</p>
          </div>
        </div>
        <div class="btn-row">
          <button class="btn" type="button" id="libExportBtn" title="Download Library JSON backup">↓ Export</button>
          <button class="btn${this._showImportPanel ? " is-active" : ""}" type="button" id="libImportToggleBtn" title="Restore or merge a Library JSON backup">↑ Import</button>
          <button class="btn${this._showDefaultStylesPanel ? " is-active" : ""}" type="button" id="libDefaultsBtn">⚙ Default Styles</button>
          <button class="btn${this._showPrintShop ? " is-active" : ""}" type="button" id="libPrintBtn">${escapeHtml(printLabel)}</button>
          <button class="btn btn-primary" type="button" id="libNewBtn">+ New Shard</button>
        </div>
      </div>
      ${
        this._showImportPanel
          ? `
        <div class="card" style="gap:12px;padding:16px 20px;border:1px solid rgba(56,189,248,0.38)">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap">
            <div>
              <h3 class="settings-heading">Import Library JSON Backup</h3>
              <span class="hint">Safe Merge is selected by default (adds new shards and updates matching IDs without deleting existing shards).</span>
            </div>
            <button type="button" class="btn btn-sm" id="libImportCloseBtn">Close</button>
          </div>
          <div class="field">
            <label>Choose JSON Backup File</label>
            <input type="file" id="libImportFile" accept=".json,application/json" />
          </div>
          <div class="field">
            <label>Or Paste Backup JSON</label>
            <textarea id="libImportTextarea" rows="5" placeholder='{"format":"runecast-library","items":[...]}' style="font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:11px"></textarea>
          </div>
          <label class="check-line">
            <input type="checkbox" id="libImportReplace" />
            <span>Replace entire Library (unchecked = Safe Merge: add new &amp; update matching IDs)</span>
          </label>
          <div class="btn-row">
            <button type="button" class="btn btn-primary btn-sm" id="libImportRunBtn">Import Library</button>
          </div>
        </div>
      `
          : ""
      }
      ${
        this._showPrintShop
          ? `
        <div class="card print-shop-card">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap">
            <div>
              <h3 class="settings-heading">A4 Print Shop (300 DPI · 9-Up)</h3>
              <span class="hint">Print at 100% scale. Export Fronts and #S8 Unified Backs as separate sticker sheets.</span>
            </div>
            <button type="button" class="btn btn-sm" id="printShopCloseBtn">Close</button>
          </div>
          <div style="display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap">
            <div class="field" style="gap:6px">
              <label>Shard Sizing Mode</label>
              <div class="layout-pills">
                <button type="button" class="subtab-btn${this._printSizingMode === "bleed" ? " active" : ""}" data-print-sizing="bleed">Exact + 1.5 mm Bleed</button>
                <button type="button" class="subtab-btn${this._printSizingMode === "inset" ? " active" : ""}" data-print-sizing="inset">Anti-Peel Inset (83.6×52 mm)</button>
                <button type="button" class="subtab-btn${this._printSizingMode === "exact" ? " active" : ""}" data-print-sizing="exact">Exact CR80 (85.6×54 mm)</button>
              </div>
            </div>
            <label class="toggle-row" style="padding:8px 12px">
              <span style="font-size:12px">Corner Crop Marks</span>
              <span class="toggle-switch">
                <input type="checkbox" id="printShopCropMarks" ${this._printCropMarks !== false ? "checked" : ""} />
                <span class="toggle-track"></span>
              </span>
            </label>
          </div>
          <div class="btn-row">
            <button type="button" class="btn btn-primary" id="printShopFrontsBtn">🖨 Download Fronts (${selectedCount > 0 ? Math.min(9, selectedCount) : Math.min(9, items.length)}/9)</button>
            <button type="button" class="btn" id="printShopBacksBtn">🖨 Download #S8 Backs (9/9)</button>
          </div>
        </div>
      `
          : ""
      }
      ${defaultsPanelHtml}
      <div class="card" style="gap:14px;padding:18px 20px">
        <div class="lib-toolbar">
          <input type="text" class="lib-search" id="libSearchInput" placeholder="Search title, media, subtitle, or NFC UID…" value="${escapeHtml(this._libraryQuery)}" />
          <select class="lib-cast-select" id="libCastTarget" title="Cast target room or player">${castOpts}</select>
        </div>
        <div class="lib-pills">
          ${LIBRARY_CATEGORIES.map(
            (c) =>
              `<button type="button" class="subtab-btn${this._libraryCategory === c.id ? " active" : ""}" data-lib-cat="${escapeHtml(c.id)}">${escapeHtml(c.label)}</button>`
          ).join("")}
        </div>
        <div class="lib-pills">
          ${[
            { id: "all", label: "All Status" },
            { id: "favorites", label: "★ Favourites" },
            { id: "unburned", label: "Needs Forging" },
            { id: "unprinted", label: "Needs Printing" },
          ]
            .map(
              (w) =>
                `<button type="button" class="subtab-btn${(this._libraryWorkflowFilter || "all") === w.id ? " active" : ""}" data-lib-wf="${escapeHtml(w.id)}">${escapeHtml(w.label)}</button>`
            )
            .join("")}
          ${allTags
            .map(
              (t) =>
                `<button type="button" class="subtab-btn${(this._libraryTagFilter || "").toLowerCase() === t.toLowerCase() ? " active" : ""}" data-lib-tag="${escapeHtml(t)}">#${escapeHtml(t)}</button>`
            )
            .join("")}
        </div>
      </div>
      ${cardsHtml}
    `;
  }

  _renderShardDetailView() {
    const item = (this._library || []).find((it) => it.id === this._selectedShardId);
    if (!item) {
      return `
        <div class="detail-bar">
          <div class="detail-head">
            <button type="button" class="btn" id="sdBackLibraryBtn">${TRANSPORT_ICONS.back} Library</button>
            <div><h2>Shard Info</h2><p>Shard not found in Library</p></div>
          </div>
        </div>
        <div class="empty-card">
          <span>This RuneShard may have been deleted or not loaded yet.</span>
          <button type="button" class="btn btn-primary" id="sdBackLibraryBtn2">Back to Library</button>
        </div>
      `;
    }

    const meta = CATEGORY_META[item.action_type] || { color: "#F59E0B", label: item.action_type };
    const devices = this._allDevices();
    if (!this._libraryCastTarget && devices.length) {
      this._libraryCastTarget = `device:${devices[0].device_id}`;
    }
    const players = this._data?.media_players || [];
    const castOpts = [
      ...devices.map(
        (d) =>
          `<option value="device:${escapeHtml(d.device_id)}"${this._libraryCastTarget === `device:${d.device_id}` ? " selected" : ""}>Room: ${escapeHtml(d.name)}</option>`
      ),
      ...players.map(
        (p) =>
          `<option value="player:${escapeHtml(p.entity_id)}"${this._libraryCastTarget === `player:${p.entity_id}` ? " selected" : ""}>Player: ${escapeHtml(p.name)}</option>`
      ),
    ].join("");

    const vol = Number(item.volume || 0);
    const sleepMin = Number(item.sleep_minutes || 0);
    const spk = String(item.speaker_override || "").trim();
    const rawNdef = actionRecord(item);
    const byteLen = computeNdefByteLen(item);
    const tags = Array.isArray(item.tags) ? item.tags : [];
    const lastSeenText = item.last_seen_at
      ? `${item.last_seen_room || "Unknown room"} · ${this._formatRelativeTime(item.last_seen_at)}`
      : "Never scanned yet";

    return `
      <div class="detail-bar">
        <div class="detail-head">
          <button type="button" class="btn" id="sdBackLibraryBtn">${TRANSPORT_ICONS.back} Library</button>
          <div>
            <h2>${escapeHtml(item.title || item.media)}</h2>
            <p>${escapeHtml([item.subtitle || "", meta.label].filter(Boolean).join(" · "))}</p>
          </div>
        </div>
        <div class="btn-row">
          <button type="button" class="btn fav-btn${item.favorite ? " is-fav" : ""}" data-fav-shard="${escapeHtml(item.id)}">${item.favorite ? "★ Favourite" : "☆ Favourite"}</button>
          <button type="button" class="btn btn-primary" id="sdEditStudioBtn">✎ Edit in Shard Studio</button>
        </div>
      </div>
      <div class="shard-detail-grid">
        <div class="shard-detail-card-col">
          <div class="shard-detail-wrap tilt-card"><canvas class="shard-detail-canvas" width="${CR80_WIDTH}" height="${CR80_HEIGHT}" data-lib-canvas-id="${escapeHtml(item.id)}"></canvas></div>
          <div class="btn-row" style="width:100%;justify-content:center">
            <button type="button" class="btn btn-sm" id="sdDownloadPngBtn">⬇ CR80 PNG</button>
            <button type="button" class="btn btn-sm" id="sdDownloadA4Btn">🖨 A4 Sheet</button>
          </div>
        </div>
        <div class="shard-detail-info-col">
          <div class="card" style="gap:14px">
            <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap">
              <h3 class="settings-heading">Workflow &amp; Quick Actions</h3>
              <div class="lib-wf-row">
                <button type="button" class="wf-badge ${item.burned_at ? "is-burned" : "is-unburned"}" data-toggle-burned="${escapeHtml(item.id)}">${item.burned_at ? "✓ Forged" : "● Not Forged"}</button>
                <button type="button" class="wf-badge ${item.printed_at ? "is-printed" : ""}" data-toggle-printed="${escapeHtml(item.id)}">${item.printed_at ? "🖨 Printed" : "Print Queue"}</button>
              </div>
            </div>
            <div class="sd-kv">
              <span class="sd-k">📍 Last Seen</span>
              <span class="sd-v" title="${escapeHtml(item.last_seen_at || "")}">${escapeHtml(lastSeenText)}</span>
            </div>
            <div class="lib-toolbar">
              <select class="lib-cast-select" id="sdCastTarget" title="Cast target room or player">${castOpts}</select>
              <button type="button" class="btn btn-primary btn-sm" data-cast-shard="${escapeHtml(item.id)}">▶ Cast Now</button>
              <button type="button" class="btn btn-sm" data-forge-shard="${escapeHtml(item.id)}">✦ Reforge on RuneForge</button>
              <button type="button" class="btn btn-sm" id="sdEditStudioBtn2">✎ Edit in Shard Studio</button>
            </div>
          </div>

          <div class="card" style="gap:14px">
            <h3 class="settings-heading">Shard Details &amp; Payload</h3>
            <div class="sd-kv-grid">
              <div class="sd-kv"><span class="sd-k">Action Type</span><span class="sd-v">${escapeHtml(meta.label)} (${escapeHtml(item.action_type)})</span></div>
              <div class="sd-kv"><span class="sd-k">Media / Target</span><span class="sd-v">${escapeHtml(item.media || "—")}</span></div>
              <div class="sd-kv"><span class="sd-k">Artist / Author</span><span class="sd-v">${escapeHtml(item.by || "—")}</span></div>
              <div class="sd-kv"><span class="sd-k">Year</span><span class="sd-v">${escapeHtml(item.year || "—")}</span></div>
              <div class="sd-kv"><span class="sd-k">Media ID</span><span class="sd-v">${escapeHtml(item.media_id || "None found, uses the title")}</span></div>
              <div class="sd-kv"><span class="sd-k">Volume Override</span><span class="sd-v">${vol > 0 ? `${vol}%` : "Room default"}</span></div>
              <div class="sd-kv"><span class="sd-k">Sleep Timer</span><span class="sd-v">${sleepMin > 0 ? `${sleepMin} min` : "Off"}</span></div>
              <div class="sd-kv"><span class="sd-k">Speaker Override</span><span class="sd-v">${escapeHtml(spk || "Portable (room player)")}</span></div>
              <div class="sd-kv"><span class="sd-k">Bound NFC UID</span><span class="sd-v" style="font-family:ui-monospace,SFMono-Regular,Consolas,monospace">${escapeHtml(item.uid || "Not bound")}</span></div>
              <div class="sd-kv"><span class="sd-k">Created</span><span class="sd-v">${escapeHtml(item.created_at ? this._formatRelativeTime(item.created_at) : "—")}</span></div>
              <div class="sd-kv"><span class="sd-k">Updated</span><span class="sd-v">${escapeHtml(item.updated_at ? this._formatRelativeTime(item.updated_at) : "—")}</span></div>
              <div class="sd-kv"><span class="sd-k">Forged</span><span class="sd-v">${escapeHtml(item.burned_at ? this._formatRelativeTime(item.burned_at) : "Not forged")}</span></div>
              <div class="sd-kv"><span class="sd-k">Printed</span><span class="sd-v">${escapeHtml(item.printed_at ? this._formatRelativeTime(item.printed_at) : "Not printed")}</span></div>
            </div>
            <div class="sd-kv">
              <span class="sd-k">Shard Data (${byteLabel(byteLen)})</span>
              <code style="font-size:11px;word-break:break-all;margin-top:2px">${escapeHtml(rawNdef)}</code>
            </div>
            ${
              tags.length
                ? `<div class="sd-kv"><span class="sd-k">Tags</span><div class="lib-wf-row" style="margin-top:4px">${tags.map((t) => `<span class="lib-tag-pill">#${escapeHtml(t)}</span>`).join("")}</div></div>`
                : ""
            }
          </div>
        </div>
      </div>
    `;
  }

  _renderStudioView() {
    const d = this._studioDraft || this._newStudioDraft();
    const st = d.card_style || {};
    const players = this._data?.media_players || [];
    const isScript = d.action_type === "script";
    const scenes = (isScript ? this._data?.scripts : this._data?.scenes) || [];
    const activeCat = libraryCategoryForType(d.action_type);
    const subtypes = SHARD_SUBTYPES_BY_CATEGORY[activeCat] || SHARD_SUBTYPES_BY_CATEGORY.music;
    const activeSubtype = subtypes.find((s) => s.type === d.action_type) || subtypes[0];
    const meta = CATEGORY_META[d.action_type] || { color: "#F59E0B" };
    const effectiveAccent = st.accent || meta.color;
    const ndefBytes = computeNdefByteLen(d);
    const forgeDev = this._defaultForgeDevice(this._studioForgeDeviceId);

    const artResultsHtml = this._studioSearching
      ? `<span class="hint">${d.action_type === "audiobook" ? "Searching Original Book Covers &amp; Music Assistant…" : "Searching Plex &amp; Music Assistant for artwork…"}</span>`
      : this._studioArtworkResults.length
      ? `
        <div class="artwork-grid">
          ${this._studioArtworkResults
            .map(
              (r, idx) => `
            <button type="button" class="art-pick" data-pick-artwork="${idx}">
              <img src="${escapeHtml(r.data_url)}" alt="" />
              <div class="art-pick-meta">
                <div class="art-pick-title">${escapeHtml(r.title)}</div>
                <div class="art-pick-sub">${escapeHtml(r.source)}${r.subtitle ? ` · ${escapeHtml(r.subtitle)}` : ""}</div>
              </div>
            </button>
          `
            )
            .join("")}
        </div>
      `
      : "";

    const plexSpec =
      d.action_type === "plex_season" || d.action_type === "plex_episode"
        ? parsePlexSpecClient(d.media)
        : null;

    const typeSpecificFieldsHtml =
      activeCat === "controls"
        ? `
          <div class="field">
            <label>Control Action</label>
            <div class="cmd-grid">
              ${CONTROL_COMMANDS.map(
                (c) =>
                  `<button type="button" class="cmd-btn${String(d.media || "").toLowerCase() === c.cmd ? " active" : ""}" data-studio-cmd="${escapeHtml(c.cmd)}" data-cmd-label="${escapeHtml(c.label)}">${MONOLINE_ICONS[c.icon] || ""}<span>${escapeHtml(c.label)}</span></button>`
              ).join("")}
            </div>
          </div>
          <div class="form-grid">
            <div class="field">
              <label>Display Title</label>
              <input type="text" data-studio-field="title" value="${escapeHtml(d.title)}" placeholder="e.g. Pause" />
            </div>
            <div class="field">
              <label>Subtitle (optional)</label>
              <input type="text" data-studio-field="subtitle" value="${escapeHtml(d.subtitle)}" placeholder="e.g. Playback Control" />
            </div>
            <div class="field">
              <label>Speaker Override (optional)</label>
              <select data-studio-field="speaker_override">${this._buildOptions(players, d.speaker_override, "Portable (use each room's player)")}</select>
            </div>
            <div class="field">
              <label>Read-Only Shard UID (optional)</label>
              <div class="uid-row">
                <input type="text" data-studio-field="uid" value="${escapeHtml(d.uid)}" placeholder="e.g. A9E7A2E6" />
                <button type="button" class="btn btn-sm" id="captureUidBtn" title="Capture latest UID from any RuneBox or RuneForge">📡 Capture</button>
              </div>
            </div>
          </div>
        `
        : activeCat === "scene"
        ? `
          <div class="form-grid">
            <div class="field">
              <label>Home Assistant ${isScript ? "Script" : "Scene"}</label>
              ${this._renderEntityPicker({
                pickerId: "studio_scene_picker",
                items: scenes,
                value: d.media,
                blankLabel: `Search and pick a ${isScript ? "script" : "scene"}…`,
                studioField: "media",
              })}
            </div>
            <div class="field">
              <label>Display Title</label>
              <input type="text" data-studio-field="title" value="${escapeHtml(d.title)}" placeholder="e.g. ${isScript ? "Goodnight" : "Movie Night"}" />
            </div>
            <div class="field">
              <label>Subtitle (optional)</label>
              <input type="text" data-studio-field="subtitle" value="${escapeHtml(d.subtitle)}" placeholder="e.g. ${isScript ? "House Script" : "Lounge Scene"}" />
            </div>
            <div class="field">
              <label>Read-Only Shard UID (optional)</label>
              <div class="uid-row">
                <input type="text" data-studio-field="uid" value="${escapeHtml(d.uid)}" placeholder="e.g. A9E7A2E6" />
                <button type="button" class="btn btn-sm" id="captureUidBtn" title="Capture latest UID from any RuneBox or RuneForge">📡 Capture</button>
              </div>
            </div>
          </div>
        `
        : `
          <div class="form-grid">
            ${
              plexSpec
                ? `
              <div class="field">
                <label>TV Show Title</label>
                <input type="text" data-studio-plex-part="show" value="${escapeHtml(plexSpec.show)}" placeholder="${escapeHtml(activeSubtype.placeholder || "e.g. Stargate SG-1")}" />
              </div>
              <div class="row">
                <div class="field">
                  <label>Season #</label>
                  <input type="number" min="1" max="99" step="1" data-studio-plex-part="season" value="${escapeHtml(plexSpec.season)}" placeholder="e.g. 3" />
                </div>
                ${
                  d.action_type === "plex_episode"
                    ? `
                  <div class="field">
                    <label>Episode #</label>
                    <input type="number" min="1" max="999" step="1" data-studio-plex-part="episode" value="${escapeHtml(plexSpec.episode)}" placeholder="e.g. 6" />
                  </div>
                `
                    : ""
                }
              </div>
            `
                : `
              <div class="field">
                <label>${escapeHtml(activeSubtype.label)} Title / Query</label>
                <input type="text" data-studio-field="media" value="${escapeHtml(d.media)}" placeholder="${escapeHtml(activeSubtype.placeholder || "Exact title or URI")}" />
              </div>
            `
            }
            <div class="field">
              <label>Display Title (Shard Label)</label>
              <input type="text" data-studio-field="title" value="${escapeHtml(d.title)}" placeholder="Defaults to media title" />
            </div>
            <div class="field">
              <label>Subtitle (optional)</label>
              <input type="text" data-studio-field="subtitle" value="${escapeHtml(d.subtitle)}" placeholder="e.g. 2009 · Warner Bros / Artist" />
            </div>
            <div class="field">
              <label>Speaker Override (optional)</label>
              <select data-studio-field="speaker_override">${this._buildOptions(players, d.speaker_override, "Portable (use each room's player)")}</select>
            </div>
            <div class="field">
              <label>Volume % (0 = default)</label>
              <input type="number" min="0" max="100" step="5" data-studio-field="volume" value="${escapeHtml(d.volume)}" />
            </div>
            <div class="field">
              <label>Sleep Timer min (0 = off)</label>
              <input type="number" min="0" max="120" step="5" data-studio-field="sleep_minutes" value="${escapeHtml(d.sleep_minutes)}" />
            </div>
            <div class="field">
              <label>Read-Only Shard UID (optional)</label>
              <div class="uid-row">
                <input type="text" data-studio-field="uid" value="${escapeHtml(d.uid)}" placeholder="e.g. A9E7A2E6" />
                <button type="button" class="btn btn-sm" id="captureUidBtn" title="Capture latest UID from any RuneBox or RuneForge">📡 Capture</button>
              </div>
            </div>
          </div>
        `;

    return `
      <div class="detail-bar">
        <div class="detail-head">
          <button type="button" class="btn" id="studioBackBtn">${TRANSPORT_ICONS.back} Back</button>
          <div>
            <h2>RuneShard Studio</h2>
            <p>Create, design &amp; forge shards (54 × 85.6 mm · ${CR80_WIDTH} × ${CR80_HEIGHT} px)</p>
          </div>
        </div>
        <span class="shard-pv-bytes${ndefBytes > MAX_ACTION_BYTES ? " over" : ""}" id="studioByteBadge">${byteLabel(ndefBytes)}</span>
      </div>
      <div class="studio-grid">
        <div class="studio-preview-col">
          <canvas class="studio-canvas${d.artwork_url ? " has-art" : ""}${this._studioCropUnlocked && d.artwork_url ? " is-crop-unlocked" : ""}" id="studioCanvas" width="${CR80_WIDTH}" height="${CR80_HEIGHT}"></canvas>
          ${
            d.artwork_url
              ? `
            <div class="crop-bar">
              <button type="button" class="btn btn-sm${this._studioCropUnlocked ? " btn-primary" : ""}" id="studioToggleCropLockBtn" title="Toggle artwork pan/zoom drag and wheel lock">
                ${this._studioCropUnlocked ? "🔓 Lock Crop" : "🔒 Unlock Crop"}
              </button>
              <span class="chip chip-ready" id="studioCropReadout">${Number(st.zoom || 1).toFixed(2)}× · X:${Math.round(Number(st.offset_x || 0))} Y:${Math.round(Number(st.offset_y || 0))}</span>
              <button type="button" class="btn btn-sm" id="studioResetCropBtn" title="Reset artwork zoom and pan to center">Reset Crop</button>
            </div>
            <span class="hint" style="text-align:center">${
              this._studioCropUnlocked
                ? "Drag preview to pan · Scroll wheel to zoom"
                : "Crop locked so scrolling won't shift artwork · Click Unlock Crop to adjust"
            }</span>
          `
              : ""
          }
          <div class="btn-row" style="width:100%;justify-content:center">
            <button type="button" class="btn btn-sm" id="studioDownloadPngBtn">⬇ CR80 PNG</button>
            <button type="button" class="btn btn-sm" id="studioDownloadA4Btn">🖨 A4 Sheet (9-Up)</button>
          </div>
          <span class="hint" style="text-align:center">Print A4 sheets at 100% scale for exact CR80 credit-card sizing.</span>
        </div>
        <div class="studio-form-col">
          <div class="studio-section">
            <h3 class="settings-heading">1. Shard Type &amp; Details</h3>
            <div class="cat-picker-grid">
              ${STYLE_CATEGORY_META.map(
                (c) => `
                <button type="button" class="cat-tile${activeCat === c.id ? " active" : ""}" data-studio-cat="${escapeHtml(c.id)}" style="--tile-color:${escapeHtml(c.color)};--tile-glow:${hexToGlow(c.color, 0.28)}">
                  ${MONOLINE_ICONS[c.icon] || ""}
                  <span>${escapeHtml(c.label)}</span>
                </button>
              `
              ).join("")}
            </div>
            ${
              subtypes.length > 1
                ? `
              <div class="layout-pills">
                ${subtypes
                  .map(
                    (s) =>
                      `<button type="button" class="subtab-btn${d.action_type === s.type ? " active" : ""}" data-studio-subtype="${escapeHtml(s.type)}">${escapeHtml(s.label)}</button>`
                  )
                  .join("")}
              </div>
            `
                : ""
            }
            ${
              ["music", "audiobook", "podcast", "film", "tv"].includes(activeCat)
                ? `
              <div class="media-browser-box">
                <span style="font-size:11px;font-weight:800;letter-spacing:0.06em;text-transform:uppercase;color:var(--t-sky)">Browse ${activeCat === "film" || activeCat === "tv" ? "Plex" : "Music Assistant"}</span>
                <div class="btn-row">
                  <input type="text" class="lib-search" id="studioMediaSearchInput" placeholder="${activeCat === "film" ? "Search Plex films…" : activeCat === "tv" ? "Search Plex TV shows…" : "Search Music Assistant library…"}" value="${escapeHtml(this._studioMediaQuery)}" />
                  <button type="button" class="btn btn-primary btn-sm" id="studioMediaSearchBtn">🔍 Browse</button>
                </div>
                ${
                  this._studioMediaSearching
                    ? `<span class="hint">Searching ${activeCat === "film" || activeCat === "tv" ? "Plex" : "Music Assistant"}…</span>`
                    : this._studioMediaResults.length
                    ? `
                  <div class="media-browser-list">
                    ${this._studioMediaResults
                      .map((r, idx) => {
                        const isPlex = r.source === "Plex";
                        const thumbHtml = r.artwork_data_url
                          ? `<img class="media-browser-thumb" src="${escapeHtml(r.artwork_data_url)}" alt="" />`
                          : `<div class="media-browser-thumb">${iconForShard(r.action_type_hint || d.action_type)}</div>`;
                        return `
                          <button type="button" class="media-browser-row" data-pick-media-idx="${idx}">
                            ${thumbHtml}
                            <span class="media-browser-meta">
                              <span class="media-browser-title">${escapeHtml(r.title)}</span>
                              <span class="media-browser-sub">${escapeHtml(r.subtitle || r.source)}</span>
                            </span>
                            <span class="media-browser-src${isPlex ? " is-plex" : " is-ma"}">${isPlex ? "Plex" : "MA"}</span>
                          </button>
                        `;
                      })
                      .join("")}
                  </div>
                `
                    : this._studioMediaNote
                    ? `<span class="hint">${escapeHtml(this._studioMediaNote)}</span>`
                    : ""
                }
              </div>
            `
                : ""
            }
            ${typeSpecificFieldsHtml}
            <div class="field">
              <label>Tags (comma-separated, optional)</label>
              <input type="text" data-studio-field="tags" value="${escapeHtml(d.tags || "")}" placeholder="e.g. Kids, Bedtime, Sci-Fi" />
            </div>
            <span class="hint">Bind a physical UID to make locked or read-only NFC cards work seamlessly in RuneCast without writing NDEF text.</span>
          </div>

          <div class="studio-section">
            <h3 class="settings-heading">2. Artwork Finder (Plex, Music Assistant &amp; Book Covers)</h3>
            <div class="btn-row">
              <input type="text" class="lib-search" id="artworkSearchInput" placeholder="Search posters, book covers, or albums…" value="${escapeHtml(this._studioSearchQuery)}" />
              <button type="button" class="btn btn-primary" id="searchArtworkBtn">🔍 Find Artwork</button>
            </div>
            ${
              d.action_type === "audiobook"
                ? `
              <div class="layout-pills">
                <button type="button" class="subtab-btn${this._studioArtSource === "auto" ? " active" : ""}" data-art-source="auto">Both (Book + Audio)</button>
                <button type="button" class="subtab-btn${this._studioArtSource === "book_cover" ? " active" : ""}" data-art-source="book_cover">Original Book Covers</button>
                <button type="button" class="subtab-btn${this._studioArtSource === "audiobook" ? " active" : ""}" data-art-source="audiobook">Audiobook Art (MA)</button>
              </div>
            `
                : ""
            }
            ${this._studioSearchNote && !this._studioSearching && !this._studioArtworkResults.length ? `<span class="hint">${escapeHtml(this._studioSearchNote)}</span>` : ""}
            ${artResultsHtml}
            <div class="form-grid">
              <div class="field">
                <label>Or Fetch Image URL</label>
                <div class="uid-row">
                  <input type="text" id="artworkUrlInput" placeholder="https://…" />
                  <button type="button" class="btn btn-sm" id="fetchArtworkUrlBtn">Fetch</button>
                </div>
              </div>
              <div class="field">
                <label>Or Upload Local Image</label>
                <input type="file" id="artworkFileInput" accept="image/*" />
              </div>
            </div>
            ${d.artwork_url ? `<div><button type="button" class="btn btn-sm" id="clearArtworkBtn">Clear Artwork</button></div>` : ""}
          </div>

          <div class="studio-section">
            <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap">
              <h3 class="settings-heading">3. Shard Style &amp; Framing</h3>
              <button type="button" class="btn btn-sm" id="studioSetDefaultBtn">★ Set as Default for ${escapeHtml((STYLE_CATEGORY_META.find((c) => c.id === libraryCategoryForType(d.action_type)) || { label: "Category" }).label)}</button>
            </div>
            <div class="layout-pills">
              <button type="button" class="subtab-btn${st.layout === "obsidian" ? " active" : ""}" data-studio-layout="obsidian">Obsidian Frame</button>
              <button type="button" class="subtab-btn${st.layout === "cinema" ? " active" : ""}" data-studio-layout="cinema">Cinema Poster</button>
              <button type="button" class="subtab-btn${st.layout === "poster" ? " active" : ""}" data-studio-layout="poster">Full-Bleed Poster</button>
              <button type="button" class="subtab-btn${st.layout === "light" ? " active" : ""}" data-studio-layout="light">Minimalist Light</button>
            </div>
            <div class="field">
              <label>Artwork Fit</label>
              <div class="layout-pills">
                <button type="button" class="subtab-btn${(st.fit || "auto") === "auto" ? " active" : ""}" data-studio-fit="auto">Auto (Smart)</button>
                <button type="button" class="subtab-btn${st.fit === "contain" ? " active" : ""}" data-studio-fit="contain">Fit Full Art</button>
                <button type="button" class="subtab-btn${st.fit === "cover" ? " active" : ""}" data-studio-fit="cover">Fill / Crop</button>
              </div>
            </div>
            <div class="form-grid">
              <div class="field">
                <label>Accent Colour</label>
                <div class="color-row">
                  <input type="color" id="studioAccentPicker" value="${escapeHtml(effectiveAccent)}" />
                  <button type="button" class="btn btn-sm" id="studioAccentAutoBtn">${st.accent ? "Reset to Auto" : "Auto (Category)"}</button>
                </div>
              </div>
              <div class="field">
                <label>Show Title</label>
                <label class="toggle-row" style="padding:7px 12px">
                  <span style="font-size:12px">Display title overlay</span>
                  <span class="toggle-switch">
                    <input type="checkbox" id="studioShowTitle" ${st.show_title !== false ? "checked" : ""} />
                    <span class="toggle-track"></span>
                  </span>
                </label>
              </div>
              <div class="field">
                <label>Show Subtitle</label>
                <label class="toggle-row" style="padding:7px 12px">
                  <span style="font-size:12px">Display subtitle line</span>
                  <span class="toggle-switch">
                    <input type="checkbox" id="studioShowSub" ${st.show_subtitle !== false ? "checked" : ""} />
                    <span class="toggle-track"></span>
                  </span>
                </label>
              </div>
              <div class="field">
                <div class="slider-head"><label>Artwork Zoom</label><span class="vol-pill" id="studioZoomVal">${Number(st.zoom || 1).toFixed(2)}×</span></div>
                <input type="range" min="0.7" max="2.5" step="0.05" data-studio-style-num="zoom" value="${escapeHtml(st.zoom || 1)}" />
              </div>
              <div class="field">
                <div class="slider-head"><label>Pan X</label><span class="vol-pill" id="studioOffXVal">${Number(st.offset_x || 0)}</span></div>
                <input type="range" min="-50" max="50" step="1" data-studio-style-num="offset_x" value="${escapeHtml(st.offset_x || 0)}" />
              </div>
              <div class="field">
                <div class="slider-head"><label>Pan Y</label><span class="vol-pill" id="studioOffYVal">${Number(st.offset_y || 0)}</span></div>
                <input type="range" min="-50" max="50" step="1" data-studio-style-num="offset_y" value="${escapeHtml(st.offset_y || 0)}" />
              </div>
            </div>
          </div>

          ${this._renderPendingBurnBanner()}
          <div class="save-bar">
            <button type="button" class="btn" id="studioCancelBtn">Cancel</button>
            <div class="btn-row">
              <button type="button" class="btn" id="studioSaveBtn">Save to Library</button>
              ${
                forgeDev
                  ? `<button type="button" class="btn btn-primary" id="studioSaveForgeBtn">✦ Save &amp; Forge on ${escapeHtml(forgeDev.name)}</button>`
                  : ""
              }
            </div>
          </div>
        </div>
      </div>
    `;
  }

  _renderBody() {
    const content = this.shadowRoot?.getElementById("content");
    const pill = this.shadowRoot?.getElementById("versionPill");
    const flashBtn = this.shadowRoot?.getElementById("flashBtn");
    const hubBtn = this.shadowRoot?.getElementById("hubBtn");
    const libBtn = this.shadowRoot?.getElementById("libraryBtn");
    if (!content) return;

    if (this._data) {
      if (pill) pill.textContent = `v${this._data.version}`;
      if (flashBtn) flashBtn.href = this._data.flasher_url;
    }
    if (hubBtn) {
      hubBtn.textContent = this._view === "hub" ? "← Devices" : "⚙ Hub Settings";
      hubBtn.classList.toggle("is-active", this._view === "hub");
    }
    if (libBtn) {
      const cnt = this._libraryLoaded ? this._library.length : Number(this._data?.library_count || 0);
      libBtn.innerHTML = cnt > 0 ? `✦ Library <span class="btn-count">${cnt}</span>` : `✦ Library`;
      libBtn.classList.toggle("is-active", this._view === "library" || this._view === "studio" || this._view === "shard_detail");
    }

    if (this._loading && !this._data) {
      content.innerHTML = `<div class="empty-card">Summoning RuneCast devices…</div>`;
      return;
    }
    if (this._error) {
      content.innerHTML = `<div class="empty-card" style="border-color:#EF4444;color:var(--t-red)">${escapeHtml(this._error)}</div>`;
      return;
    }
    if (!this._data) return;

    content.innerHTML =
      this._view === "device"
        ? this._renderDeviceDetail()
        : this._view === "hub"
        ? this._renderHubView()
        : this._view === "media" && this._mediaDraft
        ? this._renderMediaView()
        : this._view === "library"
        ? this._renderLibraryView()
        : this._view === "shard_detail"
        ? this._renderShardDetailView()
        : this._view === "studio"
        ? this._renderStudioView()
        : this._renderOverview();

    this._bindEvents();
    if (this._view === "studio") {
      this._redrawStudioCanvas();
    } else if (this._view === "library" || this._view === "shard_detail") {
      this._redrawLibraryCanvases();
    } else if (this._view === "device" && this._deviceTab === "forge") {
      this._redrawLibraryCanvases();
      this._redrawOverviewShardCanvases();
    } else if (this._view === "overview" || (this._view === "device" && this._deviceTab === "now_playing")) {
      this._redrawOverviewShardCanvases();
    }
  }

  _updateWriterPreview(form) {
    const preview = form.querySelector("[data-preview]");
    if (!preview) return;
    const select = form.querySelector('[name="action_type"]');
    const mediaInput = form.querySelector('[name="media"]');
    const volInput = form.querySelector('[name="volume"]');
    const sleepInput = form.querySelector('[name="sleep_minutes"]');
    const spkSelect = form.querySelector('[name="speaker_override"]');

    const chosenOpt = select?.options[select.selectedIndex];
    const type = String(select?.value || "album");
    const fixedCmd = String(chosenOpt?.dataset.fixed || "");
    const meta = CATEGORY_META[type] || { color: "#F59E0B", label: type };

    if (mediaInput) {
      mediaInput.disabled = Boolean(fixedCmd);
      mediaInput.placeholder = fixedCmd
        ? `Fixed command: ${fixedCmd}`
        : "e.g. Harry Potter and the Half-Blood Prince";
    }

    const media = fixedCmd || String(mediaInput?.value || "").trim();
    const vol = Number(volInput?.value || 0);
    const sleepMin = Number(sleepInput?.value || 0);
    const spk = String(spkSelect?.value || "").trim();

    const byteLen = computeNdefByteLen({
      action_type: type,
      media,
      volume: vol,
      sleep_minutes: sleepMin,
      speaker_override: spk,
    });

    preview.style.setProperty("--pv-color", meta.color);
    preview.style.setProperty("--pv-glow", hexToGlow(meta.color));

    const catEl = preview.querySelector("[data-pv-cat]");
    const iconEl = preview.querySelector("[data-pv-icon]");
    const bytesEl = preview.querySelector("[data-pv-bytes]");
    const titleEl = preview.querySelector("[data-pv-title]");
    const chipsEl = preview.querySelector("[data-pv-chips]");

    if (catEl) catEl.textContent = meta.label;
    if (iconEl) iconEl.innerHTML = iconForShard(type, fixedCmd);
    if (bytesEl) {
      bytesEl.textContent = byteLabel(byteLen);
      bytesEl.classList.toggle("over", byteLen > MAX_ACTION_BYTES);
    }
    if (titleEl) titleEl.textContent = media || "Enter a title below…";
    if (chipsEl) {
      const chips = [];
      if (vol > 0) chips.push(`Vol ${vol}%`);
      if (sleepMin > 0) chips.push(`Sleep ${sleepMin}m`);
      if (spk) chips.push(`Speaker override`);
      chipsEl.innerHTML = chips.map((c) => `<span class="pv-chip">${escapeHtml(c)}</span>`).join("");
    }
  }

  _bindEvents() {
    this._bindEntityPickers();
    this._bindMediaView();

    this.shadowRoot.querySelectorAll("[data-stop-tile]").forEach((el) => {
      el.addEventListener("click", (ev) => ev.stopPropagation());
    });

    // Inline mini media player controls on overview tiles (do not open tile!)
    this.shadowRoot.querySelectorAll("[data-tile-mp-action]").forEach((btn) => {
      btn.addEventListener("click", async (ev) => {
        ev.stopPropagation();
        const playerId = btn.dataset.tilePlayer;
        if (!playerId) return;
        try {
          await this._hass.callService("media_player", btn.dataset.tileMpAction, {
            entity_id: playerId,
          });
        } catch (err) {
          this._showToast(`Error: ${err?.message || "Playback command failed"}`, true);
        }
      });
    });

    // Open device tile
    // Home page filter pills (click again to show everything)
    this.shadowRoot.querySelectorAll("[data-home-filter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.dataset.homeFilter;
        this._homeFilter = this._homeFilter === id ? "" : id;
        this._renderBody();
        this.shadowRoot.querySelector(`.filter-pill[data-home-filter="${id}"]`)?.focus();
      });
    });
    this.shadowRoot.querySelectorAll("[data-open-device]").forEach((tile) => {
      const open = () => {
        const devId = tile.dataset.openDevice;
        const dev = this._findDevice(devId);
        this._selectedDeviceId = devId;
        this._view = "device";
        this._deviceTab = "now_playing";
        this._settingsSubTab = "general";
        this._activePlayerSlot = "auto";
        this._confirmRemoveId = null;
        if (dev) this._initDraftForDevice(dev);
        this._renderBody();
      };
      tile.addEventListener("click", open);
      tile.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          open();
        }
      });
    });

    const backBtn = this.shadowRoot.getElementById("backOverviewBtn");
    if (backBtn) {
      backBtn.addEventListener("click", () => {
        this._view = "overview";
        this._confirmRemoveId = null;
        this._renderBody();
      });
    }

    // Main device tabs
    this.shadowRoot.querySelectorAll("[data-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._deviceTab = btn.dataset.tab;
        this._confirmRemoveId = null;
        if (this._deviceTab === "settings" && !this._settingsDraft) {
          const dev = this._findDevice(this._selectedDeviceId);
          if (dev) this._initDraftForDevice(dev);
        }
        this._renderBody();
      });
    });

    this.shadowRoot.querySelectorAll("[data-open-subtab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const dev = this._findDevice(this._selectedDeviceId);
        if (dev && !this._settingsDraft) this._initDraftForDevice(dev);
        this._settingsSubTab = btn.dataset.openSubtab;
        this._deviceTab = "settings";
        this._renderBody();
      });
    });

    // Settings sub-tabs (preserve unsaved draft!)
    this.shadowRoot.querySelectorAll("[data-subtab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._settingsSubTab = btn.dataset.subtab;
        this._renderBody();
      });
    });

    // Draft field listeners (boolean toggles, strings, numbers)
    this.shadowRoot.querySelectorAll("[data-draft-bool]").forEach((input) => {
      input.addEventListener("change", () => {
        if (!this._settingsDraft) return;
        this._settingsDraft[input.dataset.draftBool] = Boolean(input.checked);
        this._settingsDirty = true;
        this._renderBody();
      });
    });
    this.shadowRoot.querySelectorAll("[data-draft-str]").forEach((el) => {
      const evt = el.tagName === "SELECT" ? "change" : "input";
      el.addEventListener(evt, () => {
        if (!this._settingsDraft) return;
        this._settingsDraft[el.dataset.draftStr] = el.value;
        this._settingsDirty = true;
        if (el.dataset.draftRerender) {
          this._renderBody();
          return;
        }
        const bar = this.shadowRoot.querySelector(".save-bar > div:first-child");
        if (bar) bar.innerHTML = `<span class="chip chip-dirty">Unsaved changes</span>`;
      });
    });
    this.shadowRoot.querySelectorAll("[data-led-preset]").forEach((el) => {
      el.addEventListener("change", () => {
        if (!this._settingsDraft) return;
        this._settingsDraft.led_presets = { ...this._settingsDraft.led_presets, [el.dataset.ledPreset]: el.value };
        this._settingsDirty = true;
        this._renderBody();
      });
    });
    this.shadowRoot.querySelectorAll("[data-draft-num]").forEach((el) => {
      el.addEventListener("input", () => {
        if (!this._settingsDraft) return;
        const v = Number(el.value || 0);
        this._settingsDraft[el.dataset.draftNum] = v;
        this._settingsDirty = true;
        const readout = this.shadowRoot.querySelector("[data-vol-readout]");
        if (readout) readout.textContent = v > 0 ? `${v}%` : "Off";
        const bar = this.shadowRoot.querySelector(".save-bar > div:first-child");
        if (bar) bar.innerHTML = `<span class="chip chip-dirty">Unsaved changes</span>`;
      });
    });

    const discardBtn = this.shadowRoot.getElementById("discardDraftBtn");
    if (discardBtn) {
      discardBtn.addEventListener("click", () => {
        const dev = this._findDevice(this._selectedDeviceId);
        if (dev) this._initDraftForDevice(dev);
        this._renderBody();
      });
    }

    const saveSettingsBtn = this.shadowRoot.getElementById("saveSettingsBtn");
    if (saveSettingsBtn) {
      saveSettingsBtn.addEventListener("click", async () => {
        const devId = saveSettingsBtn.dataset.deviceId;
        const d = this._settingsDraft;
        if (!d) return;
        if (!d.target_player) {
          this._settingsSubTab = "audio";
          this._showToast("Please select a Target Speaker in the Audio tab", true);
          this._renderBody();
          return;
        }
        try {
          await this._hass.callWS({
            type: "runecast/save_reader",
            device_id: devId,
            target_player: d.target_player,
            video_player: d.video_player || null,
            tv_power_entity: d.tv_power_entity || null,
            pre_video_action: d.pre_video_action || null,
            pre_tv_action: d.pre_tv_action || null,
            on_video_pause_action: d.on_video_pause_action || null,
            on_video_end_action: d.on_video_end_action || null,
            on_tv_pause_action: d.on_tv_pause_action || null,
            on_tv_end_action: d.on_tv_end_action || null,
            video_end_timeout: Number(d.video_end_timeout ?? 10),
            pre_audio_action: d.pre_audio_action || null,
            plex_films_library: d.plex_films_library || null,
            plex_tv_library: d.plex_tv_library || null,
            audio_enabled: Boolean(d.audio_enabled),
            video_enabled: Boolean(d.video_enabled),
            controls_enabled: Boolean(d.controls_enabled),
            scenes_enabled: Boolean(d.scenes_enabled),
            testing_mode: Boolean(d.testing_mode),
            led_light: d.led_light || null,
            led_mode: d.led_mode || "persistent",
            led_flash_seconds: Number(d.led_flash_seconds || 3),
            led_effect: d.led_effect || null,
            led_idle_action: d.led_idle_action || "off",
            default_volume: Number(d.default_volume || 0),
            runebound_mode: Boolean(d.runebound_mode),
            led_presets: d.led_presets || {},
            quiet_hours_enabled: Boolean(d.quiet_hours_enabled),
            quiet_hours_start: d.quiet_hours_start || "19:30",
            quiet_hours_end: d.quiet_hours_end || "07:00",
            quiet_max_volume: Math.min(100, Math.max(1, Math.round(Number(d.quiet_max_volume) || 30))),
            quiet_auto_sleep: Math.min(120, Math.max(0, Math.round(Number(d.quiet_auto_sleep) || 0))),
          });
          this._settingsDirty = false;
          this._showToast("Device settings saved");
          await this._loadOverview();
        } catch (err) {
          this._showToast(`Error: ${err?.message || "Save failed"}`, true);
        }
      });
    }

    // 1-click Testing Mode toggle (Forge tab) & Turn Off button (Now Playing tab)
    this.shadowRoot.querySelectorAll("[data-toggle-testing]").forEach((cb) => {
      cb.addEventListener("change", async () => {
        const devId = cb.dataset.toggleTesting;
        const enabled = Boolean(cb.checked);
        try {
          await this._hass.callWS({
            type: "runecast/set_testing_mode",
            device_id: devId,
            testing_mode: enabled,
          });
          if (this._settingsDraft && this._selectedDeviceId === devId) {
            this._settingsDraft.testing_mode = enabled;
          }
          this._showToast(
            enabled ? "Testing Mode ON — shards will dry-run" : "Testing Mode OFF — live actions restored"
          );
          await this._loadOverview();
        } catch (err) {
          this._showToast(`Error: ${err?.message || "Toggle failed"}`, true);
        }
      });
    });

    this.shadowRoot.querySelectorAll("[data-set-testing]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const devId = btn.dataset.deviceId;
        const enabled = btn.dataset.setTesting === "true";
        try {
          await this._hass.callWS({
            type: "runecast/set_testing_mode",
            device_id: devId,
            testing_mode: enabled,
          });
          if (this._settingsDraft && this._selectedDeviceId === devId) {
            this._settingsDraft.testing_mode = enabled;
          }
          this._showToast(enabled ? "Testing Mode ON" : "Testing Mode OFF — live actions restored");
          await this._loadOverview();
        } catch (err) {
          this._showToast(`Error: ${err?.message || "Update failed"}`, true);
        }
      });
    });

    // Audio / Video switcher pills on Now Playing
    this.shadowRoot.querySelectorAll("[data-player-slot]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._activePlayerSlot = btn.dataset.playerSlot;
        this._renderBody();
      });
    });

    // Live transport controls
    const controlBox = this.shadowRoot.querySelector("[data-control-player]");
    if (controlBox) {
      const playerId = controlBox.dataset.controlPlayer;
      controlBox.querySelectorAll("[data-mp-action]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await this._hass.callService("media_player", btn.dataset.mpAction, {
              entity_id: playerId,
            });
          } catch (err) {
            this._showToast(`Error: ${err?.message || "Playback command failed"}`, true);
          }
        });
      });
    }

    const volSlider = this.shadowRoot.querySelector("[data-mp-volume]");
    const volReadout = this.shadowRoot.querySelector("[data-mp-vol-readout]");
    if (volSlider) {
      volSlider.addEventListener("input", () => {
        if (volReadout) volReadout.textContent = `${volSlider.value}%`;
      });
      volSlider.addEventListener("change", async () => {
        try {
          await this._hass.callService("media_player", "volume_set", {
            entity_id: volSlider.dataset.mpVolume,
            volume_level: Number(volSlider.value) / 100,
          });
        } catch (err) {
          this._showToast(`Error: ${err?.message || "Volume failed"}`, true);
        }
      });
    }

    // Hub settings form
    const cancelHubBtn = this.shadowRoot.getElementById("cancelHubEditBtn");
    if (cancelHubBtn) {
      cancelHubBtn.addEventListener("click", () => {
        this._view = "overview";
        this._renderBody();
      });
    }
    const hubDefaultsBtn = this.shadowRoot.getElementById("hubOpenDefaultsBtn");
    if (hubDefaultsBtn) {
      hubDefaultsBtn.addEventListener("click", () => {
        this._view = "library";
        this._showDefaultStylesPanel = true;
        this._loadLibrary(false);
        this._initDefaultStylesDraft();
        this._renderBody();
      });
    }
    const hubForm = this.shadowRoot.getElementById("hubSettingsForm");
    if (hubForm) {
      hubForm.addEventListener("submit", async (ev) => {
        ev.preventDefault();
        const fd = new FormData(hubForm);
        try {
          await this._hass.callWS({
            type: "runecast/save_hub",
            default_player: String(fd.get("default_player") || ""),
            led_light: String(fd.get("led_light") || "") || null,
            runebound_mode: Boolean(hubForm.querySelector('[name="runebound_mode"]')?.checked),
            refuse_mifare_classic: Boolean(
              hubForm.querySelector('[name="refuse_mifare_classic"]')?.checked
            ),
            debounce_seconds: Number(fd.get("debounce_seconds") || 0),
            plex_films_library: String(fd.get("plex_films_library") || ""),
            plex_tv_library: String(fd.get("plex_tv_library") || ""),
            plex_scan_button: String(fd.get("plex_scan_button") || "") || null,
          });
          this._view = "overview";
          this._showToast("Hub settings saved");
          await this._loadOverview();
        } catch (err) {
          this._showToast(`Error: ${err?.message || "Save failed"}`, true);
        }
      });
    }

    this.shadowRoot.querySelectorAll("[data-reset-id]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const deviceId = btn.dataset.resetId;
        const devName = btn.dataset.deviceName || "device";
        try {
          await this._hass.callWS({ type: "runecast/reset_reader", device_id: deviceId });
          this._confirmRemoveId = null;
          this._settingsDirty = false;
          this._showToast(`Reset ${devName} to room defaults`);
          await this._loadOverview();
        } catch (err) {
          this._showToast(`Error: ${err?.message || "Reset failed"}`, true);
        }
      });
    });

    this.shadowRoot.querySelectorAll("[data-open-remove]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const deviceId = btn.dataset.openRemove;
        this._confirmRemoveId = this._confirmRemoveId === deviceId ? null : deviceId;
        this._renderBody();
      });
    });

    this.shadowRoot.querySelectorAll("[data-cancel-remove]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._confirmRemoveId = null;
        this._renderBody();
      });
    });

    this.shadowRoot.querySelectorAll("[data-confirm-remove]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const deviceId = btn.dataset.confirmRemove;
        const devName = btn.dataset.deviceName || "device";
        const panel = this.shadowRoot.querySelector(`[data-remove-panel="${CSS.escape(deviceId)}"]`);
        const removeEsp = Boolean(panel?.querySelector("[data-remove-esphome]")?.checked);
        try {
          await this._hass.callWS({
            type: "runecast/remove_reader",
            device_id: deviceId,
            remove_esphome: removeEsp,
          });
          this._confirmRemoveId = null;
          this._settingsDraft = null;
          this._settingsDirty = false;
          this._view = "overview";
          this._selectedDeviceId = null;
          this._showToast(
            removeEsp
              ? `Removed ${devName} from RuneCast & ESPHome`
              : `Removed ${devName} from RuneCast`
          );
          await this._loadOverview();
        } catch (err) {
          this._showToast(`Error: ${err?.message || "Remove failed"}`, true);
        }
      });
    });

    // Overwrite confirmation guard buttons (shared between Forge tab & Studio)
    this.shadowRoot.getElementById("cancelOverwriteBurnBtn")?.addEventListener("click", () => {
      this._pendingBurnConfirm = null;
      this._renderBody();
    });
    this.shadowRoot.getElementById("confirmOverwriteBurnBtn")?.addEventListener("click", async () => {
      const pending = this._pendingBurnConfirm;
      if (!pending) return;
      const dev = this._defaultForgeDevice(pending.deviceId);
      if (dev) {
        await this._burnShardToForge(dev, pending.item, {
          forceOverwrite: true,
          navigateToForge: this._view === "studio",
        });
      }
      this._renderBody();
    });

    // Streamlined Forge tab bindings
    this.shadowRoot.getElementById("forgeNewShardBtn")?.addEventListener("click", () => {
      const dev = this._findDevice(this._selectedDeviceId);
      this._openStudio({}, "device", dev?.device_id || "");
    });
    const forgeLibSearch = this.shadowRoot.getElementById("forgeLibSearch");
    if (forgeLibSearch) {
      forgeLibSearch.addEventListener("input", () => {
        this._forgeLibQuery = forgeLibSearch.value;
        this._renderBody();
        const nextInput = this.shadowRoot.getElementById("forgeLibSearch");
        if (nextInput) {
          nextInput.focus();
          const len = nextInput.value.length;
          nextInput.setSelectionRange(len, len);
        }
      });
    }
    this.shadowRoot.querySelectorAll("[data-forge-lib-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._forgeLibCategory = btn.dataset.forgeLibCat || "all";
        this._renderBody();
      });
    });
    this.shadowRoot.querySelectorAll("[data-forge-burn-id]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const item = this._library.find((it) => it.id === btn.dataset.forgeBurnId);
        const dev = this._findDevice(this._selectedDeviceId);
        if (item && dev) {
          await this._burnShardToForge(dev, item);
        }
      });
    });
    this.shadowRoot.querySelectorAll("[data-forge-edit-id]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const item = this._library.find((it) => it.id === btn.dataset.forgeEditId);
        const dev = this._findDevice(this._selectedDeviceId);
        if (item) {
          this._openStudio(item, "device", dev?.device_id || "");
        }
      });
    });

    // Writer status action buttons (Cancel / Format / Erase / Retry)
    this._bindWriterStatusEvents(this.shadowRoot);

    // Forge Card Inspector & Clone bindings
    this.shadowRoot.getElementById("forgeCloneCardBtn")?.addEventListener("click", () => {
      const dev = this._findDevice(this._selectedDeviceId);
      if (!dev) return;
      const altar = this._forgeAltarState(dev);
      if (altar.status !== "populated") return;
      const live = altar.shard.live || {};
      const clonedItem = {
        // Keep the link to the Library, unless the Library has moved on since
        id: altar.shard.outOfDate ? "" : altar.shard.libraryId || "",
        title: altar.title,
        action_type: altar.shard.type || "album",
        media: altar.shard.media || "",
        volume: Number(live.volume || 0),
        sleep_minutes: Number(live.sleep_minutes || 0),
        speaker_override: live.speaker_override || "",
        by: live.by || "",
        year: Number(live.year || 0),
        media_id: live.media_id || "",
        raw: String(altar.shard.raw || "").trim(),
      };
      this._clonePayload = clonedItem;
      this._showToast("Shard captured! Remove it, place a blank shard on the Forge, and click Forge Clone Now.");
      this._renderBody();
    });
    this.shadowRoot.getElementById("forgeCancelCloneBtn")?.addEventListener("click", () => {
      this._clonePayload = null;
      this._renderBody();
    });
    this.shadowRoot.getElementById("forgeBurnCloneBtn")?.addEventListener("click", async () => {
      const dev = this._findDevice(this._selectedDeviceId);
      const clone = this._clonePayload;
      if (!dev || !clone) return;
      const ok = await this._burnShardToForge(dev, clone);
      if (ok) {
        this._clonePayload = null;
        this._renderBody();
      }
    });
    this.shadowRoot.getElementById("forgeInspectSaveBtn")?.addEventListener("click", () => {
      const dev = this._findDevice(this._selectedDeviceId);
      if (!dev) return;
      const altar = this._forgeAltarState(dev);
      this._openStudio(
        {
          title: altar.title || altar.shard.media || "",
          action_type: altar.shard.type || "album",
          media: altar.shard.media || "",
          volume: altar.shard.live?.volume,
          sleep_minutes: altar.shard.live?.sleep_minutes,
          speaker_override: altar.shard.live?.speaker_override,
          by: altar.shard.live?.by,
          year: altar.shard.live?.year,
          media_id: altar.shard.live?.media_id,
          uid: altar.uid || "",
        },
        "device",
        dev.device_id
      );
    });

    // Blank tag callout buttons on Now Playing
    this.shadowRoot.getElementById("bindBlankUidBtn")?.addEventListener("click", () => {
      const dev = this._findDevice(this._selectedDeviceId);
      if (!dev) return;
      const shard = this._liveShardForDevice(dev);
      this._openStudio({ uid: shard.cardUid || "" }, "device");
    });
    this.shadowRoot.getElementById("jumpToForgeBtn")?.addEventListener("click", () => {
      this._deviceTab = "forge";
      this._renderBody();
    });

    // Now Playing "+ Save to Library" button
    const saveScannedBtn = this.shadowRoot.getElementById("saveScannedToLibBtn");
    if (saveScannedBtn) {
      saveScannedBtn.addEventListener("click", () => {
        const dev = this._findDevice(this._selectedDeviceId);
        if (!dev) return;
        const shard = this._liveShardForDevice(dev);
        const uidState = dev.card_uid_entity ? this._stateObj(dev.card_uid_entity)?.state : "";
        this._openStudio(
          {
            title: shard.media || shard.raw,
            action_type: shard.type || "album",
            media: shard.media || shard.raw,
            uid: normalizeUidClient(uidState),
          },
          "device"
        );
      });
    }

    // Library gallery bindings
    const libSearch = this.shadowRoot.getElementById("libSearchInput");
    if (libSearch) {
      libSearch.addEventListener("input", () => {
        this._libraryQuery = libSearch.value;
        this._renderBody();
        const nextInput = this.shadowRoot.getElementById("libSearchInput");
        if (nextInput) {
          nextInput.focus();
          const len = nextInput.value.length;
          nextInput.setSelectionRange(len, len);
        }
      });
    }
    const libCastTarget = this.shadowRoot.getElementById("libCastTarget");
    if (libCastTarget) {
      libCastTarget.addEventListener("change", () => {
        this._libraryCastTarget = libCastTarget.value;
      });
    }
    this.shadowRoot.querySelectorAll("[data-lib-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._libraryCategory = btn.dataset.libCat;
        this._renderBody();
      });
    });
    this.shadowRoot.querySelectorAll("[data-lib-wf]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._libraryWorkflowFilter = btn.dataset.libWf || "all";
        this._renderBody();
      });
    });
    this.shadowRoot.querySelectorAll("[data-lib-tag]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const tag = btn.dataset.libTag || "";
        this._libraryTagFilter =
          (this._libraryTagFilter || "").toLowerCase() === tag.toLowerCase() ? "" : tag;
        this._renderBody();
      });
    });
    this.shadowRoot.getElementById("libExportBtn")?.addEventListener("click", async () => {
      try {
        const bundle = await this._hass.callWS({ type: "runecast/library_export" });
        const json = JSON.stringify(bundle, null, 2);
        const blob = new Blob([json], { type: "application/json" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        const day = new Date().toISOString().slice(0, 10);
        a.href = url;
        a.download = `runecast-library-${day}.json`;
        a.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
        this._showToast(`Exported ${(bundle?.items || []).length} shards to JSON`);
      } catch (err) {
        this._showToast(`Export error: ${err?.message || "Failed"}`, true);
      }
    });
    this.shadowRoot.getElementById("libImportToggleBtn")?.addEventListener("click", () => {
      this._showImportPanel = !this._showImportPanel;
      this._renderBody();
    });
    this.shadowRoot.getElementById("libImportCloseBtn")?.addEventListener("click", () => {
      this._showImportPanel = false;
      this._renderBody();
    });
    const impFile = this.shadowRoot.getElementById("libImportFile");
    if (impFile) {
      impFile.addEventListener("change", () => {
        const f = impFile.files?.[0];
        if (!f) return;
        const reader = new FileReader();
        reader.onload = () => {
          const ta = this.shadowRoot.getElementById("libImportTextarea");
          if (ta) ta.value = String(reader.result || "");
        };
        reader.readAsText(f);
      });
    }
    this.shadowRoot.getElementById("libImportRunBtn")?.addEventListener("click", async () => {
      const ta = this.shadowRoot.getElementById("libImportTextarea");
      const rawText = String(ta?.value || "").trim();
      if (!rawText) {
        this._showToast("Select a JSON file or paste backup JSON first", true);
        return;
      }
      let bundle;
      try {
        bundle = JSON.parse(rawText);
      } catch {
        this._showToast("Invalid JSON backup format", true);
        return;
      }
      const replace = Boolean(this.shadowRoot.getElementById("libImportReplace")?.checked);
      try {
        const resp = await this._hass.callWS({
          type: "runecast/library_import",
          bundle,
          replace,
        });
        this._library = Array.isArray(resp?.items) ? resp.items : this._library;
        if (this._data) this._data.library_count = this._library.length;
        this._syncLibraryUidMap();
        this._showImportPanel = false;
        this._showToast(
          replace
            ? `Replaced Library with ${this._library.length} shard(s)`
            : `Imported Library (added ${resp?.added ?? 0}, updated ${resp?.updated ?? 0})`
        );
        this._renderBody();
      } catch (err) {
        this._showToast(`Import error: ${err?.message || "Failed"}`, true);
      }
    });
    const markShardFlag = async (id, patch, okMsg) => {
      try {
        const resp = await this._hass.callWS({
          type: "runecast/library_mark_status",
          shard_ids: [id],
          ...patch,
        });
        this._library = Array.isArray(resp?.items) ? resp.items : this._library;
        if (okMsg) this._showToast(okMsg);
        this._renderBody();
      } catch (err) {
        this._showToast(`Error: ${err?.message || "Update failed"}`, true);
      }
    };
    this.shadowRoot.querySelectorAll("[data-fav-shard]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.dataset.favShard;
        const item = this._library.find((it) => it.id === id);
        if (!item) return;
        markShardFlag(id, { favorite: !item.favorite });
      });
    });
    this.shadowRoot.querySelectorAll("[data-toggle-burned]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.dataset.toggleBurned;
        const item = this._library.find((it) => it.id === id);
        if (!item) return;
        markShardFlag(id, { burned: !Boolean(item.burned_at) });
      });
    });
    this.shadowRoot.querySelectorAll("[data-toggle-printed]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.dataset.togglePrinted;
        const item = this._library.find((it) => it.id === id);
        if (!item) return;
        markShardFlag(id, { printed: !Boolean(item.printed_at) });
      });
    });
    this.shadowRoot.querySelectorAll("[data-open-shard]").forEach((el) => {
      el.addEventListener("click", (ev) => {
        if (ev.target.closest("[data-select-shard]")) return;
        this._selectedShardId = el.dataset.openShard;
        this._view = "shard_detail";
        this._renderBody();
      });
    });
    const backToLib = () => {
      this._view = "library";
      this._renderBody();
    };
    this.shadowRoot.getElementById("sdBackLibraryBtn")?.addEventListener("click", backToLib);
    this.shadowRoot.getElementById("sdBackLibraryBtn2")?.addEventListener("click", backToLib);
    const editDetailShard = () => {
      const item = this._library.find((it) => it.id === this._selectedShardId);
      if (item) this._openStudio(item, "shard_detail");
    };
    this.shadowRoot.getElementById("sdEditStudioBtn")?.addEventListener("click", editDetailShard);
    this.shadowRoot.getElementById("sdEditStudioBtn2")?.addEventListener("click", editDetailShard);
    const sdCastTarget = this.shadowRoot.getElementById("sdCastTarget");
    if (sdCastTarget) {
      sdCastTarget.addEventListener("change", () => {
        this._libraryCastTarget = sdCastTarget.value;
      });
    }
    this.shadowRoot.getElementById("sdDownloadPngBtn")?.addEventListener("click", async () => {
      const item = this._library.find((it) => it.id === this._selectedShardId);
      if (item) await this._exportSingleCr80Png(item);
    });
    this.shadowRoot.getElementById("sdDownloadA4Btn")?.addEventListener("click", async () => {
      const item = this._library.find((it) => it.id === this._selectedShardId);
      if (!item) return;
      await this._exportA4SheetPng([item], {
        sheet: "fronts",
        sizing: this._printSizingMode,
        cropMarks: this._printCropMarks,
      });
      if (item.id) {
        try {
          const resp = await this._hass.callWS({
            type: "runecast/library_mark_status",
            shard_ids: [item.id],
            printed: true,
          });
          if (Array.isArray(resp?.items)) {
            this._library = resp.items;
            this._renderBody();
          }
        } catch {}
      }
    });
    const openNewShard = () => this._openStudio({}, "library");
    this.shadowRoot.getElementById("libNewBtn")?.addEventListener("click", openNewShard);
    this.shadowRoot.getElementById("libEmptyNewBtn")?.addEventListener("click", openNewShard);
    this.shadowRoot.getElementById("libDefaultsBtn")?.addEventListener("click", () => {
      this._showDefaultStylesPanel = !this._showDefaultStylesPanel;
      if (this._showDefaultStylesPanel) this._initDefaultStylesDraft();
      this._renderBody();
    });
    this.shadowRoot.getElementById("libDefaultsCloseBtn")?.addEventListener("click", () => {
      this._showDefaultStylesPanel = false;
      this._renderBody();
    });
    this.shadowRoot.querySelectorAll("[data-def-cat][data-def-key]").forEach((el) => {
      el.addEventListener("change", () => {
        if (!this._defaultStylesDraft) return;
        const cat = el.dataset.defCat;
        const key = el.dataset.defKey;
        const entry = this._defaultStylesDraft[cat];
        if (!entry) return;
        const prev = entry[key];
        entry[key] = el.value;
        if (key === "layout") {
          if (el.value === "cinema") {
            entry.show_title = false;
            entry.show_subtitle = false;
            this._renderBody();
          } else if (prev === "cinema" && !entry.show_title && !entry.show_subtitle) {
            entry.show_title = true;
            entry.show_subtitle = true;
            this._renderBody();
          }
        }
      });
    });
    this.shadowRoot.querySelectorAll("[data-def-cat][data-def-bool]").forEach((el) => {
      el.addEventListener("change", () => {
        if (!this._defaultStylesDraft) return;
        const entry = this._defaultStylesDraft[el.dataset.defCat];
        if (entry) entry[el.dataset.defBool] = Boolean(el.checked);
      });
    });
    this.shadowRoot.querySelectorAll("[data-def-cat][data-def-color]").forEach((el) => {
      el.addEventListener("input", () => {
        if (!this._defaultStylesDraft) return;
        const entry = this._defaultStylesDraft[el.dataset.defCat];
        if (entry) entry[el.dataset.defColor] = el.value.toUpperCase();
      });
    });
    this.shadowRoot.querySelectorAll("[data-def-accent-auto]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (!this._defaultStylesDraft) return;
        const entry = this._defaultStylesDraft[btn.dataset.defAccentAuto];
        if (entry) entry.accent = "";
        this._renderBody();
      });
    });
    this.shadowRoot.getElementById("libDefaultsResetBtn")?.addEventListener("click", async () => {
      try {
        const resp = await this._hass.callWS({
          type: "runecast/library_save_defaults",
          reset: true,
        });
        this._libraryDefaultStyles = resp?.default_styles || {};
        this._initDefaultStylesDraft();
        this._showToast("Reset default shard styles to built-in presets");
        this._renderBody();
      } catch (err) {
        this._showToast(`Error: ${err?.message || "Reset failed"}`, true);
      }
    });
    this.shadowRoot.getElementById("libDefaultsSaveBtn")?.addEventListener("click", async () => {
      if (!this._defaultStylesDraft) return;
      try {
        const resp = await this._hass.callWS({
          type: "runecast/library_save_defaults",
          default_styles: this._defaultStylesDraft,
        });
        this._libraryDefaultStyles = resp?.default_styles || this._defaultStylesDraft;
        this._showDefaultStylesPanel = false;
        this._showToast("Saved default shard styles");
        this._renderBody();
      } catch (err) {
        this._showToast(`Error: ${err?.message || "Save failed"}`, true);
      }
    });
    // Open Home Assistant's own pages in place, without a full page load
    this.shadowRoot.querySelectorAll("[data-ha-link]").forEach((link) => {
      link.addEventListener("click", (ev) => {
        if (ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.altKey || ev.button !== 0) return;
        const href = ev.currentTarget.getAttribute("href");
        if (!href) return;
        ev.preventDefault();
        window.history.pushState(null, "", href);
        window.dispatchEvent(new Event("location-changed"));
      });
    });

    this.shadowRoot.getElementById("npEditShardBtn")?.addEventListener("click", () => {
      const dev = this._findDevice(this._selectedDeviceId);
      if (!dev) return;
      const shard = this._liveShardForDevice(dev);
      const matched = this._findLibraryItemForLiveShard(shard);
      if (matched) {
        this._openStudio(matched, "device");
      } else if (shard?.hasShardData) {
        this._openStudio(
          {
            action_type: shard.type || "album",
            media: shard.media || shard.raw || "",
            title: shard.media || "",
            uid: shard.cardUid || "",
          },
          "device"
        );
      }
    });

    this.shadowRoot.getElementById("libPrintBtn")?.addEventListener("click", () => {
      this._showPrintShop = !this._showPrintShop;
      this._renderBody();
    });
    this.shadowRoot.getElementById("printShopCloseBtn")?.addEventListener("click", () => {
      this._showPrintShop = false;
      this._renderBody();
    });
    this.shadowRoot.querySelectorAll("[data-print-sizing]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._printSizingMode = btn.dataset.printSizing || "bleed";
        this._renderBody();
      });
    });
    this.shadowRoot.getElementById("printShopCropMarks")?.addEventListener("change", (ev) => {
      this._printCropMarks = Boolean(ev.target.checked);
    });
    this.shadowRoot.getElementById("printShopFrontsBtn")?.addEventListener("click", async () => {
      const visible = this._filteredLibraryItems();
      const chosen =
        this._librarySelectedIds.size > 0
          ? this._library.filter((it) => this._librarySelectedIds.has(it.id))
          : visible;
      await this._exportA4SheetPng(chosen, {
        sheet: "fronts",
        sizing: this._printSizingMode,
        cropMarks: this._printCropMarks,
      });
      const printedIds = chosen.slice(0, 9).map((it) => it.id).filter(Boolean);
      if (printedIds.length) {
        try {
          const resp = await this._hass.callWS({
            type: "runecast/library_mark_status",
            shard_ids: printedIds,
            printed: true,
          });
          if (Array.isArray(resp?.items)) {
            this._library = resp.items;
            this._renderBody();
          }
        } catch {}
      }
    });
    this.shadowRoot.getElementById("printShopBacksBtn")?.addEventListener("click", async () => {
      await this._exportA4SheetPng([], {
        sheet: "backs",
        sizing: this._printSizingMode,
        cropMarks: this._printCropMarks,
      });
    });
    this.shadowRoot.querySelectorAll("[data-select-shard]").forEach((cb) => {
      cb.addEventListener("click", (ev) => ev.stopPropagation());
      cb.addEventListener("change", () => {
        const id = cb.dataset.selectShard;
        if (cb.checked) this._librarySelectedIds.add(id);
        else this._librarySelectedIds.delete(id);
        this._renderBody();
      });
    });
    this.shadowRoot.querySelectorAll("[data-edit-shard]").forEach((el) => {
      el.addEventListener("click", (ev) => {
        if (ev.target.closest("[data-select-shard]")) return;
        const item = this._library.find((it) => it.id === el.dataset.editShard);
        if (item) this._openStudio(item, "library");
      });
    });
    this.shadowRoot.querySelectorAll("[data-forge-shard]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const item = this._library.find((it) => it.id === btn.dataset.forgeShard);
        if (item) this._sendItemToForge(item);
      });
    });
    this.shadowRoot.querySelectorAll("[data-cast-shard]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const item = this._library.find((it) => it.id === btn.dataset.castShard);
        if (!item) return;
        const target = this._libraryCastTarget || "";
        const payload = { type: "runecast/cast_shard", shard_id: item.id };
        if (target.startsWith("device:")) payload.device_id = target.slice(7);
        else if (target.startsWith("player:")) payload.target_player = target.slice(7);
        try {
          await this._hass.callWS(payload);
          this._showToast(`Casting "${item.title || item.media}"`);
        } catch (err) {
          this._showToast(`Error: ${err?.message || "Cast failed"}`, true);
        }
      });
    });
    this.shadowRoot.querySelectorAll("[data-ask-del-shard]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._libraryDeleteConfirmId = btn.dataset.askDelShard;
        this._renderBody();
      });
    });
    this.shadowRoot.querySelectorAll("[data-cancel-del-shard]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._libraryDeleteConfirmId = null;
        this._renderBody();
      });
    });
    this.shadowRoot.querySelectorAll("[data-confirm-del-shard]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = btn.dataset.confirmDelShard;
        try {
          const resp = await this._hass.callWS({ type: "runecast/library_delete", shard_id: id });
          this._library = Array.isArray(resp?.items) ? resp.items : [];
          this._librarySelectedIds.delete(id);
          this._libraryDeleteConfirmId = null;
          if (this._data) this._data.library_count = this._library.length;
          this._syncLibraryUidMap();
          this._showToast("Deleted RuneShard from Library");
          this._renderBody();
        } catch (err) {
          this._showToast(`Error: ${err?.message || "Delete failed"}`, true);
        }
      });
    });

    // Card Studio bindings
    const studioBack = () => {
      if (this._studioReturnView === "shard_detail" && this._selectedShardId) {
        this._view = "shard_detail";
      } else if (this._studioReturnView === "device" && this._selectedDeviceId) {
        this._view = "device";
      } else {
        this._view = "library";
      }
      this._renderBody();
    };
    this.shadowRoot.getElementById("studioBackBtn")?.addEventListener("click", studioBack);
    this.shadowRoot.getElementById("studioCancelBtn")?.addEventListener("click", studioBack);

    // Studio Category Tiles, Subtype Pills & Control Command Buttons
    this.shadowRoot.querySelectorAll("[data-studio-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (!this._studioDraft) return;
        const cat = btn.dataset.studioCat;
        const subs = SHARD_SUBTYPES_BY_CATEGORY[cat] || SHARD_SUBTYPES_BY_CATEGORY.music;
        const prevCat = libraryCategoryForType(this._studioDraft.action_type);
        this._studioDraft.action_type = subs[0].type;
        if (cat !== "audiobook") this._studioArtSource = "auto";
        if (cat === "controls" && prevCat !== "controls") {
          this._studioDraft.media = "play_pause";
          if (!this._studioDraft.title) this._studioDraft.title = "Play / Pause";
          this._studioDraft.volume = 0;
          this._studioDraft.sleep_minutes = 0;
        } else if (prevCat === "controls" && cat !== "controls") {
          this._studioDraft.media = "";
        }
        if ((cat === "scene") !== (prevCat === "scene")) this._studioDraft.media = "";
        if (!this._studioDraft.id && !this._studioStyleTouched) {
          this._studioDraft.card_style = this._defaultStyleForActionType(this._studioDraft.action_type);
        }
        this._renderBody();
      });
    });

    this.shadowRoot.querySelectorAll("[data-studio-subtype]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (!this._studioDraft) return;
        const prevType = this._studioDraft.action_type;
        const nextType = btn.dataset.studioSubtype;
        this._studioDraft.action_type = nextType;
        if (usesHaIcon(nextType) && prevType !== nextType) this._studioDraft.media = "";
        if (nextType !== "audiobook") this._studioArtSource = "auto";
        if (["plex_season", "plex_episode", "plex_show", "plex_shuffle"].includes(prevType) && ["plex_season", "plex_episode", "plex_show", "plex_shuffle"].includes(nextType)) {
          const p = parsePlexSpecClient(this._studioDraft.media);
          this._studioDraft.media = buildPlexSpecClient(
            p.show,
            p.season || (nextType === "plex_season" || nextType === "plex_episode" ? "1" : ""),
            p.episode || (nextType === "plex_episode" ? "1" : ""),
            nextType,
            p.library
          );
        }
        if (!this._studioDraft.id && !this._studioStyleTouched) {
          this._studioDraft.card_style = this._defaultStyleForActionType(this._studioDraft.action_type);
        }
        this._renderBody();
      });
    });

    this.shadowRoot.querySelectorAll("[data-studio-plex-part]").forEach((el) => {
      el.addEventListener("input", () => {
        if (!this._studioDraft) return;
        const showEl = this.shadowRoot.querySelector('[data-studio-plex-part="show"]');
        const seasonEl = this.shadowRoot.querySelector('[data-studio-plex-part="season"]');
        const epEl = this.shadowRoot.querySelector('[data-studio-plex-part="episode"]');
        const existing = parsePlexSpecClient(this._studioDraft.media);
        const showVal = showEl?.value || "";
        const seasonVal = seasonEl?.value || "";
        const epVal = epEl?.value || "";
        this._studioDraft.media = buildPlexSpecClient(
          showVal,
          seasonVal,
          epVal,
          this._studioDraft.action_type,
          existing.library
        );
        if (!this._studioDraft.title || this._studioDraft.title === existing.show) {
          this._studioDraft.title = showVal;
        }
        const badge = this.shadowRoot?.getElementById("studioByteBadge");
        if (badge) {
          const n = computeNdefByteLen(this._studioDraft);
          badge.textContent = byteLabel(n);
          badge.classList.toggle("over", n > MAX_ACTION_BYTES);
        }
        this._redrawStudioCanvas();
      });
    });

    this.shadowRoot.querySelectorAll("[data-studio-cmd]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (!this._studioDraft) return;
        this._studioDraft.action_type = "cmd";
        this._studioDraft.media = btn.dataset.studioCmd;
        this._studioDraft.title = btn.dataset.cmdLabel || btn.dataset.studioCmd;
        this._renderBody();
      });
    });

    this.shadowRoot.querySelectorAll("[data-studio-field]").forEach((el) => {
      const evt = el.tagName === "SELECT" ? "change" : "input";
      el.addEventListener(evt, () => {
        if (!this._studioDraft) return;
        const field = el.dataset.studioField;
        if (field === "volume" || field === "sleep_minutes") {
          this._studioDraft[field] = Number(el.value || 0);
        } else if (field === "uid") {
          this._studioDraft[field] = normalizeUidClient(el.value);
        } else {
          this._studioDraft[field] = el.value;
        }
        const badge = this.shadowRoot?.getElementById("studioByteBadge");
        if (badge) {
          const n = computeNdefByteLen(this._studioDraft);
          badge.textContent = byteLabel(n);
          badge.classList.toggle("over", n > MAX_ACTION_BYTES);
        }
        this._redrawStudioCanvas();
      });
    });

    this.shadowRoot.getElementById("captureUidBtn")?.addEventListener("click", () => {
      this._captureLatestTagUid();
    });

    this.shadowRoot.querySelectorAll("[data-studio-layout]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (!this._studioDraft) return;
        const prev = this._studioDraft.card_style.layout;
        const next = btn.dataset.studioLayout;
        this._studioStyleTouched = true;
        this._studioDraft.card_style.layout = next;
        if (next === "cinema") {
          this._studioDraft.card_style.show_title = false;
          this._studioDraft.card_style.show_subtitle = false;
        } else if (
          prev === "cinema" &&
          !this._studioDraft.card_style.show_title &&
          !this._studioDraft.card_style.show_subtitle
        ) {
          this._studioDraft.card_style.show_title = true;
          this._studioDraft.card_style.show_subtitle = true;
        }
        this._renderBody();
      });
    });

    this.shadowRoot.querySelectorAll("[data-studio-fit]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (!this._studioDraft) return;
        this._studioStyleTouched = true;
        this._studioDraft.card_style.fit = btn.dataset.studioFit;
        this._renderBody();
      });
    });

    this.shadowRoot.getElementById("studioSetDefaultBtn")?.addEventListener("click", async () => {
      if (!this._studioDraft) return;
      const cat = libraryCategoryForType(this._studioDraft.action_type);
      const catMeta = STYLE_CATEGORY_META.find((c) => c.id === cat);
      try {
        const resp = await this._hass.callWS({
          type: "runecast/library_save_defaults",
          category: cat,
          style: this._studioDraft.card_style,
        });
        if (resp?.default_styles) this._libraryDefaultStyles = resp.default_styles;
        this._showToast(`Saved default style for ${catMeta ? catMeta.label : cat}`);
      } catch (err) {
        this._showToast(`Error: ${err?.message || "Could not save default"}`, true);
      }
    });

    const accentPicker = this.shadowRoot.getElementById("studioAccentPicker");
    if (accentPicker) {
      accentPicker.addEventListener("input", () => {
        if (!this._studioDraft) return;
        this._studioStyleTouched = true;
        this._studioDraft.card_style.accent = accentPicker.value.toUpperCase();
        this._redrawStudioCanvas();
      });
    }
    this.shadowRoot.getElementById("studioAccentAutoBtn")?.addEventListener("click", () => {
      if (!this._studioDraft) return;
      this._studioStyleTouched = true;
      this._studioDraft.card_style.accent = "";
      this._renderBody();
    });
    const showTitleCb = this.shadowRoot.getElementById("studioShowTitle");
    if (showTitleCb) {
      showTitleCb.addEventListener("change", () => {
        if (!this._studioDraft) return;
        this._studioStyleTouched = true;
        this._studioDraft.card_style.show_title = Boolean(showTitleCb.checked);
        this._redrawStudioCanvas();
      });
    }
    const showSubCb = this.shadowRoot.getElementById("studioShowSub");
    if (showSubCb) {
      showSubCb.addEventListener("change", () => {
        if (!this._studioDraft) return;
        this._studioStyleTouched = true;
        this._studioDraft.card_style.show_subtitle = Boolean(showSubCb.checked);
        this._redrawStudioCanvas();
      });
    }
    const syncCropUi = () => {
      const st = this._studioDraft?.card_style;
      if (!st) return;
      const z = Number(st.zoom || 1);
      const ox = Math.round(Number(st.offset_x || 0));
      const oy = Math.round(Number(st.offset_y || 0));
      const zOut = this.shadowRoot.getElementById("studioZoomVal");
      const xOut = this.shadowRoot.getElementById("studioOffXVal");
      const yOut = this.shadowRoot.getElementById("studioOffYVal");
      const rOut = this.shadowRoot.getElementById("studioCropReadout");
      if (zOut) zOut.textContent = `${z.toFixed(2)}×`;
      if (xOut) xOut.textContent = String(ox);
      if (yOut) yOut.textContent = String(oy);
      if (rOut) rOut.textContent = `${z.toFixed(2)}× · X:${ox} Y:${oy}`;
      this.shadowRoot.querySelectorAll("[data-studio-style-num]").forEach((inp) => {
        const k = inp.dataset.studioStyleNum;
        if (k === "zoom") inp.value = String(z);
        else if (k === "offset_x") inp.value = String(ox);
        else if (k === "offset_y") inp.value = String(oy);
      });
    };

    this.shadowRoot.getElementById("studioToggleCropLockBtn")?.addEventListener("click", () => {
      this._studioCropUnlocked = !this._studioCropUnlocked;
      this._renderBody();
    });

    const studioCanvas = this.shadowRoot.getElementById("studioCanvas");
    if (studioCanvas && this._studioDraft?.artwork_url) {
      let dragging = false;
      let startX = 0;
      let startY = 0;
      let startOffX = 0;
      let startOffY = 0;
      let rafPending = false;

      studioCanvas.addEventListener("pointerdown", (ev) => {
        if (!this._studioCropUnlocked || !this._studioDraft?.artwork_url) return;
        dragging = true;
        startX = ev.clientX;
        startY = ev.clientY;
        startOffX = Number(this._studioDraft.card_style.offset_x || 0);
        startOffY = Number(this._studioDraft.card_style.offset_y || 0);
        studioCanvas.classList.add("is-dragging");
        try { studioCanvas.setPointerCapture(ev.pointerId); } catch {}
      });
      studioCanvas.addEventListener("pointermove", (ev) => {
        if (!this._studioCropUnlocked || !dragging || !this._studioDraft) return;
        const rect = studioCanvas.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        const dx = Math.round(((ev.clientX - startX) / rect.width) * 100);
        const dy = Math.round(((ev.clientY - startY) / rect.height) * 100);
        this._studioDraft.card_style.offset_x = Math.max(-50, Math.min(50, startOffX + dx));
        this._studioDraft.card_style.offset_y = Math.max(-50, Math.min(50, startOffY + dy));
        syncCropUi();
        if (!rafPending) {
          rafPending = true;
          requestAnimationFrame(() => {
            rafPending = false;
            this._redrawStudioCanvas();
          });
        }
      });
      const endDrag = () => {
        dragging = false;
        studioCanvas.classList.remove("is-dragging");
      };
      studioCanvas.addEventListener("pointerup", endDrag);
      studioCanvas.addEventListener("pointercancel", endDrag);
      studioCanvas.addEventListener(
        "wheel",
        (ev) => {
          if (!this._studioCropUnlocked || !this._studioDraft?.artwork_url) return;
          ev.preventDefault();
          const cur = Number(this._studioDraft.card_style.zoom || 1);
          const next = Math.max(0.7, Math.min(2.5, Number((cur - Math.sign(ev.deltaY) * 0.08).toFixed(2))));
          this._studioDraft.card_style.zoom = next;
          syncCropUi();
          this._redrawStudioCanvas();
        },
        { passive: false }
      );
    }

    this.shadowRoot.getElementById("studioResetCropBtn")?.addEventListener("click", () => {
      if (!this._studioDraft) return;
      this._studioDraft.card_style.zoom = 1.0;
      this._studioDraft.card_style.offset_x = 0;
      this._studioDraft.card_style.offset_y = 0;
      syncCropUi();
      this._redrawStudioCanvas();
    });

    const mediaSearchInput = this.shadowRoot.getElementById("studioMediaSearchInput");
    if (mediaSearchInput) {
      mediaSearchInput.addEventListener("input", () => {
        this._studioMediaQuery = mediaSearchInput.value;
      });
      mediaSearchInput.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") {
          ev.preventDefault();
          this.shadowRoot.getElementById("studioMediaSearchBtn")?.click();
        }
      });
    }

    this.shadowRoot.getElementById("studioMediaSearchBtn")?.addEventListener("click", async () => {
      const qEl = this.shadowRoot.getElementById("studioMediaSearchInput");
      const query = String(qEl?.value || this._studioMediaQuery || this._studioDraft?.title || this._studioDraft?.media || "").trim();
      if (!query) {
        this._showToast("Enter a search term to browse your library", true);
        return;
      }
      this._studioMediaQuery = query;
      this._studioMediaNote = "";
      this._studioMediaSearching = true;
      this._renderBody();
      try {
        const resp = await this._hass.callWS({
          type: "runecast/search_media",
          query,
          action_type: this._studioDraft?.action_type || "",
        });
        this._studioMediaResults = Array.isArray(resp?.results) ? resp.results : [];
        if (!this._studioMediaResults.length) {
          this._studioMediaNote = String(resp?.note || "No matching media found.");
        }
      } catch (err) {
        this._studioMediaNote = `Browse error: ${err?.message || "Failed"}`;
        this._showToast(this._studioMediaNote, true);
      } finally {
        this._studioMediaSearching = false;
        this._renderBody();
      }
    });

    this.shadowRoot.querySelectorAll("[data-pick-media-idx]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const picked = this._studioMediaResults[Number(btn.dataset.pickMediaIdx)];
        if (!picked || !this._studioDraft) return;
        const t = this._studioDraft.action_type;
        if (t === "uri" && picked.uri) {
          this._studioDraft.media = picked.uri;
        } else if (t === "plex_season" || t === "plex_episode") {
          const parsed = parsePlexSpecClient(this._studioDraft.media);
          this._studioDraft.media = buildPlexSpecClient(
            picked.media_value || picked.title,
            parsed.season,
            parsed.episode,
            t,
            parsed.library
          );
        } else {
          this._studioDraft.media = picked.media_value || picked.title;
        }
        Object.assign(this._studioDraft, {
          by: picked.by || "",
          year: Number(picked.year || 0),
          media_id: "",
          link: picked.uri || "",
          details_key: detailsKey(this._studioDraft),
        });
        this._studioDraft.title = picked.title || this._studioDraft.title;
        if (picked.subtitle) this._studioDraft.subtitle = picked.subtitle;
        this._studioSearchQuery = picked.title || this._studioSearchQuery;
        if (picked.artwork_data_url) {
          const small = await this._downscaleImageDataUrl(picked.artwork_data_url, 640);
          this._studioDraft.artwork_url = small;
        }
        this._studioMediaResults = [];
        this._studioMediaNote = "";
        this._showToast(`Filled from ${picked.source}: ${picked.title}`);
        this._renderBody();
      });
    });

    this.shadowRoot.querySelectorAll("[data-studio-style-num]").forEach((el) => {
      el.addEventListener("input", () => {
        if (!this._studioDraft) return;
        const key = el.dataset.studioStyleNum;
        const val = Number(el.value || 0);
        this._studioDraft.card_style[key] = val;
        syncCropUi();
        this._redrawStudioCanvas();
      });
    });

    const artSearchInput = this.shadowRoot.getElementById("artworkSearchInput");
    if (artSearchInput) {
      artSearchInput.addEventListener("input", () => {
        this._studioSearchQuery = artSearchInput.value;
      });
      artSearchInput.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") {
          ev.preventDefault();
          this.shadowRoot.getElementById("searchArtworkBtn")?.click();
        }
      });
    }

    this.shadowRoot.querySelectorAll("[data-art-source]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._studioArtSource = btn.dataset.artSource || "auto";
        this._renderBody();
        if (this._studioSearchQuery && this._studioSearchQuery.trim()) {
          this.shadowRoot.getElementById("searchArtworkBtn")?.click();
        }
      });
    });

    this.shadowRoot.getElementById("searchArtworkBtn")?.addEventListener("click", async () => {
      const qEl = this.shadowRoot.getElementById("artworkSearchInput");
      const query = String(qEl?.value || this._studioSearchQuery || this._studioDraft?.title || this._studioDraft?.media || "").trim();
      if (!query) {
        this._showToast("Enter a title to search for artwork", true);
        return;
      }
      this._studioSearchQuery = query;
      this._studioSearchNote = "";
      this._studioSearching = true;
      this._renderBody();
      try {
        const resp = await this._hass.callWS({
          type: "runecast/search_artwork",
          query,
          action_type: this._studioDraft?.action_type || "",
          source: this._studioDraft?.action_type === "audiobook" ? this._studioArtSource : "auto",
        });
        this._studioArtworkResults = Array.isArray(resp?.results) ? resp.results : [];
        if (!this._studioArtworkResults.length) {
          this._studioSearchNote = String(resp?.note || "No matching artwork found in Plex or Music Assistant.");
          this._showToast(this._studioSearchNote);
        }
      } catch (err) {
        this._studioSearchNote = `Artwork search error: ${err?.message || "Failed"}`;
        this._showToast(this._studioSearchNote, true);
      } finally {
        this._studioSearching = false;
        this._renderBody();
      }
    });

    this.shadowRoot.querySelectorAll("[data-pick-artwork]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const pick = this._studioArtworkResults[Number(btn.dataset.pickArtwork)];
        if (!pick || !this._studioDraft) return;
        const small = await this._downscaleImageDataUrl(pick.data_url, 640);
        this._studioDraft.artwork_url = small;
        if (!this._studioDraft.title && pick.title) this._studioDraft.title = pick.title;
        if (!this._studioDraft.subtitle && pick.subtitle) this._studioDraft.subtitle = pick.subtitle;
        if (!this._studioDraft.media && pick.media_title) this._studioDraft.media = pick.media_title;
        this._showToast(`Applied ${pick.source} artwork`);
        this._renderBody();
      });
    });

    this.shadowRoot.getElementById("fetchArtworkUrlBtn")?.addEventListener("click", async () => {
      const urlInput = this.shadowRoot.getElementById("artworkUrlInput");
      const rawUrl = String(urlInput?.value || "").trim();
      if (!rawUrl || !this._studioDraft) return;
      try {
        const resp = await this._hass.callWS({
          type: "runecast/fetch_artwork_data_url",
          url: rawUrl,
        });
        const small = await this._downscaleImageDataUrl(resp.data_url, 640);
        this._studioDraft.artwork_url = small;
        this._showToast("Artwork fetched & optimised");
        this._renderBody();
      } catch (err) {
        this._showToast(`Error: ${err?.message || "Could not fetch URL"}`, true);
      }
    });

    const fileInput = this.shadowRoot.getElementById("artworkFileInput");
    if (fileInput) {
      fileInput.addEventListener("change", () => {
        const file = fileInput.files?.[0];
        if (!file || !this._studioDraft) return;
        const reader = new FileReader();
        reader.onload = async () => {
          const small = await this._downscaleImageDataUrl(String(reader.result || ""), 640);
          this._studioDraft.artwork_url = small;
          this._showToast("Uploaded & optimised artwork");
          this._renderBody();
        };
        reader.readAsDataURL(file);
      });
    }

    this.shadowRoot.getElementById("clearArtworkBtn")?.addEventListener("click", () => {
      if (!this._studioDraft) return;
      this._studioDraft.artwork_url = "";
      this._renderBody();
    });

    this.shadowRoot.getElementById("studioDownloadPngBtn")?.addEventListener("click", async () => {
      if (this._studioDraft) await this._exportSingleCr80Png(this._studioDraft);
    });
    this.shadowRoot.getElementById("studioDownloadA4Btn")?.addEventListener("click", async () => {
      if (this._studioDraft) await this._exportA4SheetPng([this._studioDraft]);
    });

    const saveStudio = async (andForge = false) => {
      const d = this._studioDraft;
      if (!d) return;
      if (!String(d.media || "").trim()) {
        this._showToast("Enter a Media / Title / URI / Scene before saving", true);
        return;
      }
      try {
        const resp = await this._hass.callWS({
          type: "runecast/library_save",
          item: {
            id: d.id || undefined,
            title: String(d.title || d.media).trim(),
            subtitle: String(d.subtitle || "").trim(),
            action_type: d.action_type,
            media: String(d.media).trim(),
            volume: Number(d.volume || 0),
            sleep_minutes: Number(d.sleep_minutes || 0),
            speaker_override: String(d.speaker_override || "").trim(),
            ...(detailsStillApply(d)
              ? { by: d.by, year: d.year, media_id: d.media_id, link: d.link }
              : { by: "", year: 0, media_id: "", link: "" }),
            uid: normalizeUidClient(d.uid),
            artwork_url: d.artwork_url || "",
            favorite: Boolean(d.favorite),
            tags: String(d.tags || "")
              .split(",")
              .map((s) => s.trim())
              .filter(Boolean),
            card_style: d.card_style,
          },
        });
        this._library = Array.isArray(resp?.items) ? resp.items : this._library;
        this._libraryLoaded = true;
        if (this._data) this._data.library_count = this._library.length;
        this._syncLibraryUidMap();
        const savedItem = resp?.item || d;
        this._showToast(`Saved "${savedItem.title || savedItem.media}" to Library`);
        if (andForge) {
          const forgeDev = this._defaultForgeDevice(this._studioForgeDeviceId);
          if (forgeDev) {
            await this._burnShardToForge(forgeDev, savedItem, { navigateToForge: true });
          } else {
            this._view = "library";
            this._renderBody();
          }
        } else if (this._studioReturnView === "shard_detail" && (savedItem?.id || this._selectedShardId)) {
          this._selectedShardId = savedItem?.id || this._selectedShardId;
          this._view = "shard_detail";
          this._renderBody();
        } else {
          this._view = this._studioReturnView === "device" && this._selectedDeviceId ? "device" : "library";
          this._renderBody();
        }
      } catch (err) {
        this._showToast(`Error: ${err?.message || "Save failed"}`, true);
      }
    };
    this.shadowRoot.getElementById("studioSaveBtn")?.addEventListener("click", () => saveStudio(false));
    this.shadowRoot.getElementById("studioSaveForgeBtn")?.addEventListener("click", () => saveStudio(true));
  }
}

if (!customElements.get("runecast-panel")) {
  customElements.define("runecast-panel", RuneCastPanel);
}
