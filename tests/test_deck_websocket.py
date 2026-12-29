"""Tests for the Deck View's websocket commands.

``deck_status`` bundles info, drives, queue and device type into one answer,
because the Deck draws its whole surface at once. ``drive_unmount`` ejects a
mounted image. Both are loaded by file path with Home Assistant stubbed, as
the other websocket tests do.
"""

from __future__ import annotations

import asyncio
import importlib.util
import sys
import types
from pathlib import Path

_PKG = Path(__file__).parents[1] / "custom_components" / "ultimatecontrol"


def _load(name: str, path: Path, stubs: dict[str, types.ModuleType]):
    for module_name, module in stubs.items():
        sys.modules[module_name] = module
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class FakeConnection:
    def __init__(self):
        self.result = None
        self.error = None

    def send_result(self, msg_id, result):
        self.result = result

    def send_error(self, msg_id, code, message):
        self.error = (code, message)


def _websocket_module(runtime, device_type=None):
    """Load websocket_api.py with Home Assistant stubbed out."""
    hass_mod = types.ModuleType("homeassistant.core")
    hass_mod.HomeAssistant = object
    hass_mod.callback = lambda f: f

    vol = types.ModuleType("voluptuous")
    for name in ("Required", "Optional", "In", "All", "Coerce", "Range"):
        setattr(vol, name, lambda *a, **k: a[0] if a else None)
    vol.Schema = object

    ws_mod = types.ModuleType("homeassistant.components.websocket_api")
    ws_mod.websocket_command = lambda *a, **k: (lambda f: f)
    ws_mod.async_response = lambda f: f
    ws_mod.async_register_command = lambda *a, **k: None
    ws_mod.ActiveConnection = object

    class ConnectionError(Exception):  # noqa: N818 - mirrors HA's own class
        def __init__(self, code, message):
            super().__init__(message)
            self.code = code

    ws_mod.ConnectionError = ConnectionError

    const = types.ModuleType("ultimatecontrol.const")
    const.DOMAIN = "ultimatecontrol"
    const.CONF_HOST = "host"
    const.CONF_PASSWORD = "password"
    const.CONF_PORT = "port"
    const.CONF_DEVICE_TYPE = "device_type"
    const.CONF_FAVORITES_FOLDER = "favorites_folder"
    const.CONF_FAVORITES_COPY = "favorites_copy"
    const.DEFAULT_PORT = 80
    const.SID_CACHE_DIR = "ultimatecontrol"

    api = types.ModuleType("ultimatecontrol.api")
    api.UltimateApi = object

    class UltimateApiError(Exception):
        pass

    class UltimateConnectionError(UltimateApiError):
        pass

    api.UltimateApiError = UltimateApiError
    api.UltimateConnectionError = UltimateConnectionError

    library = types.ModuleType("ultimatecontrol.library")
    library.SidLibrary = object

    class SidLibraryError(Exception):
        pass

    library.SidLibraryError = SidLibraryError

    device_type_mod = _load(
        "ultimatecontrol.device_type", _PKG / "device_type.py", {}
    )

    components = types.ModuleType("homeassistant.components")
    components.__path__ = []
    http_mod = types.ModuleType("homeassistant.components.http")
    http_mod.HomeAssistantView = object
    aiohttp_client = types.ModuleType("homeassistant.helpers.aiohttp_client")
    aiohttp_client.async_get_clientsession = lambda hass: None
    helpers = types.ModuleType("homeassistant.helpers")
    helpers.__path__ = []
    ha_root = types.ModuleType("homeassistant")
    ha_root.__path__ = []
    config_entries = types.ModuleType("homeassistant.config_entries")
    config_entries.ConfigEntry = object
    runtime_mod = types.ModuleType("ultimatecontrol.runtime_data")
    runtime_mod.UltimateControlRuntimeData = object

    pkg = types.ModuleType("ultimatecontrol")
    pkg.__path__ = [str(_PKG)]

    stubs = {
        "homeassistant": ha_root,
        "homeassistant.config_entries": config_entries,
        "ultimatecontrol.runtime_data": runtime_mod,
        "homeassistant.core": hass_mod,
        "homeassistant.components": components,
        "homeassistant.components.http": http_mod,
        "homeassistant.helpers": helpers,
        "homeassistant.helpers.aiohttp_client": aiohttp_client,
        "homeassistant.components.websocket_api": ws_mod,
        "voluptuous": vol,
        "ultimatecontrol.const": const,
        "ultimatecontrol.library": library,
        "ultimatecontrol.api": api,
        "ultimatecontrol.device_type": device_type_mod,
        "ultimatecontrol": pkg,
    }
    module = _load("ultimatecontrol.websocket_api", _PKG / "websocket_api.py", stubs)
    module._runtime = lambda hass, entry_id: runtime
    globals()["UltimateApiErrorStub"] = UltimateApiError

    # ws_deck_status fragt den gespeicherten Gerätetyp über den Entry ab.
    class _Entry:
        data = {"device_type": device_type}

    class _Entries:
        async_get_entry = staticmethod(lambda entry_id: _Entry())

    module.hass = types.SimpleNamespace(config_entries=_Entries())
    return module


