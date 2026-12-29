"""Which kind of Ultimate a device is, and what that kind can do.

``/v1/info`` names the product ("Ultimate 64", "C64 Ultimate", "Ultimate-II+").
The config flow reads it; when it is unfamiliar the user picks the type from a
dropdown. The type is stored in the entry, so the dashboard can show only what
the hardware supports - the screen mirror needs an Ultimate 64 or a C64
Ultimate, the cartridge (Ultimate II+) has no video output.
"""

from __future__ import annotations

from typing import Any

TYPE_ULTIMATE_II_PLUS = "ultimate_ii_plus"
TYPE_ULTIMATE_64 = "ultimate_64"
TYPE_C64_ULTIMATE = "c64_ultimate"

DEVICE_TYPES = (TYPE_ULTIMATE_II_PLUS, TYPE_ULTIMATE_64, TYPE_C64_ULTIMATE)

# The virtual SID player has no hardware and no address: it plays the library
# in the browser. It is not a choice of the device-type dropdown.
TYPE_SID_PLAYER = "sid_player"

DEVICE_TYPE_LABELS = {
    TYPE_ULTIMATE_II_PLUS: "1541 Ultimate-II+ (cartridge)",
    TYPE_ULTIMATE_64: "Ultimate 64",
    TYPE_C64_ULTIMATE: "C64 Ultimate",
    TYPE_SID_PLAYER: "SID Player (virtual)",
}

# Only expose capabilities confirmed for this project so far. The screen
# mirror is specific to the new C64 Ultimate; it does not apply to the
# cartridge or to the older Ultimate 64.
CAPABILITIES: dict[str, dict[str, bool]] = {
    TYPE_ULTIMATE_II_PLUS: {"screen_mirror": False},
    TYPE_ULTIMATE_64: {"screen_mirror": False},
    TYPE_C64_ULTIMATE: {"screen_mirror": True},
    TYPE_SID_PLAYER: {"screen_mirror": False},
}


def detect_device_type(info: dict[str, Any] | None) -> str | None:
    """Return the device type named by ``/v1/info``, or None when unclear."""
    product = str((info or {}).get("product") or "").lower()
    if not product:
        return None
    compact = product.replace("-", " ").replace("_", " ")
    if "c64 ultimate" in compact or "c64u" in compact:
        return TYPE_C64_ULTIMATE
    if "ultimate 64" in compact or "u64" in compact:
        return TYPE_ULTIMATE_64
    if "ultimate ii" in compact or "1541" in compact:
        return TYPE_ULTIMATE_II_PLUS
    return None


def resolve_device_type(stored: str | None, info: dict[str, Any] | None) -> str:
    """Return the type of a device: the stored choice, else the detected one.

    Entries made before 1.10.1 store nothing; they are detected from the info
    and fall back to the cartridge, which was the only supported hardware.
    """
    if stored in DEVICE_TYPES or stored == TYPE_SID_PLAYER:
        return stored
    return detect_device_type(info) or TYPE_ULTIMATE_II_PLUS


def capabilities_for(device_type: str) -> dict[str, bool]:
    """Return the capability flags of a device type."""
    return dict(CAPABILITIES.get(device_type, CAPABILITIES[TYPE_ULTIMATE_II_PLUS]))
