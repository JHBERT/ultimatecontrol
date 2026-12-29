/**

 * UltimateControl Deck View – das Gerät auf einen Blick.

 *

 * Die Integration liefert diese Datei unter

 *   /ultimatecontrol_panel/ultimatecontrol-deck.js

 * aus; als Dashboard-Ressource (Typ: JavaScript-Modul) eintragen:

 *   /ultimatecontrol_panel/ultimatecontrol-deck.js?version=1.12.0

 *

 * type: custom:ultimatecontrol-deck

 * entry_id: <ID des Geräts>          (optional; ohne sie wählt die Karte das erste Gerät)

 * title: <Überschrift>               (optional)

 * refresh: <Sekunden>                (optional; Standard 10, 0 = nur beim Laden)

 *

 * Die Karte fragt einen einzigen WebSocket-Befehl ab (deck_status) und zeigt:

 * - Gerät: Produkt, Firmware, Host, Gerätetyp (aus dem Config Entry)

 * - Maschine: Reset, Pause/Fortsetzen, Laufwerk a/b auswerfen

 * - Laufwerke: was gemountet ist

 * - Musik: was gerade läuft, Warteschlange mit Titel, Pause, Weiter, Zurück

 * - Screen-Mirror: nur, wenn der Gerätetyp ihn anbietet (C64 Ultimate)

 *

 * Der Screen-Mirror ist bewusst ein Platzhalter: Der Befehl ist noch nicht

 * verifiziert, die Karte zeigt eine Meldung statt eines schwarzen Bildes.

 */



const DOMAIN = "ultimatecontrol";

const DECK_KEY = "ultimatecontrol_deck_device";



function deckRetroCss(config) {

  const cfg = config || {};

  if (cfg.retro === false) return "";

  const scale = Math.min(1.6, Math.max(0.85, Number(cfg.scale) || 1));

  const px = (value) => `${(value * scale).toFixed(2)}rem`;

  return `

        :host {

          --uc-bg: #2b2b6b;

          --uc-bg-deep: #1d1d4d;

          --uc-line: #6c6cdb;

          --uc-cyan: #7ce0ff;

          --uc-yellow: #ffe066;

          --uc-green: #7ee787;

          --uc-text: #eef1ff;

          --uc-dim: #a9b0e0;

        }

        ha-card {

          background: var(--uc-bg);

          border: 2px solid var(--uc-line);

          border-radius: 4px;

          box-shadow: 0 0 0 2px var(--uc-bg-deep), 0 6px 18px rgba(0,0,0,.45);

          color: var(--uc-text);

          font-family: "C64 Pro Mono", "Cascadia Mono", "Consolas", ui-monospace, monospace;

          font-size: ${px(1)};

          padding: ${px(0.9)} ${px(1)} ${px(1)};

        }

        .deckTitle {

          font-size: ${px(1.25)}; letter-spacing: .14em; text-transform: uppercase;

          color: var(--uc-yellow); text-shadow: 0 0 6px rgba(255,224,102,.35);

          margin: 0 0 ${px(0.7)};

        }

        .section {

          border: 1px solid var(--uc-line); border-radius: 6px;

          background: rgba(29,29,77,.55); padding: ${px(0.6)} ${px(0.75)};

          margin-bottom: ${px(0.7)};

        }

        .section h3 {

          margin: 0 0 ${px(0.4)}; font-size: ${px(0.82)}; letter-spacing: .1em;

          text-transform: uppercase; color: var(--uc-cyan);

        }

        .grid { display: grid; grid-template-columns: 1fr 1fr; gap: ${px(0.7)}; }

        @media (max-width: 560px) { .grid { grid-template-columns: 1fr; } }

        .kv { display:flex; gap:${px(0.5)}; font-size:${px(0.86)}; margin:${px(0.12)} 0; }

        .kv .k { color: var(--uc-dim); min-width: 7.5em; }

        .kv .v { color: var(--uc-text); word-break: break-all; }

        .btns { display:flex; gap:${px(0.4)}; flex-wrap:wrap; }

        .btns button, .qbtn {

          font: inherit; font-size: ${px(0.86)}; padding: ${px(0.28)} ${px(0.6)};

          border-radius: 6px; border: 1px solid var(--uc-line);

          background: transparent; color: var(--uc-text); cursor: pointer;

        }

        .btns button:hover, .qbtn:hover { border-color: var(--uc-cyan); color: var(--uc-cyan); }

        .btns button:disabled { opacity: .4; cursor: default; }

        .btns button.primary { background: var(--uc-line); color: #fff; }

        .btns button.warn:hover { border-color: #ff8484; color: #ff8484; }

        .now { font-size: ${px(0.95)}; color: var(--uc-yellow); word-break: break-all; }

        .dim { color: var(--uc-dim); font-size: ${px(0.8)}; }

        .bar { height: ${px(0.45)}; background: var(--uc-bg-deep); border: 1px solid var(--uc-line);

               border-radius: 3px; overflow: hidden; margin: ${px(0.35)} 0; }

        .bar > div { height: 100%; background: var(--uc-green); width: 0%; }

        .mirror {

          border: 1px dashed var(--uc-line); border-radius: 6px;

          min-height: ${px(6)}; display:flex; align-items:center; justify-content:center;

          color: var(--uc-dim); font-size: ${px(0.85)}; text-align:center; padding: ${px(0.5)};

        }

        .err { color: #ff8484; font-size: ${px(0.85)}; }

  `;

}