class FakeApi:
    """Answers like the Ultimate: info always, drives as asked."""

    def __init__(self, info=None, drives=None, fail_drives=False):
        self._info = info or {}
        self._drives = drives or {}
        self._fail_drives = fail_drives
        self.unmounted = []

    async def async_get_info(self):
        return dict(self._info)

    async def async_get_drives(self):
        if self._fail_drives:
            raise UltimateApiErrorStub("501 not implemented")
        return dict(self._drives)

    async def async_unmount_drive(self, drive="a"):
        self.unmounted.append(drive)


class _State:
    def __init__(self, state):
        self.__dict__.update(
            {
                "title": "",
                "playing": False,
                "index": -1,
                "count": 0,
                "remaining": None,
                "ends_at": None,
                "items": [],
            }
        )
        self.__dict__.update(state)

    def as_dict(self):
        return dict(self.__dict__)


class _Queue:
    def __init__(self, state):
        self.state = _State(state)


def _runtime(api, queue_state=None):
    return types.SimpleNamespace(
        api=api,
        queue=_Queue(queue_state or {}),
        last_played={"name": "Commando.sid", "song": 1, "songs": 4},
    )


def _hass(module):
    return types.SimpleNamespace(
        config=types.SimpleNamespace(config_dir="/config"),
        data={},
        config_entries=module.hass.config_entries,
    )


def test_deck_status_bundles_info_drives_queue_and_type():
    api = FakeApi(
        info={"product": "C64 Ultimate", "firmware_version": "1.0"},
        drives={"drives": [{"drive": "a", "image": "/Usb0/Games.d64"}]},
    )
    runtime = _runtime(api, {"playing": True, "index": 2, "count": 5})
    module = _websocket_module(runtime, device_type="c64_ultimate")
    hass = _hass(module)
    connection = FakeConnection()
    asyncio.run(module.ws_deck_status(hass, connection, {"id": 7, "entry_id": "e1"}))

    result = connection.result
    assert result["info"]["product"] == "C64 Ultimate"
    assert result["device_type"] == "c64_ultimate"
    assert result["capabilities"]["screen_mirror"] is True
    assert result["drives"]["drives"][0]["image"] == "/Usb0/Games.d64"
    assert result["queue"]["count"] == 5
    assert result["current"]["name"] == "Commando.sid"


def test_deck_status_survives_drives_the_firmware_does_not_know():
    api = FakeApi(info={"product": "Ultimate II+"}, fail_drives=True)
    runtime = _runtime(api)
    module = _websocket_module(runtime, device_type="ultimate_ii_plus")
    hass = _hass(module)
    connection = FakeConnection()
    asyncio.run(module.ws_deck_status(hass, connection, {"id": 1, "entry_id": "e1"}))

    result = connection.result
    assert result["info"]["product"] == "Ultimate II+"
    assert result["drives"] == {}
    assert result["capabilities"]["screen_mirror"] is False


