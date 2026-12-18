# UltimateControl 1.9.7 – „Ordner zufällig abspielen" als eigener Knopf

## Was neu ist

Neben „▶ Ordner abspielen" steht jetzt **„🔀 Ordner zufällig abspielen"** – ein
Knopf mit Beschriftung statt des kleinen Symbolknopfs. Er schickt denselben
Befehl `ultimatecontrol/queue_play_folder` mit `shuffle: true`, die Reihenfolge
wird also in Home Assistant gemischt und die Warteschlange läuft wie gewohnt mit
Timer weiter. Beide Knöpfe sperren sich gegenseitig, solange ein Ordner startet.

Auf schmalen Bildschirmen bricht die Beschriftung nicht um (`white-space:
nowrap`), die Zeile bleibt lesbar.

## Installation

1. HACS → UltimateControl → Update auf **1.9.7**.
2. Home Assistant neu starten.
3. Browser mit **Strg+F5** neu laden.

## Geprüft

* 256 Tests grün.
* `settingscheck.cjs` – Einstellungsseite ok.
