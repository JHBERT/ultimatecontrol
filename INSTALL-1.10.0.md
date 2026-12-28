# UltimateControl 1.10.0 – Curator ersetzt und fragt, Favoriten-Kopie, Playlist stoppt bei Demos

## 1) Curator: Ersetzen mit Nachfrage

Der Curator ersetzt jetzt selbst, was eindeutig ist, und fragt beim Rest:

- **Eindeutig** – der Tune fehlt in der Auswahl, oder Name und HVSC-Eintrag
  stimmen überein und die HVSC kennt den Namen nur einmal (`!=~`): die
  HVSC-Datei wird in den aufgerufenen Ordner kopiert und ersetzt die lokale.
- **Zweifelhaft** – mehrere HVSC-Kandidaten unter einem Namen (`\×/`) oder
  ganz unbekannt (`???`): die Einstellungsseite listet unter „Zweifelhafte
  Dateien – bitte wählen" jede Datei mit ihren HVSC-Kandidaten. „Übernehmen"
  kopiert den gewählten Kandidaten über die lokale Datei – der Rest der
  laufenden Wahl bleibt erhalten.
- Ohne HVSC-Kandidaten bleibt die Datei, wie sie ist.

„Fehlende übernehmen" ohne Auswahl zeigt nur den Plan (nichts wird
geschrieben), mit Auswahl wird wirklich kopiert.

## 2) Favoriten: zweite Kopie in einem flachen Ordner

In den Optionen der Integration steht ein neues Feld **„Favoriten-Kopie
(flach)"** – ein Ordner unter `DATA`, z. B. `Favoriten-Kopien`. Jede
Favoriten-Markierung legt dort eine **Kopie ohne Unterordner** ab. Heißt dort
schon eine Datei so, wird der Musician aus dem SID-Header (byte `0x25`, sonst
der Ordnername) vorangestellt: `Hubbard - X.sid`, dann `Silvia - X 2.sid`. Die
Favoritenliste selbst bleibt, wie sie ist – die Kopie kommt zu ihr dazu.

## 3) Playlist stoppt bei Demos

Startet man während einer Playlist eine Diskette, ein PRG oder eine CRT,
hält die Warteschlange an (`queue.stop()` in `image_play`), statt im Hintergrund
den nächsten SID-Tune über die Demo zu legen.

## Installation

1. HACS → UltimateControl → Update auf **1.10.0**.
2. Home Assistant neu starten (neue Option „Favoriten-Kopie (flach)" unter
   „Konfigurieren" der Integration).
3. Browser mit **Strg+F5** neu laden.

## Geprüft

* 269 Tests grün, davon 6 neue für die Curator-Wahl, 5 für die flache Kopie,
  2 für den Stop der Warteschlange.
* `settingscheck.cjs` – Einstellungsseite ok.
