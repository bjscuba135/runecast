/**
 * RuneCast custom Home Assistant sidebar panel.
 * Zero-dependency ES module using Home Assistant theme variables.
 */

const RUNE_LOGO_SVG = `
<svg viewBox="0 0 64 64" width="34" height="34" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <polygon points="32,4 54,18 54,46 32,60 10,46 10,18" stroke="#F59E0B" stroke-width="4" fill="rgba(245,158,11,0.12)" stroke-linejoin="round"/>
  <path d="M24 44V20H34C38.5 20 41 22.5 41 26.5C41 30.2 38.7 32.5 34.8 32.8L41.5 44M24 32.8H34" stroke="#F59E0B" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
`;

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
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
    this._toast = "";
    this._toastTimer = null;
    this._renderedOnce = false;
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

  _showToast(msg) {
    this._toast = msg;
    const el = this.shadowRoot?.querySelector(".toast");
    if (el) {
      el.textContent = msg;
      el.classList.add("show");
    }
    if (this._toastTimer) clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => {
      if (el) el.classList.remove("show");
    }, 3200);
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
          background: var(--primary-background-color, #111827);
          color: var(--primary-text-color, #f3f4f6);
          font-family: var(--paper-font-body1_-_font-family, Roboto, system-ui, sans-serif);
        }
        .header {
          position: sticky;
          top: 0;
          z-index: 10;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          flex-wrap: wrap;
          padding: 14px 24px;
          background: var(--card-background-color, #1f2937);
          border-bottom: 1px solid var(--divider-color, rgba(255,255,255,0.1));
        }
        .brand {
          display: flex;
          align-items: center;
          gap: 12px;
        }
        .brand h1 {
          margin: 0;
          font-size: 20px;
          font-weight: 700;
          letter-spacing: -0.02em;
        }
        .version-pill {
          font-size: 11px;
          font-weight: 600;
          padding: 3px 8px;
          border-radius: 999px;
          background: rgba(245, 158, 11, 0.16);
          color: #F59E0B;
          border: 1px solid rgba(245, 158, 11, 0.35);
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
          gap: 6px;
          border-radius: 10px;
          border: 1px solid var(--divider-color, rgba(255,255,255,0.14));
          background: var(--secondary-background-color, rgba(255,255,255,0.06));
          color: var(--primary-text-color, #f3f4f6);
          padding: 8px 14px;
          font-size: 13px;
          font-weight: 600;
          cursor: pointer;
          text-decoration: none;
          transition: opacity 0.15s ease, transform 0.1s ease;
        }
        .btn:hover { opacity: 0.9; }
        .btn:active { transform: scale(0.98); }
        .btn-primary {
          background: #F59E0B;
          border-color: #D97706;
          color: #111827;
        }
        .menu-btn {
          display: none;
          padding: 6px 10px;
        }
        .content {
          max-width: 1180px;
          margin: 0 auto;
          padding: 24px;
          display: flex;
          flex-direction: column;
          gap: 28px;
        }
        .section-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 10px;
          margin-bottom: 12px;
        }
        .section-title {
          display: flex;
          align-items: center;
          gap: 10px;
          margin: 0;
          font-size: 17px;
          font-weight: 700;
        }
        .count-badge {
          font-size: 12px;
          font-weight: 700;
          padding: 2px 9px;
          border-radius: 999px;
          background: rgba(245,158,11,0.15);
          color: #F59E0B;
        }
        .grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
          gap: 16px;
        }
        .card {
          background: var(--card-background-color, #1f2937);
          border: 1px solid var(--divider-color, rgba(255,255,255,0.1));
          border-radius: 14px;
          padding: 18px;
          display: flex;
          flex-direction: column;
          gap: 12px;
        }
        .card-top {
          display: flex;
          align-items: flex-start;
          justify-content: space-between;
          gap: 8px;
        }
        .card-title {
          margin: 0;
          font-size: 16px;
          font-weight: 700;
        }
        .card-sub {
          margin: 2px 0 0;
          font-size: 12px;
          color: var(--secondary-text-color, #9ca3af);
        }
        .chip {
          font-size: 11px;
          font-weight: 700;
          padding: 3px 9px;
          border-radius: 999px;
          white-space: nowrap;
        }
        .chip-ok {
          background: rgba(16, 185, 129, 0.16);
          color: #10B981;
        }
        .chip-pending {
          background: rgba(56, 189, 248, 0.16);
          color: #38BDF8;
        }
        .chip-forge {
          background: rgba(245, 158, 11, 0.16);
          color: #F59E0B;
        }
        .kv-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
          gap: 12px;
        }
        .kv {
          padding: 10px 12px;
          border-radius: 10px;
          background: var(--secondary-background-color, rgba(255,255,255,0.04));
        }
        .kv-label {
          font-size: 11px;
          text-transform: uppercase;
          letter-spacing: 0.04em;
          color: var(--secondary-text-color, #9ca3af);
        }
        .kv-val {
          margin-top: 3px;
          font-size: 13px;
          font-weight: 600;
          word-break: break-word;
        }
        .field {
          display: flex;
          flex-direction: column;
          gap: 4px;
        }
        .field label {
          font-size: 12px;
          font-weight: 600;
          color: var(--secondary-text-color, #9ca3af);
        }
        .field select,
        .field input[type="text"],
        .field input[type="number"] {
          width: 100%;
          box-sizing: border-box;
          padding: 8px 10px;
          border-radius: 8px;
          border: 1px solid var(--divider-color, rgba(255,255,255,0.16));
          background: var(--primary-background-color, #111827);
          color: var(--primary-text-color, #f3f4f6);
          font-size: 13px;
        }
        .row {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 10px;
          align-items: end;
        }
        .check-row {
          display: flex;
          align-items: center;
          gap: 8px;
          font-size: 13px;
          cursor: pointer;
        }
        .writer-box {
          margin-top: 4px;
          padding-top: 12px;
          border-top: 1px solid var(--divider-color, rgba(255,255,255,0.1));
          display: flex;
          flex-direction: column;
          gap: 10px;
        }
        .writer-title {
          font-size: 13px;
          font-weight: 700;
          color: #F59E0B;
        }
        .empty-card {
          background: var(--card-background-color, #1f2937);
          border: 1px dashed var(--divider-color, rgba(255,255,255,0.2));
          border-radius: 14px;
          padding: 20px;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          flex-wrap: wrap;
          color: var(--secondary-text-color, #9ca3af);
          font-size: 13px;
        }
        .last-shard {
          font-size: 12px;
          padding: 7px 10px;
          border-radius: 8px;
          background: rgba(245,158,11,0.08);
          color: var(--primary-text-color, #f3f4f6);
          word-break: break-word;
        }
        .toast {
          position: fixed;
          bottom: 24px;
          right: 24px;
          background: #111827;
          color: #f9fafb;
          border: 1px solid #F59E0B;
          border-radius: 10px;
          padding: 10px 16px;
          font-size: 13px;
          font-weight: 600;
          opacity: 0;
          transform: translateY(8px);
          transition: opacity 0.2s ease, transform 0.2s ease;
          pointer-events: none;
          z-index: 50;
        }
        .toast.show {
          opacity: 1;
          transform: translateY(0);
        }
      </style>
      <div class="header">
        <div class="brand">
          <button class="btn menu-btn" type="button" id="menuBtn" aria-label="Toggle menu">☰</button>
          ${RUNE_LOGO_SVG}
          <div>
            <h1>RuneCast</h1>
          </div>
          <span class="version-pill" id="versionPill">Loading…</span>
        </div>
        <div class="actions">
          <button class="btn" type="button" id="refreshBtn">↻ Refresh</button>
          <a class="btn" href="/config/integrations/integration/runecast">⚙ Devices &amp; Services</a>
          <a class="btn btn-primary" id="flashBtn" href="https://bjscuba135.github.io/runecast/" target="_blank" rel="noopener noreferrer">+ Flash Rune Device</a>
        </div>
      </div>
      <div class="content" id="content"></div>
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
    for (const item of items) {
      const sel = item.entity_id === selected ? " selected" : "";
      html += `<option value="${escapeHtml(item.entity_id)}"${sel}>${escapeHtml(item.name)} (${escapeHtml(item.entity_id)})</option>`;
    }
    return html;
  }

  _renderDeviceCard(dev, includeWriter) {
    const players = this._data?.media_players || [];
    const lights = this._data?.lights || [];
    const actions = this._data?.action_labels || [];
    const statusChip = dev.configured
      ? `<span class="chip chip-ok">Routed</span>`
      : `<span class="chip chip-pending">Using defaults</span>`;
    const lastShardHtml = dev.last_shard
      ? `<div class="last-shard"><strong>Last RuneShard:</strong> ${escapeHtml(dev.last_shard)}</div>`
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
          <div class="writer-title">Forge a RuneShard</div>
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

    return `
      <div class="card" data-device-id="${escapeHtml(dev.device_id)}">
        <div class="card-top">
          <div>
            <h3 class="card-title">${escapeHtml(dev.name)}</h3>
            <p class="card-sub">${escapeHtml(dev.role_label)} · Area: ${escapeHtml(dev.area)}</p>
          </div>
          ${statusChip}
        </div>
        ${lastShardHtml}
        <form class="routing-form" data-device-id="${escapeHtml(dev.device_id)}">
          <div class="field">
            <label>Target speaker</label>
            <select name="target_player" required>${this._buildOptions(players, dev.target_player, "Select a media player…")}</select>
          </div>
          <div class="row" style="margin-top:8px">
            <div class="field">
              <label>RGB Rune Ring</label>
              <select name="led_light">${this._buildOptions(lights, dev.led_light, "Hub default / none")}</select>
            </div>
            <div class="field">
              <label>Default volume %</label>
              <input type="number" name="default_volume" min="0" max="100" step="5" value="${escapeHtml(dev.default_volume)}" />
            </div>
          </div>
          <label class="check-row" style="margin-top:10px">
            <input type="checkbox" name="runebound_mode" ${dev.runebound_mode ? "checked" : ""} />
            <span>Runebound Mode (pause when card is removed)</span>
          </label>
          <div style="margin-top:12px">
            <button class="btn" type="submit">Save routing</button>
          </div>
        </form>
        ${writerHtml}
      </div>
    `;
  }

  _renderSection(title, devices, emptyMsg, includeWriter = false) {
    const body = devices.length
      ? `<div class="grid">${devices.map((d) => this._renderDeviceCard(d, includeWriter)).join("")}</div>`
      : `
        <div class="empty-card">
          <span>${escapeHtml(emptyMsg)}</span>
          <a class="btn btn-primary" href="${escapeHtml(this._data?.flasher_url || "https://bjscuba135.github.io/runecast/")}" target="_blank" rel="noopener noreferrer">+ Flash New Device</a>
        </div>
      `;
    return `
      <section>
        <div class="section-header">
          <h2 class="section-title">${escapeHtml(title)} <span class="count-badge">${devices.length}</span></h2>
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
      content.innerHTML = `<div class="empty-card">Loading RuneCast devices…</div>`;
      return;
    }
    if (this._error) {
      content.innerHTML = `<div class="empty-card" style="border-color:#EF4444;color:#FCA5A5">${escapeHtml(this._error)}</div>`;
      return;
    }
    if (!this._data) return;

    const hub = this._data.hub;
    const groups = this._data.groups;

    const mainSettingsHtml = `
      <section>
        <div class="section-header">
          <h2 class="section-title">Main Settings</h2>
          <a class="btn" href="/config/integrations/integration/runecast">Edit Hub Defaults</a>
        </div>
        <div class="card">
          <div class="kv-grid">
            <div class="kv"><div class="kv-label">Hub Name</div><div class="kv-val">${escapeHtml(hub.title)}</div></div>
            <div class="kv"><div class="kv-label">Default Player</div><div class="kv-val">${escapeHtml(hub.default_player || "Not set")}</div></div>
            <div class="kv"><div class="kv-label">Default Rune Ring</div><div class="kv-val">${escapeHtml(hub.led_light || "None")}</div></div>
            <div class="kv"><div class="kv-label">Runebound Mode</div><div class="kv-val">${hub.runebound_mode ? "Enabled" : "Disabled"}</div></div>
            <div class="kv"><div class="kv-label">Scan Debounce</div><div class="kv-val">${escapeHtml(hub.debounce_seconds)}s</div></div>
            <div class="kv"><div class="kv-label">Plex Films Library</div><div class="kv-val">${escapeHtml(hub.plex_films_library)}</div></div>
            <div class="kv"><div class="kv-label">Plex TV Library</div><div class="kv-val">${escapeHtml(hub.plex_tv_library)}</div></div>
            <div class="kv"><div class="kv-label">Apple TV Remote</div><div class="kv-val">${escapeHtml(hub.apple_tv_remote || "None")}</div></div>
          </div>
        </div>
      </section>
    `;

    const otherHtml = groups.other?.length
      ? this._renderSection(
          "Other NFC Readers",
          groups.other,
          "No custom NFC readers configured.",
          false
        )
      : "";

    content.innerHTML =
      mainSettingsHtml +
      this._renderSection(
        "RuneBoxes",
        groups.runeboxes || [],
        "No RuneBox readers detected yet.",
        false
      ) +
      this._renderSection(
        "RuneTaps",
        groups.runetaps || [],
        "No RuneTap pads detected yet — flash one in your browser with zero YAML.",
        false
      ) +
      this._renderSection(
        "RuneForges",
        groups.runeforges || [],
        "No RuneForge card writers detected yet.",
        true
      ) +
      otherHtml;

    this._bindForms();
  }

  _bindForms() {
    this.shadowRoot.querySelectorAll(".routing-form").forEach((form) => {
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
          this._showToast("Saved reader routing");
          await this._loadOverview();
        } catch (err) {
          this._showToast(`Error: ${err?.message || "Save failed"}`);
        }
      });
    });

    this.shadowRoot.querySelectorAll(".writer-box").forEach((form) => {
      form.addEventListener("submit", async (ev) => {
        ev.preventDefault();
        const select = form.querySelector('[name="action_type"]');
        const chosenOpt = select?.options[select.selectedIndex];
        const fixedCmd = chosenOpt?.dataset.fixed || "";
        const fd = new FormData(form);
        const media = fixedCmd || String(fd.get("media") || "").trim();
        if (!media) {
          this._showToast("Enter a media title, URI, or scene first");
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
          this._showToast("RuneForge armed — tap a blank card to write");
        } catch (err) {
          this._showToast(`Error: ${err?.message || "Write failed"}`);
        }
      });
    });
  }
}

if (!customElements.get("runecast-panel")) {
  customElements.define("runecast-panel", RuneCastPanel);
}