class UltimateControlDeck extends HTMLElement {



  setConfig(config) {

    this._config = { title: "Deck View", refresh: 10, ...config };

    this._hass = null;

    this._status = null;

    this._devices = [];

    this._error = null;

    this._busy = {};

    this._timer = null;

    if (!this.shadowRoot) this.attachShadow({ mode: "open" });

  }



  set hass(hass) {

    const first = !this._hass;

    this._hass = hass;

    this._live = !!(hass && hass.states && hass.connection);

    if (first && this._live) this._start();

  }



  disconnectedCallback() {

    if (super.disconnectedCallback) super.disconnectedCallback();

    if (this._timer) { clearInterval(this._timer); this._timer = null; }

  }



  getCardSize() { return 10; }



  static getConfigElement() {

    return document.createElement("ultimatecontrol-deck-editor");

  }



  static getStubConfig() {

    return { title: "Deck View" };

  }



  async _start() {

    await this._resolveDevice();

    if (this._error) { this._render(); return; }

    await this._refresh();

    // Die Warteschlange meldet sich per Ereignis; dann frischt die Karte nach.

    try {

      this._hass.connection.subscribeEvents(() => this._refresh(), `${DOMAIN}_queue_changed`)

        .then((unsub) => { this._unsubQueue = unsub; })

        .catch(() => {});

    } catch (err) { /* Karte bleibt bei Refresh-Intervall */ }

    const period = Number(this._config.refresh);

    if (period > 0) {

      this._timer = setInterval(() => this._refresh(), Math.max(5, period) * 1000);

    }

  }



  async _resolveDevice() {

    try {

      this._devices = await this._hass.connection.sendMessagePromise({

        type: `${DOMAIN}/devices`,

      });

      if (!this._devices.length) {

        this._error = "Kein UltimateControl-Gerät eingerichtet.";

        return;

      }

      let stored = "";

      try { stored = window.localStorage.getItem(DECK_KEY) || ""; } catch (err) { stored = ""; }

      const fixed = String(this._config.entry_id || "").trim();

      const wanted = fixed || stored;

      const match =

        this._devices.find((d) => d.entry_id === wanted) ||

        this._devices.find((d) => String(d.unique_id || "") === wanted) ||

        this._devices[0];

      this._entryId = match.entry_id;

      if (!fixed && stored !== this._entryId) {

        try { window.localStorage.setItem(DECK_KEY, this._entryId); } catch (err) { /* egal */ }

      }

    } catch (err) {

      this._error = err.message || String(err);

    }

  }



