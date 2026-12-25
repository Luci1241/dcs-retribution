"""Background initialization and synchronization guard for pydcs LiveryCache."""

from __future__ import annotations

import logging
import threading

from dcs.liveries.liverycache import LiveryCache

_lock = threading.Lock()
_ready = threading.Event()
_started = False


def _populate() -> None:
    try:
        LiveryCache.cache()
    except Exception:
        logging.exception("Background LiveryCache scan failed")
    finally:
        _ready.set()


def start_livery_cache_background() -> None:
    global _started
    with _lock:
        if _started:
            return
        _started = True
        thread = threading.Thread(target=_populate, name="livery-cache", daemon=True)
        thread.start()


def ensure_liveries_loaded() -> None:
    start_livery_cache_background()
    _ready.wait()
