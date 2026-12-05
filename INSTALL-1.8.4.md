# UltimateControl 1.8.4 – Playlist mit Dauer, Laufanzeige und Steuerung

Drei Ergänzungen in der Playlist-Ansicht.

## 1. Spieldauer je Zeile

Rechts in jeder Zeile steht jetzt die Länge des Tunes, etwa `5:17`. Sie kommt
aus `Songlengths.md5`, also aus der HVSC – für den Tune, der in der Playlist
steht, nicht nur für den ersten. Kennt die Datenbank den Sub-Tune nicht, steht
dort `–`.

Dafür liefert `ultimatecontrol/playlist_get` zu jedem Eintrag `duration` und
`songs` mit. Die Playlist-Datei selbst bleibt unverändert: sie speichert
weiterhin nur Verweise.

## 2. Laufender Tune unter der Liste

Unter der Liste steht die Leiste, die es auch im Bibliotheks-Reiter gibt: was
läuft, wie lange noch, was danach kommt, mit ⏮ ⏭ ⏸ ⏹. Zusätzlich ist die
laufende Zeile in der Liste selbst hervorgehoben und trägt ▶ statt ♪.

## 3. Vor, zurück und Favorit

Unter der Liste stehen jetzt vier Knöpfe mehr:

* **⏮** – vorheriger Tune der Warteschlange
* **⏭** – nächster Tune
* **★ Favorit** – legt den laufenden Tune in die Favoriten
* **▶ Playlist abspielen**, **🔀**, **Playlist löschen** wie bisher

⏮ und ⏭ sind gesperrt, wenn es nichts davor oder danach gibt; ★ ist gesperrt,
solange nichts läuft.

## Installation

1. HACS → UltimateControl → Update auf **1.8.4**.
2. Home Assistant neu starten.
3. Browser mit **Strg+F5** neu laden.

## Geprüft

* 227 Tests grün, davon 3 neue: Dauer im Eintrag, Sub-Tune ohne Länge,
  gelöschte Datei ohne Länge.
* Neue Kartenprüfung `playlistcheck`: „Dauer: 3 Zeilen, 5:17 und 1:35 dabei,
  unbekannt als – / Laufanzeige: 1 Zeile markiert / Knöpfe: ⏮ ⏭ ★ vorhanden
  und aktiv / Leiste: läuft: Gremlins.sid / Playlist-Ansicht: ok“.
* `cardcheck`, `cardscroll`, `cardopen`, `sidflowflow`, `csdblistflow` – alle ok.