  _ws(type, payload = {}) {

    return this._hass.connection.sendMessagePromise({

      type: `${DOMAIN}/${type}`,

      entry_id: this._entryId || this._config.entry_id,

      ...payload,

    });

  }



  async _refresh() {

    if (!this._live || !this._entryId) return;

    try {

      this._status = await this._ws("deck_status");

      this._error = null;

    } catch (err) {

      this._error = err.message || String(err);

    }

    this._render();

  }



  // Transport über die media_player-Entität (wie Fernbedienung/Automation);
  // ohne Entität der alte Befehl.
  async _transport(action) {
    const dev = (this._devices || []).find((d) => d.entry_id === this._entryId);
    const service = { next: "media_next_track", previous: "media_previous_track",
      stop: "media_stop", pause: "media_pause", resume: "media_play" }[action];
    if (dev && dev.entity_id && service) {
      await this._hass.callService("media_player", service, {}, { entity_id: dev.entity_id });
      return;
    }
    await this._ws("queue_action", { action });
  }

  // ---- Medien-Player-Eigenschaften der Entität (Lautstärke, Stumm, Shuffle ...).
  // Angezeigt wird nur, was die Entität laut supported_features kann; die
  // Befehle gehen über media_player.* – wie bei Fernbedienung und Automation.
  _mpEntity() {
    const dev = (this._devices || []).find((d) => d.entry_id === this._entryId);
    const id = dev && dev.entity_id;
    const st = id && this._hass && this._hass.states ? this._hass.states[id] : null;
    return st ? { id, st, a: st.attributes || {}, f: Number((st.attributes || {}).supported_features || 0) } : null;
  }

  _mpControls() {
    const m = this._mpEntity();
    if (!m) return "";
    const can = (bit) => (m.f & bit) !== 0;
    const parts = [];
    if (can(8)) parts.push(`<button data-mp="mute" title="Stumm">${m.a.is_volume_muted ? "🔇" : "🔊"}</button>`);
    if (can(4)) {
      const v = m.a.volume_level == null ? 0 : m.a.volume_level;
      parts.push(`<input type="range" data-mp="volume" min="0" max="1" step="0.05" value="${v}" style="width:7em" title="Lautstärke">`);
    }
    if (can(32768)) parts.push(`<button data-mp="shuffle" class="${m.a.shuffle ? "primary" : ""}" title="Zufällig">🔀</button>`);
    if (can(262144)) parts.push(`<button data-mp="repeat" class="${m.a.repeat && m.a.repeat !== "off" ? "primary" : ""}" title="Wiederholen: ${this._esc(m.a.repeat || "off")}">${m.a.repeat === "one" ? "🔂" : "🔁"}</button>`);
    if (can(65536) && (m.a.sound_mode_list || []).length) {
      const opts = m.a.sound_mode_list.map((o) => `<option ${o === m.a.sound_mode ? "selected" : ""}>${this._esc(o)}</option>`).join("");
      parts.push(`<select data-mp="sound_mode" title="Soundmodus / Filterkurve">${opts}</select>`);
    }
    if (can(8192)) parts.push(`<button data-mp="clear" title="Warteschlange leeren">🗑</button>`);
    return parts.length ? `<div class="btns" style="margin-top:.5em;align-items:center">${parts.join("")}</div>` : "";
  }

  _mpBind(root) {
    root.querySelectorAll("[data-mp]").forEach((el) => {
      const m = () => this._mpEntity();
      const call = (svc, data) => {
        const e = m();
        if (e) this._hass.callService("media_player", svc, data || {}, { entity_id: e.id }).catch((err) => { this._error = err.message || String(err); });
      };
      const kind = el.dataset.mp;
      const run = () => {
        const e = m();
        if (!e) return;
        if (kind === "mute") call("volume_mute", { is_volume_muted: !e.a.is_volume_muted });
        else if (kind === "volume") call("volume_set", { volume_level: Number(el.value) });
        else if (kind === "shuffle") call("shuffle_set", { shuffle: !e.a.shuffle });
        else if (kind === "repeat") call("repeat_set", { repeat: { off: "all", all: "one", one: "off" }[e.a.repeat || "off"] });
        else if (kind === "sound_mode") call("select_sound_mode", { sound_mode: el.value });
        else if (kind === "clear") call("clear_playlist");
      };
      el.addEventListener(el.tagName === "INPUT" || el.tagName === "SELECT" ? "change" : "click", run);
    });
  }

