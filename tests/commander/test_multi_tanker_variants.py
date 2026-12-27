from __future__ import annotations

from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import Any, cast

from game.ato.comm_plan import build_comm_plan_preview
from game.ato.flighttype import FlightType
from game.ato.refueling import (
    RefuelSystem,
    is_tanker_compatible,
    receiver_refuel_system,
    tanker_refuel_system,
)
from game.commander.tasks.compound.refuelingsupport import PlanRefuelingSupport
from game.commander.tasks.primitive.refueling import PlanRefueling
from game.commander.theaterstate import TheaterState
from game.missiongenerator.missiondata import MissionData, TankerInfo
from game.radio.channels import CommonRadioChannelAllocator
from game.radio.radios import MHz
from game.theater.player import Player


def _fake_ac(dcs_id: str, variant_id: str, refuel_prio: int = 0) -> Any:
    return SimpleNamespace(
        dcs_unit_type=SimpleNamespace(
            id=dcs_id,
            panel_radio={
                1: {"channels": {i: 251.0 for i in range(1, 21)}},
                2: {"channels": {i: 127.5 for i in range(1, 21)}},
            },
        ),
        variant_id=variant_id,
        display_name=variant_id,
        task_priorities=(
            {FlightType.REFUELING: refuel_prio} if refuel_prio >= 0 else {}
        ),
    )


def test_boom_and_drogue_compatibility_matrix() -> None:
    kc135 = _fake_ac("KC-135", "KC-135 Stratotanker", 50)
    mprs = _fake_ac("KC135MPRS", "KC-135 Stratotanker MPRS", 40)
    s3b = _fake_ac("S-3B Tanker", "S-3B Tanker", 0)
    f16 = _fake_ac("F-16C_50", "F-16V PoBit")
    f15ex = _fake_ac("F-15EX", "F-15EX Eagle II")
    f22 = _fake_ac("F-22A", "F-22A Raptor")
    f18 = _fake_ac("FA-18C_hornet", "F/A-18C Hornet (Lot 20)")

    assert tanker_refuel_system(kc135) is RefuelSystem.BOOM
    assert tanker_refuel_system(mprs) is RefuelSystem.DROGUE
    assert tanker_refuel_system(s3b) is RefuelSystem.DROGUE

    assert receiver_refuel_system(f16) is RefuelSystem.BOOM
    assert receiver_refuel_system(f15ex) is RefuelSystem.BOOM
    assert receiver_refuel_system(f22) is RefuelSystem.BOOM
    assert receiver_refuel_system(f18) is RefuelSystem.DROGUE

    assert is_tanker_compatible(f16, kc135) is True
    assert is_tanker_compatible(f16, mprs) is False
    assert is_tanker_compatible(f16, s3b) is False
    assert is_tanker_compatible(f18, mprs) is True
    assert is_tanker_compatible(f18, s3b) is True
    assert is_tanker_compatible(f18, kc135) is False


def test_theater_tanker_types_includes_kc135_and_mprs_leaves_s3b_for_recovery() -> None:
    kc135 = _fake_ac("KC-135", "KC-135 Stratotanker", 50)
    mprs = _fake_ac("KC135MPRS", "KC-135 Stratotanker MPRS", 40)
    s3b = _fake_ac("S-3B Tanker", "S-3B Tanker", 0)

    coalition = SimpleNamespace(
        air_wing=SimpleNamespace(
            auto_assignable_for_task=lambda task: iter(
                [
                    SimpleNamespace(aircraft=kc135),
                    SimpleNamespace(aircraft=mprs),
                    SimpleNamespace(aircraft=s3b),
                ]
            )
        )
    )
    types = TheaterState._theater_tanker_types(cast(Any, coalition))
    assert [ac.variant_id for ac in types] == [
        "KC-135 Stratotanker",
        "KC-135 Stratotanker MPRS",
    ]

    # Fallback: if only S-3B exists, it is still returned.
    s3b_only = SimpleNamespace(
        air_wing=SimpleNamespace(
            auto_assignable_for_task=lambda task: iter([SimpleNamespace(aircraft=s3b)])
        )
    )
    assert [
        ac.variant_id for ac in TheaterState._theater_tanker_types(cast(Any, s3b_only))
    ] == ["S-3B Tanker"]


