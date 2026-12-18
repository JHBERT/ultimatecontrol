# UltimateControl 1.9.5 – aktuelle Playlist, Curator-Merge, Footer aufgeräumt

## Was neu ist

**1. Aktuelle Playlist.** Im Reiter Playlists steht oben „Aktuelle Playlist" –
die Liste, die „▶ Ordner abspielen" oder eine SIDFlow-Station gefüllt hat, mit
dem laufenden Tune markiert. Darunter ein Namensfeld und „Als Playlist
speichern"; ohne Namen kommt eine Meldung statt eines leeren Eintrags.

**2. Curator-Merge.** Neuer Knopf „Fehlende übernehmen" und der Befehl
`ultimatecontrol/curator_merge` mit `entry_id`, `selection`, `hvsc`, `target`
und `copy`. Er übernimmt jede SID, die in der Auswahl fehlt oder veraltet ist
(`!=~`, `=×#`), und lässt liegen, was HVSC nicht kennt (`???`) oder mehrdeutig
ist (`\×/`). Ohne `copy` wird nur der Plan gemeldet.

**3. Ordnerauswahl zeigt alle Unterordner.** Der Wähler übergab bisher den
nackten Namen statt des vollen Pfads, deshalb blieb er auf der ersten Ebene
stehen. Jetzt trägt jeder Eintrag seinen Pfad, und die Liste füllt sich Ebene
für Ebene.

**4. Footer aufgeräumt.** Songlängen und SIDFlow stehen nur noch auf der
Einstellungsseite; unter der Liste sind nur die Funktionstasten F1–F8.

## Installation

1. HACS → UltimateControl → Update auf **1.9.5**.
2. Home Assistant neu starten.
3. Browser mit **Strg+F5** neu laden.

## Geprüft

* 252 Tests grün, davon 6 neue in `tests/test_curator_merge.py`.
* `settingscheck.cjs` – Einstellungsseite ok.
