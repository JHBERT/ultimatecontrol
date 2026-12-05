# UltimateControl 1.8.3 – ähnliche Tunes werden wieder gefunden

## Der Fehler

Jede Suche nach ähnlichen Tunes meldete „Keine ähnlichen Tunes in der
Bibliothek.“ Ursache war der Pfad: das SIDFlow-Bundle führt seine Pfade
**relativ zum HVSC-Stammordner** (`DEMOS/0-9/x.sid`), die Bibliothek relativ zu
`DATA` (`SID/C64Music/DEMOS/0-9/x.sid`). Der Vergleich beider Formen ergab
keinen einzigen Kandidaten – die Suche hatte also nie etwas, wogegen sie
rechnen konnte.

## Die Korrektur

`station.py` kennt jetzt den Stammordner `C64Music`:

* `bundle_key(path)` schneidet alles bis einschließlich `C64Music/` ab –
  `SID/C64Music/DEMOS/0-9/x.sid` wird zu `DEMOS/0-9/x.sid`. Ein Pfad ohne
  diesen Ordner bleibt, wie er ist.
* `library_map(library, source)` bildet jeden SID der Bibliothek auf seine
  Bundle-Form ab und zurück. Zusätzlich wird der reine Dateiname angeboten,
  damit auch eine Bibliothek ohne `C64Music` Treffer liefert.
* `walk()` rechnet den Start-Song genauso um, `station_items()` gibt die
  gefundenen Pfade in Bibliotheksform zurück.
* `hvsc_root(base)` findet den `C64Music`-Ordner, egal wie tief er liegt.

Der Stammordner muss also nicht an einer festen Stelle liegen – er wird in
`DATA` und allen Unterordnern gesucht, und `C64Music` heißt er immer.

## Installation

1. HACS → UltimateControl → Update auf **1.8.3**.
2. Home Assistant neu starten.
3. Browser mit **Strg+F5** neu laden.

## Geprüft

* 224 Tests grün, davon 7 neue: `bundle_key` mit und ohne Stammordner,
  `hvsc_root`, `library_map`, der Stationslauf über `SID/C64Music/...` und zwei
  Websocket-Tests, die den Befehl `sidflow_similar` über eine solche
  Bibliothek fahren.
* Gegen das echte Bundle (87 868 Tracks, 61 157 Dateien): `Commando.sid` →
  `Hardcastle` 0.9773, `Gerry_the_Germ` 0.9695, `Gremlins` 0.9641.
