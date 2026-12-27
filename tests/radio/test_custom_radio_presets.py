from __future__ import annotations

from copy import deepcopy
from types import SimpleNamespace
from typing import Any, cast

from dcs.helicopters import AH_64D_BLK_II
from dcs.planes import F_15C
from dcs.task import Modulation
from PySide6.QtWidgets import QApplication

from game.ato.comm_plan import build_comm_plan_preview
from game.ato.flight import Flight
from game.ato.flighttype import FlightType
from game.missiongenerator.aircraft.flightdata import FlightData
from game.missiongenerator.aircraft.flightgroupconfigurator import (
    FlightGroupConfigurator,
)
from game.missiongenerator.missiondata import MissionData
from game.radio.channels import ApacheChannelNamer, CommonRadioChannelAllocator
from game.radio.presets import (
    aircraft_fm_radio_id,
    aircraft_has_radio_panel,
    parse_preset_frequency,
    resolve_preset_radio_id,
)
from game.radio.radios import MHz, RadioRegistry
from game.theater.player import Player
from qt_ui.windows.QRadioPresetsDialog import QRadioPresetsDialog


def _apache_aircraft_stub() -> Any:
    return SimpleNamespace(
        display_name="AH-64D Apache Longbow",
        dcs_unit_type=AH_64D_BLK_II,
        channel_allocator=CommonRadioChannelAllocator(
            inter_flight_radio_index=2, intra_flight_radio_index=1
        ),
        channel_namer=ApacheChannelNamer,
        channel_name=ApacheChannelNamer.channel_name,
    )


def _fc3_aircraft_stub() -> Any:
    return SimpleNamespace(
        display_name="F-15C Eagle",
        dcs_unit_type=F_15C,
        channel_allocator=CommonRadioChannelAllocator(
            inter_flight_radio_index=1, intra_flight_radio_index=1
        ),
        channel_namer=ApacheChannelNamer,
        channel_name=ApacheChannelNamer.channel_name,
    )


class _FakeClientUnit:
    callsign_is_western = True

    def __init__(self, panel_radio: Any) -> None:
        self.radio = deepcopy(panel_radio) if panel_radio is not None else None

    def is_human(self) -> bool:
        return True

    def callsign_as_str(self) -> str:
        return "Pontiac11"

    def num_radio_channels(self, radio_id: int) -> int:
        if self.radio is None or radio_id not in self.radio:
            return 0
        return len(self.radio[radio_id]["channels"])

    def set_radio_channel_preset(
        self, radio_id: int, channel: int, frequency: float
    ) -> None:
        assert self.radio is not None
        self.radio[radio_id]["channels"][channel] = frequency


def test_parse_preset_frequency_and_apache_fm_radio_detection() -> None:
    apache = _apache_aircraft_stub()
    fc3 = _fc3_aircraft_stub()

    assert aircraft_has_radio_panel(apache) is True
    assert aircraft_fm_radio_id(apache) == 3
    assert aircraft_has_radio_panel(fc3) is False
    assert aircraft_fm_radio_id(fc3) is None

    f_fm = parse_preset_frequency("30.5 MHz FM")
    assert f_fm == MHz(30, 500, Modulation.FM)
    f_auto_fm = parse_preset_frequency(42.25)
    assert f_auto_fm.modulation is Modulation.FM
    assert f_auto_fm == MHz(42, 250, Modulation.FM)
    f_am = parse_preset_frequency("251.0 AM")
    assert f_am == MHz(251, 0, Modulation.AM)

    assert (
        resolve_preset_radio_id(
            "intra_flight",
            [f_fm],
            apache,
            intra_radio_index=1,
            inter_radio_index=2,
        )
        == 3
    )
    assert (
        resolve_preset_radio_id(
            "intra_flight",
            [f_fm],
            fc3,
            intra_radio_index=1,
            inter_radio_index=2,
        )
        is None
    )


