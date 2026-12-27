from __future__ import annotations

import pickle
from types import SimpleNamespace
from typing import Any, cast

import pytest
from dcs.forcedoptions import ForcedOptions
from dcs.mission import Mission
from dcs.task import SetUnlimitedFuelCommand
from PySide6.QtWidgets import QApplication, QComboBox

from game.ato.flighttype import FlightType
from game.missiongenerator.aircraft.aircraftbehavior import AircraftBehavior
from game.missiongenerator.forcedoptionsgenerator import ForcedOptionsGenerator
from game.missiongenerator.missiondata import MissionData
from game.settings import Settings
from game.settings.settings import DIFFICULTY_PAGE, MISSION_RESTRICTIONS_SECTION
from qt_ui.windows.settings.QSettingsWindow import AutoSettingsLayout


def _fake_game(settings: Settings) -> Any:
    return SimpleNamespace(
        settings=settings,
        blue=SimpleNamespace(faction=SimpleNamespace(unrestricted_satnav=False)),
        red=SimpleNamespace(faction=SimpleNamespace(unrestricted_satnav=False)),
    )


def test_forced_options_defaults_leave_preferences_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        ForcedOptionsGenerator, "load_forced_options", staticmethod(lambda: {})
    )
    mission = Mission()
    settings = Settings()

    ForcedOptionsGenerator(mission, _fake_game(settings)).generate()

    fo = mission.forced_options
    assert fo.immortal is None
    assert fo.fuel is None
    assert fo.weapons is None
    assert fo.labels is None
    assert fo.external_views is None
    assert fo.battle_damage_assessment is None
    assert fo.easy_communication is None


def test_forced_options_enforced_values_and_bda(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        ForcedOptionsGenerator, "load_forced_options", staticmethod(lambda: {})
    )
    mission = Mission()
    settings = Settings()
    settings.immortal = True
    settings.unlimited_fuel = True
    settings.unlimited_weapons = False
    settings.labels = "Full"
    settings.external_views_allowed = True
    settings.battle_damage_assessment = True

    ForcedOptionsGenerator(mission, _fake_game(settings)).generate()

    d = mission.forced_options.dict()
    assert d["immortal"] is True
    assert d["fuel"] is True
    assert d["weapons"] is False
    assert d["labels"] == ForcedOptions.Labels.Full.value
    assert d["externalViews"] is True
    assert d["RBDAI"] is True


def test_forced_options_player_preference_preserves_forced_options_lua(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        ForcedOptionsGenerator,
        "load_forced_options",
        staticmethod(
            lambda: {
                "immortal": False,
                "fuel": False,
                "weapons": False,
                "externalViews": False,
                "RBDAI": True,
                "easyCommunication": False,
            }
        ),
    )
    mission = Mission()
    settings = Settings()  # all None / "Player preference"

    ForcedOptionsGenerator(mission, _fake_game(settings)).generate()

    fo = mission.forced_options
    assert fo.immortal is False
    assert fo.fuel is False
    assert fo.weapons is False
    assert fo.external_views is False
    assert fo.battle_damage_assessment is True
    assert fo.easy_communication is False


def test_legacy_settings_migration_preserves_old_defaults() -> None:
    legacy_state: dict[str, Any] = {
        "labels": "Full",
        "external_views_allowed": True,
        "ai_unlimited_fuel": True,
    }
    restored = Settings.__new__(Settings)
    restored.__setstate__(legacy_state)

    assert restored.labels == "Player preference"
    assert restored.external_views_allowed is None
    assert restored.immortal is None
    assert restored.unlimited_fuel is None
    assert restored.unlimited_weapons is None
    assert restored.ai_unlimited_fuel is True


def test_legacy_settings_migration_preserves_explicit_false_external_views() -> None:
    legacy_state: dict[str, Any] = {
        "labels": "Dot Only",
        "external_views_allowed": False,
    }
    restored = Settings.__new__(Settings)
    restored.__setstate__(legacy_state)

    assert restored.labels == "Dot Only"
    assert restored.external_views_allowed is False


def test_new_settings_pickle_roundtrip_keeps_explicit_full_and_true() -> None:
    settings = Settings()
    settings.labels = "Full"
    settings.external_views_allowed = True
    settings.immortal = False
    settings.unlimited_fuel = False
    settings.unlimited_weapons = True

    restored = pickle.loads(pickle.dumps(settings))
    assert restored.labels == "Full"
    assert restored.external_views_allowed is True
    assert restored.immortal is False
    assert restored.unlimited_fuel is False
    assert restored.unlimited_weapons is True


def test_pr991_ai_wingman_unlimited_fuel_preserved_when_global_fuel_off(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        ForcedOptionsGenerator, "load_forced_options", staticmethod(lambda: {})
    )
    settings = Settings()
    settings.unlimited_fuel = False
    settings.ai_unlimited_fuel = True
    settings.ai_vertical_takoff_landing = False
    settings.ai_jettison_empty_tanks = False

    mission = Mission()
    ForcedOptionsGenerator(mission, _fake_game(settings)).generate()
    assert mission.forced_options.fuel is False

    flight = SimpleNamespace(
        client_count=1,
        is_helo=False,
        flight_type=FlightType.STRIKE,
        squadron=SimpleNamespace(
            coalition=SimpleNamespace(game=SimpleNamespace(settings=settings))
        ),
        coalition=SimpleNamespace(game=SimpleNamespace(settings=settings)),
        flight_plan=SimpleNamespace(layout=SimpleNamespace()),
        state=SimpleNamespace(is_at_ip=True, in_combat=False),
    )
    point0 = SimpleNamespace(tasks=[])
    group = SimpleNamespace(points=[point0], units=[])

    behavior = AircraftBehavior(FlightType.STRIKE, MissionData())
    behavior.configure_behavior(cast(Any, flight), cast(Any, group))

    assert any(
        isinstance(task, SetUnlimitedFuelCommand) for task in point0.tasks
    ), "PR #991 AI wingman SetUnlimitedFuelCommand must survive global unlimited_fuel=False"


def test_settings_window_auto_layout_search_and_update_for_forced_options() -> None:
    _app = QApplication.instance() or QApplication([])
    settings = Settings()
    sc = SimpleNamespace(settings=settings)
    layout = AutoSettingsLayout(
        DIFFICULTY_PAGE,
        MISSION_RESTRICTIONS_SECTION,
        cast(Any, sc),
        lambda: None,
    )

    for query in [
        "immortal",
        "unlimited fuel",
        "unlimited weapons",
        "BDA",
        "external views",
        "labels",
    ]:
        assert layout.apply_filter(query) >= 1, f"Live search missed query {query!r}"

    settings.immortal = True
    settings.unlimited_fuel = False
    settings.unlimited_weapons = None
    settings.external_views_allowed = True
    settings.battle_damage_assessment = False
    settings.labels = "Full"
    layout.update_from_settings()

    assert cast(QComboBox, layout.settings_map["immortal"]).currentData() is True
    assert cast(QComboBox, layout.settings_map["unlimited_fuel"]).currentData() is False
    assert (
        cast(QComboBox, layout.settings_map["unlimited_weapons"]).currentData() is None
    )
    assert (
        cast(QComboBox, layout.settings_map["external_views_allowed"]).currentData()
        is True
    )
    assert (
        cast(QComboBox, layout.settings_map["battle_damage_assessment"]).currentData()
        is False
    )
    assert cast(QComboBox, layout.settings_map["labels"]).currentData() == "Full"
