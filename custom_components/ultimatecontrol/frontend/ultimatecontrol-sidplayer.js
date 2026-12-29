/**
 * UltimateControl SID Player – spielt die SID-Bibliothek im Browser.
 *
 * Die Integration liefert diese Datei unter
 *   /ultimatecontrol_panel/ultimatecontrol-sidplayer.js
 * aus (Ressource wird automatisch eingetragen).
 *
 * type: custom:ultimatecontrol-sidplayer
 * entry_id: <ID des virtuellen Players>   (optional; sonst der erste)
 * title: <Überschrift>                    (optional)
 *
 * Der Ton entsteht im Browser: ultimatecontrol-sidengine.js (6510 + SID,
 * abgeleitet von jsSID von Hermit) rendert die Samples, die Karte spielt sie
 * über Web Audio. Home Assistant liefert nur die Dateien (Befehl sid_data).
 * Das Aussehen ist eine eigene Gestaltung in der Art von ngSid
 * (dunkles Blau, Cyan/Pink), es stammt nicht von dessen Code oder Bildern.
 */

const SILENT_WAV = "data:audio/wav;base64,UklGRkQDAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YSADAACAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgA==";
const DOMAIN = "ultimatecontrol";
const ENGINE_URL = new URL("ultimatecontrol-sidengine.js", import.meta.url).href;
const KEY = "ultimatecontrol_sidplayer_state";
const DEFAULT_LENGTH = 180;

const CSS = `
:host { display:block; }
* { box-sizing:border-box; }
ha-card { background:#090b14; color:#ebf0ff; overflow:hidden; font-family:Inter,ui-sans-serif,system-ui,sans-serif; }
.hd { display:flex; align-items:center; gap:10px; padding:10px 16px; border-bottom:1px solid #384569; background:rgba(21,26,43,.8); }
.hd b { font-size:1.05rem; } .hd b span { color:#3de0ff; }
.hd .st { margin-left:auto; color:#8594bd; font-size:.8rem; }
.grad { background:linear-gradient(100deg,#3de0ff,#ff5ccc); -webkit-background-clip:text; background-clip:text; color:transparent; }
.body { display:grid; grid-template-columns:minmax(0,1.1fr) minmax(0,1fr); gap:12px; padding:12px; }
@media (max-width:760px) { .body { grid-template-columns:minmax(0,1fr); } }
.box { background:#151a2b; border:1px solid #384569; border-radius:12px; padding:12px; min-width:0; }
.np { background:radial-gradient(500px 220px at 20% 0%,rgba(61,224,255,.16),transparent),radial-gradient(500px 220px at 90% 100%,rgba(255,92,204,.16),#151a2b); }
.title { font-size:1.25rem; font-weight:700; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; min-height:1.5em; }
.sub { color:#8594bd; font-size:.85rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; min-height:1.3em; }
.time { display:flex; align-items:center; gap:8px; margin:10px 0 4px; font-variant-numeric:tabular-nums; font-size:.85rem; color:#8594bd; }
.bar { flex:1; height:6px; border-radius:3px; background:#0d1120; border:1px solid #384569; overflow:hidden; cursor:pointer; }
.bar i { display:block; height:100%; width:0; background:linear-gradient(100deg,#3de0ff,#ff5ccc); }
canvas { width:100%; display:block; border-radius:8px; background:#05070f; border:1px solid #384569; }
.voices { display:grid; grid-template-columns:repeat(3,1fr); gap:8px; margin-top:10px; }
.voice { background:#0d1120; border:1px solid #384569; border-radius:8px; padding:6px 8px; font-size:.72rem; color:#8594bd; }
.voice .v { height:44px; display:flex; align-items:flex-end; margin:4px 0; background:#05070f; border-radius:4px; overflow:hidden; }
.voice .v i { display:block; width:100%; height:0; background:linear-gradient(0deg,#3de0ff,#ff5ccc); }
.voice b { color:#ebf0ff; font-weight:600; }
.ctl { display:flex; flex-wrap:wrap; align-items:center; gap:8px; margin-top:10px; }
button { font:inherit; cursor:pointer; padding:6px 14px; border-radius:10px; border:1px solid #384569; background:#151a2b; color:#ebf0ff; }
button:hover { border-color:#3de0ff; }
button.on { border-color:#3de0ff; color:#3de0ff; }
button.primary { border:0; color:#05070f; background:linear-gradient(100deg,#3de0ff,#ff5ccc); font-weight:600; }
button:disabled { opacity:.45; cursor:default; }
select, input[type=range] { font:inherit; color:#ebf0ff; background:#090b14; border:1px solid #384569; border-radius:8px; padding:4px 6px; }
input[type=range] { padding:0; accent-color:#3de0ff; }
.tabs { display:flex; gap:6px; margin-bottom:8px; flex-wrap:wrap; }
.crumb { color:#8594bd; font-size:.8rem; margin-bottom:6px; word-break:break-all; }
.crumb a { color:#3de0ff; cursor:pointer; }
.list { max-height:300px; overflow:auto; border:1px solid #384569; border-radius:8px; background:#0d1120; }
.row { display:flex; align-items:center; gap:8px; padding:6px 10px; border-bottom:1px solid #1e2640; cursor:pointer; font-size:.88rem; }
.row:last-child { border-bottom:0; }
.row:hover { background:#1a2140; }
.row.cur { background:rgba(61,224,255,.12); color:#3de0ff; }
.row .n { flex:1; min-width:0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.row .m { color:#8594bd; font-size:.75rem; }
.row button { padding:1px 8px; font-size:.75rem; }
.empty { padding:14px; color:#8594bd; font-size:.85rem; text-align:center; }
.msg { margin-top:8px; font-size:.82rem; color:#8594bd; min-height:1.2em; }
.msg.err { color:#ff7358; }
h3 { margin:10px 0 6px; font-size:.85rem; color:#8594bd; font-weight:600; text-transform:uppercase; letter-spacing:.06em; }
`;

