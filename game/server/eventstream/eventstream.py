from __future__ import annotations

import asyncio
from asyncio import Queue
from collections.abc import Iterator
from contextlib import contextmanager

from game.sim import GameUpdateEvents


class EventStream:
    _queue: Queue[GameUpdateEvents] = Queue()
    _loop: asyncio.AbstractEventLoop | None = None

    @classmethod
    def drain(cls) -> None:
        while not cls._queue.empty():
            cls._queue.get_nowait()
            cls._queue.task_done()

    @classmethod
    async def put(cls, events: GameUpdateEvents) -> None:
        await cls._queue.put(events)

    @classmethod
    def put_nowait(cls, events: GameUpdateEvents) -> None:
        loop = cls._loop
        if loop is not None and loop.is_running() and not loop.is_closed():
            try:
                running = asyncio.get_running_loop()
            except RuntimeError:
                running = None
            if running is not loop:
                try:
                    loop.call_soon_threadsafe(cls._queue.put_nowait, events)
                except RuntimeError:
                    # Event loop closed concurrently during shutdown.
                    pass
                return
        # The queue has infinite size so this should never need to block anyway. If for
        # some reason the queue is full this will throw QueueFull.
        cls._queue.put_nowait(events)

    @classmethod
    async def get(cls) -> GameUpdateEvents:
        cls._loop = asyncio.get_running_loop()
        events = await cls._queue.get()
        cls._queue.task_done()
        return events

    @staticmethod
    @contextmanager
    def event_context() -> Iterator[GameUpdateEvents]:
        events = GameUpdateEvents()
        yield events
        EventStream.put_nowait(events)