def test_deck_unmount_ejects_drive_a():
    api = FakeApi()
    runtime = _runtime(api)
    module = _websocket_module(runtime)
    hass = _hass(module)
    connection = FakeConnection()
    asyncio.run(
        module.ws_drive_unmount(hass, connection, {"id": 3, "entry_id": "e1", "drive": "a"})
    )
    assert connection.result == {"ejected": "a"}
    assert api.unmounted == ["a"]


def test_deck_unmount_reports_a_device_error():
    class Broken(FakeApi):
        async def async_unmount_drive(self, drive="a"):
            raise UltimateApiErrorStub("no media")

    api = Broken()
    runtime = _runtime(api)
    module = _websocket_module(runtime)
    hass = _hass(module)
    connection = FakeConnection()
    asyncio.run(
        module.ws_drive_unmount(hass, connection, {"id": 3, "entry_id": "e1", "drive": "b"})
    )
    assert connection.error[0] == "device_error"


# ---- favourites settings (gear page of the dashboard) ---------------------


class _Entry:
    def __init__(self, options=None):
        self.entry_id = "e1"
        self.options = dict(options or {})
        self.data = {}


class _FakeEntries:
    def __init__(self, entry):
        self.entry = entry
        self.updated = None

    def async_get_entry(self, entry_id):
        return self.entry

    def async_update_entry(self, entry, options=None, **kwargs):
        entry.options = dict(options)
        self.updated = options


def _fav_hass(entry, tmp_path):
    entries = _FakeEntries(entry)

    class _Hass:
        data = {}
        config_entries = entries
        config = types.SimpleNamespace(config_dir=str(tmp_path))

        async def async_add_executor_job(self, func, *args):
            return func(*args)

    return _Hass()


def test_favorites_settings_read_returns_the_stored_options():
    module = _websocket_module(_runtime(FakeApi()))
    entry = _Entry({"favorites_folder": "/config/fav", "favorites_copy": "SID/Fav"})
    connection = FakeConnection()
    asyncio.run(
        module.ws_favorites_settings(_fav_hass(entry, "."), connection, {"id": 1, "entry_id": "e1"})
    )
    assert connection.result == {"folder": "/config/fav", "copy": "SID/Fav"}


def test_favorites_settings_save_keeps_other_options_and_skips_the_reload(tmp_path):
    runtime = _runtime(FakeApi())
    module = _websocket_module(runtime)
    entry = _Entry({"scan_interval": 30})
    hass = _fav_hass(entry, tmp_path)
    connection = FakeConnection()
    asyncio.run(
        module.ws_favorites_settings_save(
            hass, connection, {"id": 2, "entry_id": "e1", "folder": "", "copy": "/SID/Fav/"}
        )
    )
    assert connection.error is None
    assert entry.options == {
        "scan_interval": 30,
        "favorites_folder": "",
        "favorites_copy": "SID/Fav",
    }
    assert runtime.favorites_copy == "SID/Fav"
    assert hass.data["ultimatecontrol_skip_reload_e1"] is True


def test_favorites_settings_save_refuses_a_missing_folder_and_a_path_escape(tmp_path):
    module = _websocket_module(_runtime(FakeApi()))
    entry = _Entry()
    hass = _fav_hass(entry, tmp_path)

    bad = FakeConnection()
    asyncio.run(
        module.ws_favorites_settings_save(
            hass, bad, {"id": 3, "entry_id": "e1", "folder": str(tmp_path / "nope"), "copy": ""}
        )
    )
    assert bad.error[0] == "invalid"

    escape = FakeConnection()
    asyncio.run(
        module.ws_favorites_settings_save(
            hass, escape, {"id": 4, "entry_id": "e1", "folder": "", "copy": "../outside"}
        )
    )
    assert escape.error[0] == "invalid"
    assert entry.options == {}
