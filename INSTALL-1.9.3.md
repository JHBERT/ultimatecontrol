# UltimateControl 1.9.3 – Einstellungsseite mit Curator

## Was neu ist

Ein neuer Reiter **⚙** in der Kopfzeile öffnet eine Einstellungsseite mit drei
Abschnitten:

* **Songlängen-Datenbank** – Zahl der SIDs in `Songlengths.md5`, lokale und
  entfernte HVSC-Version, dazu „Prüfen" und „Holen".
* **SIDFlow** – Anzahl der Tunes und ein Knopf zum (Nach-)Laden der Daten.
* **Curator** – zwei Pfadfelder (Auswahl und HVSC) und zwei Knöpfe:
  „Prüfen" und „Prüfen und CSV schreiben".

## Curator

`curator.py` ist eine Portierung von `curator.zsh` v11.1 („map dat sid") von
Christian „Peri Fractic" Simpson. Der Hash wird ab Byte 125 gebildet, der
124-Byte-PSID/RSID-Kopf bleibt außen vor – so zählt der Klang, nicht die
Metadaten. Die Statuscodes sind dieselben:

| Code | Bedeutung |
| --- | --- |
| `===` | Dateiname und Hash stimmen |
| `=×#` | Hash stimmt, anderer Name oder Pfad |
| `!=~` | Name stimmt, Hash nicht (Update oder Defekt) |
| `\×/` | mehrere Namen, keiner passt per Hash |
| `???` | in HVSC nicht gefunden |

Neu gegenüber dem Skript: Die „Peel-back"-Suche nach `Tune_-_Author.sid` ist
eingebaut, der Lauf passiert im Executor (die Oberfläche bleibt bedienbar), und
die CSV wird nur auf Wunsch geschrieben.

Neuer Websocket-Befehl: `ultimatecontrol/curator_scan` mit `entry_id`,
`selection`, `hvsc` und `write`. Beide Pfade müssen unter `DATA` liegen.

## Installation

1. HACS → UltimateControl → Update auf **1.9.3**.
2. Home Assistant neu starten.
3. Browser mit **Strg+F5** neu laden.

## Geprüft

* 241 Tests grün, davon 13 neue in `tests/test_curator.py`.
* `settingscheck.cjs`: Reiter, Songlängen, SIDFlow, Curator-Lauf mit und ohne
  CSV, Zurück – ok.
