# UltimateControl 1.8.5 – hacs.json ist wieder da

## Was kaputt war

HACS brach das Update mit „In Version v1.8.4 von JHBERT/ultimatecontrol fehlt
die für die Installation erforderliche Datei hacs.json“ ab.

Der Commit für 1.8.4 hat nicht nur die Integration geändert: ein `git add -A`
hat 42 Dateien aus dem Repository entfernt, die im Arbeitsordner fehlten –
darunter `hacs.json`, `LICENSE`, `tools/build_songlengths.py` und alle alten
`INSTALL-*.md`. HACS liest `hacs.json` aus dem Repository des Tags; ohne die
Datei verweigert es die Installation.

## Die Korrektur

Alle 42 Dateien sind aus dem Tag `v1.8.3` zurückgeholt, unverändert:

* `hacs.json` – Name, `content_in_root: false`, `render_readme: true`,
  `homeassistant: 2025.1.0`
* `LICENSE` – MIT
* `tools/build_songlengths.py`
* die Dokumente `CARD-EINBAU.md`, `CARD-FIX-0.4.1.md`, `HACS-RELEASE.md`,
  `HACS-VERSIONEN.md`, `HVSC-ANALYSE.md`, `WARUM-0.4.2-NICHT-HALF.md`,
  `WARUM-RESSOURCE-LEER.md`
* alle `INSTALL-0.3.0.md` bis `INSTALL-1.7.6.md`

Am Code der Integration ändert sich nichts.

## Installation

1. HACS → UltimateControl → Update auf **1.8.5**.
2. Home Assistant neu starten.
3. Browser mit **Strg+F5** neu laden.

## Geprüft

* `hacs.json` liegt im Tag `v1.8.5` und wird von HACS gelesen.
* 227 Tests grün, Kartenprüfungen unverändert ok.
