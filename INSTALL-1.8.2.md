# UltimateControl 1.8.2 – CSDb-Liste lädt wieder

## Der Fehler

Latest Releases und Top Demos zeigten nur „Lade …“, auch nach Minuten. Ursache
war eine Zeile in der Karte: `_csdbOpenList` setzte `_csdbBusy = true` und rief
dann `_csdbLoadPage(1)` – und das steigt bei gesetztem `_csdbBusy` sofort aus.
Die Liste blieb damit leer, und der Ladehinweis blieb stehen.

`_csdbOpenList` setzt das Kennzeichen nicht mehr selbst; `_csdbLoadPage`
erledigt das allein.

## Filter ohne Zahlen, mit Nachladen

Das Dropdown zeigt die Typen jetzt ohne Anzahl: `Alle Typen`, `C64 Demo`,
`C64 One-File Demo`, `C64 Intro`, `C64 Music`, `C64 Graphics`, `C64 Tool`,
`C64 Game`, `C64 Crack`, `C64 Game Preview`, `C64 Misc.`, `EasyFlash Release`,
`Diskmag`, `Papermag`. Rechts daneben steht die Trefferzahl der geladenen
Einträge, etwa `7 von 25`.

Wählt man einen Typ, lädt die Karte automatisch weiter, bis 25 Treffer da sind
oder die Liste zu Ende ist – und beim Scrollen ans Ende weiter wie bisher.
Top Demos kommt weiterhin in einem Stück und ohne Dropdown.

## Installation

1. HACS → UltimateControl → Update auf **1.8.2**.
2. Home Assistant neu starten.
3. Browser mit **Strg+F5** neu laden.

## Geprüft

* 217 Tests grün.
* Neue Kartenprüfung `csdblistflow`: „Latest: 25 Zeilen, Seite 1 / Filter
  C64 Music: 25 Treffer, Seite 5 / Nachladen: 125 → 150 Einträge /
  Top Demos: 3 Zeilen / CSDb-Liste: ok“.
* `cardcheck`, `cardscroll`, `cardopen`, `csdbclick`, `csdbflow`,
  `sidflowflow` – alle ok.