def test_apache_vhf_fm_intra_flight_assigns_fm1_and_keeps_am_group_freq() -> None:
    apache = _apache_aircraft_stub()
    unit = _FakeClientUnit(AH_64D_BLK_II.panel_radio)
    fm_freq = MHz(30, 500, Modulation.FM)
    pkg_freq = MHz(255, 0, Modulation.AM)
    atc_freq = MHz(260, 0, Modulation.AM)

    fd = FlightData(
        package=cast(Any, SimpleNamespace(frequency=pkg_freq)),
        flight_type=FlightType.CAS,
        aircraft_type=apache,
        squadron=cast(Any, SimpleNamespace(radio_presets={"intra_flight": [fm_freq]})),
        units=[cast(Any, unit)],
        size=1,
        friendly=Player.BLUE,
        departure_delay=cast(Any, None),
        arrival=cast(Any, SimpleNamespace(atc=atc_freq)),
        departure=cast(Any, SimpleNamespace(atc=atc_freq)),
        divert=None,
        waypoints=[],
        intra_flight_channel=fm_freq,
        bingo_fuel=None,
        joker_fuel=None,
        laser_codes=[None],
        custom_name=None,
        group_name="Apache-1",
        radio_presets={"intra_flight": [fm_freq]},
    )

    allocator = CommonRadioChannelAllocator(
        inter_flight_radio_index=2, intra_flight_radio_index=1
    )
    allocator.assign_channels_for_flight(fd, MissionData())

    # FM1 (Radio 3) Ch 1 receives 30.5 MHz FM; UHF (Radio 2) still gets ATC & Package!
    assert unit.radio is not None
    assert unit.radio[3]["channels"][1] == 30.5
    assert fd.channel_for(fm_freq) is not None
    assert fd.channel_for(fm_freq).radio_id == 3  # type: ignore[union-attr]
    assert fd.channel_for(fm_freq).channel == 1  # type: ignore[union-attr]
    assert unit.radio[2]["channels"][1] == 260.0
    assert unit.radio[2]["channels"][2] == 255.0

    # Verify FlightGroupConfigurator keeps group.set_frequency() >= 100 MHz AM
    # even when intra-flight channel is 30.5 MHz FM!
    recorded_group_freqs: list[float] = []
    cfg = FlightGroupConfigurator.__new__(FlightGroupConfigurator)
    cfg.radio_registry = RadioRegistry()
    cfg.group = cast(
        Any, SimpleNamespace(set_frequency=lambda f: recorded_group_freqs.append(f))
    )
    cfg.flight = cast(
        Any,
        SimpleNamespace(
            frequency=None,
            package=SimpleNamespace(frequency=pkg_freq),
            flight_type=FlightType.CAS,
            client_count=1,
            effective_radio_presets=lambda: {"intra_flight": [fm_freq]},
            unit_type=apache,
        ),
    )
    returned_freq = cfg.setup_radios()
    assert returned_freq == fm_freq
    assert recorded_group_freqs == [255.0]


def test_aircraft_without_radio_panel_never_gets_invalid_presets() -> None:
    fc3 = _fc3_aircraft_stub()
    unit = _FakeClientUnit(None)
    fd = FlightData(
        package=cast(Any, SimpleNamespace(frequency=MHz(255))),
        flight_type=FlightType.BARCAP,
        aircraft_type=fc3,
        squadron=cast(
            Any,
            SimpleNamespace(
                radio_presets={"intra_flight": [MHz(30, 500, Modulation.FM)]}
            ),
        ),
        units=[cast(Any, unit)],
        size=1,
        friendly=Player.BLUE,
        departure_delay=cast(Any, None),
        arrival=cast(Any, SimpleNamespace(atc=MHz(260))),
        departure=cast(Any, SimpleNamespace(atc=MHz(260))),
        divert=None,
        waypoints=[],
        intra_flight_channel=MHz(251),
        bingo_fuel=None,
        joker_fuel=None,
        laser_codes=[None],
        custom_name=None,
        group_name="Eagle-1",
        radio_presets={"intra_flight": [MHz(30, 500, Modulation.FM)]},
    )
    allocator = CommonRadioChannelAllocator(
        inter_flight_radio_index=1, intra_flight_radio_index=1
    )
    allocator.assign_channels_for_flight(fd, MissionData())
    assert unit.radio is None
    assert fd.frequency_to_channel_map == {}


def test_flight_setstate_defaults_radio_presets_and_comm_plan_preview() -> None:
    apache = _apache_aircraft_stub()
    fm_freq = MHz(30, 500, Modulation.FM)

    # Legacy Flight.__setstate__ without radio_presets defaults cleanly to {}.
    f = Flight.__new__(Flight)
    f.__setstate__(
        {
            "squadron": SimpleNamespace(
                settings=SimpleNamespace(),
                radio_presets={"intra_flight": [fm_freq]},
            ),
            "roster": SimpleNamespace(),
        }
    )
    assert f.radio_presets == {}
    assert f.effective_radio_presets() == {"intra_flight": [fm_freq]}

    # Per-flight empty list clears inherited squadron preset.
    f.radio_presets = {"intra_flight": []}
    assert f.effective_radio_presets() == {}

    # Comm plan preview reflects FM1 Ch 1 preset.
    f.radio_presets = {"intra_flight": [fm_freq]}
    cp = SimpleNamespace(name="FARP London", is_fleet=False)
    flight_stub = SimpleNamespace(
        callsign=SimpleNamespace(name="Pontiac", nr=1),
        custom_name=None,
        unit_type=apache,
        frequency=None,
        tacan=None,
        effective_radio_presets=lambda: {"intra_flight": [fm_freq]},
        package=SimpleNamespace(
            package_description="CAS", custom_name=None, frequency=MHz(255)
        ),
        departure=cp,
        arrival=cp,
        divert=None,
        coalition=SimpleNamespace(
            ato=SimpleNamespace(packages=[]),
            faction=SimpleNamespace(has_jtac=False),
        ),
    )
    game_stub = SimpleNamespace(
        theater=SimpleNamespace(conflicts=lambda: []),
        settings=SimpleNamespace(plugins={}),
    )
    preview = build_comm_plan_preview(cast(Any, flight_stub), cast(Any, game_stub))
    assert "30.500 MHz FM" in preview
    assert "Custom Radio Presets:" in preview
    assert "FM1 Ch 1" in preview


