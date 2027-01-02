/**

 * UltimateControl – SID-Auswahl für das Dashboard.

 *

 * Die Integration liefert diese Datei unter

 *   /ultimatecontrol_panel/ultimatecontrol-panel.js

 * aus; als Dashboard-Ressource (Typ: JavaScript-Modul) eintragen:

 *   /ultimatecontrol_panel/ultimatecontrol-panel.js?version=1.12.0

 *

 * type: custom:ultimatecontrol-panel

 * entry_id: <ID des Geräts>          (Einstellungen → Geräte → Ultimate)

 * title: Ultimate 2 Cartridge        (optional)

 * device_picker: true|false         (optional; Standard: Dropdown, wenn es mehrere Geräte

 *                                   gibt und keine entry_id gesetzt ist)

 * autostart_method: prg|keyboard|none (optional; wie eine Diskette startet)

 * retro: true|false                 (optional; Standard true - C64-Design)

 * scale: 1|1.15|1.3                 (optional; Schriftgroesse, Standard 1)

 */

const DOMAIN = "ultimatecontrol";

const DEVICE_KEY = "ultimatecontrol_device";



/* ------------------------------------------------------------------

 * Retro-Design

 * ------------------------------------------------------------------

 * Eine gemeinsame Schicht über allen Ansichten: C64-Blau, Monospace,

 * groessere Schrift, klare Kanten. Sie steht in jedem <style> am Ende und

 * ueberschreibt damit die Grundwerte. `scale` in der Konfiguration macht

 * die Schrift groesser (1 = normal, 1.15 = Tablet, 1.3 = gross).

 */

