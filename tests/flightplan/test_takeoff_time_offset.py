from __future__ import annotations

from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import Any, cast

from PySide6.QtWidgets import QApplication, QLabel

from game.ato.flightplans.flightplan import FlightPlan
from game.ato.flighttype import FlightType
from game.ato.starttype import StartType
from game.ato.traveltime import TotEstimator
from game.settings import Settings
from game.settings.settings import CAMPAIGN_DOCTRINE_PAGE, GENERAL_SECTION
from qt_ui.windows.mission.QPackageDialog import PackageTotTimelineStrip
from qt_ui.windows.settings.QSettingsWindow import AutoSettingsLayout


class _DummyFlightPlan(FlightPlan[Any]):
    def __init__(self, flight: Any, tot: datetime, travel_minutes: int = 15) -> None:
        self.flight = flight
        self._tot = tot
        self._travel = timedelta(minutes=travel_minutes)
        self._tot_offset = timedelta()

    @property
    def tot(self) -> datetime:
        return self._tot + self._tot_offset

    @property
    def tot_offset(self) -> timedelta:
        return self._tot_offset

    @tot_offset.setter
    def tot_offset(self, offset: timedelta) -> None:
        self._tot_offset = offset

    @property
    def tot_waypoint(self) -> Any:
        return None

    def _travel_time_to_waypoint(self, destination: Any) -> timedelta:
        return self._travel

    @property
    def waypoints(self) -> list[Any]:
        return []

    @property
    def mission_begin_on_station_time(self) -> datetime | None:
        return self.tot

    @property
    def mission_departure_time(self) -> datetime:
        return self.tot

    @property
    def landing_time(self) -> datetime:
        return self.tot


def _make_flight(
    settings: Settings,
    *,
    start_type: StartType = StartType.COLD,
    client_count: int = 1,
    is_fleet: bool = False,
    is_fob: bool = False,
    is_offmap: bool = False,
) -> Any:
    return SimpleNamespace(
        start_type=start_type,
        client_count=client_count,
        departure=SimpleNamespace(
            is_fleet=is_fleet, is_fob=is_fob, is_offmap=is_offmap
        ),
        coalition=SimpleNamespace(game=SimpleNamespace(settings=settings)),
        flight_type=FlightType.STRIKE,
        callsign=SimpleNamespace(name="Enfield", nr=1),
        custom_name=None,
        unit_type=SimpleNamespace(display_name="F-16CM"),
        state=SimpleNamespace(is_waiting_for_start=True),
    )


def test_default_cold_player_takeoff_lead_is_18_minutes() -> None:
    settings = Settings()
    flight = _make_flight(settings, start_type=StartType.COLD, client_count=1)
    tot = datetime(2026, 6, 1, 12, 0, 0)
    plan = _DummyFlightPlan(flight, tot, travel_minutes=15)

    assert plan.estimate_startup() == timedelta(minutes=10)
    assert plan.estimate_ground_ops() == timedelta(minutes=8)
    assert plan.estimate_startup() + plan.estimate_ground_ops() == timedelta(minutes=18)
    assert plan.takeoff_time() == datetime(2026, 6, 1, 11, 45, 0)
    assert plan.startup_time() == datetime(2026, 6, 1, 11, 26, 30)


def test_configurable_startup_and_ground_ops_offsets() -> None:
    settings = Settings()
    settings.player_startup_time = 4
    settings.ai_startup_time = 1
    settings.airfield_ground_ops_time = 3
    settings.fleet_fob_ground_ops_time = 1

    tot = datetime(2026, 6, 1, 12, 0, 0)
    now = datetime(2026, 6, 1, 11, 0, 0)

    player_af = _make_flight(settings, start_type=StartType.COLD, client_count=1)
    player_af_plan = _DummyFlightPlan(player_af, tot, travel_minutes=15)
    player_af.flight_plan = player_af_plan
    assert player_af_plan.estimate_startup() == timedelta(minutes=4)
    assert player_af_plan.estimate_ground_ops() == timedelta(minutes=3)
    assert player_af_plan.startup_time() == datetime(2026, 6, 1, 11, 37, 30)

    ai_cv = _make_flight(
        settings, start_type=StartType.COLD, client_count=0, is_fleet=True
    )
    ai_cv_plan = _DummyFlightPlan(ai_cv, tot, travel_minutes=10)
    ai_cv.flight_plan = ai_cv_plan
    assert ai_cv_plan.estimate_startup() == timedelta(minutes=1)
    assert ai_cv_plan.estimate_ground_ops() == timedelta(minutes=1)

    pkg = SimpleNamespace(flights=[player_af, ai_cv], time_over_target=tot)
    earliest = TotEstimator(cast(Any, pkg)).earliest_tot(now)
    assert earliest == now + timedelta(minutes=15 + 4 + 3, seconds=30)


def test_legacy_save_migration_defaults_takeoff_offsets() -> None:
    restored = Settings.__new__(Settings)
    restored.__setstate__({})
    assert restored.player_startup_time == 10
    assert restored.ai_startup_time == 2
    assert restored.airfield_ground_ops_time == 8
    assert restored.fleet_fob_ground_ops_time == 2


def test_package_tot_timeline_tooltip_reflects_custom_takeoff_offset() -> None:
    _app = QApplication.instance() or QApplication([])
    settings = Settings()
    settings.player_startup_time = 3
    settings.airfield_ground_ops_time = 2

    tot = datetime(2026, 6, 1, 12, 0, 0)
    flight = _make_flight(settings, start_type=StartType.COLD, client_count=1)
    flight.flight_plan = _DummyFlightPlan(flight, tot, travel_minutes=15)
    pkg = SimpleNamespace(flights=[flight], time_over_target=tot)

    strip = PackageTotTimelineStrip()
    strip.refresh(cast(Any, pkg), flight)

    labels = [
        strip.strip_layout.itemAt(i).widget()
        for i in range(strip.strip_layout.count())
        if isinstance(strip.strip_layout.itemAt(i).widget(), QLabel)
    ]
    assert labels
    tip = labels[0].toolTip()
    assert "Startup: 11:39:30" in tip
    assert "Takeoff: 11:45:00" in tip
    assert "TOT: 12:00:00" in tip

    sc = SimpleNamespace(settings=settings)
    layout = AutoSettingsLayout(
        CAMPAIGN_DOCTRINE_PAGE, GENERAL_SECTION, cast(Any, sc), lambda: None
    )
    assert layout.apply_filter("ground ops") >= 2
    assert layout.apply_filter("startup") >= 2