def test_plan_refueling_support_and_rebuild_subtraction_per_variant() -> None:
    kc135 = _fake_ac("KC-135", "KC-135 Stratotanker", 50)
    mprs = _fake_ac("KC135MPRS", "KC-135 Stratotanker MPRS", 40)

    class _Target:
        name = "Al Dhafra"

    target = _Target()

    state = SimpleNamespace(
        refueling_targets=[target],
        refueling_types={target: [kc135, mprs]},
        recovery_targets={},
        barcaps_needed={},
        aewc_targets=[],
        enemy_air_defenses=[],
        enemy_ships=[],
        strike_targets=[],
        oca_targets=[],
        enemy_battle_positions={},
        enemy_convoys=[],
        enemy_shipping=[],
        context=SimpleNamespace(
            settings=SimpleNamespace(aircraft_per_recovery_tanker=4)
        ),
    )

    methods = list(PlanRefuelingSupport().each_valid_method(cast(Any, state)))
    assert len(methods) == 2
    assert isinstance(methods[0][0], PlanRefueling)
    assert methods[0][0].preferred_type is kc135
    assert isinstance(methods[1][0], PlanRefueling)
    assert methods[1][0].preferred_type is mprs

    # Applying one variant removes only that variant, keeping the target active for the second.
    task0 = methods[0][0]
    task0.package = None
    task0.apply_effects(cast(Any, state))
    assert target in state.refueling_targets
    assert state.refueling_types[target] == [mprs]

    # Applying the second variant removes the target completely.
    task1 = methods[1][0]
    task1.package = None
    task1.apply_effects(cast(Any, state))
    assert target not in state.refueling_targets
    assert state.refueling_types[target] == []


def test_mission_data_tanker_binding_and_radio_channel_filtering() -> None:
    now = datetime(2026, 6, 1, 12, 0, 0)
    kc135_info = TankerInfo(
        group_name="Blue KC-135",
        callsign="Texaco 1",
        freq=MHz(251),
        blue=Player.BLUE,
        variant="KC-135 Stratotanker",
        tacan=None,
        start_time=now,
        end_time=now + timedelta(hours=1),
        refuel_system=RefuelSystem.BOOM,
        is_recovery=False,
    )
    mprs_info = TankerInfo(
        group_name="Blue MPRS",
        callsign="Shell 1",
        freq=MHz(252),
        blue=Player.BLUE,
        variant="KC-135 Stratotanker MPRS",
        tacan=None,
        start_time=now,
        end_time=now + timedelta(hours=1),
        refuel_system=RefuelSystem.DROGUE,
        is_recovery=False,
    )
    red_il78_info = TankerInfo(
        group_name="Red IL-78",
        callsign="Arco 1",
        freq=MHz(253),
        blue=Player.RED,
        variant="IL-78M",
        tacan=None,
        start_time=now,
        end_time=now + timedelta(hours=1),
        refuel_system=RefuelSystem.DROGUE,
        is_recovery=False,
    )

    f16_ac = _fake_ac("F-16C_50", "F-16V PoBit")
    f18_ac = _fake_ac("FA-18C_hornet", "F/A-18C Hornet (Lot 20)")

    assigned_f16: list[Any] = []
    assigned_f18: list[Any] = []

    def _make_flight_data(group_name: str, ac: Any, assigned: list[Any]) -> Any:
        return SimpleNamespace(
            group_name=group_name,
            flight_type=FlightType.STRIKE,
            aircraft_type=ac,
            friendly=Player.BLUE,
            package=SimpleNamespace(frequency=MHz(260)),
            departure=SimpleNamespace(atc=None),
            arrival=SimpleNamespace(atc=None),
            divert=None,
            intra_flight_channel=MHz(270),
            client_units=[],
            squadron=SimpleNamespace(radio_presets={}),
            num_radio_channels=lambda _r: 20,
            assign_channel=lambda r, ch, freq: assigned.append((r, ch, freq)),
        )

    f16_fd = _make_flight_data("F-16 Flight", f16_ac, assigned_f16)
    f18_fd = _make_flight_data("F-18 Flight", f18_ac, assigned_f18)

    md = MissionData(
        tankers=[kc135_info, mprs_info, red_il78_info],
        flights=[f16_fd, f18_fd],
    )
    md.bind_compatible_tankers_for_flights()

    assert md.tanker_for_group("Blue KC-135") is kc135_info
    assert md.tanker_for_group("Blue MPRS") is mprs_info
    assert md.tanker_for_group("F-16 Flight") is kc135_info
    assert md.tanker_for_group("F-18 Flight") is mprs_info

    allocator = CommonRadioChannelAllocator(
        inter_flight_radio_index=1, intra_flight_radio_index=2
    )
    allocator.assign_channels_for_flight(f16_fd, md)
    allocator.assign_channels_for_flight(f18_fd, md)

    f16_freqs = {freq for _, _, freq in assigned_f16}
    f18_freqs = {freq for _, _, freq in assigned_f18}
    assert MHz(251) in f16_freqs
    assert MHz(252) not in f16_freqs
    assert MHz(253) not in f16_freqs
    assert MHz(252) in f18_freqs
    assert MHz(251) not in f18_freqs
    assert MHz(253) not in f18_freqs


