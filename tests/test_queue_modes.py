"""Shuffle and repeat of the folder queue."""

import asyncio
import importlib.util
import sys
from pathlib import Path

_PKG = Path(__file__).parents[1] / "custom_components" / "ultimatecontrol"


def _queue_module():
    spec = importlib.util.spec_from_file_location("uc_queue_modes", _PKG / "queue_player.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["uc_queue_modes"] = module
    spec.loader.exec_module(module)
    return module


def _player(module, count=3):
    played = []

    async def play(item):
        played.append(item.path)

    async def factory_coro():
        return None

    queue = module.QueuePlayer(play, factory=lambda coro: (coro.close(), None)[1])
    queue.replace([module.QueueItem(source="library", path=f"{i}.sid", length=10) for i in range(count)])
    return queue, played


def test_repeat_all_starts_again_after_the_last_tune():
    module = _queue_module()
    queue, played = _player(module)
    queue.repeat = "all"

    async def run():
        await queue.start()
        await queue.next()
        await queue.next()
        await queue.next()

    asyncio.run(run())
    assert played == ["0.sid", "1.sid", "2.sid", "0.sid"]


def test_without_repeat_the_queue_ends():
    module = _queue_module()
    queue, played = _player(module)

    async def run():
        await queue.start()
        await queue.next()
        await queue.next()
        await queue.next()

    asyncio.run(run())
    assert played == ["0.sid", "1.sid", "2.sid"]
    assert queue.state.playing is False


def test_repeat_one_replays_on_the_timer_but_a_skip_still_moves_on():
    module = _queue_module()
    queue, played = _player(module)
    queue.repeat = "one"

    async def run():
        await queue.start()
        await queue.next(auto=True)
        await queue.next()

    asyncio.run(run())
    assert played == ["0.sid", "0.sid", "1.sid"]


def test_shuffle_never_repeats_the_same_tune_twice_in_a_row():
    module = _queue_module()
    queue, played = _player(module, count=4)
    queue.shuffle = True

    async def run():
        await queue.start()
        for _ in range(30):
            await queue.next()

    asyncio.run(run())
    assert all(a != b for a, b in zip(played, played[1:]))
    assert len(set(played)) > 1
