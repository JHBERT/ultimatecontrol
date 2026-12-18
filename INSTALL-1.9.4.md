# UltimateControl 1.9.4 – Funktionstasten, größerer Pfad, Ordnerwahl

## Was neu ist

**1. Funktionstasten im Footer.** Unter der Liste stehen F1 bis F8. Ein Klick
schreibt den PETSCII-Code der Taste nach `$0277` und die Länge 1 nach `$00C6` –
das ist derselbe Weg wie beim Tippen von `LOAD"*",8,1`, weil
`/v1/machine:input` auf einem 1541 Ultimate II+ mit HTTP 501 antwortet. Neuer
Befehl: `ultimatecontrol/function_key` mit `entry_id` und `key` (1–8).

**2. Ordnerpfad und Hoch-Knopf größer.** Der Knopf `↰` hat jetzt mindestens
2,4 × 2,2 em, der Pfad die volle Kartengröße statt 0,78 rem. Auf dem Telefon
wächst beides noch einmal, und die F-Tasten teilen sich die Zeile.

**3. Curator: Ordner per Knopf wählen.** Neben beiden Pfadfeldern sitzt ein
📁-Knopf. Er öffnet einen Ordnerwähler, der unter `DATA` navigiert; „Diesen
Ordner" übernimmt den Pfad, „Abbrechen" lässt ihn stehen.

**4. Credit korrigiert.** `curator.py` nennt jetzt **Rayden** als Autor von
`curator.zsh`, nicht „Peri Fractic".

## Installation

1. HACS → UltimateControl → Update auf **1.9.4**.
2. Home Assistant neu starten.
3. Browser mit **Strg+F5** neu laden.

## Geprüft

* 246 Tests grün, davon 5 neue in `tests/test_function_key.py`.
* `settingscheck.cjs` – Einstellungsseite weiterhin ok.