def test_comm_plan_preview_tags_and_sorts_compatible_tankers() -> None:
    kc135_ac = _fake_ac("KC-135", "KC-135 Stratotanker", 50)
    mprs_ac = _fake_ac("KC135MPRS", "KC-135 Stratotanker MPRS", 40)
    s3b_ac = _fake_ac("S-3B Tanker", "S-3B Tanker", 0)
    f18_ac = _fake_ac("FA-18C_hornet", "F/A-18C Hornet (Lot 20)")

    tanker_boom = SimpleNamespace(
        flight_type=FlightType.REFUELING,
        unit_type=kc135_ac,
        callsign=SimpleNamespace(name="Texaco", nr=1),
        custom_name=None,
        frequency=MHz(251),
        tacan="11Y",
    )
    tanker_drogue = SimpleNamespace(
        flight_type=FlightType.REFUELING,
        unit_type=mprs_ac,
        callsign=SimpleNamespace(name="Shell", nr=1),
        custom_name=None,
        frequency=MHz(252),
        tacan="12Y",
    )
    tanker_recovery = SimpleNamespace(
        flight_type=FlightType.RECOVERY,
        unit_type=s3b_ac,
        callsign=SimpleNamespace(name="Arco", nr=1),
        custom_name=None,
        frequency=MHz(253),
        tacan="13Y",
    )

    coalition = SimpleNamespace(
        ato=SimpleNamespace(
            packages=[
                SimpleNamespace(flights=[tanker_boom]),
                SimpleNamespace(flights=[tanker_drogue]),
                SimpleNamespace(flights=[tanker_recovery]),
            ]
        ),
        faction=SimpleNamespace(has_jtac=False),
    )
    cp = SimpleNamespace(name="CVN-73", is_fleet=True)
    flight = SimpleNamespace(
        callsign=SimpleNamespace(name="Chevy", nr=1),
        custom_name=None,
        unit_type=f18_ac,
        frequency=MHz(265),
        tacan=None,
        package=SimpleNamespace(
            package_description="Strike", custom_name=None, frequency=MHz(260)
        ),
        departure=cp,
        arrival=cp,
        divert=None,
        coalition=coalition,
    )
    game = SimpleNamespace(
        theater=SimpleNamespace(conflicts=lambda: []),
        settings=SimpleNamespace(plugins={}),
    )

    preview = build_comm_plan_preview(cast(Any, flight), cast(Any, game))
    assert "Shell 1 (KC-135 Stratotanker MPRS) [Drogue]" in preview
    assert "Arco 1 (S-3B Tanker) [Drogue] [Recovery]" in preview
    assert "Texaco 1 (KC-135 Stratotanker) [Boom] [Incompatible]" in preview
    # Compatible drogue tankers must appear before incompatible boom tanker.
    assert preview.index("Shell 1") < preview.index("Texaco 1")
    assert preview.index("Arco 1") < preview.index("Texaco 1")
