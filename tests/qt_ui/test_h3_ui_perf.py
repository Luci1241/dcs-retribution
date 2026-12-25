from __future__ import annotations

import logging
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock

import pytest

from qt_ui.logging_handler import HookableInMemoryHandler
from qt_ui.models import AtoModel, PackageModel
from qt_ui.widgets.clientslots import MaxPlayerCount


def test_hookable_in_memory_handler_bounded_deque() -> None:
    handler = HookableInMemoryHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    seen: list[str] = []
    handler.setHook(seen.append)

    for i in range(10_050):
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg=f"line-{i}",
            args=(),
            exc_info=None,
        )
        handler.emit(record)

    lines = handler.log.splitlines()
    assert len(lines) == 10_000
    assert lines[0] == "line-50"
    assert lines[-1] == "line-10049"
    assert len(seen) == 10_050

    handler.clearHook()
    handler.clearLog()
    assert handler.log == ""


def test_max_player_count_avoids_acquiring_package_models(
    capsys: pytest.CaptureFixture[str],
) -> None:
    from PySide6.QtWidgets import QApplication

    _app = QApplication.instance() or QApplication([])
    p1 = SimpleNamespace(flights=[SimpleNamespace(client_count=2)])
    p2 = SimpleNamespace(flights=[SimpleNamespace(client_count=1)])
    fake_ato = SimpleNamespace(
        ato=SimpleNamespace(packages=[p1, p2]),
        client_slots_changed=MagicMock(),
    )

    def _boom() -> None:
        raise AssertionError("Should not acquire PackageModels")

    fake_ato.packages = property(lambda _self: _boom())
    widget = MaxPlayerCount(cast(AtoModel, fake_ato))
    assert widget.count_client_slots == 3
    assert "AttributeError" not in capsys.readouterr().err


def test_package_model_cleanup_disconnects_and_bounds_data_changed(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake_sim_update = MagicMock()
    game_model = SimpleNamespace(
        sim_controller=SimpleNamespace(sim_update=fake_sim_update)
    )
    pkg = SimpleNamespace(flights=[])
    model = PackageModel(cast(MagicMock, pkg), cast(MagicMock, game_model))
    fake_sim_update.connect.assert_called_once_with(model.on_sim_update)

    emitted: list[object] = []
    cast(Any, model).dataChanged.connect(lambda a, b: emitted.append((a, b)))
    model.on_sim_update(MagicMock())
    assert emitted == []

    model.cleanup()
    fake_sim_update.disconnect.assert_called_once_with(model.on_sim_update)
    assert "AttributeError" not in capsys.readouterr().err
