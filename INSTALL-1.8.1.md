# UltimateControl 1.8.1 – CSDb: Filter, Nachladen, einzelne Dateien

Drei Korrekturen am CSDb-Reiter.

## 1. Einzelne Dateien werden nicht mehr entpackt

Unter den Releases liegen nicht nur ZIP-Archive, sondern auch blanke `.d64`,
`.prg`, `.crt` und `.sid`. Bisher lief jeder Download durch den Entpacker und
scheiterte dann mit `BadZipFile`.

Jetzt entscheidet der Inhalt: beginnt er mit `PK\x03\x04`, wird entpackt;
sonst wird die Datei gespeichert, wie sie kam – vorausgesetzt, die Endung ist
eine, die der C64 starten kann (`.sid`, `.d64`, `.d71`, `.d81`, `.g64`, `.g71`,
`.prg`, `.crt`). Alles andere wird mit einer klaren Meldung abgelehnt.

Die Rückmeldung in der Karte unterscheidet beides: „… entpackt“ oder
„… geladen“.

## 2. Typ-Filter in Latest Releases

Über der Liste steht ein Dropdown mit allen Typen der geladenen Einträge,
alphabetisch und mit Anzahl: `Alle Typen (25)`, `C64 Demo (7)`,
`C64 Graphics (3)`, `C64 Music (4)`, `C64 One-File Demo (2)`, `C64 Tool (5)` …
Die Auswahl filtert sofort, ohne neu zu laden.

## 3. Latest Releases lädt beim Scrollen nach

Top Demos lieferte schon die ganze Liste. Latest Releases zeigte nur die ersten
25. Jetzt holt die Karte beim Scrollen ans Ende die nächste Seite
(`latestreleases.php?count=25&page=N`) und hängt sie an. Darunter steht
„Weiter scrollen lädt mehr“ bzw. „Ende der Liste“.

Der Websocket-Befehl `ultimatecontrol/csdb_list` hat dafür den Parameter `page`
bekommen und meldet `more`; die Seiten werden fünf Minuten zwischengespeichert.

## Installation

1. HACS → UltimateControl → Update auf **1.8.1**.
2. Home Assistant neu starten.
3. Browser mit **Strg+F5** neu laden.

## Geprüft

* 217 Tests grün (`pytest`), davon 5 neue für `store_download` und 4 für die
  Seitenlogik.
* Kartenprüfungen `cardcheck`, `cardscroll`, `cardopen`, `csdbclick`,
  `csdbflow`, `sidflowflow` – alle ok.
* Vorschauen mit Beispieldaten: Liste mit Filter, gefiltert auf `C64 Music`.