  async _run(key, type, payload) {

    if (this._busy[key]) return;

    this._busy[key] = true;

    this._render();

    try {

      if (type === "queue_action") await this._transport(payload.action);
      else await this._ws(type, payload);

    } catch (err) {

      this._error = err.message || String(err);

    }

    this._busy[key] = false;

    await this._refresh();

  }



  /* -------------------------------------------------- Darstellung */



  _esc(value) {

    return String(value ?? "").replace(/[&<>"']/g, (ch) => ({

      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",

    }[ch]));

  }



  _fmtLength(seconds) {

    const total = Math.max(0, Math.round(Number(seconds) || 0));

    const m = Math.floor(total / 60);

    const s = total % 60;

    return `${m}:${String(s).padStart(2, "0")}`;

  }



  _fmtTime(unix) {

    if (!unix) return "";

    try {

      return new Date(unix * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

    } catch (err) { return ""; }

  }



  _render() {

    if (!this.shadowRoot) return;

    const st = this._status;

    const busy = (key) => (this._busy[key] ? "disabled" : "");



    const info = (st && st.info) || {};

    const drives = (st && st.drives) || {};

    const queue = (st && st.queue) || { count: 0, index: -1, playing: false, items: [] };

    const current = (st && st.current) || {};

    const caps = (st && st.capabilities) || {};

    const typeName = st ? String(st.device_type || "") : "";

    const typeLabel = {

      ultimate_ii_plus: "1541 Ultimate-II+ (Cartridge)",

      ultimate_64: "Ultimate 64",

      c64_ultimate: "C64 Ultimate",

    }[typeName] || (info.product || "Unbekannt");



    const driveRows = [];

    const driveList = Array.isArray(drives.drives) ? drives.drives

      : Array.isArray(drives) ? drives : Object.values(drives.mounted || drives || {}).filter((d) => d && typeof d === "object");

    for (const drive of driveList) {

      const letter = String(drive.drive || drive.letter || drive.name || "").toUpperCase();

      if (!letter) continue;

      const image = String(drive.image || drive.file || "").trim();

      driveRows.push(`

        <div class="kv"><span class="k">Laufwerk ${this._esc(letter)}</span>

          <span class="v">${image ? this._esc(image) : "leer"}

            ${image ? `<button class="qbtn" data-eject="${this._esc(letter.toLowerCase())}" ${busy("eject")}>Auswerfen</button>` : ""}

          </span></div>`);

    }

    if (!driveRows.length) driveRows.push(`<div class="dim">Keine Laufwerksmeldung des Geräts.</div>`);



    // Musik: der laufende Tune und die Warteschlange.

    const item = queue.count > 0 && queue.index >= 0 ? queue.items[queue.index] : null;

    const name = item ? item.name : (current.name || "");

    const song = item ? item.song : (current.song || "");

    const songs = item ? item.songs : (current.songs || "");

    const length = item ? item.length : (current.length || current.song_length);

    const remaining = queue.playing && queue.ends_at

      ? Math.max(0, queue.ends_at - Date.now() / 1000)

      : (queue.playing && queue.remaining != null ? queue.remaining : null);

    const pct = length && remaining != null

      ? Math.max(0, Math.min(100, 100 * (1 - remaining / length)))

      : 0;



    const music = `

      <div class="section">

        <h3>Musik</h3>

        ${name

          ? `<div class="now">${this._esc(name)}${songs ? ` · Tune ${this._esc(song)}/${this._esc(songs)}` : ""}</div>`

          : `<div class="dim">Nichts läuft gerade.</div>`}

        ${remaining != null && length

          ? `<div class="bar"><div style="width:${pct}%"></div></div>

             <div class="dim">noch ${this._fmtLength(remaining)} von ${this._fmtLength(length)} · bis ${this._fmtTime(queue.ends_at)}</div>`

          : ""}

        ${queue.count

          ? `<div class="dim">Warteschlange: ${queue.index + 1}/${queue.count}${queue.title ? ` · ${this._esc(queue.title)}` : ""}</div>`

          : ""}

        <div class="btns" style="margin-top:.5em">

          <button data-q="previous" ${busy("q")}>◀ Zurück</button>

          ${queue.playing

            ? `<button data-q="pause" ${busy("q")}>Pause</button>`

            : `<button data-q="resume" class="primary" ${busy("q")}>Weiter</button>`}

          <button data-q="next" ${busy("q")}>Weiter ▶</button>

          <button data-q="stop" class="warn" ${busy("q")}>Stop</button>

        </div>

      </div>`;



    const machine = `

      <div class="section">

        <h3>Maschine</h3>

        <div class="btns">

          <button data-act="reset" class="warn" ${busy("reset")}>Reset</button>

          <button data-act="pause" ${busy("pause")}>Pause</button>

          <button data-act="resume" ${busy("resume")}>Fortsetzen</button>

        </div>

      </div>`;



    const driveSection = `

      <div class="section">

        <h3>Laufwerke</h3>

        ${driveRows.join("")}

      </div>`;



    const device = `

      <div class="section">

        <h3>Gerät</h3>

        <div class="kv"><span class="k">Typ</span><span class="v">${this._esc(typeLabel)}</span></div>

        ${info.firmware_version ? `<div class="kv"><span class="k">Firmware</span><span class="v">${this._esc(info.firmware_version)}</span></div>` : ""}

        ${info.hostname ? `<div class="kv"><span class="k">Hostname</span><span class="v">${this._esc(info.hostname)}</span></div>` : ""}

        ${info.unique_id ? `<div class="kv"><span class="k">ID</span><span class="v">${this._esc(info.unique_id)}</span></div>` : ""}

      </div>`;



    const mirror = caps.screen_mirror

      ? `

      <div class="section">

        <h3>Bildschirm</h3>

        <div class="mirror">Screen-Mirror: dieser Gerätetyp kann ihn.

          Der Empfänger ist noch nicht implementiert – er braucht eine

          Brücke, die den UDP-Videostrom in WebSocket-Pakete umsetzt.</div>

      </div>`

      : "";



    const picker = this._devices.length > 1 && !String(this._config.entry_id || "").trim()

      ? `<div class="section"><h3>Geräte</h3>

           <select id="deckDevice" style="font:inherit;background:var(--uc-bg-deep);color:var(--uc-text);

             border:1px solid var(--uc-line);border-radius:6px;padding:.3em .5em;max-width:100%">

             ${this._devices.map((d) => `<option value="${this._esc(d.entry_id)}" ${d.entry_id === this._entryId ? "selected" : ""}>${this._esc(d.name || d.title || d.entry_id)}</option>`).join("")}

           </select></div>`

      : "";



    this.shadowRoot.innerHTML = `

      <style>${deckRetroCss(this._config)}</style>

      <ha-card>

        <h2 class="deckTitle">${this._esc(this._config.title || "Deck View")}</h2>

        ${this._error ? `<div class="err">${this._esc(this._error)}</div>` : ""}

        ${!st ? `<div class="dim">Lade Gerätestand …</div>` : `

        ${picker}

        <div class="grid">

          <div>${device}${machine}</div>

          <div>${music}${driveSection}</div>

        </div>

        ${mirror}

        `}

      </ha-card>`;



    // Aktionen

    this.shadowRoot.querySelectorAll("[data-q]").forEach((btn) =>

      btn.addEventListener("click", () => this._run("q", "queue_action", { action: btn.dataset.q }))

    );

    this._mpBind(this.shadowRoot);
    this.shadowRoot.querySelectorAll("[data-act]").forEach((btn) =>

      btn.addEventListener("click", () => this._run(btn.dataset.act, "machine_" + btn.dataset.act))

    );

    this.shadowRoot.querySelectorAll("[data-eject]").forEach((btn) =>

      btn.addEventListener("click", () => this._run("eject", "drive_unmount", { drive: btn.dataset.eject }))

    );

    const sel = this.shadowRoot.querySelector("#deckDevice");

    if (sel) sel.addEventListener("change", () => {

      this._entryId = sel.value;

      try { window.localStorage.setItem(DECK_KEY, sel.value); } catch (err) { /* egal */ }

      this._refresh();

    });

  }

}



