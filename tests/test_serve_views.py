"""Several entries share the card views: they must be registered only once.

Home Assistant refuses a second view on the same route, so a second device
would fail to set up ("Error setting up entry").
"""

from __future__ import annotations

import re
from pathlib import Path

SOURCE = (
    Path(__file__).parents[1] / "custom_components" / "ultimatecontrol" / "__init__.py"
).read_text(encoding="utf-8")


def _serve_body() -> str:
    match = re.search(r"def _async_serve_panel\(.*?\n\n\n", SOURCE, re.S)
    assert match
    return match.group(0)


def test_both_views_sit_inside_the_register_once_guard():
    body = _serve_body()
    guard = body.index("if not hass.data.get")
    for view in ("PanelView()", "DeckView()"):
        line = next(ln for ln in body.splitlines() if view in ln)
        assert body.index(line) > guard
        assert line.startswith("        "), f"{view} must be indented under the guard"


def test_the_flag_is_set_once_after_registering():
    assert _serve_body().count("_panel_served\"] = True") == 1
