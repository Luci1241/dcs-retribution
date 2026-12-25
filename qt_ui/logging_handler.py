import collections
import logging
import typing

LogHook = typing.Callable[[str], None]


class HookableInMemoryHandler(logging.Handler):
    """Hookable in-memory logging handler for logs window"""

    _lines: collections.deque[str]
    _hook: typing.Optional[typing.Callable[[str], None]]

    def __init__(self, *args, **kwargs):
        super(HookableInMemoryHandler, self).__init__(*args, **kwargs)
        self._lines = collections.deque(maxlen=10_000)
        self._hook = None

    @property
    def log(self) -> str:
        if not self._lines:
            return ""
        return "\n".join(self._lines) + "\n"

    def emit(self, record):
        msg = self.format(record)
        self._lines.append(msg)
        if self._hook is not None:
            self._hook(msg)

    def write(self, m):
        pass

    def clearLog(self) -> None:
        self._lines.clear()

    def setHook(self, hook: typing.Callable[[str], None]) -> None:
        self._hook = hook

    def clearHook(self) -> None:
        self._hook = None
