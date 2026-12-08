# UltimateControl 1.9.0 – Retro-Design und fertiges YAML

## Was neu ist

Die Karte hat eine eigene Gestaltungsschicht bekommen: C64-Blau, Monospace,
klare Kanten, größere Schrift. Sie liegt über **allen** Ansichten – DATA,
Favoriten, Playlists, CSDb, Ähnliche Tunes, Import – und ersetzt die bisherigen
Standardwerte, statt sie zu verdoppeln.

Drei neue Optionen in der Kartenkonfiguration:

| Option | Werte | Wirkung |
| --- | --- | --- |
| `retro` | `true` / `false` | C64-Design an oder aus (Standard: `true`) |
| `scale` | `1` … `1.6` | Schriftgröße, Standard `1`; `1.15` fürs Tablet, `1.3` für groß |
| `autostart_method` | `prg` / `keyboard` / `none` | wie eine Diskette startet |

## Telefon und Tablet

Die Schrift skaliert mit `scale`, das Layout mit der Breite:

* **bis 480 px** – Kopf und Reiter brechen um, Knöpfe werden kleiner, die
  Warteschlangen-Leiste stellt den Titel über die Knöpfe, Liste 280 px hoch
* **ab 720 px** – mehr Innenabstand, höhere Zeilen, Liste 420 px
* **ab 1100 px** – nochmals größere Schrift und Zeilen, Liste 520 px

## Fertiges YAML

```yaml
type: custom:ultimatecontrol-panel
entry_id: 01KPBXTJKSR8ER5FZKMPGWYKXB
title: SIDPLAY
retro: true
scale: 1.15
autostart_method: prg
```

Ohne `entry_id` erscheint das Geräte-Dropdown, sobald mehr als ein Ultimate
eingerichtet ist. `scale: 1.3` ist die große Variante für ein Wandtablet,
`retro: false` schaltet das Design ab und liefert wieder die schlichte Karte.

## Installation

1. HACS → UltimateControl → Update auf **1.9.0**.
2. Home Assistant neu starten.
3. Browser mit **Strg+F5** neu laden (die Karte wird zwischengespeichert).

## Geprüft

* 227 Tests grün.
* `cardcheck` prüft jetzt zusätzlich die Retro-Schicht, `scale: 1.3`
  (Schrift 1.30rem), `retro: false` (kein Retro-CSS) sowie die Telefon- und
  Tablet-Regel.
* `cardscroll`, `cardopen`, `playlistcheck`, `csdblistflow`, `sidflowflow` – ok.
* Vorschau in zwei Breiten: `retro-karte.html`.
