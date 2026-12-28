"""Device type detection and its capabilities."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "device_type",
    Path(__file__).resolve().parents[1] / "custom_components" / "ultimatecontrol" / "device_type.py",
)
dt = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(dt)


def test_products_are_recognised():
    assert dt.detect_device_type({"product": "Ultimate 64"}) == dt.TYPE_ULTIMATE_64
    assert dt.detect_device_type({"product": "Ultimate 64 Elite"}) == dt.TYPE_ULTIMATE_64
    assert dt.detect_device_type({"product": "C64 Ultimate"}) == dt.TYPE_C64_ULTIMATE
    assert dt.detect_device_type({"product": "Ultimate-II+"}) == dt.TYPE_ULTIMATE_II_PLUS
    assert dt.detect_device_type({"product": "1541 Ultimate II+"}) == dt.TYPE_ULTIMATE_II_PLUS


def test_an_unknown_product_is_not_guessed():
    assert dt.detect_device_type({"product": "Something else"}) is None
    assert dt.detect_device_type({}) is None
    assert dt.detect_device_type(None) is None


def test_the_stored_type_wins_over_the_info():
    assert dt.resolve_device_type("c64_ultimate", {"product": "Ultimate II+"}) == "c64_ultimate"


def test_an_old_entry_is_detected_or_a_cartridge():
    assert dt.resolve_device_type(None, {"product": "Ultimate 64"}) == dt.TYPE_ULTIMATE_64
    assert dt.resolve_device_type(None, {}) == dt.TYPE_ULTIMATE_II_PLUS
    assert dt.resolve_device_type("nonsense", {}) == dt.TYPE_ULTIMATE_II_PLUS


def test_screen_mirror_is_only_for_the_new_c64_ultimate():
    assert dt.capabilities_for(dt.TYPE_ULTIMATE_II_PLUS)["screen_mirror"] is False
    assert dt.capabilities_for(dt.TYPE_ULTIMATE_64)["screen_mirror"] is False
    assert dt.capabilities_for(dt.TYPE_C64_ULTIMATE)["screen_mirror"] is True
    assert dt.capabilities_for("unknown")["screen_mirror"] is False
