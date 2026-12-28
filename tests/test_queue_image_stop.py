"""A demo or program on the device stops the playlist timer."""

from __future__ import annotations

import ast
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "custom_components" / "ultimatecontrol"
SOURCE = (BASE / "websocket_api.py").read_text(encoding="utf-8")


def _source(name: str) -> str:
    tree = ast.parse(SOURCE)
    return ast.get_source_segment(
        SOURCE,
        next(
            node
            for node in tree.body
            if isinstance(node, ast.AsyncFunctionDef) and node.name == name
        ),
    )


def test_the_image_command_stops_the_queue_before_its_mount():
    body = _source("ws_image_play")
    stop = body.index("queue_for(runtime).stop()")
    mount = body.index("async_mount_drive")
    assert stop < mount


def test_the_stop_is_announced_to_the_dashboards():
    body = _source("ws_image_play")
    stop = body.index("queue_for(runtime).stop()")
    notify = body.index("notify_queue(runtime)", stop)
    assert stop < notify
