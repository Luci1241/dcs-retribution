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


def test_waypoints_set_position_marshals_update_tot_on_qt_thread(
    capsys: pytest.CaptureFixture[str],
) -> None:
    from unittest.mock import patch
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication
    from dcs.terrain import Caucasus
    from game.server.leaflet import LeafletPoint
    from game.server.waypoints import routes as wp_routes

    _app = QApplication.instance() or QApplication([])
    waypoint = SimpleNamespace(
        position=None,
        waypoint_type=SimpleNamespace(name="NAV"),
    )
    flight = MagicMock(
        blue=True,
        flight_plan=SimpleNamespace(waypoints=[waypoint]),
        package=SimpleNamespace(waypoints=None, primary_flight=None, flights=[]),
    )
    game = SimpleNamespace(
        theater=SimpleNamespace(terrain=Caucasus()),
        db=SimpleNamespace(flights=SimpleNamespace(get=lambda _fid: flight)),
    )
    fake_pkg_model = MagicMock()
    fake_game_model = SimpleNamespace(
        ato_model_for=lambda _b: SimpleNamespace(
            find_matching_package_model=lambda _p: fake_pkg_model
        )
    )
    with (
        patch.object(wp_routes.GameContext, "get_model", return_value=fake_game_model),
        patch.object(wp_routes, "update_package_waypoints_if_primary_flight"),
        patch("game.server.EventStream.put_nowait"),
        patch("PySide6.QtCore.QMetaObject.invokeMethod") as mock_invoke,
    ):
        wp_routes.set_position(
            MagicMock(),
            1,
            LeafletPoint(lat=42.0, lng=42.0),
            cast(Any, game),
        )
        mock_invoke.assert_called_once_with(
            fake_pkg_model, "update_tot", Qt.ConnectionType.QueuedConnection
        )
        fake_pkg_model.update_tot.assert_not_called()
    assert "AttributeError" not in capsys.readouterr().err
