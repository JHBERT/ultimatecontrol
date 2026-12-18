# UltimateControl 1.9.8 – Zurück/Weiter in der Playlist, größere Knöpfe

## Was neu ist

**Zurück und Weiter in der aktuellen Playlist.** Im Reiter Playlists stehen
neben dem Namensfeld jetzt **„⏮ Zurück"** und **„Weiter ⏭"**. Sie schalten die
laufende Warteschlange weiter (`queue_action` mit `previous` bzw. `next`) und
sperren sich am Anfang und am Ende von selbst.

**Größere Knöpfe in allen Ansichten.** Die Leiste der Warteschlange wuchs von
0,8 rem auf 0,98 rem mit 5 × 12 px Innenabstand und mindestens 2,3 em Breite,
die Aktionszeilen von 0,85 rem auf 0,95 rem mit 8 × 16 px. Auf dem Telefon
zieht die Retro-Regel mit (0,9 rem statt 0,8 rem, Warteschlange 0,95 rem), damit
die Knöpfe dort nicht wieder schrumpfen.

## Installation

1. HACS → UltimateControl → Update auf **1.9.8**.
2. Home Assistant neu starten.
3. Browser mit **Strg+F5** neu laden.

## Geprüft

* 256 Tests grün.
* `settingscheck.cjs` – Einstellungsseite ok.