def test_radio_presets_dialog_quick_fm_and_no_panel_guard() -> None:
    _app = QApplication.instance() or QApplication([])
    apache = _apache_aircraft_stub()
    dlg = QRadioPresetsDialog(apache, {}, "Test Apache")
    assert hasattr(dlg, "vhf_fm_quick_btn")
    dlg.vhf_fm_quick_btn.click()
    assert dlg.result_presets() == {"intra_flight": [MHz(30, 500, Modulation.FM)]}

    fc3 = _fc3_aircraft_stub()
    fc3_dlg = QRadioPresetsDialog(fc3, {}, "Test FC3")
    assert not hasattr(fc3_dlg, "radio_combo")
    assert fc3_dlg.result_presets() == {}


def test_clearing_inherited_squadron_preset_does_not_resurrect_in_miz() -> None:
    apache = _apache_aircraft_stub()
    unit = _FakeClientUnit(AH_64D_BLK_II.panel_radio)
    sq_fm = MHz(30, 500, Modulation.FM)
    vhf_am = MHz(131, 0, Modulation.AM)

    # Flight explicitly cleared the inherited squadron FM preset, so
    # effective_radio_presets() passed {} into FlightData.radio_presets.
    fd = FlightData(
        package=cast(Any, SimpleNamespace(frequency=MHz(255))),
        flight_type=FlightType.CAS,
        aircraft_type=apache,
        squadron=cast(Any, SimpleNamespace(radio_presets={"intra_flight": [sq_fm]})),
        units=[cast(Any, unit)],
        size=1,
        friendly=Player.BLUE,
        departure_delay=cast(Any, None),
        arrival=cast(Any, SimpleNamespace(atc=MHz(260))),
        departure=cast(Any, SimpleNamespace(atc=MHz(260))),
        divert=None,
        waypoints=[],
        intra_flight_channel=vhf_am,
        bingo_fuel=None,
        joker_fuel=None,
        laser_codes=[None],
        custom_name=None,
        group_name="Apache-Cleared",
        radio_presets={},
    )

    allocator = CommonRadioChannelAllocator(
        inter_flight_radio_index=2, intra_flight_radio_index=1
    )
    allocator.assign_channels_for_flight(fd, MissionData())

    assert unit.radio is not None
    # Cleared FM preset must NOT be resurrected onto FM1 Ch 1 (remains default 30.0).
    assert unit.radio[3]["channels"][1] != 30.5
    assert unit.radio[1]["channels"][1] == 131.0


def test_non_common_allocator_applies_custom_presets() -> None:
    from dcs.planes import P_51D
    from game.radio.channels import SCR522ChannelNamer, SCR522RadioChannelAllocator

    p51_stub = SimpleNamespace(
        display_name="P-51D Mustang",
        dcs_unit_type=P_51D,
        channel_allocator=SCR522RadioChannelAllocator(),
        channel_namer=SCR522ChannelNamer,
        channel_name=SCR522ChannelNamer.channel_name,
    )
    unit = _FakeClientUnit(P_51D.panel_radio)
    custom_ch1 = MHz(124, 500, Modulation.AM)
    custom_ch2 = MHz(126, 250, Modulation.AM)

    fd = FlightData(
        package=cast(Any, SimpleNamespace(frequency=MHz(130))),
        flight_type=FlightType.BARCAP,
        aircraft_type=cast(Any, p51_stub),
        squadron=cast(Any, SimpleNamespace(radio_presets={})),
        units=[cast(Any, unit)],
        size=1,
        friendly=Player.BLUE,
        departure_delay=cast(Any, None),
        arrival=cast(Any, SimpleNamespace(atc=MHz(121))),
        departure=cast(Any, SimpleNamespace(atc=MHz(122))),
        divert=None,
        waypoints=[],
        intra_flight_channel=MHz(125),
        bingo_fuel=None,
        joker_fuel=None,
        laser_codes=[None],
        custom_name=None,
        group_name="Mustang-1",
        radio_presets={1: [custom_ch1, custom_ch2]},
    )

    SCR522RadioChannelAllocator().assign_channels_for_flight(fd, MissionData())
    assert unit.radio is not None
    assert unit.radio[1]["channels"][1] == 124.5
    assert unit.radio[1]["channels"][2] == 126.25
    # Unclaimed Ch 3 still receives arrival ATC.
    assert unit.radio[1]["channels"][3] == 121.0
