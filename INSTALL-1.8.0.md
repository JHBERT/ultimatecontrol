# UltimateControl 1.8.0 – ähnliche Tunes mit SIDFlow

Diese Version bringt eine automatische Abspielliste ähnlicher SIDs: ein Tune
als Startpunkt, danach immer der nächste Nachbar aus SIDFlows Analyse der
HVSC. Die Warteschlange füllt sich auf Wunsch mit 50 Titeln und spielt sie
nacheinander ab – mit den bekannten Songlängen.

## Was neu ist

* **Reiter DATA: Knopf „≈“ je SID.** Öffnet die Liste der ähnlichen Tunes mit
  ihrer Bewertung (1.000 = identisch).
* **Ansicht „Ähnlich wie …“** mit „▶ Station starten“: füllt die
  Ordner-Warteschlange mit den ähnlichsten Titeln aus der eigenen Bibliothek
  und startet sie.
* **SIDFlow-Daten laden** in der Fußzeile der Karte (8,1 MB, einmalig).
* Vier neue Websocket-Befehle: `sidflow_status`, `sidflow_download`,
  `sidflow_similar`, `sidflow_station`.

## Was SIDFlow dafür liefert

SIDFlow (https://github.com/chrisgleissner/sidflow) analysiert die HVSC und
veröffentlicht das Ergebnis als kompaktes Paket `sidcorr-lite-1`
(https://github.com/chrisgleissner/sidflow-data, Release 1.0.0):

| Feld | Wert |
| --- | --- |
| Datei | `sidcorr-hvsc-full-sidcorr-lite-1.sidcorr` |
| Größe | 8 118 973 Bytes |
| Tunes | 87 868 |
| Dateien | 61 157 |
| Vektoren | 58 Dimensionen |
| Metrik | gewichtetes Cosinus |
| HVSC | „HVSC 85 + Update 85“ |

Die Integration liest das Paket selbst (reines Python, keine zusätzliche
Abhängigkeit) und legt es unter
`config/ultimatecontrol/sidflow/` ab.

## Installation

1. HACS → UltimateControl → Update auf **1.8.0**.
2. Home Assistant neu starten.
3. Browser mit **Strg+F5** neu laden (die Karte wird mit
   `?version=1.8.0` ausgeliefert).
4. In der Karte unten auf **„SIDFlow-Daten laden“** tippen. Danach steht dort
   „SIDFlow: 87868 Tunes · HVSC 85 + Update 85“.

Ohne diese Daten funktioniert alles andere weiter; nur „≈“ meldet dann, dass
die Daten fehlen.

## Bedienung

1. Reiter **DATA**, Ordner mit SIDs öffnen.
2. Bei einer SID auf **≈** tippen → Liste der ähnlichen Tunes.
3. **▶ Station starten** → die Warteschlange füllt sich und der erste Tune
   läuft. ⏭ ⏸ ⏹ wie bei „Ordner abspielen“.
4. **‹ Zurück** führt in die Liste zurück.

Die Station bleibt in der Bibliothek: Titel, die dort nicht liegen, werden
übersprungen. Wer die ganze HVSC importiert hat, bekommt die volle Auswahl.

## Wie die Ähnlichkeit gerechnet wird

Jeder Tune ist ein Vektor aus 58 Zahlen. Zwei Tune-Vektoren werden mit den
Gewichten aus dem Manifest multipliziert und über das gewichtete Cosinus
verglichen. Die Station geht in Sprüngen weiter: die Nachbarn des Starttitels,
dann die Nachbarn dieser Nachbarn, ohne Wiederholung – so entfernt sie sich
langsam vom Starttune, statt um ihn zu kreisen.

## Technische Hinweise

* Das Paket wird beim ersten Zugriff geparst (0,5 s) und im Speicher
  gehalten; die Datei wird nur bei Änderung neu gelesen.
* Ohne Manifest wird nichts geraten: fehlt es, meldet die Karte einen Fehler.
* Getestet mit 206 Tests (`pytest`) sowie den Kartenprüfungen `cardcheck`,
  `cardscroll`, `cardopen`, `csdbclick`, `csdbflow` und `sidflowflow`.

## Danksagung

Danke an Christian „Peri Fractic“ Simpson für SIDFlow und an alle, die die
HVSC-Analyse veröffentlichen. SIDFlow steht unter MIT-Lizenz; die
Lizenzhinweise liegen im Projekt unter `THIRD-PARTY-NOTICES.md`.
