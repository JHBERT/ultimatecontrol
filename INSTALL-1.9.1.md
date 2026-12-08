# UltimateControl 1.9.1 – Mount und 8,1 als Knöpfe

## Was neu ist

Jede Diskette in der Liste hat zwei zusätzliche Knöpfe. Damit lässt sich pro
Datei entscheiden, wie sie starten soll – ohne die Kartenkonfiguration zu
ändern:

| Knopf | Was passiert | Wofür |
| --- | --- | --- |
| 💾 | nur einlegen (`mount`) | Demos und Spiele mit mehreren Disketten: das laufende Programm fragt die nächste Scheibe an, das Laufwerk muss sie nur tragen |
| ⌨ | einlegen und `LOAD"*",8,1` tippen | alles, was über den Klassiker startet; auch dann, wenn das Verzeichnis der Diskette hier nicht lesbar ist |
| Klick auf den Namen | Autostart nach `autostart_method` | der schnelle Weg, weiterhin `prg` als Standard |

Die Knöpfe erscheinen bei `.d64` und `.d71`, nicht bei SIDs, PRGs oder CRTs.

## Warum das den Fehler behebt

Bei der Demo „Christmas Megademo" (CSDb-Release 198283) liegt auf Seite A ein
Startprogramm, das selbst nachlädt. Der bisherige Autostart holte das erste PRG
aus dem Verzeichnis und schickte es über `run_prg` – das Programm lief an, fand
aber seine Nachlade-Routine nicht im erwarteten Zustand, und am Bildschirm
passierte nichts. Mit 💾 bleibt die Diskette einfach im Laufwerk, und der
Demo-Start funktioniert wie am echten C64.

## Installation

1. HACS → UltimateControl → Update auf **1.9.1**.
2. Home Assistant neu starten.
3. Browser mit **Strg+F5** neu laden.

## Geprüft

* 227 Tests grün.
* `cardcheck` prüft jetzt zusätzlich, dass 💾 und ⌨ an einer `.d64` erscheinen
  und an einer `.sid` nicht.
* `cardscroll`, `playlistcheck`, `csdblistflow`, `sidflowflow` – ok.
