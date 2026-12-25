from __future__ import annotations

from types import SimpleNamespace
from typing import cast
from unittest.mock import MagicMock, patch

from game.commander.theaterstate import PersistentContext, TheaterState
from game.threatzones import ThreatZones


def _make_state(enemy_air_defenses: list[object]) -> TheaterState:
    context = cast(
        PersistentContext,
        SimpleNamespace(
            theater=MagicMock(),
            coalition=SimpleNamespace(opponent=SimpleNamespace(doctrine=MagicMock())),
        ),
    )
    return TheaterState(
        context=context,
        barcaps_needed={},
        active_front_lines=[],
        front_line_stances={},
        vulnerable_front_lines=[],
        aewc_targets=[],
        refueling_targets=[],
        recovery_targets={},
        enemy_air_defenses=enemy_air_defenses,  # type: ignore[arg-type]
        threatening_air_defenses=[],
        detecting_air_defenses=[],
        enemy_convoys=[],
        enemy_shipping=[],
        enemy_ships=[],
        enemy_battle_positions={},
        oca_targets=[],
        strike_targets=[],
        motorpool_targets={},
        enemy_barcaps=[],
        threat_zones=cast(ThreatZones, MagicMock()),
        vulnerable_control_points=[],
        control_point_priority_queue=[],
        priority_cp=None,
    )


def test_eliminate_air_defense_rebuilds_threat_zones_lazily() -> None:
    sam = MagicMock()
    state = _make_state([sam])
    state.add_detecting_air_defense(sam)
    state.add_detecting_air_defense(sam)
    assert state.detecting_air_defenses == [sam]

    sentinel_tz = cast(ThreatZones, MagicMock())
    with patch.object(
        ThreatZones, "for_threats", return_value=sentinel_tz
    ) as mock_build:
        state.eliminate_air_defense(sam)
        mock_build.assert_not_called()
        assert state.detecting_air_defenses == []
        assert state.threat_zones is sentinel_tz  # type: ignore[attr-defined]
        mock_build.assert_called_once()
        # Cached on subsequent reads.
        assert state.threat_zones is sentinel_tz  # type: ignore[attr-defined]
        mock_build.assert_called_once()