function retroCss(config) {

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

        .title, .csdbTitle {

          font-size: ${px(1.25)};

          letter-spacing: .14em;

          text-transform: uppercase;

          color: var(--uc-yellow);

          text-shadow: 0 0 6px rgba(255,224,102,.35);

        }

        .tabs button, #fav, #unfav, .actions button, .bar button, .plname,

        .row .tune, .tunes .tune, .row .sim, #device, .csdbHead select {

          border-radius: 3px;

          border: 1px solid var(--uc-line);

          background: var(--uc-bg-deep);

          color: var(--uc-text);

          font-family: inherit;

          font-size: ${px(0.86)};

          letter-spacing: .06em;

          text-transform: uppercase;

        }

        .tabs button.on, .actions button.primary, .bar button.primary {

          background: var(--uc-cyan);

          border-color: var(--uc-cyan);

          color: #10103a;

          font-weight: 700;

        }

        .tabs button:hover, .actions button:hover, .bar button:hover,

        .plname:hover, .row .tune:hover, .row .sim:hover {

          border-color: var(--uc-cyan);

          color: var(--uc-cyan);

        }

        .actions button.primary:hover, .bar button.primary:hover { color: #10103a; }

        #device {

          border: 1px solid var(--uc-line);

          background: var(--uc-bg-deep);

          color: var(--uc-text);

          font-size: ${px(0.95)};

        }

        .list { max-height: ${(340 * scale).toFixed(0)}px; }

        .row {

          font-size: ${px(1)};

          padding: ${px(0.42)} ${px(0.35)};

          border-radius: 3px;

          border-bottom: 1px dotted rgba(108,108,219,.35);

        }

        .row:hover { background: rgba(124,224,255,.10); }

        .row.dir .icon { color: var(--uc-yellow); }

        .row .name { letter-spacing: .02em; }

        .badge {

          background: var(--uc-line);

          color: #10103a;

          font-weight: 700;

          border-radius: 2px;

          font-size: ${px(0.68)};

        }

        .len, .hint, .more, .score, .csdbHead .count, .row .len {
          color: var(--uc-dim);
          font-size: ${px(0.78)};
        }
        /* Der Ordnerpfad und der Hoch-Knopf waren auf jeder Größe zu klein. */
        .path { color: var(--uc-dim); font-size: ${px(1)}; }
        .path .crumb { font-size: ${px(1)}; letter-spacing: .02em; }
        .path .up {
          font: inherit; font-size: ${px(1.15)}; line-height: 1;
          min-width: 2.4em; min-height: 2.2em; padding: 2px 8px; margin-right: 6px;
          border-radius: 3px; border: 1px solid var(--uc-line);
          background: transparent; color: var(--uc-cyan); cursor: pointer;
        }
        .path .up:hover { border-color: var(--uc-cyan); background: rgba(124,224,255,.18); }
        .fkeys button {
          font-size: ${px(0.95)}; min-width: 3em; min-height: 2.2em;
          border-radius: 3px; border: 1px solid var(--uc-line);
          background: transparent; color: var(--uc-text);
        }
        .fkeys button:hover { border-color: var(--uc-cyan); color: var(--uc-cyan); }

        .row.file.current { background: rgba(126,231,135,.16); }

        .row.file.current .icon { color: var(--uc-green); }

        .row[data-plcur] { background: rgba(124,224,255,.14); }

        .tunes .tune.main {

          border-color: var(--uc-cyan);

          background: rgba(124,224,255,.30);

          color: #fff;

        }

        .tunes .tune.playing {

          border-color: var(--uc-green);

          background: rgba(126,231,135,.34);

          color: #fff;

        }

        .queue, .now {

          background: var(--uc-bg-deep);

          border: 1px solid var(--uc-line);

          border-radius: 3px;

          font-size: ${px(0.82)};

        }

        .queue button, .now button {

          border-radius: 3px;

          border: 1px solid var(--uc-line);

          background: transparent;

          color: var(--uc-text);

          font-size: ${px(0.82)};

        }

        .msg.ok { color: var(--uc-green); }

        .msg.err { color: #ff8b8b; }

        .empty { color: var(--uc-dim); font-size: ${px(0.86)}; }

        .csdbHead select, .csdbHead .count { font-family: inherit; }

        /* Smartphone: alles etwas enger, Knoepfe dürfen umbrechen. */

        @media (max-width: 480px) {

          ha-card { padding: ${px(0.7)} ${px(0.7)} ${px(0.8)}; }

          .head { flex-wrap: wrap; }

          .tabs { flex-wrap: wrap; }

          .tabs button, #fav, #unfav, .actions button, .bar button {
            font-size: ${px(0.9)};
            padding: ${px(0.4)} ${px(0.6)};
          }
          .queue button { font-size: ${px(0.95)}; padding: ${px(0.3)} ${px(0.55)}; }

          .row { font-size: ${px(0.94)}; }

          .title { font-size: ${px(1.05)}; letter-spacing: .08em; }

          .list { max-height: ${(280 * scale).toFixed(0)}px; }
          .path { font-size: ${px(1.05)}; }
          .path .up { min-width: 2.6em; min-height: 2.4em; }
          .fkeys button { flex: 1 0 20%; }
          .queue { flex-wrap: wrap; }

          .queue .qtext { flex: 1 0 100%; white-space: normal; }

        }

        /* Tablet und grosser Bildschirm: mehr Luft und groessere Zeilen. */

        @media (min-width: 720px) {

          ha-card { padding: ${px(1.1)} ${px(1.3)} ${px(1.2)}; }

          .row { padding: ${px(0.55)} ${px(0.45)}; }

          .list { max-height: ${(420 * scale).toFixed(0)}px; }

        }

        @media (min-width: 1100px) {

          ha-card { font-size: ${px(1.1)}; }

          .row { font-size: ${px(1.1)}; }

          .list { max-height: ${(520 * scale).toFixed(0)}px; }

        }

      `;

}



/* Die Release-Typen von CSDb für das Filter-Dropdown. Was in den geladenen

 * Einträgen zusätzlich vorkommt, ergänzt die Liste. */

const CSDB_TYPES = [

  "C64 Demo",

  "C64 One-File Demo",

  "C64 Intro",

  "C64 One-File Intro",

  "C64 Music",

  "C64 Graphics",

  "C64 Tool",

  "C64 Game",

  "C64 Crack",

  "C64 Game Preview",

  "C64 Misc.",

  "EasyFlash Release",

  "Diskmag",

  "Papermag",

];



/* ------------------------------------------------------------------

 * Konfigurations-Dialog der Karte

 * ------------------------------------------------------------------

 * Ohne Editor kann eine Karte in der Oberfläche nur als YAML eingefügt

 * werden. Mit `getConfigElement` bekommt sie ein Formular mit einem

 * Geräte-Dropdown, damit man bei mehreren Ultimates das richtige wählt.

 */

class UltimateControlPanelEditor extends HTMLElement {

  setConfig(config) {

    this._config = { ...config };

    this._render();

  }



  set hass(hass) {

    const first = !this._hass;

    this._hass = hass;

    if (first) this._loadDevices();

  }



  async _loadDevices() {
    try {
      this._devices = await this._hass.connection.sendMessagePromise({
        type: `${DOMAIN}/devices`,
      });
    } catch (err) {
      this._devices = [];
      this._deviceError = err.message || String(err);
    }
    /* Ein umbenanntes Gerät kommt als Ereignis, nicht als Zustand: ohne dieses
       Abo bliebe der alte Name im Dropdown stehen. */
    if (!this._devSub) {
      try {
        this._devSub = await this._hass.connection.subscribeEvents(
          () => this._loadDevices(),
          "device_registry_updated"
        );
      } catch (err) {
        this._devSub = null;
      }
    }
    this._render();
  }

  disconnectedCallback() {
    if (super.disconnectedCallback) super.disconnectedCallback();
    if (this._devSub) {
      try {
        this._devSub();
      } catch (err) {
        /* egal */
      }
      this._devSub = null;
    }
  }



  _fire() {

    this.dispatchEvent(

      new CustomEvent("config-changed", {

        detail: { config: this._config },

        bubbles: true,

        composed: true,

      })

    );

  }



  _set(key, value) {

    this._config = { ...this._config, [key]: value };

    if (!value) delete this._config[key];

    this._fire();

  }



  _render() {

    if (!this.shadowRoot) this.attachShadow({ mode: "open" });

    const cfg = this._config || {};

    const devices = this._devices || [];

    const options = devices

      .map((device) => {

        const label = `${device.name || device.title || device.entry_id}${

          device.host ? ` (${device.host})` : ""

        }`;

        const selected =

          device.entry_id === cfg.entry_id ||

          String(device.unique_id || "") === String(cfg.entry_id || "") ||

          (!cfg.entry_id && devices.length === 1);

        return `<option value="${this._esc(device.entry_id)}" ${

          selected ? "selected" : ""

        }>${this._esc(label)}</option>`;

      })

      .join("");



    this.shadowRoot.innerHTML = `

      <style>

        .form { display:flex; flex-direction:column; gap:12px; padding:4px 2px 8px; }

        label { font-size:.85rem; color: var(--secondary-text-color,#999); display:block; margin-bottom:4px; }

        select, input {

          width:100%; box-sizing:border-box; font:inherit; padding:8px 10px; border-radius:8px;

          border:1px solid var(--divider-color,#444); background: var(--card-background-color,#1c1c1c);

          color: var(--primary-text-color,#eee);

        }

        .hint { font-size:.78rem; color: var(--secondary-text-color,#888); }

      ${retroCss(this._config)}</style>

      <div class="form">

        <div>

          <label for="device">Gerät</label>

          <select id="device">

            <option value="">Automatisch (erstes Gerät)</option>

            ${options}

          </select>

          <div class="hint">${

            devices.length

              ? `${devices.length} Gerät(e) eingerichtet.`

              : this._deviceError || "Noch keine Geräte gefunden."

          }</div>

        </div>

        <div>

          <label for="title">Titel</label>

          <input id="title" type="text" value="${this._esc(cfg.title || "SID-Auswahl")}" />

        </div>

      </div>`;



    this.shadowRoot.querySelector("#device").addEventListener("change", (event) =>

      this._set("entry_id", event.target.value)

    );

    this.shadowRoot.querySelector("#title").addEventListener("change", (event) =>

      this._set("title", event.target.value)

    );

  }



  _esc(value) {

    return String(value ?? "").replace(/[&<>"']/g, (ch) => ({

      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",

    }[ch]));

  }

}



customElements.define("ultimatecontrol-panel-editor", UltimateControlPanelEditor);



class UltimateControlPanel extends HTMLElement {

  setConfig(config) {

    // entry_id darf fehlen: die Card sucht sich das Gerät dann selbst.

    this._config = { source: "library", path: "", title: "SID-Auswahl", ...config };

    this._hass = null;

    this._view = { source: this._config.source, path: this._config.path };

    this._entries = [];

    this._error = null;

    this._current = {};

    this._lastDir = {};

    // Ordner-Warteschlange: was läuft, was kommt als Nächstes.

    this._queue = { count: 0, index: -1, playing: false, items: [] };

    // Gespeicherte Playlists und die gerade geöffnete.

    this._playlists = [];

    this._playlist = null;

    this._playlistView = false;

    // CSDb: die zwei Tabellen der Startseite und eine geöffnete Demo.

    this._csdbView = false;

    this._csdb = null;

    this._csdbList = null;

    this._csdbRelease = null;

    // Typ-Filter der Liste ("" = alle) für das Dropdown.

    this._csdbType = "";

    this._csdbBusy = false;
    // Einstellungen: Songlängen, SIDFlow und der Curator-Lauf.
    this._settingsView = false;
    this._curator = { selection: "", hvsc: "", busy: false, error: null, result: null };
    this._picker = null;
    this._fkeyBusy = null;
    this._devSub = null;
    this._curatorChoices = null;
    this._nowName = "";
    this._nowError = null;
    this._plBusy = false;
    // SIDFlow: ähnliche Tunes und die daraus gebaute Station.

    this._sidflow = null;

    this._sidflowBusy = false;

    this._similarView = false;

    this._similar = null;

    this._similarBusy = false;

    if (!this.shadowRoot) {

      this.attachShadow({ mode: "open" });

    }

  }



  set hass(hass) {

    const first = !this._hass;

    this._hass = hass;

    // Nur eine echte Home-Assistant-Verbindung hat `states`; die Demo-Attrappe

    // reicht ein Objekt ohne, damit die Vorschau ohne HA funktioniert.

    this._live = !!(hass && hass.states && hass.connection);

    if (first) {

      this._firstLoad();

      // Die Integration meldet jeden Wechsel der Warteschlange; damit zieht

      // die Karte auch nach, wenn sie zwischenzeitlich geschlossen war.

      if (this._live && hass.connection && hass.connection.subscribeEvents) {

        hass.connection

          .subscribeEvents((event) => {

            const state = event && event.data ? event.data : null;

            if (!state) return;

            // Mit mehreren Geräten kommen die Ereignisse aller Warteschlangen an.

            if (state.entry_id && this._entryId && state.entry_id !== this._entryId) return;

            this._queue = state;

            this._queueTick();

            this._render();

          }, `${DOMAIN}_queue_changed`)

          .catch(() => {});

      }

    }

  }



  getCardSize() {

    return 8;

  }



  /* Der Konfigurations-Dialog der Karte (Geräte-Dropdown + Titel). */

  static getConfigElement() {

    return document.createElement("ultimatecontrol-panel-editor");

  }



  /* Vorschlag, wenn die Karte über „Karte hinzufügen“ eingefügt wird. */

  static getStubConfig(hass) {

    return { title: "SID-Auswahl" };

  }



  /* -------------------------------------------------- Laden */

  async _firstLoad() {

    if (this._live) {

      await this._resolveDevice();

    }

    if (this._resolveError) {

      this._render();

      return;

    }

    await this._load();

    await this._refreshCurrent();

    await this._queueStatus();

    // Läuft noch eine Warteschlange (Seite war zu), gleich den Tune setzen.

    this._queueTick();

    await this._playlistsLoad();

    await this._hvscStatus(false);

    await this._sidflowStatus(false);

  }



  /* -------------------------------------------------- Warteschlange */

  /* Restzeit aus der Endzeit rechnen (die Seite kann zwischenzeitlich zu sein). */

  _queueRemaining() {

    const q = this._queue || {};

    if (!q.playing || !q.ends_at) return null;

    return Math.max(0, q.ends_at - Date.now() / 1000);

  }



  _queueTick() {

    const left = this._queueRemaining();

    if (left === null) {

      if (this._queueTimer) {

        clearInterval(this._queueTimer);

        this._queueTimer = null;

      }

      return;

    }

    // Einmal pro Sekunde die Leiste nachziehen, ohne die ganze Karte neu zu bauen.

    if (!this._queueTimer) {

      this._queueTimer = setInterval(() => {

        const rest = this._queueRemaining();

        const el = this.shadowRoot && this.shadowRoot.querySelector("#qLeft");

        if (el && rest !== null) el.textContent = `noch ${this._fmtLength(rest)}`;

        if (rest === null || rest <= 0) {

          clearInterval(this._queueTimer);

          this._queueTimer = null;

          // Tune ist zu Ende: Zustand neu holen (die Integration schaltet weiter).

          this._queueStatus();

        }

      }, 1000);

    }

  }



  async _queueStatus() {

    if (!this._live) return;

    try {

      this._queue = await this._ws("queue_status");

    } catch (err) {

      this._queue = { count: 0, index: -1, playing: false, items: [] };

    // Gespeicherte Playlists und die gerade geöffnete.

    this._playlists = [];

    this._playlist = null;

    this._playlistView = false;

    }

    this._render();

  }



  /* Ganzen Ordner abspielen: HA schickt Tune für Tune und timert dazwischen. */

  async _playFolder(shuffle) {

    if (this._folderBusy) return;

    this._folderBusy = true;

    this._error = null;

    this._flash = null;

    this._render();

    try {

      this._queue = await this._ws("queue_play_folder", {

        source: this._view.source,

        path: this._view.path,

        shuffle: !!shuffle,

      });

      const count = this._queue.count || 0;

      this._flash = `${count} Tune(s) in der Warteschlange`;

      await this._refreshCurrent();

    } catch (err) {

      this._error = err.message || String(err);

    } finally {

      this._folderBusy = false;

      this._render();

    }

  }



  // Transport über die media_player-Entität des Geräts (dieselbe, die auch
  // Fernbedienungen und Automationen benutzen); ohne Entität der alte Befehl.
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

  async _queueAction(action) {

    if (this._queueBusy) return;

    this._queueBusy = true;

    this._error = null;

    this._render();

    try {

      await this._transport(action);
      this._queue = await this._ws("queue_status", {});

      if (action === "next" || action === "previous" || action === "resume") {

        await this._refreshCurrent();

      }

    } catch (err) {

      this._error = err.message || String(err);

    } finally {

      this._queueBusy = false;

      this._render();

    }

  }



  /* Songlängen und HVSC-Version holen; refresh=true fragt den Mirror. */

  /* -------------------------------------------------- Funktionstasten */
  _footerKeys() {
    const keys = [1, 2, 3, 4, 5, 6, 7, 8];
    return `<div class="fkeys">
      ${keys
        .map(
          (n) => `<button data-fkey="${n}" title="F${n} auf dem C64 drücken"
                    ${this._fkeyBusy ? "disabled" : ""}>F${n}</button>`
        )
        .join("")}
    </div>`;
  }

  async _functionKey(number) {
    if (this._fkeyBusy) return;
    this._fkeyBusy = number;
    this._error = null;
    this._markFooter();
    try {
      await this._ws("function_key", { key: number });
      this._flash = `F${number} gedrückt`;
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._fkeyBusy = null;
    this._markFooter();
  }

  /* Nur die Knöpfe sperren, nicht die Karte neu bauen. */
  _markFooter() {
    const root = this.shadowRoot;
    if (!root) return;
    root.querySelectorAll("[data-fkey]").forEach((el) => {
      el.disabled = !!this._fkeyBusy;
    });
    const ok = root.querySelector(".msg.ok");
    if (ok && this._flash) ok.textContent = this._flash;
  }

  /* -------------------------------------------------- Einstellungen */
  /* Die laufende Liste: was „Ordner abspielen" oder eine Station gefüllt hat. */
  _nowPlaylistHtml() {
    const q = this._queue || {};
    const items = q.items || [];
    if (!items.length) return "";
    const rows = items
      .map(
        (item, index) => `<div class="row file"${
          index === q.index ? ' data-plcur="1"' : ""
        }>
          <span class="icon">${index === q.index ? "▶" : "♪"}</span>
          <span class="name">${this._esc(item.name)}${
            item.song > 1 ? ` · Tune ${item.song}` : ""
          }</span>
        </div>`
      )
      .join("");
    return `<div class="nowlist">
      <div class="path"><b>Aktuelle Playlist</b> · ${items.length} Tune(s)${
        q.title ? ` · ${this._esc(q.title)}` : ""
      }</div>
      <div class="list" id="nowList">${rows}</div>
      <div class="actions">
        <button id="nowPrev" title="Vorheriger Tune" ${
          (q.index || 0) > 0 ? "" : "disabled"
        }>⏮ Zurück</button>
        <button id="nowNext" title="Nächster Tune" ${
          (q.index || 0) + 1 < items.length ? "" : "disabled"
        }>Weiter ⏭</button>
        <input id="nowName" placeholder="Name für die Playlist"
               value="${this._esc(this._nowName || "")}">
        <button id="nowSave" class="primary" ${this._plBusy ? "disabled" : ""}>${
          this._plBusy ? "speichert …" : "Als Playlist speichern"
        }</button>
      </div>
      ${this._nowError ? `<div class="msg err">${this._esc(this._nowError)}</div>` : ""}
    </div>`;
  }

  async _saveNow() {
    const q = this._queue || {};
    const items = q.items || [];
    if (!items.length || this._plBusy) return;
    const name = String(this._nowName || "").trim();
    if (!name) {
      this._nowError = "Bitte einen Namen eingeben.";
      this._render();
      return;
    }
    this._plBusy = true;
    this._nowError = null;
    this._render();
    try {
      await this._ws("playlist_add", {
        name,
        items: items.map((item) => ({
          source: item.source || "library",
          path: item.path,
          name: item.name,
          song: item.song || 1,
        })),
      });
      this._nowName = "";
      this._flash = `Playlist „${name}" gespeichert`;
      this._playlists = await this._ws("playlists");
    } catch (err) {
      this._nowError = err.message || String(err);
    }
    this._plBusy = false;
    this._render();
  }

  _settingsOpen() {
    this._settingsView = true;
    this._flash = null;
    this._error = null;
    this._render();
    if (this._live) {
      this._hvscStatus(false);
      this._sidflowStatus(false);
      this._favSettingsLoad();
    }
  }

  async _favSettingsLoad() {
    try {
      this._favSettings = { ...(await this._ws("favorites_settings")), msg: "", error: "", busy: false };
    } catch (err) {
      this._favSettings = { folder: "", copy: "", msg: "", error: err.message || String(err), busy: false };
    }
    if (this._settingsView) this._render();
  }

  async _favSettingsSave() {
    const root = this.shadowRoot;
    const folder = (root.querySelector("#favFolder") || {}).value || "";
    const copy = (root.querySelector("#favCopy") || {}).value || "";
    this._favSettings = { ...(this._favSettings || {}), folder, copy, busy: true, msg: "", error: "" };
    this._render();
    try {
      const res = await this._ws("favorites_settings_save", { folder, copy });
      this._favSettings = { folder: res.folder, copy: res.copy, busy: false, error: "",
        msg: res.folder ? "Gespeichert, SID-Dateien aus dem Ordner wurden übernommen." : "Gespeichert." };
    } catch (err) {
      this._favSettings = { ...this._favSettings, busy: false, error: err.message || String(err), msg: "" };
    }
    this._render();
  }

  _settingsClose() {
    this._settingsView = false;
    this._render();
  }

  _settingsHtml() {
    const hvsc = this._hvsc || {};
    const flow = this._sidflow || {};
    const cur = this._curator || {};
    const result = cur.result || null;
    const counts = (result && result.counts) || {};
    const text = {
      "===": "Dateiname und Hash stimmen",
      "=×#": "Hash stimmt, anderer Name",
      "!=~": "Name stimmt, Hash nicht",
      "\\×/": "mehrere Namen, kein Hash",
      "???": "in HVSC nicht gefunden",
    };
    const order = ["===", "=×#", "!=~", "\\×/", "???"];
    const summary = result
      ? order
          .map(
            (status) => `<div class="srow">
              <span class="code">${this._esc(status)}</span>
              <span class="grow">${this._esc(text[status] || "")}</span>
              <b>${counts[status] || 0}</b>
            </div>`
          )
          .join("")
      : "";
    const problems = (result && result.problems) || [];
    const problemRows = problems
      .map(
        (entry) => `<div class="srow">
          <span class="code">${this._esc(entry.status)}</span>
          <span class="grow">${this._esc(entry.local_name)}${
            entry.hvsc_path && entry.hvsc_path !== "N/A"
              ? ` <span class="hint">→ ${this._esc(entry.hvsc_path)}</span>`
              : ""
          }</span>
        </div>`
      )
      .join("");
    const songCount = hvsc.songlengths || 0;
    return `
      <style>
        :host { display:block; }
        ha-card { padding:12px; font-size:.9rem; color: var(--primary-text-color,#eee); }
        .head { display:flex; align-items:center; gap:8px; margin-bottom:10px; }
        .head .title { font-weight:600; flex:1; }
        .head button { font:inherit; font-size:.8rem; padding:2px 10px; border-radius:12px;
                       border:1px solid var(--divider-color,#444); background:transparent;
                       color: var(--primary-text-color,#eee); cursor:pointer; }
        .sec { border:1px solid var(--divider-color,#333); border-radius:10px;
               padding:10px; margin-bottom:10px; }
        .sec h3 { font-size:.92rem; margin:0 0 6px; }
        .sec .line { font-size:.82rem; color: var(--secondary-text-color,#aaa); margin-bottom:6px; }
        .sec .acts { display:flex; gap:8px; flex-wrap:wrap; }
        .sec button { font:inherit; font-size:.8rem; padding:3px 10px; border-radius:12px;
                      border:1px solid var(--divider-color,#444); background:transparent;
                      color: var(--primary-text-color,#eee); cursor:pointer; }
        .sec button.primary { border-color: var(--primary-color,#03a9f4); }
        .sec button:disabled { opacity:.4; cursor:default; }
        .sec input { font:inherit; font-size:.82rem; width:100%; box-sizing:border-box;
                     padding:4px 8px; margin-bottom:6px; border-radius:8px;
                     border:1px solid var(--divider-color,#444); background:transparent;
                     color: var(--primary-text-color,#eee); }
        .srow { display:flex; align-items:center; gap:8px; font-size:.8rem;
                padding:3px 0; border-bottom:1px dotted var(--divider-color,#333); }
        .srow:last-child { border-bottom:0; }
        .srow .code { font-family:monospace; min-width:3.2em; }
        .srow .grow { flex:1; }
        .hint { color: var(--secondary-text-color,#999); font-size:.75rem; }
        .pick { display:flex; gap:6px; align-items:center; }
        .pick input { flex:1; }
        .pick button { font:inherit; font-size:.85rem; padding:4px 8px; border-radius:8px;
                       border:1px solid var(--divider-color,#444); background:transparent;
                       color: var(--primary-text-color,#eee); cursor:pointer; }
        .picker { border:1px solid var(--primary-color,#03a9f4); border-radius:10px;
                  padding:8px; margin-top:8px; max-height:260px; overflow:auto; }
        .warn { color:#ffb86b; }
      ${retroCss(this._config)}</style>
      <ha-card>
        <div class="head">
          <span class="title">Einstellungen</span>
          <button id="setBack">‹ Zurück</button>
        </div>
        <div class="sec">
          <h3>Songlängen-Datenbank</h3>
          <div class="line">${
            songCount
              ? `Songlengths.md5 mit <strong>${songCount}</strong> SIDs`
              : '<span class="warn">Keine Songlängen – jede Melodie spielt 5 Minuten.</span>'
          }${hvsc.local ? ` · HVSC ${this._esc(hvsc.local)}` : ""}${
            hvsc.remote && hvsc.update_available
              ? ` · <span class="warn">Update ${this._esc(hvsc.remote)} verfügbar</span>`
              : hvsc.remote && hvsc.local
                ? " · aktuell"
                : ""
          }</div>
          <div class="acts">
            <button id="setHvscCheck" ${this._hvscBusy ? "disabled" : ""}>Prüfen</button>
            <button id="setHvscGet" class="primary" ${this._hvscBusy ? "disabled" : ""}>${
              this._hvscBusy ? "lädt …" : "Holen"
            }</button>
          </div>
        </div>
        <div class="sec">
          <h3>SIDFlow</h3>
          <div class="line">${
            flow.installed
              ? `<strong>${flow.tracks || 0}</strong> Tunes${flow.hvsc ? ` · ${this._esc(flow.hvsc)}` : ""}`
              : '<span class="warn">Keine SIDFlow-Daten – „Ähnlich" braucht sie.</span>'
          }</div>
          <div class="acts">
            <button id="setSidflowGet" class="primary" ${this._sidflowBusy ? "disabled" : ""}>${
              this._sidflowBusy ? "lädt …" : flow.installed ? "Neu laden" : "SIDFlow-Daten laden"
            }</button>
          </div>
        </div>
        <div class="sec">
          <h3>Favoriten</h3>
          <div class="line">Ordner auf dem Home-Assistant-Rechner, dessen SID-Dateien beim Speichern in die Favoriten kopiert werden. Leer lassen, wenn du Favoriten nur im Dashboard verwaltest.</div>
          <div class="pick">
            <input id="favFolder" placeholder="Favoriten-Ordner, z. B. /config/media/favorites"
                   value="${this._esc((this._favSettings || {}).folder || "")}">
          </div>
          <div class="line">Flache Kopie: Unterordner der Bibliothek, in den jeder neue Favorit zusätzlich ohne Verzeichnisstruktur kopiert wird. Leer = aus.</div>
          <div class="pick">
            <input id="favCopy" placeholder="Flache Kopie, z. B. SID/Favoriten"
                   value="${this._esc((this._favSettings || {}).copy || "")}">
          </div>
          <div class="acts">
            <button id="favSave" class="primary" ${(this._favSettings || {}).busy ? "disabled" : ""}>${
              (this._favSettings || {}).busy ? "speichert …" : "Speichern"
            }</button>
          </div>
          ${(this._favSettings || {}).msg ? `<div class="msg">${this._esc(this._favSettings.msg)}</div>` : ""}
          ${(this._favSettings || {}).error ? `<div class="msg err">${this._esc(this._favSettings.error)}</div>` : ""}
        </div>
        <div class="sec">
          <h3>Curator – Auswahl gegen HVSC prüfen</h3>
          <div class="line">Vergleicht einen eigenen SID-Ordner mit der HVSC, wie
            <code>curator.zsh</code>. Beide Pfade liegen unter <code>DATA</code>.</div>
          <div class="pick">
            <input id="curatorSelection" placeholder="Auswahl, z. B. SID/6581/phat"
                   value="${this._esc(cur.selection || "")}">
            <button data-pick="selection" title="Ordner für die Auswahl wählen">📁</button>
          </div>
          <div class="pick">
            <input id="curatorHvsc" placeholder="HVSC, z. B. SID/C64Music"
                   value="${this._esc(cur.hvsc || "")}">
            <button data-pick="hvsc" title="HVSC-Ordner wählen">📁</button>
          </div>
          <div class="acts">
            <button id="curatorRun" class="primary" ${cur.busy ? "disabled" : ""}>${
              cur.busy ? "prüft …" : "Prüfen"
            }</button>
            <button id="curatorWrite" ${cur.busy ? "disabled" : ""}>Prüfen und CSV schreiben</button>
            <button id="curatorMerge" class="primary" ${cur.busy ? "disabled" : ""}>${
              cur.busy ? "läuft …" : "Fehlende übernehmen"
            }</button>
          </div>
          ${cur.error ? `<div class="msg err">${this._esc(cur.error)}</div>` : ""}
          ${
            (cur.choices || []).length
              ? `<div class="sec"><h3>Zweifelhafte Dateien – bitte wählen</h3>
            ${(cur.choices || [])
              .map(
                (choice) => `<div class="srow">
              <b class="grow">${this._esc(choice.local_name)}</b>
            </div>
            ${
              (choice.candidates || []).length
                ? (choice.candidates || [])
                    .map(
                      (cand) => `<div class="srow">
                  <span class="hint">└</span>
                  <span class="grow">${this._esc(cand.path)}</span>
                  <button data-cmerge="${this._esc(choice.local_name)}|${this._esc(cand.path)}"
                          ${cur.busy ? "disabled" : ""}>Übernehmen</button>
                </div>`
                    )
                    .join("")
                : `<div class="srow"><span class="hint">└ kein HVSC-Kandidat gefunden – Datei bleibt, wie sie ist</span></div>`
            }`
              )
              .join("")}
          </div>`
              : ""
          }
          ${summary}
          ${
            result
              ? `<div class="line">${result.local_files} Dateien in der Auswahl ·
                   ${result.hvsc_files} in der HVSC${
                     result.index_path ? ` · geschrieben: ${this._esc(result.index_path)}` : ""
                   }</div>`
              : ""
          }
          ${problemRows}
        </div>
        ${this._pickerHtml()}
      </ha-card>`;
  }

  _pickerHtml() {
    const pick = this._picker;
    if (!pick) return "";
    const rows = (pick.entries || [])
      .map(
        (entry) => `<div class="srow">
          <span class="grow" data-pickdir="${this._esc(entry.path)}" style="cursor:pointer">
            📁 ${this._esc(entry.name)}
          </span>
        </div>`
      )
      .join("");
    return `<div class="picker">
      <div class="srow"><b class="grow">${
        pick.target === "hvsc" ? "HVSC-Ordner" : "Ordner der Auswahl"
      }</b>
        <button id="pickerCancel">Abbrechen</button></div>
      <div class="srow">
        <span class="grow" data-pickup="${this._esc(pick.parent || "")}"
              style="cursor:pointer">↰ ${this._esc(pick.path || "DATA")}</span>
        <button id="pickerTake" class="primary">Diesen Ordner</button>
      </div>
      ${rows || `<div class="hint">Keine Unterordner.</div>`}
      ${pick.error ? `<div class="msg err">${this._esc(pick.error)}</div>` : ""}
    </div>`;
  }

  async _pickerOpen(target) {
    this._picker = { target, path: "", parent: null, entries: [], error: null };
    this._render();
    await this._pickerGo("");
  }

  _pickerClose() {
    this._picker = null;
    this._render();
  }

  async _pickerGo(path) {
    const pick = this._picker;
    if (!pick) return;
    try {
      const result = await this._ws("browse", { source: "library", path: path || "" });
      pick.path = path || "";
      pick.entries = (result.entries || [])
        .filter((entry) => entry.is_dir)
        .map((entry) => ({
          name: entry.name,
          path: pick.path ? pick.path + "/" + entry.name : entry.name,
        }));
      pick.parent =
        pick.path.indexOf("/") > 0 ? pick.path.slice(0, pick.path.lastIndexOf("/")) : "";
      pick.error = null;
    } catch (err) {
      pick.error = err.message || String(err);
    }
    this._render();
  }

  _pickerTake() {
    const pick = this._picker;
    if (!pick) return;
    if (pick.target === "hvsc") this._curator.hvsc = pick.path;
    else this._curator.selection = pick.path;
    this._picker = null;
    this._render();
  }

  async _curatorMerge(choices) {
    const cur = this._curator;
    if (!cur || cur.busy) return;
    if (!String(cur.selection || "").trim()) {
      cur.error = "Bitte einen Ordner für die Auswahl angeben.";
      this._render();
      return;
    }
    cur.busy = true;
    cur.error = null;
    if (choices) cur.choices = choices;
    this._render();
    try {
      const answer = await this._ws("curator_merge", {
        selection: String(cur.selection).trim(),
        hvsc: String(cur.hvsc || "").trim(),
        target: String(cur.selection).trim(),
        copy: !!choices,
        choices: choices || [],
      });
      cur.merge = answer;
      cur.choices = (answer.choices || []).length ? answer.choices : null;
      if (choices) {
        cur.result = null;
        this._flash = `${(answer.copied || 0)} Datei(en) übernommen`;
        cur.merge = null;
      } else if (!cur.choices) {
        this._flash = "Nichts zu tun – alles eindeutig.";
      }
    } catch (err) {
      cur.error = err.message || String(err);
    }
    cur.busy = false;
    this._render();
  }

  async _curatorChoose(localName, hvscPath) {
    const cur = this._curator;
    if (!cur) return;
    const picked = { local_name: localName, hvsc_path: hvscPath };
    const open = (cur.choices || []).filter(
      (choice) => (choice.local_name || "") !== localName
    );
    await this._curatorMerge([picked, ...open.flatMap((c) => (c.picked ? [c.picked] : []))]);
    /* Nach dem Übernehmen bleibt der Rest zweifelhaft und wird wieder angefragt. */
  }

  async _curatorScan(write) {
    const cur = this._curator;
    if (!cur || cur.busy) return;
    if (!String(cur.selection || "").trim()) {
      cur.error = "Bitte einen Ordner für die Auswahl angeben.";
      this._render();
      return;
    }
    cur.busy = true;
    cur.error = null;
    this._render();
    try {
      cur.result = await this._ws("curator_scan", {
        selection: String(cur.selection).trim(),
        hvsc: String(cur.hvsc || "").trim(),
        write: !!write,
      });
      this._flash = null;
    } catch (err) {
      cur.error = err.message || String(err);
      cur.result = null;
    }
    cur.busy = false;
    this._render();
  }

  async _hvscStatus(refresh) {

    if (!this._live) return;

    try {

      this._hvsc = await this._ws("hvsc_status", { refresh: !!refresh });

    } catch (err) {

      this._hvsc = { error: err.message || String(err) };

    }

    this._render();

  }



  async _sidflowStatus(refresh) {

    if (!this._live) return;

    try {

      this._sidflow = await this._ws("sidflow_status");

    } catch (err) {

      this._sidflow = { installed: false, error: err.message || String(err) };

    }

    this._render();

  }



  async _sidflowDownload() {

    if (this._sidflowBusy) return;

    this._sidflowBusy = true;

    this._flash = null;

    this._error = null;

    this._render();

    try {

      const result = await this._ws("sidflow_download");

      this._flash =

        "SIDFlow-Daten geladen: " +

        Math.round((result.bytes || 0) / 1024) +

        " KB";

    } catch (err) {

      this._error = err.message || String(err);

    }

    this._sidflowBusy = false;

    await this._sidflowStatus(false);

  }



  /* Ähnliche Tunes zu einem SID anzeigen (ohne zu spielen). */

  async _similarOpen(name) {

    const key = this._view.path ? this._view.path + "/" + name : name;

    this._similarBusy = true;

    this._similar = { seed: key, tracks: [] };

    this._similarView = true;

    this._error = null;

    this._render();

    try {

      this._similar = await this._ws("sidflow_similar", {

        path: key,

        song: 0,

        source: this._view.source,

        limit: 30,

      });

    } catch (err) {

      this._error = err.message || String(err);

    }

    this._similarBusy = false;

    this._render();

  }



  /* Aus einem SID eine Station machen: die Warteschlange füllen und starten. */

  async _stationStart(name, song) {

    // `name` ist ein Pfad relativ zur Bibliothek, nicht nur ein Dateiname.

    const key = String(name || "").includes("/")

      ? String(name)

      : this._view.path

        ? this._view.path + "/" + name

        : name;

    this._flash = null;

    this._error = null;

    try {

      const state = await this._ws("sidflow_station", {

        path: key,

        song: song || 0,

        source: this._view.source,

        limit: 50,

      });

      this._queue = state;

      this._flash = "Station gestartet: " + (state.count || 0) + " Tunes";

    } catch (err) {

      this._error = err.message || String(err);

    }

    this._render();

  }



  _similarClose() {

    this._similarView = false;

    this._similar = null;

    this._error = null;

    this._render();

  }



  async _hvscDownload() {

    if (this._hvscBusy) return;

    this._hvscBusy = true;

    this._flash = null;

    this._error = null;

    this._render();

    try {

      const result = await this._ws("hvsc_download_songlengths");

      this._flash =

        `Songlängen geladen: ${result.entries} SIDs` +

        (result.bytes ? ` (${Math.round(result.bytes / 1024)} KB)` : "");

      await this._load();

      await this._hvscStatus(false);

    } catch (err) {

      this._error = err.message || String(err);

    } finally {

      this._hvscBusy = false;

      this._render();

    }

  }



  /* Sucht das Gerät, wenn 'entry_id' fehlt oder nicht (mehr) stimmt.

     Akzeptiert auch die unique_id des Geräts (z. B. 415204). */

  async _resolveDevice() {

    try {

      const devices = await this._hass.connection.sendMessagePromise({

        type: `${DOMAIN}/devices`,

      });

      if (!devices.length) {

        this._resolveError =

          "Kein UltimateControl-Gerät eingerichtet (Einstellungen → Geräte & Dienste).";

        return;

      }

      this._devices = devices;

      // Ohne feste entry_id gilt die zuletzt im Browser gewählte Quelle.

      let stored = "";

      try {

        stored = window.localStorage.getItem(DEVICE_KEY) || "";

      } catch (err) {

        stored = "";

      }

      const fixed = String(this._config.entry_id || "").trim();

      const wanted = this._pickedDevice || fixed || stored;

      const match =

        devices.find((d) => d.entry_id === wanted) ||

        devices.find((d) => String(d.unique_id || "") === wanted) ||

        devices.find((d) => String(d.info?.unique_id || "") === wanted) ||

        devices.find((d) =>

          String(d.title || "").toLowerCase().includes(wanted.toLowerCase())

        );

      if (match) {

        this._entryId = match.entry_id;

      } else if (!fixed) {

        // Gemerktes Gerät gibt es nicht mehr: das erste nehmen.

        this._entryId = devices[0].entry_id;

      } else {

        this._resolveError =

          `Gerät "${wanted}" nicht gefunden. IDs: ` +

          devices

            .map((d) => `${d.title} → ${d.entry_id}`)

            .join(" · ");

      }

    } catch (err) {

      this._resolveError = err.message || String(err);

    }

  }



  /* Zeigt das Geräte-Dropdown, wenn es mehr als ein Gerät gibt und die Karte

     nicht fest an eines gebunden ist (entry_id) - außer device_picker: true. */

  _showPicker() {

    const devices = this._devices || [];

    if (devices.length < 2 || this._config.device_picker === false) return false;

    return !String(this._config.entry_id || "").trim() || this._config.device_picker === true;

  }



  _devicePicker() {

    const options = this._devices

      .map(

        (d) =>

          `<option value="${this._esc(d.entry_id)}" ${

            d.entry_id === this._entryId ? "selected" : ""

          }>${this._esc(d.name || d.title || d.entry_id)}</option>`

      )

      .join("");

    return `<select id="device" title="Abspielgerät wählen">${options}</select>`;

  }



  /* Anderes Gerät wählen: alles, was zum alten Gerät gehörte, verwerfen. */

  async _switchDevice(entryId) {

    if (!entryId || entryId === this._entryId) return;

    this._pickedDevice = entryId;

    this._entryId = entryId;

    try {

      window.localStorage.setItem(DEVICE_KEY, entryId);

    } catch (err) {

      /* Speicher gesperrt: die Wahl gilt dann nur bis zum Neuladen. */

    }

    if (this._queueTimer) {

      clearInterval(this._queueTimer);

      this._queueTimer = null;

    }

    this._queue = { count: 0, index: -1, playing: false, items: [] };

    this._current = {};

    this._detail = null;

    this._openTunes = null;

    this._playlist = null;

    this._playlistView = false;

    this._playlists = [];

    this._entries = [];

    this._view = { source: this._view.source, path: "" };

    this._lastDir = {};

    this._flash = null;

    this._render();

    await this._load();

    await this._refreshCurrent();

    await this._queueStatus();

    this._queueTick();

    await this._playlistsLoad();

    await this._hvscStatus(false);

  }



  async _ws(type, payload = {}) {

    return this._hass.connection.sendMessagePromise({

      type: `${DOMAIN}/${type}`,

      entry_id: this._entryId || this._config.entry_id,

      ...payload,

    });

  }



  async _load() {

    this._error = null;

    this._render();

    try {

      const result = await this._ws("browse", {

        source: this._view.source,

        path: this._view.path,

      });

      this._entries = result.entries || [];

      this._lastDir[`${this._view.source}:${this._view.path}`] = this._entries;

    } catch (err) {

      this._error = err.message || String(err);

      this._entries = [];

    }

    this._render();

  }



  async _refreshCurrent() {

    try {

      this._current = await this._ws("current");

    } catch (err) {

      this._current = {};

    }

    this._render();

  }



  /* -------------------------------------------------- Aktionen */

  async _open(entry) {

    if (entry.is_dir) {

      this._view = {

        source: this._view.source,

        path: this._view.path ? `${this._view.path}/${entry.name}` : entry.name,

      };

      this._load();

      return;

    }

    // Diskette, Programm oder Cartridge: hochladen und starten.

    if (entry.kind && entry.kind !== "sid") {

      this._startImage(entry);

      return;

    }

    // SID mit mehreren Tunes: Tune-Auswahl aufklappen, sonst direkt spielen.

    // Auf- und Zuklappen arbeiten im DOM, ohne die Karte neu zu bauen: ein

    // neues innerHTML setzt die Scrollposition der Liste auf 0, und die Liste

    // sprang bei mehrteiligen SIDs nach oben ins Menü.

    if (entry.songs > 1) {

      const key = `${this._view.path}/${entry.name}`;

      const open = this._openTunes !== key;

      this._openTunes = open ? key : null;

      if (!open) {

        this._removeTunes();

        this._setIcon(entry.name, "♪");

        return;

      }

      try {

        this._detail = await this._ws("inspect", {

          source: this._view.source,

          path: key,

        });

        this._error = null;

      } catch (err) {

        this._error = err.message || String(err);

      }

      if (this._openTunes !== key) return;

      if (!this._insertTunes(entry.name, key)) this._render();

      return;

    }

    this._play(entry.name, 1);

  }



  async _play(name, song, source, fullPath) {

    const path = fullPath || (this._view.path ? `${this._view.path}/${name}` : name);

    this._playing = path;

    // Nur die Zeile markieren, nicht die ganze Karte neu bauen: sonst springt

    // die Liste nach oben.

    this._markRows();

    try {

      this._current = await this._ws("play", {

        source: source || this._view.source,

        path,

        song,

      });

      this._error = null;

    } catch (err) {

      this._error = err.message || String(err);

    }

    this._playing = null;

    // Die Zeile des gestarteten Tunes bleibt im Blick.

    this._keep = path;

    this._markRows();

    // Nur markieren, nichts neu aufbauen: sonst springt die Liste nach oben -

    // auch bei einem SID mit mehreren Tunes.

    this._markRows();

    this._markTunes();

    this._renderNow();

  }



  /* Die Tune-Knöpfe unter einer Zeile einfügen, ohne die Karte neu zu bauen.

     Liefert false, wenn die Zeile nicht im DOM steht - dann baut der Aufrufer

     die Karte wie bisher neu. */

  _insertTunes(name, key) {

    const root = this.shadowRoot;

    if (!root) return false;

    const row = root.querySelector(`.row.file[data-play="${CSS.escape(name)}"]`);

    if (!row) return false;

    const detail = this._detail;

    if (!detail || detail.path !== key) return false;

    this._removeTunes();

    const lengths = detail.lengths || [];

    const main = detail.start_song || 1;

    const cur = this._current || {};

    const playing =

      cur.source === this._view.source && cur.path === key ? cur.song || 0 : 0;

    let html = "";

    for (let i = 1; i <= Math.min(detail.songs, 64); i += 1) {

      const cls = i === playing ? "tune playing" : i === main ? "tune main" : "tune";

      const mark = i === playing ? "▶ " : i === main ? "★ " : "";

      const title = i === playing ? "läuft gerade" : i === main ? "Haupttune des SID" : "";

      html += `<button class="${cls}" data-song="${i}" data-name="${this._esc(name)}"

        title="${title}"><span class="mark">${mark}</span><b>${i}</b>${

          lengths[i - 1] ? `<span class="len">${this._fmtLength(lengths[i - 1])}</span>` : ""

        }</button>`;

    }

    row.insertAdjacentHTML("afterend", `<div class="tunes">${html}</div>`);

    const tunes = row.nextElementSibling;

    if (tunes) {

      tunes.querySelectorAll(".tune").forEach((el) =>

        el.addEventListener("click", (event) => {

          event.stopPropagation();

          this._play(el.dataset.name, Number(el.dataset.song));

        })

      );

    }

    this._setIcon(name, "▾");

    return true;

  }



  _removeTunes() {

    const root = this.shadowRoot;

    if (!root) return;

    root.querySelectorAll(".tunes").forEach((el) => el.remove());

  }



  _setIcon(name, icon) {

    const root = this.shadowRoot;

    if (!root) return;

    const row = root.querySelector(`.row.file[data-play="${CSS.escape(name)}"]`);

    const el = row && row.querySelector(".icon");

    if (el) el.textContent = icon;

  }



  /* Die Tune-Knöpfe des aufgeklappten SID in place markieren: der laufende

     Tune grün, der Haupttune blau. Kein innerHTML, also kein Sprung. */

  _markTunes() {

    const root = this.shadowRoot;

    if (!root || !this._openTunes) return false;

    const name = String(this._openTunes).split("/").pop();

    const row = root.querySelector(`.row.file[data-play="${CSS.escape(name)}"]`);

    if (!row) return false;

    const tunes = row.nextElementSibling;

    if (!tunes || !tunes.classList || !tunes.classList.contains("tunes")) return false;

    const cur = this._current || {};

    const playing =

      cur.source === this._view.source && cur.path === this._openTunes ? cur.song || 0 : 0;

    const main = (this._detail && this._detail.start_song) || 1;

    tunes.querySelectorAll(".tune").forEach((el) => {

      const nr = Number(el.dataset.song);

      const isPlaying = nr === playing;

      el.classList.toggle("playing", isPlaying);

      el.classList.toggle("main", !isPlaying && nr === main);

      el.title = isPlaying ? "läuft gerade" : nr === main ? "Haupttune des SID" : "";

      const mark = el.querySelector(".mark");

      if (mark) mark.textContent = isPlaying ? "▶ " : nr === main ? "★ " : "";

    });

    return true;

  }



  /* Den "läuft gerade"-Text unten aktualisieren, ohne die Karte neu zu bauen. */

  _renderNow() {

    const root = this.shadowRoot;

    if (!root) return;

    const cur = this._current || {};

    const el = root.querySelector(".nowText");

    if (!el) return;

    el.textContent = cur.name

      ? `▶ ${cur.name}${cur.song && cur.songs ? ` · Tune ${cur.song}/${cur.songs}` : ""}${

          cur.song_length ? ` · ${this._fmtLength(cur.song_length)}` : ""

        }${cur.kind && cur.kind !== "sid" ? ` · ${String(cur.kind).toUpperCase()}` : ""}`

      : "";

  }



  async _favorite() {

    const cur = this._current || {};

    if (!cur.path || cur.source === "device") {

      return;

    }

    try {

      const answer = await this._ws("favorite_add", { path: cur.path });

      this._flash = answer.flat_copy
        ? `${cur.name} in den Favoriten, Kopie in ${answer.flat_copy}`
        : `${cur.name} liegt jetzt in den Favoriten`;

    } catch (err) {

      this._error = err.message || String(err);

    }

    this._render();

  }



  async _unfavorite() {

    const cur = this._current || {};

    if (!cur.path || cur.source !== "favorites") return;

    try {

      await this._ws("favorite_remove", { path: cur.path });

      this._flash = `${cur.name} ist nicht mehr in den Favoriten`;

      this._current = {};

      await this._load();

      return;

    } catch (err) {

      this._error = err.message || String(err);

    }

    this._render();

  }



  /* Zeile am Kartenende: Songlängen-Status und HVSC-Version. */

  _stationBar() {

    if (!this._live || !this._sidflow) return "";

    const st = this._sidflow;

    const parts = [];

    if (st.installed) {

      parts.push(

        "SIDFlow: <strong>" + (st.tracks || 0) + "</strong> Tunes" +

          (st.hvsc ? " · " + this._esc(st.hvsc) : "")

      );

    } else {

      parts.push(

        '<span class="warn">Keine SIDFlow-Daten – „Ähnlich" braucht sie.</span>'

      );

    }

    return `<div class="hvsc">

      <span class="grow">${parts.join(" · ")}</span>

      ${

        st.installed

          ? ""

          : `<button class="primary" id="sidflowGet" ${

              this._sidflowBusy ? "disabled" : ""

            }>${this._sidflowBusy ? "lädt …" : "SIDFlow-Daten laden"}</button>`

      }

    </div>`;

  }



  _hvscBar() {

    if (!this._live || !this._hvsc) return "";

    const st = this._hvsc;

    const count = st.songlengths || 0;

    const parts = [];

    if (count) {

      parts.push(`Songlängen: <strong>${count}</strong> SIDs`);

    } else {

      parts.push(`<span class="warn">Keine Songlängen – jede Melodie spielt 5 Minuten.</span>`);

    }

    if (st.local) parts.push(`HVSC ${st.local}`);

    if (st.remote && st.update_available) {

      parts.push(`<span class="warn">Update ${st.remote} verfügbar</span>`);

    } else if (st.remote && st.local) {

      parts.push(`aktuell`);

    }

    return `<div class="hvsc">

      <span class="grow">${parts.join(" · ")}</span>

      ${

        count

          ? ""

          : `<button class="primary" id="hvscGet" ${this._hvscBusy ? "disabled" : ""}>

               ${this._hvscBusy ? "lädt …" : "Songlängen laden"}

             </button>`

      }

      <button id="hvscCheck" title="Beim HVSC-Mirror nach einer neuen Version fragen">Prüfen</button>

    </div>`;

  }



  _up() {

    const parts = (this._view.path || "").split("/").filter(Boolean);

    parts.pop();

    this._view = { source: this._view.source, path: parts.join("/") };

    this._load();

  }



  _switch(source) {

    this._view = { source, path: "" };

    this._openTunes = null;

    this._load();

  }



  /* -------------------------------------------------- Import */

  /* Diskette/PRG/CRT aus der Bibliothek aufs Gerät bringen und starten. */

  async _startImage(entry, method) {

    if (this._playing) return;

    const how = method || this._config.autostart_method || "prg";

    const key = `${this._view.path}/${entry.name}`;

    this._playing = key;

    this._error = null;

    this._markRows();

    try {

      const result = await this._ws("image_play", {

        source: this._view.source,

        path: key,

        autostart: how !== "none",

        autostart_method: how,

      });

      const disk = entry.kind === "d64" || entry.kind === "d71" || entry.kind === "d81";

      this._flash = result && result.started

        ? how === "keyboard"

          ? `${entry.name} eingelegt, LOAD"*",8,1 getippt`

          : `${entry.name} eingelegt, ${result.started} gestartet`

        : disk

          ? `${entry.name} in Laufwerk A eingelegt`

          : `${entry.name} gestartet`;

      this._current = {

        source: this._view.source,

        path: key,

        name: entry.name,

        kind: entry.kind,

      };

      this._keep = key;

    } catch (err) {

      this._error = err.message || String(err);

    } finally {

      this._playing = null;

      this._markRows();

      this._render();

    }

  }



  /* Reset wie der Knopf am Ultimate: die Diskette bleibt eingelegt. */

  async _machineReset() {

    if (this._resetting) return;

    this._resetting = true;

    this._error = null;

    this._render();

    try {

      await this._ws("machine_reset", {});

      this._flash = "C64 zurückgesetzt";

      this._current = {};

    } catch (err) {

      this._error = err.message || String(err);

    } finally {

      this._resetting = false;

      this._render();

    }

  }



  async _openImport() {

    this._import = { path: "", parent: null, entries: [], sidCount: null, busy: false };

    this._render();

    await this._importGo("");

  }



  async _importGo(path) {

    if (!this._import) return;

    this._import.busy = true;

    this._render();

    try {

      const result = await this._ws("host_folders", path ? { path } : {});

      this._import = {

        path: result.path,

        parent: result.parent,

        entries: result.entries || [],

        sidCount: result.sid_count,

        busy: false,

      };

      this._error = null;

    } catch (err) {

      this._import.busy = false;

      this._error = err.message || String(err);

    }

    this._render();

  }



  async _importRun() {

    if (!this._import || !this._import.path) return;

    this._import.busy = true;

    this._render();

    try {

      const result = await this._ws("import", { folder: this._import.path });

      this._flash = `${result.imported} SID-Datei(en) importiert`;

      if (result.skipped && result.skipped.length) {

        this._error = `${result.skipped.length} übersprungen: ${result.skipped[0]}`;

      }

      this._import = null;

      this._view = { source: "library", path: "" };

      await this._load();

      return;

    } catch (err) {

      this._error = err.message || String(err);

    }

    if (this._import) this._import.busy = false;

    this._render();

  }



  _importClose() {

    this._import = null;

    this._render();

  }



  /* -------------------------------------------------- Playlists */

  async _playlistsLoad() {

    if (!this._live) return;

    try {

      const result = await this._ws("playlists");

      this._playlists = result.playlists || [];

    } catch (err) {

      this._playlists = [];

    }

    this._render();

  }



  /* Den laufenden Tune in eine Playlist legen (Name wird abgefragt). */

  async _addToPlaylist() {

    const cur = this._current || {};

    if (!cur.path) {

      this._error = "Es läuft gerade kein Tune aus der Bibliothek.";

      this._render();

      return;

    }

    let name = "";

    try {

      name = window.prompt(

        "In welche Playlist? (neuer Name legt sie an)",

        (this._playlists[0] && this._playlists[0].name) || "Meine Playlist"

      ) || "";

    } catch (err) {

      name = "";

    }

    if (!name.trim()) return;

    try {

      // Der laufende Tune kann tiefer liegen als der offene Ordner, deshalb

      // über die Bibliothek suchen lassen.

      const found = await this._ws("browse", {

        source: cur.source || "library",

        path: cur.path,

        file: true,

      });

      const file = found.file || {};

      const result = await this._ws("playlist_add", {

        name: name.trim(),

        source: cur.source || "library",

        path: cur.path,

        song: cur.song || 1,

        // Für den Fall, dass die Datei in einem Unterordner liegt:

        items: [

          {

            source: cur.source || "library",

            path: cur.path,

            name: file.name || cur.name,

            song: cur.song || 1,

          },

        ],

      });

      this._flash = `„${cur.name}“ → Playlist „${result.name}“ (${result.count})`;

      this._error = null;

      await this._playlistsLoad();

    } catch (err) {

      this._error = err.message || String(err);

      this._render();

    }

  }



  async _openPlaylist(name) {

    try {

      this._playlist = await this._ws("playlist_get", { name });

      this._error = null;

    } catch (err) {

      this._playlist = null;

      this._error = err.message || String(err);

    }

    this._render();

  }



  async _playPlaylist(shuffle) {

    if (!this._playlist) return;

    this._playlistBusy = true;

    this._render();

    try {

      this._queue = await this._ws("playlist_play", {

        name: this._playlist.name,

        shuffle: !!shuffle,

      });

      this._flash = `Playlist „${this._playlist.name}“ läuft (${this._queue.count} Tune(s))`;

      await this._refreshCurrent();

    } catch (err) {

      this._error = err.message || String(err);

    } finally {

      this._playlistBusy = false;

      this._render();

    }

  }



  /* Läuft gerade der Tune dieser Zeile? */

  _plIsCurrent(item) {

    const cur = this._current || {};

    if (!cur.path || !item) return false;

    return (

      String(cur.path) === String(item.path) &&

      (cur.source || "library") === (item.source || "library")

    );

  }



  async _playlistRemove(index) {

    if (!this._playlist) return;

    try {

      this._playlist = await this._ws("playlist_edit", {

        name: this._playlist.name,

        action: "remove",

        index,

      });

      await this._playlistsLoad();

    } catch (err) {

      this._error = err.message || String(err);

      this._render();

    }

  }



  async _playlistDelete() {

    if (!this._playlist) return;

    const name = this._playlist.name;

    try {

      await this._ws("playlist_edit", { name, action: "delete" });

      this._playlist = null;

      this._flash = `Playlist „${name}“ gelöscht`;

      await this._playlistsLoad();

    } catch (err) {

      this._error = err.message || String(err);

      this._render();

    }

  }



  /* -------------------------------------------------- Darstellung */

  /* Die Leiste unter der Liste: was läuft, wie lange noch, nächster Tune. */

  _queueBar() {

    const q = this._queue || {};

    if (!q.count) return "";

    const items = q.items || [];

    const cur = items[q.index] || null;

    const next = items[q.index + 1] || null;

    const rest = this._queueRemaining();

    const left = rest !== null ? this._fmtLength(rest) : null;

    const info = cur

      ? `<b>${this._esc(cur.name)}</b>${

          cur.song > 1 ? ` · Tune ${cur.song}` : ""

        } · ${q.index + 1}/${q.count}` +

        (left ? ` · <span id="qLeft">noch ${left}</span>` : "") +

        (next ? ` · dann ${this._esc(next.name)}` : " · letzter Tune")

      : `${q.count} Tune(s) bereit`;

    return `<div class="queue">

      <div class="qtext">${q.playing ? "▶" : "⏸"} ${info}</div>

      <div class="qbtns">

        <button id="qPrev" title="Vorheriger Tune" ${q.index > 0 ? "" : "disabled"}>⏮</button>

        <button id="qNext" title="Nächster Tune" ${next ? "" : "disabled"}>⏭</button>

        ${

          q.playing

            ? `<button id="qPause" title="Anhalten">⏸</button>`

            : `<button id="qPlay" title="Weiter" ${cur ? "" : "disabled"}>▶</button>`

        }

        <button id="qStop" title="Warteschlange beenden">⏹</button>

      </div>
      ${this._mpControls()}

    </div>`;

  }



  _fmtLength(seconds) {

    if (!seconds && seconds !== 0) return "–";

    const m = Math.floor(seconds / 60);

    const s = Math.round(seconds % 60).toString().padStart(2, "0");

    return `${m}:${s}`;

  }



  _render() {

    if (!this.shadowRoot) return;

    this._rememberScroll();

    const view = this._view;

    const cur = this._current || {};

    const rows = this._entries

      .map((entry) => {

        if (entry.is_dir) {

          return `<div class="row dir" data-dir="${this._esc(entry.name)}">

            <span class="icon">📁</span><span class="name">${this._esc(entry.name)}</span>

          </div>`;

        }

        const kind = entry.kind || "sid";

        const tunes =

          kind === "sid" && entry.songs > 1

            ? `<span class="badge">${entry.songs} Tunes</span>`

            : "";

        const len =

          kind === "sid"

            ? entry.duration

              ? `<span class="len">${this._fmtLength(entry.duration)}</span>`

              : ""

            : entry.size

              ? `<span class="len">${Math.round(entry.size / 1024)} KB</span>`

              : "";

        const icon = { sid: "♪", d64: "💾", d71: "💾", d81: "💾", g64: "💾", g71: "💾", prg: "▶", crt: "🎮" }[kind] || "♪";

        const key = `${view.path}/${entry.name}`;

        const open = this._openTunes === key;

        let tuneRows = "";

        if (open && this._detail && this._detail.path === key) {

          const lengths = this._detail.lengths || [];

          const main = this._detail.start_song || 1;

          const cur = this._current || {};

          const playing =

            cur.source === view.source && cur.path === key ? cur.song || 0 : 0;

          let html = "";

          for (let i = 1; i <= Math.min(this._detail.songs, 64); i += 1) {

            const cls = i === playing ? "tune playing" : i === main ? "tune main" : "tune";

            const mark = i === playing ? "▶ " : i === main ? "★ " : "";

            html += `<button class="${cls}" data-song="${i}" data-name="${this._esc(entry.name)}"

              title="${i === playing ? "läuft gerade" : i === main ? "Haupttune des SID" : ""}">

              <span class="mark">${mark}</span><b>${i}</b>${

                lengths[i - 1] ? `<span class="len">${this._fmtLength(lengths[i - 1])}</span>` : ""

              }

            </button>`;

          }

          tuneRows = `<div class="tunes">${html}</div>`;

        }

        // Läuft dieser Tune (von Hand gestartet oder aus der Warteschlange)?

        const isCurrent = cur.source === view.source && cur.path === key;

        return `<div class="row file ${this._playing === key ? "busy" : ""} ${

          isCurrent ? "current" : ""

        }"

                     data-play="${this._esc(entry.name)}">

            <span class="icon">${open ? "▾" : icon}</span>

            <span class="name">${this._esc(entry.name)}</span>

            ${tunes}${len}

            ${

              kind === "sid"

                ? `<button class="sim" data-sim="${this._esc(entry.name)}"

                     title="Ähnliche Tunes (SIDFlow)">≈</button>`

                : ""

            }${

              kind === "d64" || kind === "d71"

                ? `<button class="act" data-mount="${this._esc(entry.name)}"

                     title="Nur einlegen – für Demos mit mehreren Disketten">💾</button>

                   <button class="act" data-load="${this._esc(entry.name)}"

                     title='Einlegen und LOAD"*",8,1 tippen'>⌨</button>`

                : ""

            }

          </div>${tuneRows}`;

      })

      .join("");



    if (this._resolveError) {

      this.shadowRoot.innerHTML = `

        <style>

          ha-card { padding:14px; font-size:.88rem; color: var(--primary-text-color,#eee); }

          .t { font-weight:600; margin-bottom:6px; }

        ${retroCss(this._config)}</style>

        <ha-card>

          <div class="t">UltimateControl</div>

          <div>${this._esc(this._resolveError)}</div>

        </ha-card>`;

      return;

    }



    if (this._settingsView) {
      this.shadowRoot.innerHTML = this._settingsHtml();
      const root = this.shadowRoot;
      const back = root.querySelector("#setBack");
      if (back) back.addEventListener("click", () => this._settingsClose());
      const check = root.querySelector("#setHvscCheck");
      if (check) check.addEventListener("click", () => this._hvscStatus(true));
      const get = root.querySelector("#setHvscGet");
      if (get) get.addEventListener("click", () => this._hvscDownload());
      const flow = root.querySelector("#setSidflowGet");
      if (flow) flow.addEventListener("click", () => this._sidflowDownload());
      const favSave = root.querySelector("#favSave");
      if (favSave) favSave.addEventListener("click", () => this._favSettingsSave());
      const run = root.querySelector("#curatorRun");
      if (run) run.addEventListener("click", () => this._curatorScan(false));
      const write = root.querySelector("#curatorWrite");
      if (write) write.addEventListener("click", () => this._curatorScan(true));
      const mergeBtn = root.querySelector("#curatorMerge");
      if (mergeBtn) mergeBtn.addEventListener("click", () => this._curatorMerge());
      root.querySelectorAll("[data-cmerge]").forEach((el) =>
        el.addEventListener("click", () => {
          const where = String(el.dataset.cmerge || "").indexOf("|");
          if (where < 0) return;
          this._curatorChoose(
            el.dataset.cmerge.slice(0, where),
            el.dataset.cmerge.slice(where + 1)
          );
        })
      );
      root.querySelectorAll("[data-pick]").forEach((el) =>
        el.addEventListener("click", () => this._pickerOpen(el.dataset.pick))
      );
      root.querySelectorAll("[data-pickdir]").forEach((el) =>
        el.addEventListener("click", () => this._pickerGo(el.dataset.pickdir))
      );
      root.querySelectorAll("[data-pickup]").forEach((el) =>
        el.addEventListener("click", () => this._pickerGo(el.dataset.pickup))
      );
      const take = root.querySelector("#pickerTake");
      if (take) take.addEventListener("click", () => this._pickerTake());
      const cancel = root.querySelector("#pickerCancel");
      if (cancel) cancel.addEventListener("click", () => this._pickerClose());
      const sel = root.querySelector("#curatorSelection");
      if (sel)
        sel.addEventListener("input", () => {
          this._curator.selection = sel.value;
        });
      const hv = root.querySelector("#curatorHvsc");
      if (hv)
        hv.addEventListener("input", () => {
          this._curator.hvsc = hv.value;
        });
      this._restoreScroll(false);
      return;
    }

    if (this._csdbView) {
      this.shadowRoot.innerHTML = this._csdbHtml();

      const root = this.shadowRoot;

      const back = root.querySelector("#csdbBack");

      if (back) back.addEventListener("click", () => this._csdbBack());

      root.querySelectorAll("[data-csdb-list]").forEach((el) =>

        el.addEventListener("click", () => this._csdbOpenList(el.dataset.csdbList))

      );

      root.querySelectorAll("[data-csdb-id]").forEach((el) =>

        el.addEventListener("click", () => this._csdbOpenRelease(Number(el.dataset.csdbId)))

      );

      root.querySelectorAll("[data-csdb-dl]").forEach((el) =>

        el.addEventListener("click", () => this._csdbInstall(Number(el.dataset.csdbDl)))

      );

      root.querySelectorAll("[data-csdb-start]").forEach((el) =>

        el.addEventListener("click", () => this._csdbStart(el.dataset.csdbStart))

      );

      const typePicker = root.querySelector("#csdbType");

      if (typePicker)

        typePicker.addEventListener("change", () => {

          this._csdbType = typePicker.value;

          this._render();

          const current = this._csdbList;

          if (

            this._csdbType &&

            current &&

            current.more &&

            this._csdbMatches().length < 25

          ) {

            this._csdbLoadPage((current.page || 1) + 1);

          }

        });

      const listBox = root.querySelector("#list");

      if (listBox && this._csdbList && this._csdbList.more)

        listBox.addEventListener("scroll", () => {

          const left = listBox.scrollHeight - listBox.scrollTop - listBox.clientHeight;

          if (left < 48) this._csdbMore();

        });

      this._restoreScroll(false);

      return;

    }



    if (this._similarView) {

      const found = this._similar || {};

      const tracks = found.tracks || [];

      const seedPath =

        found.seed && found.seed.path ? found.seed.path : String(found.seed || "");

      const seedName = seedPath.split("/").pop();

      const rows = tracks

        .map(

          (track) => `<div class="row file" data-simplay="${this._esc(track.path)}"

                data-simsong="${track.song || 1}">

            <span class="icon">♪</span>

            <span class="name">${this._esc(track.name)}${

              track.song > 1 ? ` · Tune ${track.song}` : ""

            }</span>

            <span class="score">${(track.score || 0).toFixed(3)}</span>

          </div>`

        )

        .join("");

      this.shadowRoot.innerHTML = `

        <style>

          :host { display:block; }

          ha-card { padding: 12px 14px 14px; }

          .head { display:flex; align-items:center; gap:8px; margin-bottom:8px; }

          .title { font-size:1.05rem; font-weight:600; flex:1; }

          .list { max-height: 320px; overflow-y:auto; }

          .row { display:flex; align-items:center; gap:8px; padding:6px 4px; border-radius:6px;

                 cursor:pointer; font-size:.92rem; }

          .row:hover { background: rgba(127,127,127,.12); }

          .row .name { flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }

          .score { font-size:.72rem; color: var(--secondary-text-color,#999); }

          .msg { font-size:.8rem; margin-top:6px; }

          .msg.err { color: var(--error-color,#f44336); }

          .msg.ok { color: var(--success-color,#4caf50); }

          .empty { font-size:.85rem; color: var(--secondary-text-color,#888); padding:10px 4px; }

          .bar { display:flex; gap:6px; margin-bottom:6px; }

          .bar button { font:inherit; font-size:.8rem; padding:4px 12px; border-radius:14px;

                        border:1px solid var(--divider-color,#444); background:transparent;

                        color: var(--primary-text-color,#eee); cursor:pointer; }

          .bar button.primary { background: var(--primary-color,#03a9f4);

                                border-color:transparent; color:#fff; }

          .bar button:disabled { opacity:.45; cursor:default; }

          .path { font-size:.78rem; color: var(--secondary-text-color,#999); margin-bottom:6px; }

        ${retroCss(this._config)}</style>

        <ha-card>

          <div class="head">

            <div class="title">Ähnlich wie ${this._esc(seedName || "…")}</div>

            <div class="bar">

              <button id="simBack">‹ Zurück</button>

            </div>

          </div>

          <div class="path">${tracks.length} Tunes aus der Bibliothek · SIDFlow</div>

          <div class="bar">

            <button class="primary" id="simStation" ${

              this._similarBusy || !tracks.length ? "disabled" : ""

            }>▶ Station starten</button>

          </div>

          <div class="list" id="list">

            ${

              this._similarBusy

                ? `<div class="empty">Suche ähnliche Tunes …</div>`

                : rows || `<div class="empty">Keine ähnlichen Tunes in der Bibliothek.</div>`

            }

          </div>

          ${this._flash ? `<div class="msg ok">${this._esc(this._flash)}</div>` : ""}

          ${this._error ? `<div class="msg err">${this._esc(this._error)}</div>` : ""}

        </ha-card>`;

      const root = this.shadowRoot;

      const back = root.querySelector("#simBack");

      if (back) back.addEventListener("click", () => this._similarClose());

      const station = root.querySelector("#simStation");

      if (station)

        station.addEventListener("click", () =>

          this._stationStart(seedPath, 0)

        );

      root.querySelectorAll("[data-simplay]").forEach((el) =>

        el.addEventListener("click", () => {

          const path = el.dataset.simplay;

          this._play(path.split("/").pop(), Number(el.dataset.simsong), "library", path);

        })

      );

      this._restoreScroll(false);

      return;

    }



    if (this._playlistView) {

      const list = this._playlist;

      const items = list ? list.items || [] : [];

      const rows = items

        .map(

          (item, index) => `<div class="row file"${

            this._plIsCurrent(item) ? ' data-plcur="1"' : ""

          }>

            <span class="icon">${this._plIsCurrent(item) ? "▶" : "♪"}</span>

            <span class="name" data-plplay="${index}" title="Diesen Tune jetzt spielen"

                  style="cursor:pointer">${this._esc(item.name)}${

              item.song > 1 ? ` · Tune ${item.song}` : ""

            }</span>

            <span class="len">${item.duration ? this._fmtLength(item.duration) : "–"}</span>

            <button class="tune" data-plrm="${index}" title="Aus der Playlist entfernen">✕</button>

          </div>`

        )

        .join("");

      const names = (this._playlists || [])

        .map(

          (item) => `<button class="plname" data-plopen="${this._esc(item.name)}">

            ${this._esc(item.name)} <span class="badge">${item.count}</span>

          </button>`

        )

        .join("");

      this.shadowRoot.innerHTML = `

        <style>

          :host { display:block; }

          ha-card { padding: 12px 14px 14px; }

          .head { display:flex; align-items:center; gap:8px; margin-bottom:8px; }

          .title { font-size:1.05rem; font-weight:600; flex:1; }

          .list { max-height: 300px; overflow-y:auto; }

          .row { display:flex; align-items:center; gap:8px; padding:6px 4px; border-radius:6px;

                 font-size:.92rem; }

          .row .name { flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }

          .row .len { font-size:.72rem; color: var(--secondary-text-color,#999);

                      font-variant-numeric: tabular-nums; }

          .row[data-plcur] { background: rgba(3,169,244,.14); }

          .row .tune { font:inherit; font-size:.78rem; padding:1px 8px; border-radius:10px;

                       border:1px solid var(--divider-color,#444); background:transparent;

                       color:var(--primary-text-color,#eee); cursor:pointer; }

          .badge { font-size:.7rem; padding:1px 6px; border-radius:8px;

                   background:rgba(127,127,127,.22); }

          .plname { font:inherit; font-size:.82rem; padding:4px 10px; border-radius:14px;

                    border:1px solid var(--divider-color,#444); background:transparent;

                    color: var(--primary-text-color,#eee); cursor:pointer; margin:0 4px 4px 0; }

          .hint { font-size:.78rem; color: var(--secondary-text-color,#999); margin:8px 0; }

          .actions { display:flex; gap:8px; margin-top:10px; flex-wrap:wrap; }

          .actions button { font:inherit; font-size:.95rem; padding:8px 16px; border-radius:16px;

                            border:1px solid var(--divider-color,#444); background:transparent;

                            color: var(--primary-text-color,#eee); cursor:pointer; }

          .actions button.primary { background: var(--primary-color,#03a9f4);

                                    border-color:transparent; color:#fff; }

          .actions button:disabled { opacity:.45; cursor:default; }

          .msg { font-size:.8rem; margin-top:6px; }

          .msg.err { color: var(--error-color,#f44336); }

        .actions input { font:inherit; font-size:.82rem; padding:5px 10px;
                         border-radius:14px; border:1px solid var(--divider-color,#444);
                         background:transparent; color: var(--primary-text-color,#eee); }
        .nowlist { border:1px solid var(--divider-color,#444); border-radius:10px;
                   padding:8px; margin-bottom:10px; }
        .nowlist .list { max-height:200px; position:relative; }
        ${retroCss(this._config)}</style>
        <ha-card>
          <div class="head">
            <div class="title">Playlists</div>

            <button class="tune" id="plBack">Zurück</button>

          </div>

          ${this._nowPlaylistHtml()}
          <div>${names || `<div class="hint">Noch keine Playlist. Tune spielen und „＋ Playlist“ drücken.</div>`}</div>

          ${

            list

              ? `<div class="path"><b>${this._esc(list.name)}</b> · ${items.length} Tune(s)</div>

                 <div class="list" id="list">${

                   rows || `<div class="hint">Diese Playlist ist leer.</div>`

                 }</div>

                 ${this._queueBar()}

                 <div class="actions">

                   <button class="primary" id="plPlay" ${

                     items.length && !this._playlistBusy ? "" : "disabled"

                   }>▶ Playlist abspielen</button>

                   <button id="plShuffle" ${items.length ? "" : "disabled"}>🔀</button>

                   <button id="plPrev" title="Vorheriger Tune" ${

                     this._queue && this._queue.index > 0 ? "" : "disabled"

                   }>⏮</button>

                   <button id="plNext" title="Nächster Tune" ${

                     this._queue && this._queue.index + 1 < (this._queue.count || 0)

                       ? ""

                       : "disabled"

                   }>⏭</button>

                   <button id="plFav" title="Laufenden Tune zu den Favoriten" ${

                     this._current && this._current.path ? "" : "disabled"

                   }>★ Favorit</button>

                   <button id="plDelete">Playlist löschen</button>

                 </div>`

              : `<div class="hint">Eine Playlist antippen, um sie zu sehen und abzuspielen.</div>`

          }

          ${this._error ? `<div class="msg err">${this._esc(this._error)}</div>` : ""}

        </ha-card>`;



      const root = this.shadowRoot;

      root.querySelector("#plBack").addEventListener("click", () => {

        this._playlistView = false;

        this._render();

      });

      const nowName = root.querySelector("#nowName");
      if (nowName)
        nowName.addEventListener("input", () => {
          this._nowName = nowName.value;
        });
      const nowSave = root.querySelector("#nowSave");
      if (nowSave) nowSave.addEventListener("click", () => this._saveNow());
      // Die laufende Playlist: der letzte Titel bleibt oben sichtbar, darunter
      // der laufende und die folgenden. Wer selbst scrollt, behält seine
      // Position, bis der Titel wechselt.
      const nowList = root.querySelector("#nowList");
      if (nowList) {
        const cur = nowList.querySelector("[data-plcur]");
        const idx = this._queue ? this._queue.index : -1;
        const changed = this._nowShownIndex !== idx || this._nowShownCount !== (this._queue.items || []).length;
        if (cur && changed) {
          const before = cur.previousElementSibling;
          nowList.scrollTop = Math.max(0, cur.offsetTop - (before ? before.offsetHeight : 0));
        } else if (this._nowScroll != null) {
          nowList.scrollTop = this._nowScroll;
        }
        this._nowShownIndex = idx;
        this._nowShownCount = (this._queue.items || []).length;
        this._nowScroll = nowList.scrollTop;
        nowList.addEventListener("scroll", () => {
          this._nowScroll = nowList.scrollTop;
        });
      }
      const nowPrev = root.querySelector("#nowPrev");
      if (nowPrev) nowPrev.addEventListener("click", () => this._queueAction("previous"));
      const nowNext = root.querySelector("#nowNext");
      if (nowNext) nowNext.addEventListener("click", () => this._queueAction("next"));
      root.querySelectorAll("[data-plopen]").forEach((el) =>

        el.addEventListener("click", () => this._openPlaylist(el.dataset.plopen))

      );

      root.querySelectorAll("[data-plrm]").forEach((el) =>

        el.addEventListener("click", () => this._playlistRemove(Number(el.dataset.plrm)))

      );

      root.querySelectorAll("[data-plplay]").forEach((el) =>

        el.addEventListener("click", () => {

          const item = items[Number(el.dataset.plplay)];

          if (item) {

            this._play(item.name, item.song || 1, item.source || "library", item.path);

          }

        })

      );

      const play = root.querySelector("#plPlay");

      if (play) play.addEventListener("click", () => this._playPlaylist(false));

      const shuffle = root.querySelector("#plShuffle");

      if (shuffle) shuffle.addEventListener("click", () => this._playPlaylist(true));

      // Die Leiste unter der Liste trägt dieselben Kennungen wie im

      // Bibliotheks-Reiter, also werden sie hier ebenfalls verdrahtet.

      [

        ["#qPrev", "previous"],

        ["#qNext", "next"],

        ["#qStop", "stop"],

        ["#qPause", "pause"],

        ["#qPlay", "resume"],

      ].forEach(([sel, action]) => {

        const el = root.querySelector(sel);

        if (el) el.addEventListener("click", () => this._queueAction(action));

      });

      const prev = root.querySelector("#plPrev");

      if (prev) prev.addEventListener("click", () => this._queueAction("previous"));

      const next = root.querySelector("#plNext");

      if (next) next.addEventListener("click", () => this._queueAction("next"));

      const fav = root.querySelector("#plFav");

      if (fav) fav.addEventListener("click", () => this._favorite());

      const del = root.querySelector("#plDelete");

      if (del) del.addEventListener("click", () => this._playlistDelete());

      this._restoreScroll(false);

      return;

    }



    if (this._import) {

      const imp = this._import;

      const rows = imp.entries

        .map(

          (entry) => `<div class="row dir" data-imp="${this._esc(entry.path)}">

            <span class="icon">📁</span><span class="name">${this._esc(entry.name)}</span>

          </div>`

        )

        .join("");

      const count =

        imp.sidCount === null || imp.sidCount === undefined

          ? ""

          : `<div class="hint">${imp.sidCount} SID-Datei(en) in diesem Ordner (Unterordner werden mit importiert)</div>`;

      this.shadowRoot.innerHTML = `

        <style>

          :host { display:block; }

          ha-card { padding: 12px 14px 14px; }

          .head { display:flex; align-items:center; gap:8px; margin-bottom:8px; }

          .title { font-size:1.05rem; font-weight:600; flex:1; }

          .path { font-size:.78rem; color: var(--secondary-text-color,#999); margin-bottom:6px;

                  display:flex; align-items:center; gap:8px; word-break:break-all; }

          .list { max-height: 300px; overflow-y:auto; }

          .row { display:flex; align-items:center; gap:8px; padding:6px 4px; border-radius:6px;

                 cursor:pointer; font-size:.92rem; }

          .row:hover { background: rgba(127,127,127,.12); }

          .row .name { flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }

          .hint { font-size:.78rem; color: var(--secondary-text-color,#999); margin:8px 0; }

          .actions { display:flex; gap:8px; margin-top:10px; }

          .actions button { font:inherit; font-size:.95rem; padding:8px 16px; border-radius:16px;

                            border:1px solid var(--divider-color,#444); background:transparent;

                            color: var(--primary-text-color,#eee); cursor:pointer; }

          .actions button.primary { background: var(--primary-color,#03a9f4);

                                    border-color:transparent; color:#fff; }

          .actions button:disabled { opacity:.45; cursor:default; }

          .msg { font-size:.8rem; margin-top:6px; }

          .msg.err { color: var(--error-color,#f44336); }

        ${retroCss(this._config)}</style>

        <ha-card>

          <div class="head"><div class="title">SIDs importieren</div></div>

          <div class="path">

            ${imp.parent !== null ? `<button class="up">↑</button>` : ""}

            <span>${this._esc(imp.path || "Ordner auf dem Home-Assistant-Rechner")}</span>

          </div>

          <div class="list" id="list">${rows || `<div class="hint">Keine Unterordner.</div>`}</div>

          ${count}

          <div class="actions">

            <button class="primary" id="impRun" ${imp.path && !imp.busy ? "" : "disabled"}>

              ${imp.busy ? "…" : "Diesen Ordner importieren"}

            </button>

            <button id="impCancel">Abbrechen</button>

          </div>

          ${this._error ? `<div class="msg err">${this._esc(this._error)}</div>` : ""}

        </ha-card>`;



      const root = this.shadowRoot;

      root.querySelectorAll("[data-imp]").forEach((el) =>

        el.addEventListener("click", () => this._importGo(el.dataset.imp))

      );

      const up = root.querySelector(".up");

      if (up) up.addEventListener("click", () => this._importGo(imp.parent || ""));

      root.querySelector("#impRun").addEventListener("click", () => this._importRun());

      root.querySelector("#impCancel").addEventListener("click", () => this._importClose());

      this._restoreScroll(false);

      return;

    }



    const crumb = (view.path || "…").split("/").filter(Boolean).join(" / ");

    const current = cur.name

      ? `<div class="now">

           ${

             cur.source !== "device" && view.source !== "favorites"

               ? `<button id="fav" title="Zur aktuellen Datei in die Favoriten">★ Favorit</button>`

               : ""

           }

           ${

             view.source === "favorites" && cur.source === "favorites"

               ? `<button id="unfav" title="Aus den Favoriten entfernen">✕ Entfernen</button>`

               : ""

           }

           ${

             cur.source !== "device"

               ? `<button id="topl" title="Diesen Tune in eine Playlist legen">＋ Playlist</button>`

               : ""

           }

           <span class="nowText">▶ ${this._esc(cur.name)}${

             cur.song && cur.songs ? ` · Tune ${cur.song}/${cur.songs}` : ""

           }${cur.song_length ? ` · ${this._fmtLength(cur.song_length)}` : ""}${

             cur.kind && cur.kind !== "sid" ? ` · ${this._esc(cur.kind.toUpperCase())}` : ""

           }</span>

         </div>`

      : "";



    /* Songlängen und SIDFlow stehen auf der Einstellungsseite, nicht hier. */



    this.shadowRoot.innerHTML = `

      <style>

        :host { display:block; }

        ha-card { padding: 12px 14px 14px; }

        .head { display:flex; align-items:center; gap:8px; margin-bottom:8px; }

        .title { font-size:1.05rem; font-weight:600; flex:1; }

        .tabs { display:flex; gap:4px; }

        #device { flex:1; min-width:0; font:inherit; font-weight:600; padding:5px 8px;

          color:var(--primary-text-color); background:var(--card-background-color,#222);

          border:1px solid var(--divider-color,#555); border-radius:8px; }

        .tabs button, #fav, #unfav {

          font:inherit; font-size:.8rem; padding:4px 10px; border-radius:14px;

          border:1px solid var(--divider-color,#444); background:transparent;

          color: var(--primary-text-color,#eee); cursor:pointer;

        }

        .tabs button.on { background: var(--primary-color,#03a9f4); border-color:transparent; color:#fff; }

        .path { font-size:.78rem; color: var(--secondary-text-color,#999); margin-bottom:6px;

                display:flex; align-items:center; gap:8px; }

        .path .up { cursor:pointer; border:none; background:transparent; color:inherit; font:inherit; }

        .list { max-height: 340px; overflow-y:auto; }

        .row { display:flex; align-items:center; gap:8px; padding:6px 4px; border-radius:6px;

               cursor:pointer; font-size:.92rem; }

        .row:hover { background: rgba(127,127,127,.12); }

        .row.dir .icon { color:#ffb300; }

        .row .name { flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }

        .badge { font-size:.7rem; padding:1px 6px; border-radius:8px;

                 background:rgba(127,127,127,.22); }

        .len { font-size:.75rem; color: var(--secondary-text-color,#999); }

        .row.busy { opacity:.5; }

        .row.file.current { background: rgba(76,175,80,.16); }

        .row.file.current .icon { color: var(--success-color,#4caf50); }

        .tunes { display:flex; flex-wrap:wrap; gap:4px; padding:2px 4px 8px 26px; }

        .tunes .tune { font:inherit; font-size:.78rem; padding:3px 8px; border-radius:12px;

                       border:1px solid var(--divider-color,#444); background:transparent;

                       color:var(--primary-text-color,#eee); cursor:pointer; }

        .tunes .tune span { opacity:.6; margin-left:4px; }

        .tunes .tune .mark { opacity:1; margin-left:0; }

        /* Haupttune des SID: blau vorbelegt. */

        .tunes .tune.main { border-color: var(--primary-color,#03a9f4); color:#fff;

                            background: color-mix(in srgb, var(--primary-color,#03a9f4) 45%, transparent); }

        /* Was gerade läuft: grün. */

        .tunes .tune.playing { border-color: var(--success-color,#4caf50); color:#fff;

                               background: color-mix(in srgb, var(--success-color,#4caf50) 60%, transparent); }

        .now { display:flex; align-items:center; gap:10px; margin-top:10px;

               padding-top:8px; border-top:1px solid var(--divider-color,#333);

               font-size:.82rem; color: var(--secondary-text-color,#bbb); }

        .nowText { flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }

        .msg { font-size:.8rem; margin-top:6px; }

        .msg.err { color: var(--error-color,#f44336); }

        .msg.ok { color: var(--success-color,#4caf50); }

        .empty { font-size:.85rem; color: var(--secondary-text-color,#888); padding:10px 4px; }

        .hvsc { display:flex; align-items:center; gap:8px; flex-wrap:wrap; margin-top:8px;

                padding-top:8px; border-top:1px solid var(--divider-color,#333);

                font-size:.76rem; color: var(--secondary-text-color,#999); }

        .hvsc .grow { flex:1; }

        .hvsc button { font:inherit; font-size:.76rem; padding:3px 10px; border-radius:12px;

                       border:1px solid var(--divider-color,#444); background:transparent;

                       color: var(--primary-text-color,#eee); cursor:pointer; }

        .hvsc button.primary { background: var(--primary-color,#03a9f4);

                               border-color:transparent; color:#fff; }

        .hvsc button:disabled { opacity:.45; cursor:default; }

        .hvsc .warn { color:#ffb300; }

        #playFolder { font:inherit; font-size:.8rem; padding:4px 12px; border-radius:14px;

                      border:1px solid var(--divider-color,#444); background:transparent;

                      color: var(--primary-text-color,#eee); cursor:pointer; }

        #playFolder.primary { background: var(--primary-color,#03a9f4);

                              border-color:transparent; color:#fff; }

        #playFolder:disabled, #playShuffle:disabled { opacity:.45; cursor:default; }

        #playShuffle { font:inherit; font-size:.8rem; padding:4px 10px; border-radius:14px;
                       white-space:nowrap;

                       border:1px solid var(--divider-color,#444); background:transparent;

                       color: var(--primary-text-color,#eee); cursor:pointer; }

        .queue { display:flex; align-items:center; gap:8px; margin-top:10px; padding:8px 10px;

                 border-radius:10px; background:rgba(127,127,127,.12); font-size:.78rem; }

        .queue .qtext { flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }

        .queue .qbtns { display:flex; gap:4px; }

        .queue button { font:inherit; font-size:.98rem; padding:5px 12px; min-width:2.3em;
                        border-radius:12px;

                        border:1px solid var(--divider-color,#444); background:transparent;

                        color: var(--primary-text-color,#eee); cursor:pointer; }

        .queue button:disabled { opacity:.35; cursor:default; }

        .row .sim { font:inherit; font-size:.8rem; padding:0 7px; border-radius:10px;

                    border:1px solid var(--divider-color,#444); background:transparent;

                    color: var(--primary-text-color,#eee); cursor:pointer; }

        .row .sim:hover { border-color: var(--primary-color,#03a9f4); }

        .row .act { font:inherit; font-size:.8rem; padding:0 6px; border-radius:10px;

                    border:1px solid var(--divider-color,#444); background:transparent;

                    color: var(--primary-text-color,#eee); cursor:pointer; }

        .row .act:hover { border-color: var(--primary-color,#03a9f4); }
        .fkeys { display:flex; gap:6px; flex-wrap:wrap; margin-top:10px; }
        .fkeys button { font:inherit; font-size:.85rem; min-width:2.6em; padding:5px 0;
                        border-radius:8px; border:1px solid var(--divider-color,#444);
                        background:transparent; color: var(--primary-text-color,#eee);
                        cursor:pointer; }
        .fkeys button:hover { border-color: var(--primary-color,#03a9f4); }
        .fkeys button:disabled { opacity:.4; cursor:default; }

        .similar { font-size:.82rem; }

        .similar .score { font-size:.72rem; color: var(--secondary-text-color,#999); }

      ${retroCss(this._config)}</style>

      <ha-card>

        <div class="head">

          ${

            this._showPicker()

              ? this._devicePicker()

              : `<div class="title">${this._esc(this._config.title)}</div>`

          }

          <div class="tabs">

            <button data-src="library" class="${view.source !== "favorites" ? "on" : ""}"

                    title="Bibliothek: config/ultimatecontrol/DATA">DATA</button>

            <button data-src="favorites" class="${view.source === "favorites" ? "on" : ""}">★ Favoriten</button>

            <button data-playlists="1" title="Playlists ansehen">Playlists${

              this._playlists && this._playlists.length ? ` (${this._playlists.length})` : ""

            }</button>

            <button data-csdb="1" class="${this._csdbView ? "on" : ""}"

                    title="Demos von CSDb (csdb.dk)">CSDb</button>

            <button data-settings="1" class="${this._settingsView ? "on" : ""}"
                    title="Einstellungen: Songlängen, SIDFlow, Curator">⚙</button>
            <button data-import="1" title="SID-Ordner vom Home-Assistant-Rechner importieren">＋</button>

          </div>

        </div>

        <div class="path">

          ${view.path ? `<button class="up" title="Eine Ordnerebene höher">↰</button>` : ""}<span class="crumb">${this._esc(crumb)}</span>

        </div>

        <div class="path">

          <button id="playFolder" class="primary" ${

            this._folderBusy ? "disabled" : ""

          } title="Alle SIDs dieses Ordners nacheinander spielen">▶ Ordner abspielen</button>

          <button id="playShuffle" ${this._folderBusy ? "disabled" : ""}
                  title="Alle SIDs dieses Ordners in zufälliger Reihenfolge spielen">🔀 Ordner zufällig abspielen</button>

          <button id="machineReset" ${this._resetting ? "disabled" : ""}

                  title="C64 zurücksetzen – die eingelegte Diskette bleibt im Laufwerk">⟲ Reset</button>

        </div>

        <div class="list" id="list">

          ${rows || `<div class="empty">Keine SID-Dateien hier.</div>`}

        </div>

        ${this._queueBar()}

        ${current}

        ${this._flash ? `<div class="msg ok">${this._esc(this._flash)}</div>` : ""}

        ${this._error ? `<div class="msg err">${this._esc(this._error)}</div>` : ""}

        ${this._footerKeys()}
      </ha-card>`;



    const root = this.shadowRoot;

    const devSel = root.querySelector("#device");

    if (devSel) devSel.addEventListener("change", () => this._switchDevice(devSel.value));

    root.querySelectorAll("[data-src]").forEach((el) =>

      el.addEventListener("click", () => this._switch(el.dataset.src))

    );

    root.querySelectorAll("[data-dir]").forEach((el) =>

      el.addEventListener("click", () => this._open({ name: el.dataset.dir, is_dir: true }))

    );

    root.querySelectorAll(".row.file").forEach((el) => {

      const name = el.dataset.play;

      const entry = this._entries.find((item) => item.name === name);

      el.addEventListener("click", (event) => {

        if (event.target.closest(".tune")) return;

        if (event.target.closest(".sim")) return;

        if (event.target.closest(".act")) return;

        if (this._playing) return;

        this._open(entry);

      });

    });

    root.querySelectorAll(".tune").forEach((el) =>

      el.addEventListener("click", (event) => {

        event.stopPropagation();

        this._play(el.dataset.name, Number(el.dataset.song));

      })

    );

    const up = root.querySelector(".up");

    if (up) up.addEventListener("click", () => this._up());

    const fav = root.querySelector("#fav");

    if (fav) fav.addEventListener("click", () => this._favorite());

    const hvscGet = root.querySelector("#hvscGet");

    if (hvscGet) hvscGet.addEventListener("click", () => this._hvscDownload());

    const sidflowGet = root.querySelector("#sidflowGet");

    if (sidflowGet)

      sidflowGet.addEventListener("click", () => this._sidflowDownload());

    const resetBtn = root.querySelector("#machineReset");

    if (resetBtn) resetBtn.addEventListener("click", () => this._machineReset());

    root.querySelectorAll("[data-mount]").forEach((el) =>

      el.addEventListener("click", (event) => {

        event.stopPropagation();

        const entry = this._entries.find((item) => item.name === el.dataset.mount);

        if (entry) this._startImage(entry, "none");

      })

    );

    root.querySelectorAll("[data-load]").forEach((el) =>

      el.addEventListener("click", (event) => {

        event.stopPropagation();

        const entry = this._entries.find((item) => item.name === el.dataset.load);

        if (entry) this._startImage(entry, "keyboard");

      })

    );

    root.querySelectorAll("[data-sim]").forEach((el) =>

      el.addEventListener("click", (event) => {

        event.stopPropagation();

        this._similarOpen(el.dataset.sim);

      })

    );

    const hvscCheck = root.querySelector("#hvscCheck");

    if (hvscCheck) hvscCheck.addEventListener("click", () => this._hvscStatus(true));

    const unfav = root.querySelector("#unfav");

    if (unfav) unfav.addEventListener("click", () => this._unfavorite());

    // Position halten: nach einem Klick auf einen Tune nicht nach oben springen.

    this._restoreScroll(false);

    const csdbTab = root.querySelector("[data-csdb]");

    if (csdbTab)

      csdbTab.addEventListener("click", () => {

        this._csdbView = true;

        this._csdbList = null;

        this._csdbRelease = null;

        this._csdbLoad();

      });

    root.querySelectorAll("[data-fkey]").forEach((el) =>
      el.addEventListener("click", () => this._functionKey(Number(el.dataset.fkey)))
    );
    const setTab = root.querySelector("[data-settings]");
    if (setTab) setTab.addEventListener("click", () => this._settingsOpen());
    const imp = root.querySelector("[data-import]");

    if (imp) imp.addEventListener("click", () => this._openImport());

    const topl = root.querySelector("#topl");

    if (topl) topl.addEventListener("click", () => this._addToPlaylist());

    const plTab = root.querySelector("[data-playlists]");

    if (plTab)

      plTab.addEventListener("click", () => {

        this._playlistView = true;

        this._playlist = null;

        this._playlistsLoad();

        this._render();

      });

    const playFolder = root.querySelector("#playFolder");

    if (playFolder) playFolder.addEventListener("click", () => this._playFolder(false));

    const playShuffle = root.querySelector("#playShuffle");

    if (playShuffle) playShuffle.addEventListener("click", () => this._playFolder(true));

    const qPrev = root.querySelector("#qPrev");

    if (qPrev) qPrev.addEventListener("click", () => this._queueAction("previous"));

    const qNext = root.querySelector("#qNext");

    if (qNext) qNext.addEventListener("click", () => this._queueAction("next"));

    this._mpBind(root);

    const qStop = root.querySelector("#qStop");

    if (qStop) qStop.addEventListener("click", () => this._queueAction("stop"));

    const qPause = root.querySelector("#qPause");

    if (qPause) qPause.addEventListener("click", () => this._queueAction("pause"));

    const qPlay = root.querySelector("#qPlay");

    if (qPlay) qPlay.addEventListener("click", () => this._queueAction("resume"));

  }



  /* Zeilen ohne Neuaufbau markieren: "lädt gerade" und "läuft gerade".

     Ein neues innerHTML würde die Scrollposition der Liste zurücksetzen. */

  _keyOf(name) {

    return this._view.path ? `${this._view.path}/${name}` : name;

  }



  _markRows() {

    const root = this.shadowRoot;

    if (!root) return;

    const cur = this._current || {};

    root.querySelectorAll(".row.file").forEach((el) => {

      const key = this._keyOf(el.dataset.play);

      el.classList.toggle("busy", this._playing === key);

      el.classList.toggle(

        "current",

        cur.source === this._view.source && cur.path === key

      );

    });

  }





  /* ---------------------------------------------------------------- CSDb */



  async _csdbLoad(refresh) {

    this._csdbBusy = true;

    this._render();

    try {

      this._csdb = await this._ws("csdb_front", { refresh: !!refresh });

      this._error = null;

    } catch (err) {

      this._error = err.message || String(err);

    }

    this._csdbBusy = false;

    this._render();

  }



  async _csdbOpenList(list) {

    this._csdbType = "";

    this._csdbList = { list, entries: [], page: 0, more: true };

    this._error = null;

    // _csdbLoadPage setzt _csdbBusy selbst; vorher gesetzt stieg es sofort aus

    // und die Liste blieb beim Ladehinweis stehen.

    await this._csdbLoadPage(1);

  }



  /* Eine Seite holen und an die Liste hängen. Latest Releases geht über

     Seiten, Top Demos kommt in einem Stück. */

  async _csdbLoadPage(page) {

    const list = this._csdbList;

    if (!list || this._csdbBusy) return;

    this._csdbBusy = true;

    this._render();

    try {

      const result = await this._ws("csdb_list", { list: list.list, page });

      const known = new Set((list.entries || []).map((entry) => entry.id));

      const fresh = (result.entries || []).filter((entry) => !known.has(entry.id));

      list.entries = (list.entries || []).concat(fresh);

      list.page = page;

      list.more = !!result.more && fresh.length > 0;

      this._error = null;

    } catch (err) {

      this._error = err.message || String(err);

      list.more = false;

    }

    this._csdbBusy = false;

    this._render();

    // Ein Filter, der auf dieser Seite nichts findet, soll trotzdem Treffer

    // zeigen: weiterblättern, bis genug da sind oder die Liste zu Ende ist.

    if (this._csdbType && list.more && this._csdbMatches().length < 25) {

      await this._csdbLoadPage((list.page || 1) + 1);

    }

  }



  /* Die Einträge, die zum gewählten Typ passen. */

  _csdbMatches() {

    const list = this._csdbList;

    const all = (list && list.entries) || [];

    if (!this._csdbType) return all;

    return all.filter((entry) => entry.type === this._csdbType);

  }



  /* Beim Scrollen ans Ende die nächste Seite holen. */

  _csdbMore() {

    const list = this._csdbList;

    if (!list || !list.more || this._csdbBusy) return;

    this._csdbLoadPage((list.page || 1) + 1);

  }



  /* Zwei Klicks kurz hintereinander: die Antwort des ersten darf die des

     zweiten nicht überschreiben, sonst steht die falsche Demo auf der Karte.

     Deshalb zählt jede Anfrage mit, und nur die jüngste darf schreiben. */

  async _csdbOpenRelease(id) {

    const seq = (this._csdbSeq = (this._csdbSeq || 0) + 1);

    this._csdbBusy = true;

    this._csdbRelease = { id, loading: true };

    this._render();

    let release = null;

    let error = null;

    try {

      // Nicht "id": das Websocket setzt message.id selbst und überschreibt es.

      release = await this._ws("csdb_release", { release: id });

    } catch (err) {

      error = err.message || String(err);

    }

    if (seq !== this._csdbSeq) return;

    this._csdbRelease = release;

    this._error = error;

    this._csdbBusy = false;

    this._render();

  }



  _csdbBack() {

    if (this._csdbRelease) {

      this._csdbRelease = null;

    } else if (this._csdbList) {

      this._csdbList = null;

    } else {

      this._csdbView = false;

    }

    this._render();

  }



  async _csdbInstall(index) {

    if (!this._csdbRelease || this._csdbBusy) return;

    this._csdbBusy = true;

    this._error = null;

    this._render();

    try {

      const result = await this._ws("csdb_install", {

        release: this._csdbRelease.id,

        download: index,

        overwrite: true,

      });

      this._flash =

        result.kind === "file"

          ? `${result.archive} nach ${result.folder} geladen`

          : result.images.length

            ? `${result.images.length} Datei(en) aus ${result.archive} nach ${result.folder} entpackt`

            : `${result.archive} entpackt, aber keine Diskette, kein Programm und kein SID darin`;

      this._csdbRelease = { ...this._csdbRelease, images: result.images, folder: result.folder };

    } catch (err) {

      this._error = err.message || String(err);

    }

    this._csdbBusy = false;

    this._render();

  }



  _csdbStart(path) {

    const name = String(path).split("/").pop();

    this._startImage({ name, kind: String(name).split(".").pop().toLowerCase(), path });

  }



  _csdbRow(entry, list) {

    const bits = [];

    if (entry.type) bits.push(this._esc(entry.type));

    if (entry.group) bits.push(this._esc(entry.group));

    if (entry.date) bits.push(this._esc(entry.date));

    if (entry.rating) bits.push(`★ ${this._esc(entry.rating)}`);

    return `<div class="row file" data-csdb-id="${entry.id}">

      <span class="icon">${list === "top_demos" ? "🏆" : "📄"}</span>

      <span class="name">${this._esc(entry.name)}</span>

      <span class="len">${bits.join(" · ")}</span>

    </div>`;

  }



  /* Die Typen für das Dropdown: die bekannten von CSDb plus alles, was in

     den geladenen Einträgen vorkommt. */

  _csdbTypes() {

    const list = this._csdbList;

    const seen = new Set(CSDB_TYPES);

    ((list && list.entries) || []).forEach((entry) => {

      if (entry.type) seen.add(entry.type);

    });

    return [...seen].sort((a, b) => a.localeCompare(b));

  }



  _csdbHtml() {

    const rel = this._csdbRelease;

    if (rel) return this._csdbReleaseHtml(rel);

    if (this._csdbList) {

      const all = this._csdbList.entries || [];

      const filtered = this._csdbMatches();

      const title = this._csdbList.list === "top_demos" ? "Top Demos" : "Latest Releases";

      const rows = filtered

        .map((entry) => this._csdbRow(entry, this._csdbList.list))

        .join("");

      const types = this._csdbTypes();

      const picker =

        this._csdbList.list === "latest"

          ? `<div class="csdbHead">

               <select id="csdbType" title="Nach Typ filtern">

                 <option value="">Alle Typen</option>

                 ${types

                   .map(

                     (type) =>

                       `<option value="${this._esc(type)}"${

                         type === this._csdbType ? " selected" : ""

                       }>${this._esc(type)}</option>`

                   )

                   .join("")}

               </select>

               <span class="count">${filtered.length} von ${all.length}</span>

             </div>`

          : "";

      const more =

        this._csdbList.list === "latest"

          ? `<div class="more">${

              this._csdbBusy

                ? "Lade weitere …"

                : this._csdbList.more

                  ? "Weiter scrollen lädt mehr"

                  : "Ende der Liste"

            }</div>`

          : "";

      return this._csdbShell(

        title,

        `${picker}<div class="list" id="list">${

          rows || `<div class="empty">${this._csdbBusy ? "Lade …" : "Keine Einträge."}</div>`

        }</div>${more}`

      );

    }

    const front = this._csdb || { latest: [], top_demos: [] };

    const table = (title, list, entries) => `

      <div class="csdbHead">

        <button class="csdbTitle" data-csdb-list="${list}" title="Ganze Liste zeigen">

          ${title} ›

        </button>

      </div>

      <div class="list" id="list">${

        entries.length

          ? entries.slice(0, 5).map((entry) => this._csdbRow(entry, list)).join("")

          : `<div class="empty">${this._csdbBusy ? "Lade …" : "Nichts geladen."}</div>`

      }</div>`;

    return this._csdbShell(

      "CSDb",

      `${table("Latest Releases", "latest", front.latest || [])}

       ${table("Top Demos", "top_demos", front.top_demos || [])}

       <div class="hint">Daten von <a href="https://csdb.dk" target="_blank" rel="noreferrer">csdb.dk</a></div>`

    );

  }



  _csdbShell(title, body) {

    return `

      <style>

        :host { display:block; }

        ha-card { padding: 12px 14px 14px; }

        .head { display:flex; align-items:center; gap:8px; margin-bottom:8px; }

        .title { font-size:1.05rem; font-weight:600; flex:1; }

        .back { font:inherit; font-size:.8rem; padding:4px 12px; border-radius:14px;

                border:1px solid var(--divider-color,#444); background:transparent;

                color: var(--primary-text-color,#eee); cursor:pointer; }

        .csdbHead { display:flex; align-items:center; gap:8px; margin:10px 0 2px; }

        #csdbType { font:inherit; font-size:.8rem; padding:4px 8px; border-radius:10px;

                    color: var(--primary-text-color,#eee);

                    background: var(--card-background-color,#222);

                    border:1px solid var(--divider-color,#444); max-width:100%; }

        .more { font-size:.72rem; color: var(--secondary-text-color,#888); padding:6px 4px; }

        .csdbHead .count { font-size:.72rem; color: var(--secondary-text-color,#888); }

        .csdbTitle { font:inherit; font-size:.85rem; font-weight:600; padding:0;

                     border:0; background:transparent; color: var(--primary-color,#03a9f4);

                     cursor:pointer; }

        .list { max-height: 300px; overflow-y:auto; }

        .row { display:flex; align-items:center; gap:8px; padding:6px 4px; border-radius:6px;

               cursor:pointer; font-size:.9rem; }

        .row:hover { background: rgba(127,127,127,.12); }

        .row .name { flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }

        .len { font-size:.72rem; color: var(--secondary-text-color,#999); }

        .empty, .hint { font-size:.8rem; color: var(--secondary-text-color,#888); padding:8px 4px; }

        .hint a { color: var(--primary-color,#03a9f4); }

        .msg { font-size:.8rem; margin-top:6px; }

        .msg.err { color: var(--error-color,#f44336); }

        .msg.ok { color: var(--success-color,#4caf50); }

        .meta { font-size:.82rem; color: var(--secondary-text-color,#bbb); margin:2px 0 8px; }

        .shot { max-width:100%; border-radius:8px; margin:6px 0; display:block; }

        .actions { display:flex; gap:8px; flex-wrap:wrap; margin-top:10px; }

        .actions button { font:inherit; font-size:.82rem; padding:5px 12px; border-radius:14px;

                          border:1px solid var(--divider-color,#444); background:transparent;

                          color: var(--primary-text-color,#eee); cursor:pointer; }

        .actions button.primary { background: var(--primary-color,#03a9f4);

                                  border-color:transparent; color:#fff; }

        .actions button:disabled { opacity:.45; cursor:default; }

        .credits { display:flex; flex-wrap:wrap; gap:4px; margin-top:8px; }

        .credits .credit { font-size:.75rem; padding:2px 8px; border-radius:10px;

                           background:rgba(127,127,127,.18); }

        .comment { font-size:.78rem; margin-top:6px; padding:6px 8px; border-radius:8px;

                   background:rgba(127,127,127,.1); }

        .comment b { font-weight:600; }

      ${retroCss(this._config)}</style>

      <ha-card>

        <div class="head">

          <div class="title">${this._esc(title)}</div>

          <button class="back" id="csdbBack">‹ Zurück</button>

        </div>

        ${body}

        ${this._flash ? `<div class="msg ok">${this._esc(this._flash)}</div>` : ""}

        ${this._error ? `<div class="msg err">${this._esc(this._error)}</div>` : ""}

      </ha-card>`;

  }



  _csdbReleaseHtml(rel) {

    if (rel.loading) return this._csdbShell("Demo", `<div class="empty">Lade …</div>`);

    const meta = [];

    if (rel.type) meta.push(this._esc(rel.type));

    if (rel.date) meta.push(this._esc(rel.date));

    if (rel.groups && rel.groups.length) meta.push(this._esc(rel.groups.join(", ")));

    if (rel.event) meta.push(this._esc(rel.event) + (rel.place ? ` · Platz ${rel.place}` : ""));

    else if (rel.place) meta.push(`Platz ${rel.place}`);

    if (rel.rating) meta.push(`★ ${this._esc(rel.rating)}`);

    const credits = (rel.credits || [])

      .map(

        (credit) =>

          `<span class="credit">${this._esc(credit.role)}: ${this._esc(credit.handle)}</span>`

      )

      .join("");

    const downloads = (rel.downloads || [])

      .map(

        (item, index) =>

          `<button data-csdb-dl="${index}" ${this._csdbBusy ? "disabled" : ""}

             title="${this._esc(item.url)}">⤓ ${this._esc(item.name)} (${item.downloads})</button>`

      )

      .join("");

    const images = (rel.images || [])

      .map(

        (path) =>

          `<button data-csdb-start="${this._esc(path)}" title="Auf dem C64 starten">

             ▶ ${this._esc(String(path).split("/").pop())}</button>`

      )

      .join("");

    const comments = (rel.comments || [])

      .slice(0, 5)

      .map(

        (comment) =>

          `<div class="comment"><b>${this._esc(comment.user || "?")}</b>

             <span class="len">${this._esc(comment.date || "")}</span><br>

             ${this._esc(comment.text)}</div>`

      )

      .join("");

    const shot = rel.screenshot

      ? `<img class="shot" src="${this._esc(rel.screenshot)}" alt="">`

      : "";

    return this._csdbShell(

      rel.name,

      `<div class="meta">${meta.join(" · ")}</div>

       ${shot}

       ${credits ? `<div class="credits">${credits}</div>` : ""}

       ${

         downloads || images

           ? `<div class="actions">${images}${downloads}</div>`

           : `<div class="hint">Kein Download hinterlegt.</div>`

       }

       ${comments}

       <div class="hint"><a href="${this._esc(rel.url)}" target="_blank" rel="noreferrer">

         Auf csdb.dk öffnen</a></div>`

    );

  }



  /* Scrollposition sichern - ein neues innerHTML setzt sie sonst auf 0, und

     die Ansicht springt nach jedem Klick nach oben. Gesichert wird die Liste

     und die Seite, denn die Karte wird bei jedem Klick neu aufgebaut. */

  _rememberScroll() {

    const list = this.shadowRoot && this.shadowRoot.querySelector("#list");

    if (list) this._scroll = list.scrollTop;

    this._pageScroll = window.scrollY || 0;

  }



  /* Nach dem Neuaufbau: alte Position wiederherstellen. Der aufgeklappte Tune

     und der laufende Tune bleiben dabei im Blick. */

  _restoreScroll(keepTune) {

    const list = this.shadowRoot && this.shadowRoot.querySelector("#list");

    const page = this._pageScroll || 0;

    if (!list) {

      window.scrollTo(0, page);

      return;

    }

    list.scrollTop = this._scroll || 0;

    // Der Tune, dessen Untertunes offen sind, und der laufende Tune sollen

    // sichtbar bleiben - sonst bleibt die Liste einfach stehen.

    const open = this._openTunes

      ? list.querySelector(`.row.file[data-play="${CSS.escape(this._openTunes.split("/").pop())}"]`)

      : null;

    const focus = keepTune ? list.querySelector(".row.file.current") : null;

    const kept = this._keep

      ? list.querySelector(

          `.row.file[data-play="${CSS.escape(String(this._keep).split("/").pop())}"]`

        )

      : null;

    const target = focus || kept || open;

    if (target) target.scrollIntoView({ block: "nearest" });

    // scrollIntoView kann auch die Seite mitscrollen: Position zurückholen.

    window.scrollTo(0, page);

  }



  _esc(value) {

    return String(value ?? "").replace(/[&<>"']/g, (ch) => ({

      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",

    }[ch]));

  }

}



customElements.define("ultimatecontrol-panel", UltimateControlPanel);

window.customCards = window.customCards || [];

window.customCards.push({

  type: "ultimatecontrol-panel",

  name: "UltimateControl Simple View",

  description: "HVSC durchsuchen, Tune wählen, auf dem C64 abspielen, Favoriten verwalten.",

});

