# UltimateControl 1.9.6 – umbenannte Geräte erscheinen im Dropdown

## Was neu ist

**Der Name kommt aus dem Geräteregister.** Bisher zeigte das Dropdown
`entry.title` – den Namen, den die Integration beim Einrichten bekommt und der
bei einer Umbenennung in „Geräte & Dienste" stehen bleibt. Jetzt liefert der
Befehl `ultimatecontrol/devices` zusätzlich `name` aus dem Geräteregister
(`name_by_user`, sonst `name`), und die Karte zeigt ihn: erst `name`, dann
`title`, dann die `entry_id`. Das gilt für das Dropdown in der Karte und für
das im Editor.

**Die Karte hört auf Umbenennungen.** Sie abonniert `device_registry_updated`
und lädt die Geräteliste neu, sobald du ein Gerät umbenennst – ohne Neuladen der
Seite. Beim Verlassen der Karte wird das Abo wieder abbestellt.

## Installation

1. HACS → UltimateControl → Update auf **1.9.6**.
2. Home Assistant neu starten.
3. Browser mit **Strg+F5** neu laden.

## Geprüft

* 256 Tests grün, davon 4 neue in `tests/test_device_name.py`
  (umbenanntes Gerät, unverändertes Gerät, fehlendes Gerät, Befehl liefert `name`).
* `settingscheck.cjs` – Einstellungsseite ok.
