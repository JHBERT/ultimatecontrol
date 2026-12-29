"""The favourites settings moved to the dashboard: no longer in the device options."""

from __future__ import annotations

import json
from pathlib import Path

PKG = Path(__file__).parents[1] / "custom_components" / "ultimatecontrol"


def test_options_flow_no_longer_asks_for_the_favourites():
    source = (PKG / "config_flow.py").read_text(encoding="utf-8")
    options = source[source.index("class UltimateControlOptionsFlow"):]
    assert "vol.Optional(\n                    CONF_FAVORITES" not in options
    assert "user_input.get(CONF_FAVORITES" not in options
    # stored values survive saving the other options
    assert "**dict(self.config_entry.options)" in options


def test_translations_have_no_favourites_labels_left():
    for name in ("strings.json", "translations/en.json"):
        text = (PKG / name).read_text(encoding="utf-8")
        json.loads(text)
        options = json.loads(text)["options"]["step"]["init"]
        assert "favorites_folder" not in options["data"]
        assert "favorites_copy" not in options["data"]
        assert "data_description" not in options
