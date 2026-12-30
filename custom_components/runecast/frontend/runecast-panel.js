/**
 * RuneCast custom Home Assistant sidebar panel.
 * Obsidian & amber-gold arcane-tech command console using the official
 * RuneCast angular Raido R-in-crystal brand mark.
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
  podcast: { color: "#10B981", label: "Podcast", icon: "audiobook" },
  plex_film: { color: "#EF4444", label: "Plex · Film", icon: "film" },
  plex_show: { color: "#8B5CF6", label: "Plex · Next Ep", icon: "tv" },
  plex_shuffle: { color: "#8B5CF6", label: "Plex · Random Ep", icon: "tv" },
  cmd: { color: "#38BDF8", label: "Control", icon: "controls" },
  scene: { color: "#EC4899", label: "Smart Scene", icon: "scene" },
};

// Finalized RuneCast Minimalist Monoline category icons (matching #S1–#S8 cards)
const MONOLINE_ICONS = {
  music: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M9 17V6l10-2v11"/><circle cx="6.5" cy="17" r="2.5"/><circle cx="16.5" cy="15" r="2.5"/></svg>`,
  audiobook: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 12L5 10v8l7 2 7-2v-8l-7 2z"/><path d="M12 12v8"/><path d="M8.5 7.5a5 5 0 0 1 7 0"/><path d="M6.2 5a8.5 8.5 0 0 1 11.6 0"/></svg>`,
  film: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3.5" y="6" width="17" height="13" rx="2"/><path d="M3.5 10h17M8.5 6l-1.5 4M13.5 6l-1.5 4M18.5 6l-1.5 4"/><path d="M10.5 12.8l4 2.2-4 2.2v-4.4z"/></svg>`,
  tv: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3.5" y="8" width="17" height="11.5" rx="2.5"/><path d="M12 8L8 4M12 8l4-4"/><path d="M10.5 11.8l4 2.2-4 2.2v-4.4z"/></svg>`,
  controls: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M5.5 6.5l7.5 5.5-7.5 5.5V6.5z"/><path d="M15.5 7v10M19 7v10"/></svg>`,
  moon: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M19 14.5A7.5 7.5 0 0 1 9.5 5a7.5 7.5 0 1 0 9.5 9.5z"/></svg>`,
  hourglass: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M6.5 4h11M6.5 20h11M7.5 4v3.5L12 12l4.5 4.5V20M16.5 4v3.5L12 12l-4.5 4.5V20"/></svg>`,
  scene: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.9 6.6L20.5 12l-6.6 2.4L12 21l-1.9-6.6L3.5 12l6.6-2.4L12 3z"/><path d="M18.5 4v3M17 5.5h3"/></svg>`,
};

function iconForShard(type, fixedCmd = "") {
  if (type === "cmd" && String(fixedCmd).startsWith("sleep")) {
    return MONOLINE_ICONS.hourglass;
  }
  const key = CATEGORY_META[type]?.icon || "music";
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

function inferShardType(lastShard, explicitType) {
  if (explicitType && CATEGORY_META[explicitType]) return explicitType;
  if (!lastShard) return null;
  const text = String(lastShard).trim();
  if (text.startsWith("{")) {
    try {
      const obj = JSON.parse(text);
      const t = String(obj.t || obj.type || "").toLowerCase();
      if (CATEGORY_META[t]) return t;
    } catch {
      return null;
    }
  }
  const idx = text.indexOf(":");
  if (idx > 0) {
    const head = text.slice(0, idx).trim().toLowerCase();
    if (CATEGORY_META[head]) return head;
  }
  return null;
}

let _ringSeq = 0;

function ledRingSvg(color, active) {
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
    <svg class="led-ring ${active ? "is-active" : "is-idle"}" viewBox="0 0 44 44" width="42" height="42" aria-hidden="true">
      ${glow}
      <circle cx="22" cy="22" r="19" fill="#0d121c" stroke="${active ? color : "rgba(255,255,255,0.12)"}" stroke-opacity="${active ? "0.45" : "1"}" stroke-width="1.5"/>
      ${outer}
      <circle cx="22" cy="22" r="3.4" class="center-led" fill="${active ? color : "#7c5514"}"/>
    </svg>
  `;
}

function roleBadgeHtml(role, color, active) {
  const icon = ROLE_ICONS[role] || ROLE_ICONS.other;
  return `<div class="role-badge${active ? " is-active" : ""}" style="--badge-color:${color}" aria-hidden="true">${icon}</div>`;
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
    this._editingHub = false;
    this._confirmRemoveId = null;
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._renderedOnce) {
      this._renderedOnce = true;
      this._renderShell();
      this._loadOverview();
    }
  }

  set narrow(narrow) {
    this._narrow = Boolean(narrow);
    const btn = this.shadowRoot?.querySelector(".menu-btn");
    if (btn) btn.style.display = this._narrow ? "inline-flex" : "none";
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
    } catch (err) {
      this._error = err?.message || "Failed to load RuneCast overview.";
    } finally {
      this._loading = false;
      this._renderBody();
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
          --rc-surface-2: #19202e;
          --rc-inset: #0d121b;
          --rc-border: rgba(245, 158, 11, 0.16);
          --rc-border-subtle: rgba(255, 255, 255, 0.08);
          --rc-text: #f3f4f6;
          --rc-muted: #94a3b8;
          --rc-amber: #f59e0b;
          --rc-amber-hi: #fbbf24;
          --rc-copper: #fb923c;
          --rc-cyan: #38bdf8;
          --rc-emerald: #10b981;
          background:
            radial-gradient(ellipse 70% 42% at 50% -10%, rgba(245, 158, 11, 0.16), transparent 65%),
            radial-gradient(circle at 92% 18%, rgba(251, 146, 60, 0.08), transparent 36%),
            radial-gradient(circle at 8% 80%, rgba(56, 189, 248, 0.06), transparent 40%),
            var(--rc-bg);
          color: var(--rc-text);
          font-family: var(--paper-font-body1_-_font-family, Inter, Roboto, system-ui, sans-serif);
        }
        .hex-backdrop {
          min-height: 100vh;
          background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='56' height='98' viewBox='0 0 56 98'%3E%3Cpath fill='none' stroke='%23f59e0b' stroke-opacity='0.045' stroke-width='1' d='M28 66L0 50L0 16L28 0L56 16L56 50L28 66L28 100'/%3E%3C/svg%3E");
        }
        .hero {
          position: sticky;
          top: 0;
          z-index: 20;
          backdrop-filter: blur(14px);
          background: rgba(11, 14, 20, 0.86);
          border-bottom: 1px solid var(--rc-border);
        }
        .hero-inner {
          max-width: 1220px;
          margin: 0 auto;
          padding: 16px 24px;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 14px;
          flex-wrap: wrap;
        }
        .brand {
          display: flex;
          align-items: center;
          gap: 14px;
        }
        .medallion {
          width: 48px;
          height: 48px;
          border-radius: 14px;
          background: linear-gradient(145deg, #1d2432, #0f141d);
          border: 1px solid rgba(245, 158, 11, 0.45);
          box-shadow: 0 0 22px rgba(245, 158, 11, 0.18), inset 0 1px 0 rgba(255,255,255,0.06);
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
        }
        .brand-text h1 {
          margin: 0;
          font-size: 21px;
          font-weight: 800;
          letter-spacing: 0.12em;
          text-transform: uppercase;
          background: linear-gradient(90deg, #fff7ed, #fbbf24 55%, #f59e0b);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          background-clip: text;
        }
        .brand-sub {
          margin: 2px 0 0;
          font-size: 12px;
          color: var(--rc-muted);
          letter-spacing: 0.03em;
        }
        .version-pill {
          font-size: 11px;
          font-weight: 700;
          padding: 3px 10px;
          border-radius: 999px;
          background: rgba(245, 158, 11, 0.12);
          color: var(--rc-amber-hi);
          border: 1px solid rgba(245, 158, 11, 0.35);
          letter-spacing: 0.02em;
        }
        .actions {
          display: flex;
          align-items: center;
          gap: 10px;
          flex-wrap: wrap;
        }
        .btn {
          display: inline-flex;
          align-items: center;
          gap: 7px;
          border-radius: 10px;
          border: 1px solid var(--rc-border-subtle);
          background: rgba(255, 255, 255, 0.04);
          color: var(--rc-text);
          padding: 9px 14px;
          font-size: 13px;
          font-weight: 600;
          cursor: pointer;
          text-decoration: none;
          transition: border-color 0.15s ease, background 0.15s ease, transform 0.1s ease, box-shadow 0.15s ease;
        }
        .btn:hover {
          background: rgba(245, 158, 11, 0.1);
          border-color: rgba(245, 158, 11, 0.4);
        }
        .btn:active { transform: scale(0.98); }
        .btn-primary {
          background: linear-gradient(135deg, #fbbf24 0%, #f59e0b 55%, #d97706 100%);
          border-color: #fbbf24;
          color: #0b0e14;
          font-weight: 700;
          box-shadow: 0 4px 18px rgba(245, 158, 11, 0.28);
        }
        .btn-primary:hover {
          background: linear-gradient(135deg, #fde68a 0%, #fbbf24 55%, #f59e0b 100%);
          box-shadow: 0 6px 24px rgba(245, 158, 11, 0.4);
        }
        .menu-btn { display: none; padding: 7px 11px; }
        .content {
          max-width: 1220px;
          margin: 0 auto;
          padding: 24px 24px 64px;
          display: flex;
          flex-direction: column;
          gap: 30px;
        }
        .stats-strip {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
          gap: 14px;
        }
        .stat-card {
          background: linear-gradient(160deg, rgba(25, 32, 46, 0.92), rgba(16, 21, 30, 0.92));
          border: 1px solid var(--rc-border-subtle);
          border-top: 2px solid var(--accent, var(--rc-amber));
          border-radius: 14px;
          padding: 14px 18px;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
        }
        .stat-label {
          font-size: 11px;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.08em;
          color: var(--rc-muted);
        }
        .stat-val {
          margin-top: 4px;
          font-size: 26px;
          font-weight: 800;
          line-height: 1;
          color: var(--rc-text);
        }
        .stat-val.compact {
          font-size: 13px;
          line-height: 1.3;
          font-weight: 600;
          color: var(--rc-amber-hi);
          word-break: break-word;
        }
        .stat-icon {
          width: 38px;
          height: 38px;
          border-radius: 10px;
          display: flex;
          align-items: center;
          justify-content: center;
          background: rgba(255,255,255,0.04);
          color: var(--accent, var(--rc-amber));
          flex-shrink: 0;
        }
        .section-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          margin-bottom: 14px;
          padding-bottom: 8px;
          border-bottom: 1px solid var(--rc-border-subtle);
        }
        .section-title {
          display: flex;
          align-items: center;
          gap: 10px;
          margin: 0;
          font-size: 15px;
          font-weight: 800;
          letter-spacing: 0.08em;
          text-transform: uppercase;
          color: var(--rc-text);
        }
        .section-icon {
          color: var(--accent, var(--rc-amber));
          display: inline-flex;
        }
        .count-badge {
          font-size: 11px;
          font-weight: 800;
          padding: 2px 9px;
          border-radius: 999px;
          background: rgba(245, 158, 11, 0.14);
          color: var(--accent, var(--rc-amber-hi));
          border: 1px solid rgba(255,255,255,0.08);
        }
        .grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
          gap: 18px;
        }
        .card {
          position: relative;
          background: linear-gradient(170deg, rgba(22, 28, 40, 0.96), rgba(14, 18, 27, 0.96));
          border: 1px solid var(--rc-border-subtle);
          border-radius: 16px;
          padding: 20px;
          display: flex;
          flex-direction: column;
          gap: 14px;
          box-shadow: 0 12px 28px rgba(0, 0, 0, 0.28);
          transition: border-color 0.2s ease, transform 0.2s ease;
          overflow: hidden;
        }
        .card::before {
          content: "";
          position: absolute;
          top: 0;
          left: 0;
          right: 0;
          height: 2px;
          background: linear-gradient(90deg, transparent, var(--accent, var(--rc-amber)), transparent);
          opacity: 0.7;
        }
        .card:hover {
          border-color: rgba(245, 158, 11, 0.34);
          transform: translateY(-1px);
        }
        .card-top {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
        }
        .card-id {
          display: flex;
          align-items: center;
          gap: 12px;
          min-width: 0;
        }
        .card-title {
          margin: 0;
          font-size: 16px;
          font-weight: 700;
          letter-spacing: -0.01em;
          word-break: break-word;
        }
        .card-sub {
          margin: 3px 0 0;
          font-size: 12px;
          color: var(--rc-muted);
        }
        .led-ring.is-idle .center-led {
          animation: runePulse 3.2s ease-in-out infinite;
        }
        .role-badge {
          width: 42px;
          height: 42px;
          border-radius: 12px;
          background: #0d121c;
          border: 1.5px solid rgba(255, 255, 255, 0.12);
          color: var(--badge-color, var(--rc-amber));
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
        }
        .role-badge.is-active {
          border-color: var(--badge-color, var(--rc-amber));
          box-shadow: 0 0 14px rgba(245, 158, 11, 0.25);
        }
        @keyframes runePulse {
          0%, 100% { opacity: 0.4; }
          50% { opacity: 1; }
        }
        .chip {
          font-size: 11px;
          font-weight: 700;
          padding: 4px 10px;
          border-radius: 999px;
          white-space: nowrap;
          letter-spacing: 0.02em;
        }
        .chip-ok {
          background: rgba(16, 185, 129, 0.14);
          color: #34d399;
          border: 1px solid rgba(16, 185, 129, 0.32);
        }
        .chip-pending {
          background: rgba(56, 189, 248, 0.14);
          color: #7dd3fc;
          border: 1px solid rgba(56, 189, 248, 0.32);
        }
        .last-shard {
          display: flex;
          align-items: center;
          gap: 10px;
          font-size: 12px;
          padding: 9px 12px;
          border-radius: 10px;
          background: var(--rc-inset);
          border: 1px solid rgba(255,255,255,0.06);
          border-left: 3px solid var(--shard-color, var(--rc-amber));
          word-break: break-word;
        }
        .last-shard-cat {
          font-size: 10px;
          font-weight: 800;
          text-transform: uppercase;
          letter-spacing: 0.06em;
          color: var(--shard-color, var(--rc-amber-hi));
          white-space: nowrap;
        }
        .kv-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
          gap: 12px;
        }
        .kv {
          padding: 12px 14px;
          border-radius: 12px;
          background: var(--rc-inset);
          border: 1px solid rgba(255, 255, 255, 0.06);
        }
        .kv-label {
          font-size: 10px;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.07em;
          color: var(--rc-muted);
        }
        .kv-val {
          margin-top: 4px;
          font-size: 13px;
          font-weight: 600;
          color: var(--rc-text);
          word-break: break-word;
        }
        .field {
          display: flex;
          flex-direction: column;
          gap: 5px;
        }
        .field label {
          font-size: 11px;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.05em;
          color: var(--rc-muted);
        }
        .field select,
        .field input[type="text"],
        .field input[type="number"] {
          width: 100%;
          box-sizing: border-box;
          padding: 9px 11px;
          border-radius: 9px;
          border: 1px solid rgba(255, 255, 255, 0.12);
          background: var(--rc-inset);
          color: var(--rc-text);
          font-size: 13px;
          outline: none;
          transition: border-color 0.15s ease, box-shadow 0.15s ease;
        }
        .field select:focus,
        .field input[type="text"]:focus,
        .field input[type="number"]:focus {
          border-color: var(--rc-amber);
          box-shadow: 0 0 0 2px rgba(245, 158, 11, 0.18);
        }
        .field input:disabled {
          opacity: 0.45;
          cursor: not-allowed;
        }
        .row {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 10px;
          align-items: end;
        }
        .slider-head {
          display: flex;
          align-items: center;
          justify-content: space-between;
        }
        .vol-pill {
          font-size: 11px;
          font-weight: 700;
          color: var(--rc-amber-hi);
        }
        input[type="range"] {
          -webkit-appearance: none;
          appearance: none;
          width: 100%;
          height: 6px;
          border-radius: 999px;
          background: rgba(255, 255, 255, 0.12);
          outline: none;
          margin: 6px 0 2px;
        }
        input[type="range"]::-webkit-slider-thumb {
          -webkit-appearance: none;
          appearance: none;
          width: 16px;
          height: 16px;
          border-radius: 50%;
          background: var(--rc-amber);
          border: 2px solid #0b0e14;
          box-shadow: 0 0 10px rgba(245, 158, 11, 0.65);
          cursor: pointer;
        }
        .toggle-row {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 10px;
          padding: 9px 12px;
          border-radius: 10px;
          background: var(--rc-inset);
          border: 1px solid rgba(255,255,255,0.06);
          cursor: pointer;
          font-size: 13px;
        }
        .toggle-switch {
          position: relative;
          width: 40px;
          height: 22px;
          flex-shrink: 0;
        }
        .toggle-switch input {
          opacity: 0;
          width: 0;
          height: 0;
        }
        .toggle-track {
          position: absolute;
          inset: 0;
          border-radius: 999px;
          background: rgba(255, 255, 255, 0.16);
          transition: background 0.18s ease, box-shadow 0.18s ease;
        }
        .toggle-track::after {
          content: "";
          position: absolute;
          top: 3px;
          left: 3px;
          width: 16px;
          height: 16px;
          border-radius: 50%;
          background: #f3f4f6;
          transition: transform 0.18s ease;
        }
        .toggle-switch input:checked + .toggle-track {
          background: var(--rc-amber);
          box-shadow: 0 0 12px rgba(245, 158, 11, 0.45);
        }
        .toggle-switch input:checked + .toggle-track::after {
          transform: translateX(18px);
          background: #0b0e14;
        }
        .writer-box {
          margin-top: 4px;
          padding-top: 14px;
          border-top: 1px solid rgba(245, 158, 11, 0.2);
          display: flex;
          flex-direction: column;
          gap: 11px;
        }
        .writer-title {
          display: flex;
          align-items: center;
          gap: 8px;
          font-size: 12px;
          font-weight: 800;
          letter-spacing: 0.08em;
          text-transform: uppercase;
          color: var(--rc-amber-hi);
        }
        .shard-preview {
          position: relative;
          border-radius: 12px;
          padding: 0 15px 14px 15px;
          background:
            radial-gradient(circle at 88% 18%, var(--pv-glow, rgba(245,158,11,0.22)), transparent 58%),
            linear-gradient(145deg, #161c29, #0e131d);
          border: 1.5px solid var(--pv-color, #F59E0B);
          box-shadow: 0 0 20px var(--pv-glow, rgba(245, 158, 11, 0.14));
          display: flex;
          flex-direction: column;
          gap: 8px;
          overflow: hidden;
        }
        .shard-pv-top {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 8px;
          margin-left: -15px;
        }
        .shard-pv-notch {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          width: 38px;
          height: 32px;
          background: var(--pv-color, #F59E0B);
          color: #16181D;
          clip-path: polygon(0 0, 100% 0, 100% 68%, 74% 100%, 0 100%);
          flex-shrink: 0;
        }
        .shard-pv-cat {
          font-size: 10px;
          font-weight: 800;
          text-transform: uppercase;
          letter-spacing: 0.08em;
          color: var(--pv-color, #F59E0B);
          margin-left: 4px;
        }
        .shard-pv-left {
          display: flex;
          align-items: center;
          gap: 6px;
        }
        .last-shard-icon {
          display: inline-flex;
          color: var(--shard-color, var(--rc-amber-hi));
          flex-shrink: 0;
        }
        .shard-pv-bytes {
          font-size: 10px;
          font-weight: 700;
          padding: 2px 7px;
          border-radius: 999px;
          background: rgba(255,255,255,0.06);
          color: var(--rc-muted);
        }
        .shard-pv-bytes.over {
          background: rgba(239, 68, 68, 0.2);
          color: #fca5a5;
        }
        .shard-pv-title {
          font-size: 15px;
          font-weight: 700;
          color: #fff;
          word-break: break-word;
        }
        .shard-pv-chips {
          display: flex;
          flex-wrap: wrap;
          gap: 6px;
        }
        .pv-chip {
          font-size: 10px;
          font-weight: 700;
          padding: 2px 8px;
          border-radius: 999px;
          background: rgba(255,255,255,0.08);
          color: #e2e8f0;
        }
        .empty-card {
          background: linear-gradient(160deg, rgba(20, 26, 37, 0.8), rgba(13, 17, 25, 0.8));
          border: 1px dashed rgba(245, 158, 11, 0.3);
          border-radius: 16px;
          padding: 22px;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 14px;
          flex-wrap: wrap;
          color: var(--rc-muted);
          font-size: 13px;
        }
        .btn-row {
          display: flex;
          align-items: center;
          gap: 8px;
          flex-wrap: wrap;
        }
        .btn-row .btn-save {
          flex: 1 1 120px;
          justify-content: center;
        }
        .btn-danger {
          background: rgba(239, 68, 68, 0.14);
          border-color: rgba(239, 68, 68, 0.42);
          color: #fca5a5;
        }
        .btn-danger:hover {
          background: rgba(239, 68, 68, 0.24);
          border-color: #ef4444;
          color: #fee2e2;
        }
        .btn-danger-solid {
          background: linear-gradient(135deg, #ef4444, #dc2626);
          border-color: #f87171;
          color: #fff;
          font-weight: 700;
        }
        .btn-danger-solid:hover {
          background: linear-gradient(135deg, #f87171, #ef4444);
          border-color: #fca5a5;
        }
        .confirm-panel {
          margin-top: 10px;
          padding: 13px 14px;
          border-radius: 12px;
          background: rgba(239, 68, 68, 0.08);
          border: 1px solid rgba(239, 68, 68, 0.38);
          display: flex;
          flex-direction: column;
          gap: 10px;
          font-size: 12px;
          color: #fecaca;
        }
        .confirm-panel p {
          margin: 0;
          line-height: 1.45;
        }
        .check-line {
          display: flex;
          align-items: center;
          gap: 8px;
          font-size: 12px;
          color: var(--rc-text);
          cursor: pointer;
        }
        .check-line input[type="checkbox"] {
          accent-color: #ef4444;
          width: 15px;
          height: 15px;
          flex-shrink: 0;
        }
        .hub-form-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
          gap: 14px;
        }
        .filter-mode-row {
          display: flex;
          gap: 14px;
          flex-wrap: wrap;
          padding: 8px 12px;
          border-radius: 10px;
          background: var(--rc-inset);
          border: 1px solid rgba(255, 255, 255, 0.06);
          font-size: 13px;
        }
        .filter-mode-row label {
          display: inline-flex;
          align-items: center;
          gap: 7px;
          cursor: pointer;
          text-transform: none;
          letter-spacing: 0;
          font-weight: 500;
          color: var(--rc-text);
        }
        .speaker-checklist {
          max-height: 210px;
          overflow-y: auto;
          padding: 8px 10px;
          border-radius: 10px;
          background: var(--rc-inset);
          border: 1px solid rgba(255, 255, 255, 0.1);
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
          gap: 6px 12px;
        }
        .speaker-checklist label {
          display: flex;
          align-items: center;
          gap: 8px;
          font-size: 12px;
          color: var(--rc-text);
          cursor: pointer;
          text-transform: none;
          letter-spacing: 0;
          font-weight: 500;
          padding: 3px 0;
        }
        .speaker-checklist label span.muted-id {
          color: var(--rc-muted);
          font-size: 11px;
        }
        .speaker-checklist input[type="checkbox"] {
          accent-color: var(--rc-amber);
          width: 14px;
          height: 14px;
          flex-shrink: 0;
        }
        .toast {
          position: fixed;
          bottom: 24px;
          right: 24px;
          background: #131822;
          color: #f9fafb;
          border: 1px solid var(--rc-amber);
          box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45), 0 0 16px rgba(245, 158, 11, 0.2);
          border-radius: 12px;
          padding: 12px 18px;
          font-size: 13px;
          font-weight: 600;
          opacity: 0;
          transform: translateY(10px);
          transition: opacity 0.2s ease, transform 0.2s ease;
          pointer-events: none;
          z-index: 60;
        }
        .toast.error {
          border-color: #ef4444;
          box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45), 0 0 16px rgba(239, 68, 68, 0.22);
        }
        .toast.show {
          opacity: 1;
          transform: translateY(0);
        }
      </style>
      <div class="hex-backdrop">
        <div class="hero">
          <div class="hero-inner">
            <div class="brand">
              <button class="btn menu-btn" type="button" id="menuBtn" aria-label="Toggle menu">☰</button>
              <div class="medallion">${RUNE_MARK_SVG(34)}</div>
              <div class="brand-text">
                <h1>RuneCast</h1>
                <p class="brand-sub">Tactile NFC Media &amp; Forge Console</p>
              </div>
              <span class="version-pill" id="versionPill">Loading…</span>
            </div>
            <div class="actions">
              <button class="btn" type="button" id="refreshBtn">↻ Refresh</button>
              <a class="btn" href="/config/integrations/integration/runecast">⚙ Devices &amp; Services</a>
              <a class="btn btn-primary" id="flashBtn" href="https://bjscuba135.github.io/runecast/" target="_blank" rel="noopener noreferrer">+ Flash Rune Device</a>
            </div>
          </div>
        </div>
        <div class="content" id="content"></div>
      </div>
      <div class="toast" id="toast"></div>
    `;

    this.shadowRoot.getElementById("refreshBtn").addEventListener("click", () => {
      this._loadOverview();
    });
    this.shadowRoot.getElementById("menuBtn").addEventListener("click", () => {
      this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true }));
    });
    this.shadowRoot.querySelector(".menu-btn").style.display = this._narrow
      ? "inline-flex"
      : "none";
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

  _hexToGlow(hex) {
    const clean = hex.replace("#", "");
    const r = parseInt(clean.slice(0, 2), 16);
    const g = parseInt(clean.slice(2, 4), 16);
    const b = parseInt(clean.slice(4, 6), 16);
    return `rgba(${r}, ${g}, ${b}, 0.22)`;
  }

  _renderDeviceCard(dev, accentColor, includeWriter) {
    const players = this._data?.media_players || [];
    const lights = this._data?.lights || [];
    const actions = this._data?.action_labels || [];
    const statusChip = dev.configured
      ? `<span class="chip chip-ok">Routed</span>`
      : `<span class="chip chip-pending">Auto-detected</span>`;

    const shardType = inferShardType(dev.last_shard, dev.last_shard_type);
    const shardMeta = shardType ? CATEGORY_META[shardType] : null;
    const ringColor = shardMeta ? shardMeta.color : accentColor;
    const hasRing = Boolean(dev.led_light);
    const visualHtml = hasRing
      ? ledRingSvg(ringColor, Boolean(shardMeta))
      : roleBadgeHtml(dev.role, ringColor, Boolean(shardMeta));

    const lastShardHtml = dev.last_shard
      ? `
        <div class="last-shard" style="--shard-color:${ringColor}">
          <span class="last-shard-icon">${iconForShard(shardType)}</span>
          <span class="last-shard-cat">${escapeHtml(shardMeta ? shardMeta.label : "Last Shard")}</span>
          <span>${escapeHtml(dev.last_shard)}</span>
        </div>
      `
      : "";

    let writerHtml = "";
    if (includeWriter) {
      const actionOpts = actions
        .map(
          (a) =>
            `<option value="${escapeHtml(a.type)}" data-fixed="${escapeHtml(a.fixed_cmd || "")}">${escapeHtml(a.label)}</option>`
        )
        .join("");
      writerHtml = `
        <form class="writer-box" data-writer-prefix="${escapeHtml(dev.writer_prefix || "")}">
          <div class="writer-title">${ROLE_ICONS.runeforge} Forge a RuneShard</div>
          <div class="shard-preview" data-preview>
            <div class="shard-pv-top">
              <div class="shard-pv-left">
                <span class="shard-pv-notch" data-pv-icon>${MONOLINE_ICONS.music}</span>
                <span class="shard-pv-cat" data-pv-cat>Music · Album</span>
              </div>
              <span class="shard-pv-bytes" data-pv-bytes>0 / 220 B</span>
            </div>
            <div class="shard-pv-title" data-pv-title>Enter a title below…</div>
            <div class="shard-pv-chips" data-pv-chips></div>
          </div>
          <div class="field">
            <label>Action</label>
            <select name="action_type">${actionOpts}</select>
          </div>
          <div class="field">
            <label>Media / Title / URI / Scene</label>
            <input type="text" name="media" placeholder="e.g. Kind of Blue, Bluey, scene.movie_night" />
          </div>
          <div class="row">
            <div class="field">
              <label>Volume % (0 = default)</label>
              <input type="number" name="volume" min="0" max="100" step="5" value="0" />
            </div>
            <div class="field">
              <label>Sleep min (0 = off)</label>
              <input type="number" name="sleep_minutes" min="0" max="120" step="5" value="0" />
            </div>
          </div>
          <div class="field">
            <label>Speaker override (optional)</label>
            <select name="speaker_override">${this._buildOptions(players, "", "Use reader's default speaker")}</select>
          </div>
          <button class="btn btn-primary" type="submit">Arm RuneForge to Write Card</button>
        </form>
      `;
    }

    const volVal = Number(dev.default_volume || 0);
    const volText = volVal > 0 ? `${volVal}%` : "Off";

    return `
      <div class="card" style="--accent:${accentColor}" data-device-id="${escapeHtml(dev.device_id)}">
        <div class="card-top">
          <div class="card-id">
            ${visualHtml}
            <div>
              <h3 class="card-title">${escapeHtml(dev.name)}</h3>
              <p class="card-sub">${escapeHtml(dev.role_label)} · Area: ${escapeHtml(dev.area)}</p>
            </div>
          </div>
          ${statusChip}
        </div>
        ${lastShardHtml}
        <form class="routing-form" data-device-id="${escapeHtml(dev.device_id)}">
          <div class="field">
            <label>Target speaker</label>
            <select name="target_player" required>${this._buildOptions(players, dev.target_player, "Select a media player…")}</select>
          </div>
          <div class="field" style="margin-top:10px">
            <label>RGB Rune Ring</label>
            <select name="led_light">${this._buildOptions(lights, dev.led_light, "None (no Rune Ring)")}</select>
          </div>
          <div class="field" style="margin-top:10px">
            <div class="slider-head">
              <label>Default volume</label>
              <span class="vol-pill" data-vol-readout>${escapeHtml(volText)}</span>
            </div>
            <input type="range" name="default_volume" min="0" max="100" step="5" value="${escapeHtml(volVal)}" />
          </div>
          <label class="toggle-row" style="margin-top:10px">
            <span>Runebound Mode <span style="color:var(--rc-muted);font-size:11px">(pause on lift)</span></span>
            <span class="toggle-switch">
              <input type="checkbox" name="runebound_mode" ${dev.runebound_mode ? "checked" : ""} />
              <span class="toggle-track"></span>
            </span>
          </label>
          <div class="btn-row" style="margin-top:12px">
            <button class="btn btn-primary btn-save" type="submit">Save</button>
            <button class="btn" type="button" data-reset-id="${escapeHtml(dev.device_id)}" data-device-name="${escapeHtml(dev.name)}">Reset Defaults</button>
            <button class="btn btn-danger" type="button" data-open-remove="${escapeHtml(dev.device_id)}">Remove</button>
          </div>
        </form>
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
        ${writerHtml}
      </div>
    `;
  }

  _renderSection(title, iconSvg, accentColor, devices, emptyMsg, includeWriter = false) {
    const body = devices.length
      ? `<div class="grid">${devices.map((d) => this._renderDeviceCard(d, accentColor, includeWriter)).join("")}</div>`
      : `
        <div class="empty-card">
          <span>${escapeHtml(emptyMsg)}</span>
          <a class="btn btn-primary" href="${escapeHtml(this._data?.flasher_url || "https://bjscuba135.github.io/runecast/")}" target="_blank" rel="noopener noreferrer">+ Flash New Device</a>
        </div>
      `;
    return `
      <section style="--accent:${accentColor}">
        <div class="section-header">
          <h2 class="section-title">
            <span class="section-icon">${iconSvg}</span>
            <span>${escapeHtml(title)}</span>
            <span class="count-badge">${devices.length}</span>
          </h2>
        </div>
        ${body}
      </section>
    `;
  }

  _renderBody() {
    const content = this.shadowRoot?.getElementById("content");
    const pill = this.shadowRoot?.getElementById("versionPill");
    const flashBtn = this.shadowRoot?.getElementById("flashBtn");
    if (!content) return;

    if (this._data) {
      if (pill) pill.textContent = `v${this._data.version}`;
      if (flashBtn) flashBtn.href = this._data.flasher_url;
    }

    if (this._loading && !this._data) {
      content.innerHTML = `<div class="empty-card">Summoning RuneCast devices…</div>`;
      return;
    }
    if (this._error) {
      content.innerHTML = `<div class="empty-card" style="border-color:#EF4444;color:#FCA5A5">${escapeHtml(this._error)}</div>`;
      return;
    }
    if (!this._data) return;

    const hub = this._data.hub;
    const groups = this._data.groups;
    const boxes = groups.runeboxes || [];
    const taps = groups.runetaps || [];
    const forges = groups.runeforges || [];
    const other = groups.other || [];

    const statsHtml = `
      <div class="stats-strip">
        <div class="stat-card" style="--accent:#F59E0B">
          <div><div class="stat-label">RuneBoxes</div><div class="stat-val">${boxes.length}</div></div>
          <div class="stat-icon">${ROLE_ICONS.runebox}</div>
        </div>
        <div class="stat-card" style="--accent:#38BDF8">
          <div><div class="stat-label">RuneTaps</div><div class="stat-val">${taps.length}</div></div>
          <div class="stat-icon">${ROLE_ICONS.runetap}</div>
        </div>
        <div class="stat-card" style="--accent:#FB923C">
          <div><div class="stat-label">RuneForges</div><div class="stat-val">${forges.length}</div></div>
          <div class="stat-icon">${ROLE_ICONS.runeforge}</div>
        </div>
        <div class="stat-card" style="--accent:#10B981">
          <div><div class="stat-label">Hub Default</div><div class="stat-val compact">${escapeHtml(hub.default_player || "Not set")}</div></div>
          <div class="stat-icon">${ROLE_ICONS.hub}</div>
        </div>
      </div>
    `;

    const allPlayers = this._data.all_media_players || this._data.media_players || [];
    const filteredPlayers = this._data.media_players || allPlayers;
    const lights = this._data.lights || [];
    const remotes = this._data.remotes || [];
    const buttons = this._data.buttons || [];
    const allowedSet = new Set(hub.allowed_players || []);
    const isCustomFilter = allowedSet.size > 0;

    const findPlayerLabel = (eid) => {
      if (!eid) return "Not set";
      const match = allPlayers.find((p) => p.entity_id === eid);
      return match ? `${match.name} — ${eid}` : eid;
    };

    const mainSettingsBody = this._editingHub
      ? `
        <form class="hub-form" id="hubSettingsForm">
          <div class="hub-form-grid">
            <div class="field">
              <label>Default Speaker</label>
              <select name="default_player" required>${this._buildOptions(filteredPlayers, hub.default_player, "Select a media player…")}</select>
            </div>
            <div class="field">
              <label>Default RGB Rune Ring</label>
              <select name="led_light">${this._buildOptions(lights, hub.led_light, "None")}</select>
            </div>
            <div class="field">
              <label>Scan Debounce (seconds)</label>
              <input type="number" name="debounce_seconds" min="0" max="30" step="1" value="${escapeHtml(hub.debounce_seconds)}" />
            </div>
            <div class="field">
              <label>Plex Films Library</label>
              <input type="text" name="plex_films_library" value="${escapeHtml(hub.plex_films_library)}" />
            </div>
            <div class="field">
              <label>Plex TV Library</label>
              <input type="text" name="plex_tv_library" value="${escapeHtml(hub.plex_tv_library)}" />
            </div>
            <div class="field">
              <label>Apple TV Remote</label>
              <select name="apple_tv_remote">${this._buildOptions(remotes, hub.apple_tv_remote, "None")}</select>
            </div>
            <div class="field">
              <label>Plex Scan Clients Button</label>
              <select name="plex_scan_button">${this._buildOptions(buttons, hub.plex_scan_button, "None")}</select>
            </div>
          </div>
          <label class="toggle-row" style="margin-top:14px">
            <span>Default Runebound Mode <span style="color:var(--rc-muted);font-size:11px">(pause when RuneShard is lifted)</span></span>
            <span class="toggle-switch">
              <input type="checkbox" name="runebound_mode" ${hub.runebound_mode ? "checked" : ""} />
              <span class="toggle-track"></span>
            </span>
          </label>
          <div class="field" style="margin-top:14px">
            <label>Speaker Dropdown Filter</label>
            <div class="filter-mode-row">
              <label><input type="radio" name="filter_mode" value="auto" ${!isCustomFilter ? "checked" : ""} /> Auto (Music Assistant + TVs)</label>
              <label><input type="radio" name="filter_mode" value="custom" ${isCustomFilter ? "checked" : ""} /> Custom speaker list</label>
            </div>
            <div class="speaker-checklist" id="allowedPlayersList" style="display:${isCustomFilter ? "grid" : "none"};margin-top:8px">
              ${allPlayers
                .map(
                  (p) => `
                <label>
                  <input type="checkbox" name="allowed_player" value="${escapeHtml(p.entity_id)}" ${allowedSet.has(p.entity_id) ? "checked" : ""} />
                  <span>${escapeHtml(p.name)} <span class="muted-id">(${escapeHtml(p.entity_id)})</span></span>
                </label>`
                )
                .join("")}
            </div>
          </div>
          <div class="btn-row" style="margin-top:16px">
            <button class="btn btn-primary" type="submit">Save Hub Settings</button>
            <button class="btn" type="button" id="cancelHubEditBtn">Cancel</button>
          </div>
        </form>
      `
      : `
        <div class="kv-grid">
          <div class="kv"><div class="kv-label">Hub Name</div><div class="kv-val">${escapeHtml(hub.title)}</div></div>
          <div class="kv"><div class="kv-label">Default Player</div><div class="kv-val">${escapeHtml(findPlayerLabel(hub.default_player))}</div></div>
          <div class="kv"><div class="kv-label">Default Rune Ring</div><div class="kv-val">${escapeHtml(hub.led_light || "None")}</div></div>
          <div class="kv"><div class="kv-label">Runebound Mode</div><div class="kv-val">${hub.runebound_mode ? "Enabled" : "Disabled"}</div></div>
          <div class="kv"><div class="kv-label">Scan Debounce</div><div class="kv-val">${escapeHtml(hub.debounce_seconds)}s</div></div>
          <div class="kv"><div class="kv-label">Plex Films Library</div><div class="kv-val">${escapeHtml(hub.plex_films_library)}</div></div>
          <div class="kv"><div class="kv-label">Plex TV Library</div><div class="kv-val">${escapeHtml(hub.plex_tv_library)}</div></div>
          <div class="kv"><div class="kv-label">Apple TV Remote</div><div class="kv-val">${escapeHtml(hub.apple_tv_remote || "None")}</div></div>
          <div class="kv"><div class="kv-label">Speaker Filter</div><div class="kv-val">${isCustomFilter ? `Custom (${escapeHtml(hub.allowed_players.length)} selected)` : "Auto (Music Assistant + TVs)"}</div></div>
        </div>
      `;

    const mainSettingsHtml = `
      <section style="--accent:#F59E0B">
        <div class="section-header">
          <h2 class="section-title">
            <span class="section-icon">${ROLE_ICONS.hub}</span>
            <span>Main Settings</span>
          </h2>
          <button class="btn" type="button" id="toggleHubEditBtn">${this._editingHub ? "Close Editor" : "Edit Hub Settings"}</button>
        </div>
        <div class="card">
          ${mainSettingsBody}
        </div>
      </section>
    `;

    const otherHtml = other.length
      ? this._renderSection(
          "Other NFC Readers",
          ROLE_ICONS.other,
          "#94A3B8",
          other,
          "No custom NFC readers configured.",
          false
        )
      : "";

    content.innerHTML =
      statsHtml +
      mainSettingsHtml +
      this._renderSection(
        "RuneBoxes",
        ROLE_ICONS.runebox,
        "#F59E0B",
        boxes,
        "No RuneBox readers detected yet.",
        false
      ) +
      this._renderSection(
        "RuneTaps",
        ROLE_ICONS.runetap,
        "#38BDF8",
        taps,
        "No RuneTap pads detected yet — flash one in your browser with zero YAML.",
        false
      ) +
      this._renderSection(
        "RuneForges",
        ROLE_ICONS.runeforge,
        "#FB923C",
        forges,
        "No RuneForge card writers detected yet.",
        true
      ) +
      otherHtml;

    this._bindForms();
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
        : "e.g. Kind of Blue, Bluey, scene.movie_night";
    }

    const media = fixedCmd || String(mediaInput?.value || "").trim();
    const vol = Number(volInput?.value || 0);
    const sleepMin = Number(sleepInput?.value || 0);
    const spk = String(spkSelect?.value || "").trim();

    let encoded = "";
    if (media) {
      if (vol === 0 && sleepMin === 0 && !spk) {
        encoded = `${type}: ${media}`;
      } else {
        const obj = { t: type, m: media };
        if (vol > 0) obj.v = vol;
        if (sleepMin > 0) obj.sl = sleepMin;
        if (spk) obj.sp = spk;
        encoded = JSON.stringify(obj);
      }
    }
    const byteLen = new TextEncoder().encode(encoded).length;

    preview.style.setProperty("--pv-color", meta.color);
    preview.style.setProperty("--pv-glow", this._hexToGlow(meta.color));

    const catEl = preview.querySelector("[data-pv-cat]");
    const iconEl = preview.querySelector("[data-pv-icon]");
    const bytesEl = preview.querySelector("[data-pv-bytes]");
    const titleEl = preview.querySelector("[data-pv-title]");
    const chipsEl = preview.querySelector("[data-pv-chips]");

    if (catEl) catEl.textContent = meta.label;
    if (iconEl) iconEl.innerHTML = iconForShard(type, fixedCmd);
    if (bytesEl) {
      bytesEl.textContent = `${byteLen} / 220 B`;
      bytesEl.classList.toggle("over", byteLen > 220);
    }
    if (titleEl) {
      titleEl.textContent = media || "Enter a title below…";
    }
    if (chipsEl) {
      const chips = [];
      if (vol > 0) chips.push(`Vol ${vol}%`);
      if (sleepMin > 0) chips.push(`Sleep ${sleepMin}m`);
      if (spk) chips.push(`Speaker override`);
      chipsEl.innerHTML = chips.map((c) => `<span class="pv-chip">${escapeHtml(c)}</span>`).join("");
    }
  }

  _bindForms() {
    const toggleHubBtn = this.shadowRoot.getElementById("toggleHubEditBtn");
    if (toggleHubBtn) {
      toggleHubBtn.addEventListener("click", () => {
        this._editingHub = !this._editingHub;
        this._renderBody();
      });
    }

    const cancelHubBtn = this.shadowRoot.getElementById("cancelHubEditBtn");
    if (cancelHubBtn) {
      cancelHubBtn.addEventListener("click", () => {
        this._editingHub = false;
        this._renderBody();
      });
    }

    const hubForm = this.shadowRoot.getElementById("hubSettingsForm");
    if (hubForm) {
      const checklist = hubForm.querySelector("#allowedPlayersList");
      hubForm.querySelectorAll('input[name="filter_mode"]').forEach((radio) => {
        radio.addEventListener("change", () => {
          if (checklist) {
            checklist.style.display =
              hubForm.querySelector('input[name="filter_mode"]:checked')?.value === "custom"
                ? "grid"
                : "none";
          }
        });
      });

      hubForm.addEventListener("submit", async (ev) => {
        ev.preventDefault();
        const fd = new FormData(hubForm);
        const filterMode = String(fd.get("filter_mode") || "auto");
        const allowedPlayers =
          filterMode === "custom"
            ? Array.from(hubForm.querySelectorAll('input[name="allowed_player"]:checked')).map(
                (el) => el.value
              )
            : [];
        const payload = {
          type: "runecast/save_hub",
          default_player: String(fd.get("default_player") || ""),
          allowed_players: allowedPlayers,
          led_light: String(fd.get("led_light") || "") || null,
          runebound_mode: Boolean(hubForm.querySelector('[name="runebound_mode"]')?.checked),
          debounce_seconds: Number(fd.get("debounce_seconds") || 0),
          plex_films_library: String(fd.get("plex_films_library") || ""),
          plex_tv_library: String(fd.get("plex_tv_library") || ""),
          apple_tv_remote: String(fd.get("apple_tv_remote") || "") || null,
          plex_scan_button: String(fd.get("plex_scan_button") || "") || null,
        };
        try {
          await this._hass.callWS(payload);
          this._editingHub = false;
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

    this.shadowRoot.querySelectorAll(".routing-form").forEach((form) => {
      const slider = form.querySelector('input[name="default_volume"]');
      const readout = form.querySelector("[data-vol-readout]");
      if (slider && readout) {
        slider.addEventListener("input", () => {
          const v = Number(slider.value || 0);
          readout.textContent = v > 0 ? `${v}%` : "Off";
        });
      }

      form.addEventListener("submit", async (ev) => {
        ev.preventDefault();
        const deviceId = form.dataset.deviceId;
        const fd = new FormData(form);
        const payload = {
          type: "runecast/save_reader",
          device_id: deviceId,
          target_player: String(fd.get("target_player") || ""),
          led_light: String(fd.get("led_light") || "") || null,
          default_volume: Number(fd.get("default_volume") || 0),
          runebound_mode: Boolean(form.querySelector('[name="runebound_mode"]')?.checked),
        };
        try {
          await this._hass.callWS(payload);
          this._showToast("RuneCast routing updated");
          await this._loadOverview();
        } catch (err) {
          this._showToast(`Error: ${err?.message || "Save failed"}`, true);
        }
      });
    });

    this.shadowRoot.querySelectorAll(".writer-box").forEach((form) => {
      const refresh = () => this._updateWriterPreview(form);
      form.querySelectorAll("select, input").forEach((el) => {
        el.addEventListener("input", refresh);
        el.addEventListener("change", refresh);
      });
      refresh();

      form.addEventListener("submit", async (ev) => {
        ev.preventDefault();
        const select = form.querySelector('[name="action_type"]');
        const chosenOpt = select?.options[select.selectedIndex];
        const fixedCmd = chosenOpt?.dataset.fixed || "";
        const fd = new FormData(form);
        const media = fixedCmd || String(fd.get("media") || "").trim();
        if (!media) {
          this._showToast("Enter a media title, URI, or scene first", true);
          return;
        }
        const serviceData = {
          action_type: String(fd.get("action_type")),
          media,
          volume: Number(fd.get("volume") || 0),
          sleep_minutes: Number(fd.get("sleep_minutes") || 0),
        };
        const prefix = form.dataset.writerPrefix;
        if (prefix) serviceData.device_prefix = prefix;
        const spk = String(fd.get("speaker_override") || "").trim();
        if (spk) serviceData.speaker_override = spk;

        try {
          await this._hass.callService("runecast", "write_shard", serviceData);
          this._showToast("RuneForge armed — tap a blank RuneShard to write");
        } catch (err) {
          this._showToast(`Error: ${err?.message || "Write failed"}`, true);
        }
      });
    });
  }
}

if (!customElements.get("runecast-panel")) {
  customElements.define("runecast-panel", RuneCastPanel);
}