const fmt = (t) => {
  t = Math.max(0, Math.floor(t || 0));
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`;
};
const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
const noteName = (hz) => {
  if (!hz || hz < 16) return "–";
  const n = Math.round(12 * Math.log2(hz / 440) + 69);
  return `${NOTES[((n % 12) + 12) % 12]}${Math.floor(n / 12) - 1}`;
};
const WAVES = [[0x10, "Tri"], [0x20, "Saw"], [0x40, "Pul"], [0x80, "Noi"]];

class UltimateControlSidPlayer extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._hass = null;
    this._entryId = "";
    this._source = "library";
    this._path = "";
    this._entries = [];
    this._queue = [];
    this._index = -1;
    this._engine = null;
    this._ctx = null;
    this._node = null;
    this._gain = null;
    this._playing = false;
    this._length = DEFAULT_LENGTH;
    this._volume = 0.8;
    this._shuffle = false;
    this._repeat = "off";
    this._model = "auto";
    this._message = "";
    this._error = false;
    this._scope = new Float32Array(1024);
    this._scopePos = 0;
    this._raf = 0;
    this._rendered = false;
    try {
      const saved = JSON.parse(localStorage.getItem(KEY) || "{}");
      if (typeof saved.volume === "number") this._volume = saved.volume;
      this._shuffle = !!saved.shuffle;
      this._repeat = saved.repeat === true ? "all" : (["all", "one"].includes(saved.repeat) ? saved.repeat : "off");
      if (saved.model) this._model = saved.model;
      if (saved.source) this._source = saved.source;
    } catch (e) { /* ignore */ }
  }

  setConfig(config) {
    this._config = { ...(config || {}) };
    if (this._config.entry_id) this._entryId = String(this._config.entry_id);
    this._render();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this._init();
  }

  getCardSize() { return 8; }
  static getStubConfig() { return {}; }

  disconnectedCallback() {
    cancelAnimationFrame(this._raf);
    this._raf = 0;
    clearInterval(this._reportTimer);
    if (this._unsub) Promise.resolve(this._unsub).then((u) => u && u()).catch(() => {});
    this._unsub = null;
    this._teardownAudio();
  }

  connectedCallback() {
    if (this._rendered && !this._raf) this._loop();
    if (this._rendered && this._entryId && !this._unsub) this._connectRemote();
  }

  _save() {
    try {
      localStorage.setItem(KEY, JSON.stringify({
        volume: this._volume, shuffle: this._shuffle, repeat: this._repeat, model: this._model, source: this._source,
      }));
    } catch (e) { /* ignore */ }
  }

  async _ws(msg) {
    return this._hass.connection.sendMessagePromise(msg);
  }

  async _init() {
    try {
      const devices = await this._ws({ type: `${DOMAIN}/devices`, player: true });
      if (!devices.length) {
        this._say("Kein virtueller SID-Player eingerichtet: Einstellungen → Geräte & Dienste → Integration hinzufügen → UltimateControl → „Virtueller SID-Player“.", true);
        return;
      }
      const wanted = this._entryId;
      const dev = devices.find((d) => d.entry_id === wanted) || devices[0];
      this._entryId = dev.entry_id;
      this._name = dev.name || dev.title || "SID Player";
      this._render();
      this._connectRemote();
      await this._browse("");
    } catch (err) {
      this._say(`Start fehlgeschlagen: ${err.message || err.code || err}`, true);
    }
  }

  // ------------------------------------- Fernsteuerung über die Entität
  // Die media_player-Entität des Geräts schickt Play/Pause/Weiter/... an jede
  // offene Karte; die Karte meldet Zustand und Titel zurück. So lässt sich der
  // Player mit Automationen, Fernbedienungen und Sprachassistenten steuern.
  async _connectRemote() {
    try {
      if (this._unsub) { try { (await this._unsub)(); } catch (e) { /* ignore */ } }
      this._unsub = this._hass.connection.subscribeMessage(
        (ev) => this._remote(ev.command, ev.value),
        { type: `${DOMAIN}/player_subscribe`, entry_id: this._entryId });
      await this._unsub;
      this._report();
      clearInterval(this._reportTimer);
      this._reportTimer = setInterval(() => this._report(), 10000);
    } catch (err) {
      this._say(`Fernsteuerung nicht verfügbar: ${err.message || err.code || err}`, true);
    }
  }

  _remote(command, value) {
    switch (command) {
      case "play":
        if (this._engine && this._queue[this._index]) { this._playing = true; this._ensureAudio(); }
        else if (this._queue.length) this._playIndex(Math.max(0, this._index));
        break;
      case "pause": this._playing = false; break;
      case "stop": this._stop(); break;
      case "next": this._next(); break;
      case "previous": this._prev(); break;
      case "volume": this._setVolume(Number(value)); break;
      case "volume_step":
        this._setVolume(this._volume + Number(value)); break;
      case "mute": this._mute(!!value); break;
      case "model": this._model = String(value); this._save(); this._applyModel();
        { const m = this.shadowRoot.querySelector("#model"); if (m) m.value = this._model; }
        break;
      case "source": this._source = value === "favorites" ? "favorites" : "library"; this._save(); this._browse(""); break;
      case "clear":
        this._queue = []; this._index = -1; this._playing = false;
        if (this._engine) this._engine.start(this._engine.subtune());
        this._renderQueue(); break;
      case "seek": this._seek(Number(value)); return;
      case "play_media": this._playMedia(value); return;
      case "shuffle": this._shuffle = !!value; this._save(); break;
      case "repeat": this._repeat = ["all", "one"].includes(value) ? value : "off"; this._save(); break;
      default: return;
    }
    this._renderInfo();
    this._report();
  }

  _setVolume(v) {
    this._volume = Math.min(1, Math.max(0, v));
    this._muted = false;
    if (this._gain) this._gain.gain.value = this._volume;
    const el = this.shadowRoot.querySelector("#vol");
    if (el) el.value = this._volume;
    this._save();
  }

  _mute(on) {
    this._muted = on;
    if (this._gain) this._gain.gain.value = on ? 0 : this._volume;
  }

  // Ein SID lässt sich nicht springen: neu starten und bis zur Zeit
  // schneller rendern (ohne Ausgabe), dann normal weiterspielen.
  _seek(seconds) {
    const e = this._engine;
    if (!e || !this._queue[this._index] || !(seconds >= 0)) return;
    const was = this._playing;
    this._playing = false;
    e.start(this._song - 1);
    const buf = new Float32Array(4096);
    let left = Math.floor(seconds * e.sampleRate);
    while (left > 0) { const n = Math.min(left, buf.length); e.render(buf, n); left -= n; }
    this._playing = was;
    this._renderInfo();
    this._report();
  }

  // "library/Ordner/x.sid" aus play_media: abspielen, einreihen oder als Nächstes.
  async _playMedia(v) {
    if (!v || !v.path) return;
    const name = v.path.split("/").pop();
    const item = { source: v.source, path: v.path, name, song: 1, songs: 1, length: null };
    if (v.enqueue === "add") { this._queue.push(item); this._renderQueue(); }
    else if (v.enqueue === "next") { this._queue.splice(this._index + 1, 0, item); this._renderQueue(); }
    else {
      if (v.enqueue === "replace") { this._queue = [item]; this._index = -1; }
      else { this._queue.splice(this._index + 1, 0, item); }
      await this._playIndex(v.enqueue === "replace" ? 0 : this._index + 1);
    }
    this._report();
  }

  _report() {
    if (!this._hass || !this._entryId) return;
    const e = this._engine;
    const item = this._queue[this._index];
    const state = !e || !item ? "idle" : this._playing ? "playing" : "paused";
    const key = `${state}|${this._index}|${this._song}|${this._shuffle}|${this._repeat}|${this._volume}`;
    this._lastKey = key;
    const msg = {
      type: `${DOMAIN}/player_report`, entry_id: this._entryId, state,
      title: item && e ? (e.title() || item.name) : null,
      artist: item && e ? e.author() : null,
      position: e && item ? e.playtime() : null,
      duration: item ? this._length : null,
      volume: this._volume, index: this._index, count: this._queue.length,
      tune: item ? this._song : null, tunes: item ? this._songs : null,
      path: item ? item.path : null, shuffle: this._shuffle, repeat: this._repeat,
      muted: !!this._muted, model: e ? String(this._model === "auto" ? "auto" : this._model) : "auto",
      source: this._source, released: item && e ? (e.info() || null) : null,
      folder: this._path || null,
    };
    this._hass.connection.sendMessagePromise(msg).catch(() => {});
  }

  _say(text, error = false) {
    this._message = text;
    this._error = error;
    const el = this.shadowRoot.querySelector(".msg");
    if (el) { el.textContent = text; el.className = `msg${error ? " err" : ""}`; }
  }

  // ------------------------------------------------------------ Bibliothek
  async _browse(path) {
    try {
      const res = await this._ws({ type: `${DOMAIN}/browse`, entry_id: this._entryId, source: this._source, path });
      this._path = path;
      this._entries = (res.entries || []).slice().sort((a, b) =>
        (b.is_dir ? 1 : 0) - (a.is_dir ? 1 : 0) || String(a.name).localeCompare(String(b.name), undefined, { numeric: true, sensitivity: "base" }));
      this._say("");
    } catch (err) {
      this._entries = [];
      this._say(`Ordner nicht lesbar: ${err.message || err.code || err}`, true);
    }
    this._renderBrowser();
  }

  _join(name) { return this._path ? `${this._path}/${name}` : name; }

  _itemFor(entry) {
    const path = this._join(entry.name);
    return {
      source: this._source, path, name: entry.name,
      song: entry.start_song || 1, songs: entry.songs || 1, length: entry.duration || null,
    };
  }

  _addFolder(replace) {
    const items = this._entries.filter((e) => !e.is_dir && e.kind === "sid").map((e) => this._itemFor(e));
    if (!items.length) { this._say("Keine SID-Dateien in diesem Ordner.", true); return; }
    if (replace) { this._queue = items; this._index = -1; } else this._queue.push(...items);
    this._renderQueue();
    if (replace) this._playIndex(0);
  }

  // --------------------------------------------------------------- Audio
  async _loadEngine() {
    if (this._engineMod) return this._engineMod;
    this._engineMod = await import(ENGINE_URL);
    return this._engineMod;
  }

  // iOS (Safari, Chrome und die HA-App nutzen alle WebKit) erlaubt Ton nur,
  // wenn der AudioContext SYNCHRON in der Nutzergeste entsperrt wird: ein
  // resume() nach einem await (Engine laden, Daten holen) zählt nicht mehr.
  // Dazu kommt der Stummschalter, der Web Audio sonst stumm hält.
  _unlockAudio() {
    try {
      if (navigator.audioSession) navigator.audioSession.type = "playback";
    } catch (e) { /* ältere Browser */ }
    if (!this._ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      this._ctx = new AC();
    }
    const ctx = this._ctx;
    if (ctx.state !== "running") { const r = ctx.resume(); if (r && r.catch) r.catch(() => {}); }
    // Ein stiller Impuls, damit iOS den Kontext wirklich freigibt.
    try {
      const b = ctx.createBuffer(1, 1, 22050);
      const src = ctx.createBufferSource();
      src.buffer = b; src.connect(ctx.destination); src.start(0);
    } catch (e) { /* ignore */ }
    // Ein <audio>-Element in "playback"-Kategorie: damit läuft der Ton auch
    // bei aktivem Stummschalter des iPhones (Web Audio allein wird stumm).
    if (!this._keepAlive) {
      const a = document.createElement("audio");
      a.setAttribute("playsinline", "");
      a.loop = true;
      a.src = SILENT_WAV;
      a.volume = 0.01;
      this._keepAlive = a;
    }
    const p = this._keepAlive.play();
    if (p && p.catch) p.catch(() => {});
    if (!this._unlockHooked) {
      this._unlockHooked = true;
      const again = () => { if (this._ctx && this._ctx.state !== "running" && this._playing) this._ctx.resume().catch(() => {}); };
      ["pointerdown", "touchend", "click"].forEach((ev) => document.addEventListener(ev, again, { passive: true }));
    }
  }

  async _ensureAudio() {
    this._unlockAudio();
    if (!this._engine) {
      const mod = await this._loadEngine();
      this._engine = mod.createSidEngine(this._ctx.sampleRate);
      this._gain = this._ctx.createGain();
      this._gain.gain.value = this._muted ? 0 : this._volume;
      this._gain.connect(this._ctx.destination);
      this._node = this._ctx.createScriptProcessor(4096, 0, 1);
      this._node.onaudioprocess = (e) => {
        const out = e.outputBuffer.getChannelData(0);
        if (!this._playing || !this._engine) { out.fill(0); return; }
        this._engine.render(out, out.length);
        for (let i = 0; i < out.length; i += 8) {
          this._scope[this._scopePos] = out[i];
          this._scopePos = (this._scopePos + 1) % this._scope.length;
        }
      };
      this._node.connect(this._gain);
    }
    if (this._ctx.state !== "running") await this._ctx.resume();
  }

  _teardownAudio() {
    this._playing = false;
    try { this._node && this._node.disconnect(); } catch (e) { /* ignore */ }
    try { this._ctx && this._ctx.close(); } catch (e) { /* ignore */ }
    try { this._keepAlive && this._keepAlive.pause(); } catch (e) { /* ignore */ }
    this._node = this._ctx = this._gain = this._engine = null;
  }

  async _playIndex(i, song) {
    if (i < 0 || i >= this._queue.length) return;
    const item = this._queue[i];
    this._index = i;
    this._say(`Lade ${item.name} …`);
    try {
      await this._ensureAudio();
      const res = await this._ws({ type: `${DOMAIN}/sid_data`, entry_id: this._entryId, source: item.source, path: item.path });
      const bin = atob(res.data);
      const bytes = new Uint8Array(bin.length);
      for (let k = 0; k < bin.length; k++) bytes[k] = bin.charCodeAt(k);
      this._playing = false;
      const tune = song || item.song || 1;
      this._engine.load(bytes, tune - 1);
      this._applyModel();
      this._song = tune;
      this._songs = this._engine.subtunes();
      item.songs = this._songs;
      this._length = item.length || DEFAULT_LENGTH;
      this._lengthFor(item, tune);
      this._playing = true;
      this._say("");
    } catch (err) {
      this._playing = false;
      this._say(`Abspielen fehlgeschlagen: ${err.message || err.code || err}`, true);
    }
    this._renderInfo();
    this._renderQueue();
  }

  async _lengthFor(item, tune) {
    try {
      const info = await this._ws({ type: `${DOMAIN}/inspect`, entry_id: this._entryId, source: item.source, path: item.path });
      if (this._queue[this._index] !== item || this._song !== tune) return;
      const l = (info.lengths || [])[tune - 1];
      this._length = l > 0 ? l : (info.duration > 0 && tune === 1 ? info.duration : DEFAULT_LENGTH);
    } catch (e) { /* default stays */ }
  }

  _applyModel() {
    if (!this._engine) return;
    if (this._model === "auto") this._engine.setModel(this._engine.preferredModel());
    else this._engine.setModel(Number(this._model));
  }

  _toggle() {
    if (!this._engine) { if (this._queue.length) this._playIndex(Math.max(0, this._index)); return; }
    this._playing = !this._playing;
    this._renderInfo();
  }

  _stop() {
    this._playing = false;
    if (this._engine) this._engine.start(this._engine.subtune());
    this._renderInfo();
  }

  _next(auto = false) {
    if (!this._queue.length) return;
    if (auto && this._repeat === "one") { this._playIndex(this._index, this._song); return; }
    if (this._song < this._songs && !this._shuffle && auto === "tune") { this._playIndex(this._index, this._song + 1); return; }
    let i;
    if (this._shuffle && this._queue.length > 1) {
      do { i = Math.floor(Math.random() * this._queue.length); } while (i === this._index);
    } else i = this._index + 1;
    if (i >= this._queue.length) {
      if (this._repeat === "all") i = 0;
      else { this._playing = false; this._renderInfo(); return; }
    }
    this._playIndex(i);
  }

  _prev() {
    if (!this._queue.length) return;
    if (this._engine && this._engine.playtime() > 3) { this._playIndex(this._index, this._song); return; }
    this._playIndex(Math.max(0, this._index - 1));
  }

  // ----------------------------------------------------------- Zeichnen
  _render() {
    const title = this._config.title || "";
    this.shadowRoot.innerHTML = `<style>${CSS}</style>
    <ha-card>
      <div class="hd"><b>${esc(title) || '<span class="grad">UltimateControl</span> SID Player'}</b><span class="st" id="st"></span></div>
      <div class="body">
        <div>
          <div class="box np">
            <div class="title" id="t">Nichts geladen</div>
            <div class="sub" id="a">Ordner wählen und ein SID anklicken</div>
            <div class="sub" id="i"></div>
            <canvas id="scope" width="640" height="120"></canvas>
            <div class="voices">${[0, 1, 2].map((v) => `<div class="voice">Stimme ${v + 1}<div class="v"><i id="e${v}"></i></div><b id="n${v}">–</b> <span id="w${v}"></span></div>`).join("")}</div>
            <div class="time"><span id="pt">0:00</span><div class="bar" id="bar"><i id="pb"></i></div><span id="tl">0:00</span></div>
            <div class="ctl">
              <button id="prev" title="Zurück">⏮</button>
              <button id="play" class="primary" title="Wiedergabe/Pause">▶</button>
              <button id="stop" title="Stopp">⏹</button>
              <button id="next" title="Weiter">⏭</button>
              <select id="tune" title="Tune"></select>
              <select id="model" title="SID-Modell"><option value="auto">Modell: Auto</option><option value="6581">6581</option><option value="8580">8580</option></select>
              <button id="shuf" title="Zufall">🔀</button>
              <button id="rep" title="Wiederholen">🔁</button>
              <input id="vol" type="range" min="0" max="1" step="0.01" title="Lautstärke" style="width:90px">
            </div>
          </div>
          <h3>Warteschlange</h3>
          <div class="list" id="queue"></div>
        </div>
        <div class="box">
          <div class="tabs">
            <button id="src-library">Bibliothek</button>
            <button id="src-favorites">Favoriten</button>
            <button id="playfolder" class="primary">Ordner spielen</button>
            <button id="addfolder">Ordner anhängen</button>
          </div>
          <div class="crumb" id="crumb"></div>
          <div class="list" id="browser"><div class="empty">Lade …</div></div>
          <div class="msg" id="msg"></div>
        </div>
      </div>
    </ha-card>`;
    this._rendered = true;
    const $ = (s) => this.shadowRoot.querySelector(s);
    $("#play").onclick = () => this._toggle();
    $("#stop").onclick = () => this._stop();
    $("#next").onclick = () => this._next();
    $("#prev").onclick = () => this._prev();
    $("#shuf").onclick = () => { this._shuffle = !this._shuffle; this._save(); this._renderInfo(); };
    $("#rep").onclick = () => { this._repeat = { off: "all", all: "one", one: "off" }[this._repeat] || "all"; this._save(); this._renderInfo(); };
    $("#vol").value = this._volume;
    $("#vol").oninput = (e) => {
      this._volume = Number(e.target.value);
      if (this._gain) this._gain.gain.value = this._volume;
      this._save();
    };
    $("#model").value = this._model;
    $("#model").onchange = (e) => { this._model = e.target.value; this._save(); this._applyModel(); };
    $("#tune").onchange = (e) => this._playIndex(this._index, Number(e.target.value));
    $("#src-library").onclick = () => { this._source = "library"; this._save(); this._browse(""); };
    $("#src-favorites").onclick = () => { this._source = "favorites"; this._save(); this._browse(""); };
    $("#playfolder").onclick = () => this._addFolder(true);
    $("#addfolder").onclick = () => this._addFolder(false);
    $("#bar").onclick = (e) => {
      if (!this._engine) return;
      this._say("Springen innerhalb eines Tunes ist beim SID nicht möglich.");
    };
    this._renderBrowser();
    this._renderQueue();
    this._renderInfo();
    cancelAnimationFrame(this._raf);
    this._loop();
  }

  _renderBrowser() {
    const $ = (s) => this.shadowRoot.querySelector(s);
    if (!$("#browser")) return;
    $("#src-library").classList.toggle("on", this._source === "library");
    $("#src-favorites").classList.toggle("on", this._source === "favorites");
    const parts = this._path ? this._path.split("/") : [];
    let acc = "";
    const crumbs = [`<a data-p="">${this._source === "library" ? "Bibliothek" : "Favoriten"}</a>`].concat(
      parts.map((p) => { acc = acc ? `${acc}/${p}` : p; return `<a data-p="${esc(acc)}">${esc(p)}</a>`; }));
    $("#crumb").innerHTML = crumbs.join(" / ");
    $("#crumb").querySelectorAll("a").forEach((a) => { a.onclick = () => this._browse(a.dataset.p); });
    const rows = [];
    if (this._path) rows.push(`<div class="row" data-up="1"><span class="n">⬑ eine Ebene höher</span></div>`);
    this._entries.forEach((e, k) => {
      if (e.is_dir) rows.push(`<div class="row" data-k="${k}"><span class="n">📁 ${esc(e.name)}</span></div>`);
      else if (e.kind === "sid") rows.push(`<div class="row" data-k="${k}"><span class="n">${esc(e.name.replace(/\.sid$/i, ""))}</span><span class="m">${e.songs > 1 ? `${e.songs} Tunes · ` : ""}${e.duration ? fmt(e.duration) : ""}</span><button data-add="${k}" title="An die Warteschlange hängen">+</button></div>`);
    });
    $("#browser").innerHTML = rows.length ? rows.join("") : `<div class="empty">Dieser Ordner ist leer. Die Bibliothek füllt man mit dem Dienst ultimatecontrol.import_folder oder den Favoriten der Simple View.</div>`;
    $("#browser").querySelectorAll(".row").forEach((row) => {
      row.onclick = (ev) => {
        if (row.dataset.up) { this._browse(this._path.split("/").slice(0, -1).join("/")); return; }
        const entry = this._entries[Number(row.dataset.k)];
        if (ev.target.dataset && ev.target.dataset.add !== undefined) {
          this._queue.push(this._itemFor(entry)); this._renderQueue(); return;
        }
        if (entry.is_dir) { this._browse(this._join(entry.name)); return; }
        this._queue = this._entries.filter((x) => !x.is_dir && x.kind === "sid").map((x) => this._itemFor(x));
        this._playIndex(this._queue.findIndex((x) => x.name === entry.name));
      };
    });
  }

  _renderQueue() {
    const box = this.shadowRoot.querySelector("#queue");
    if (!box) return;
    if (!this._queue.length) { box.innerHTML = `<div class="empty">Leer. Ein SID anklicken oder „Ordner spielen“.</div>`; return; }
    box.innerHTML = this._queue.map((q, k) =>
      `<div class="row${k === this._index ? " cur" : ""}" data-k="${k}"><span class="m">${k + 1}</span><span class="n">${esc(q.name.replace(/\.sid$/i, ""))}</span><button data-rm="${k}" title="Entfernen">×</button></div>`).join("");
    box.querySelectorAll(".row").forEach((row) => {
      row.onclick = (ev) => {
        const k = Number(row.dataset.k);
        if (ev.target.dataset && ev.target.dataset.rm !== undefined) {
          this._queue.splice(k, 1);
          if (k < this._index) this._index--;
          else if (k === this._index) this._index = -1;
          this._renderQueue();
          return;
        }
        this._playIndex(k);
      };
    });
    const cur = box.querySelector(".cur");
    if (cur && cur.scrollIntoView) cur.scrollIntoView({ block: "nearest" });
  }

  _renderInfo() {
    const $ = (s) => this.shadowRoot.querySelector(s);
    if (!$("#t")) return;
    const e = this._engine;
    const item = this._queue[this._index];
    if (e && item) {
      $("#t").textContent = e.title() || item.name;
      $("#a").textContent = e.author();
      $("#i").textContent = `${e.info()} · SID ${e.model()}${e.sidCount() > 1 ? ` · ${e.sidCount()}× SID` : ""}`;
      const sel = $("#tune");
      const n = this._songs || 1;
      sel.innerHTML = Array.from({ length: n }, (_, k) => `<option value="${k + 1}"${k + 1 === this._song ? " selected" : ""}>Tune ${k + 1}/${n}</option>`).join("");
      sel.style.display = n > 1 ? "" : "none";
    }
    $("#play").textContent = this._playing ? "⏸" : "▶";
    $("#shuf").classList.toggle("on", this._shuffle);
    $("#rep").classList.toggle("on", this._repeat !== "off");
    $("#rep").textContent = this._repeat === "one" ? "🔂" : "🔁";
    $("#st").textContent = this._name ? `${this._name} · Ton im Browser` : "";
    const key = `${this._engine && item ? (this._playing ? "playing" : "paused") : "idle"}|${this._index}|${this._song}|${this._shuffle}|${this._repeat}|${this._volume}`;
    if (key !== this._lastKey) this._report();
  }

  _loop() {
    const step = () => {
      this._raf = requestAnimationFrame(step);
      const $ = (s) => this.shadowRoot.querySelector(s);
      const e = this._engine;
      if (!e || !$("#scope")) return;
      const t = e.playtime();
      if (this._playing) {
        if (this._length && t >= this._length) { this._playing = false; this._next("tune"); return; }
        $("#pt").textContent = fmt(t);
        $("#tl").textContent = fmt(this._length);
        $("#pb").style.width = `${Math.min(100, (t / (this._length || 1)) * 100)}%`;
      }
      for (let v = 0; v < 3; v++) {
        const o = v * 7;
        const freq = e.register(o) + e.register(o + 1) * 256;
        const hz = (freq * 985248) / 16777216;
        const ctrl = e.register(o + 4);
        const env = this._playing ? e.envelope(v) / 255 : 0;
        $(`#e${v}`).style.height = `${Math.round(env * 100)}%`;
        $(`#n${v}`).textContent = env > 0.02 ? noteName(hz) : "–";
        $(`#w${v}`).textContent = env > 0.02 ? WAVES.filter(([m]) => ctrl & m).map(([, n]) => n).join("+") : "";
      }
      const c = $("#scope");
      const g = c.getContext("2d");
      const w = c.width, h = c.height;
      g.fillStyle = "#05070f"; g.fillRect(0, 0, w, h);
      g.strokeStyle = "#1e2640"; g.beginPath(); g.moveTo(0, h / 2); g.lineTo(w, h / 2); g.stroke();
      const grad = g.createLinearGradient(0, 0, w, 0);
      grad.addColorStop(0, "#3de0ff"); grad.addColorStop(1, "#ff5ccc");
      g.strokeStyle = grad; g.lineWidth = 2; g.beginPath();
      const n = this._scope.length;
      for (let x = 0; x < w; x++) {
        const s = this._scope[(this._scopePos + Math.floor((x / w) * n)) % n] || 0;
        const y = h / 2 - s * h * 1.6;
        if (x === 0) g.moveTo(x, y); else g.lineTo(x, y);
      }
      g.stroke();
    };
    this._raf = requestAnimationFrame(step);
  }
}

if (!customElements.get("ultimatecontrol-sidplayer")) {
  customElements.define("ultimatecontrol-sidplayer", UltimateControlSidPlayer);
}
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "ultimatecontrol-sidplayer")) {
  window.customCards.push({
    type: "ultimatecontrol-sidplayer",
    name: "UltimateControl SID Player",
    description: "Spielt die SID-Bibliothek im Browser (virtueller Player, ohne Hardware).",
  });
}
