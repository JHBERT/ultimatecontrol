# UltimateControl 1.9.2 – Reset-Knopf

## Was neu ist

In der Aktionsleiste neben „▶ Ordner abspielen" und „🔀" sitzt jetzt
**⟲ Reset**. Er schickt `PUT /v1/machine:reset` an das Ultimate: der C64
startet neu, eine eingelegte Diskette bleibt im Laufwerk.

Damit lässt sich eine Demo, die sich verrannt hat, neu anfahren, ohne die
Diskette noch einmal hochzuladen – erst 💾, dann ⟲ Reset, dann ⌨.

## Neuer Websocket-Befehl

`ultimatecontrol/machine_reset` mit `entry_id`, Antwort `{"reset": true}`.
Er steht in derselben Liste wie die übrigen 30 Befehle; der Schema-Test prüft,
dass er `entry_id` annimmt.

## Installation

1. HACS → UltimateControl → Update auf **1.9.2**.
2. Home Assistant neu starten.
3. Browser mit **Strg+F5** neu laden.

## Geprüft

* 228 Tests grün (neu: `test_the_reset_command_carries_the_entry_id`).
* `cardcheck` prüft zusätzlich, dass `#machineReset` und „⟲ Reset" im Kopf
  stehen.
* `cardscroll`, `playlistcheck`, `csdblistflow`, `sidflowflow` – ok.