customElements.define("ultimatecontrol-deck", UltimateControlDeck);



class UltimateControlDeckEditor extends HTMLElement {

  setConfig(config) { this._config = { ...config }; this._render(); }

  set hass(hass) {

    const first = !this._hass;

    this._hass = hass;

    if (first && !this._devices) this._loadDevices();

  }

  async _loadDevices() {

    try {

      this._devices = await this._hass.connection.sendMessagePromise({ type: `${DOMAIN}/devices` });

    } catch (err) { this._devices = []; }

    this._render();

  }

  _fire() {

    this.dispatchEvent(new CustomEvent("config-changed", {

      detail: { config: this._config }, bubbles: true, composed: true,

    }));

  }

  _set(key, value) {

    this._config = { ...this._config, [key]: value };

    if (value === "" || value === undefined) delete this._config[key];

    this._fire();

  }

  _render() {

    if (!this.shadowRoot) this.attachShadow({ mode: "open" });

    const cfg = this._config || {};

    const options = (this._devices || []).map((device) => {

      const label = `${device.name || device.title || device.entry_id}${device.host ? ` (${device.host})` : ""}`;

      return `<option value="${this._esc(device.entry_id)}" ${

        device.entry_id === cfg.entry_id || (!cfg.entry_id && (this._devices || []).length === 1) ? "selected" : ""

      }>${this._esc(label)}</option>`;

    }).join("");

    this.shadowRoot.innerHTML = `

      <style>

        .form { display:flex; flex-direction:column; gap:12px; padding:4px 2px 8px; }

        label { font-size:.85rem; color: var(--secondary-text-color,#999); display:block; margin-bottom:4px; }

        select, input { width:100%; box-sizing:border-box; font:inherit; padding:8px 10px; border-radius:8px;

          border:1px solid var(--divider-color,#444); background: var(--card-background-color,#1c1c1c);

          color: var(--primary-text-color,#eee); }

        .hint { font-size:.78rem; color: var(--secondary-text-color,#888); }

      </style>

      <div class="form">

        <div>

          <label for="device">Gerät</label>

          <select id="device">

            <option value="">Automatisch (erstes Gerät)</option>

            ${options}

          </select>

        </div>

        <div>

          <label for="title">Titel</label>

          <input id="title" type="text" value="${this._esc(cfg.title || "Deck View")}" />

        </div>

        <div>

          <label for="refresh">Aktualisierung (Sekunden, 0 = nur beim Laden)</label>

          <input id="refresh" type="number" min="0" step="1" value="${this._esc(cfg.refresh != null ? cfg.refresh : 10)}" />

        </div>

      </div>`;

    this.shadowRoot.querySelector("#device").addEventListener("change", (e) => this._set("entry_id", e.target.value));

    this.shadowRoot.querySelector("#title").addEventListener("change", (e) => this._set("title", e.target.value));

    this.shadowRoot.querySelector("#refresh").addEventListener("change", (e) => this._set("refresh", Number(e.target.value)));

  }

  _esc(value) {

    return String(value ?? "").replace(/[&<>"']/g, (ch) => ({

      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",

    }[ch]));

  }

}



customElements.define("ultimatecontrol-deck-editor", UltimateControlDeckEditor);



window.customCards = window.customCards || [];



window.customCards.push({

  type: "ultimatecontrol-deck",

  name: "UltimateControl Deck View",

  description: "Gerät, Maschine, Laufwerke, Warteschlange und Bildschirm auf einen Blick.",

});
