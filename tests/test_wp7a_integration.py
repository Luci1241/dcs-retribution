from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

from lupa.lua51 import LuaRuntime

from game.ato.comm_plan import build_comm_plan_preview
from game.ato.flighttype import FlightType
from game.lasercodes.lasercoderegistry import LaserCodeRegistry
from game.missiongenerator.interceptattrition import (
    available_qra_pilots_for,
    fielded_qra_by_squadron,
)
from game.missiongenerator.interceptluadata import (
    InterceptEntry,
    populate_intercept_lua,
)
from game.missiongenerator.luagenerator import LuaData
from game.missiongenerator.missiondata import JtacInfo, MissionData
from game.radio.channels import (
    CommonRadioChannelAllocator,
    ViggenRadioChannelAllocator,
)
from game.radio.radios import MHz
from game.settings import AutoAtoBehavior, Settings
from game.squadrons.pilot import Pilot
from game.squadrons.squadron import Squadron
from game.theater.frontline import FrontLine
from game.theater.player import Player


def test_settings_setstate_migrates_retired_moose_autolase_and_jtacautolase_keys() -> (
    None
):
    s = Settings()
    raw_state = dict(s.__dict__)
    raw_state["plugins"] = {
        "MooseAutolase": True,
        "MooseAutolase.JtacAlphaSmoke": False,
        "MooseAutolase.JtacAlphaRadiusNM": 35,
        "MooseAutolase.JtacAlphaUHF": 250,
        "MooseAutolase.JtacAlphaVHF": 123,
        "MooseAutolase.JtacAlphaTargetsMax": 2,
        "MooseAutolase.JtacBravoSmoke": True,
        "MooseAutolase.JtacBravoUHF": 251,
        "MooseAutolase.JtacBravoVHF": 124,
        "MooseAutolase.JtacBravoTargetsMax": 1,
        "MooseAutolase.JtacBravoRadiusNM": 50,
        "jtacautolase": True,
        "jtacautolase.smoke": True,
    }
    restored = Settings.__new__(Settings)
    restored.__setstate__(raw_state)

    assert restored.plugins["MooseAutolase.JtacSmoke"] is False
    assert restored.plugins["MooseAutolase.JtacRadiusNM"] == 35
    for retired in (
        "MooseAutolase.JtacAlphaSmoke",
        "MooseAutolase.JtacAlphaRadiusNM",
        "MooseAutolase.JtacAlphaUHF",
        "MooseAutolase.JtacAlphaVHF",
        "MooseAutolase.JtacAlphaTargetsMax",
        "MooseAutolase.JtacBravoSmoke",
        "MooseAutolase.JtacBravoUHF",
        "MooseAutolase.JtacBravoVHF",
        "MooseAutolase.JtacBravoTargetsMax",
        "MooseAutolase.JtacBravoRadiusNM",
        "jtacautolase",
        "jtacautolase.smoke",
    ):
        assert retired not in restored.plugins


def test_comm_plan_preview_multi_jtac_and_fc3_without_mutating_registry() -> None:
    reg = LaserCodeRegistry()
    before_avail = len(reg.available_codes)
    fl = FrontLine.__new__(FrontLine)
    fl.laser_code = reg.alloc_laser_code()  # 1688
    fl.extra_laser_codes = [reg.alloc_laser_code()]  # 1687
    fl_name = "Frontline Alpha/Bravo"
    fl.blue_cp = SimpleNamespace(name="Alpha")  # type: ignore[assignment]
    fl.red_cp = SimpleNamespace(name="Bravo")  # type: ignore[assignment]
    assert len(reg.available_codes) == before_avail - 2

    settings = Settings()
    settings.set_plugin_option("MooseAutolase.JtacsPerFrontline", 3)
    settings.set_plugin_option("ctld.fc3LaserCode", False)

    coalition = SimpleNamespace(
        faction=SimpleNamespace(has_jtac=True),
        ato=SimpleNamespace(packages=[]),
    )
    game = SimpleNamespace(
        settings=settings,
        laser_code_registry=reg,
        theater=SimpleNamespace(conflicts=lambda: [fl]),
    )
    flight = SimpleNamespace(
        callsign=SimpleNamespace(name="Viper", nr=1),
        custom_name=None,
        unit_type=SimpleNamespace(display_name="F-16CM"),
        frequency=MHz(251),
        tacan=None,
        package=SimpleNamespace(
            package_description="CAS", custom_name=None, frequency=MHz(252)
        ),
        departure=SimpleNamespace(name="Alpha", airport=None),
        arrival=SimpleNamespace(name="Alpha", airport=None),
        divert=None,
        coalition=coalition,
    )

    preview = build_comm_plan_preview(flight, game)  # type: ignore[arg-type]
    assert fl_name in preview
    assert "1688, 1687 (+1 AUTO)" in preview
    # Preview MUST NOT allocate codes from the registry
    assert len(reg.available_codes) == before_avail - 2

    # FC3 mode overrides to single 1113
    settings.plugins["ctld.fc3LaserCode"] = True
    fc3_preview = build_comm_plan_preview(flight, game)  # type: ignore[arg-type]
    assert "Laser: 1113" in fc3_preview


def test_radio_channel_allocators_handle_many_jtacs_without_stop_iteration() -> None:
    jtacs = [
        JtacInfo(
            group_name=f"JTAC {i}",
            unit_name=f"JTAC {i} #1",
            callsign=f"Axeman {i}",
            region=f"Frontline {i}",
            code=str(1688 - i),
            blue=Player.BLUE,
            freq=MHz(250 + i),
            freq_vhf=MHz(120 + i),
        )
        for i in range(16)
    ]
    mission_data = MissionData(jtacs=jtacs)

    assigned: list[tuple[int, int, Any]] = []
    flight_data = SimpleNamespace(
        client_units=[],
        squadron=SimpleNamespace(radio_presets={}),
        intra_flight_channel=MHz(225),
        departure=SimpleNamespace(atc=MHz(230)),
        arrival=SimpleNamespace(atc=MHz(231)),
        divert=SimpleNamespace(atc=MHz(232)),
        package=SimpleNamespace(frequency=MHz(233)),
        num_radio_channels=lambda _radio_id: 6,
        assign_channel=lambda radio_id, ch, freq: assigned.append((radio_id, ch, freq)),
    )

    common = CommonRadioChannelAllocator(
        inter_flight_radio_index=1, intra_flight_radio_index=2
    )
    common.assign_channels_for_flight(flight_data, mission_data)  # type: ignore[arg-type]
    inter_assigned = [entry for entry in assigned if entry[0] == 1]
    assert len(inter_assigned) == 6

    assigned.clear()
    viggen = ViggenRadioChannelAllocator()
    viggen.assign_channels_for_flight(flight_data, mission_data)  # type: ignore[arg-type]
    assert len(assigned) > 10


def test_qra_never_counts_or_kills_player_pilots_under_never_or_disabled() -> None:
    for behavior in (AutoAtoBehavior.Never, AutoAtoBehavior.Disabled):
        settings = Settings()
        settings.enable_squadron_pilot_limits = True
        settings.invulnerable_player_pilots = False
        settings.auto_ato_behavior = behavior

        sq = Squadron.__new__(Squadron)
        sq.id = "sq-test"  # type: ignore[assignment]
        sq.settings = settings
        sq.owned_aircraft = 4
        sq.intercept_reserve = 3
        ai_pilot = Pilot("AI One", player=False)
        player_pilot_1 = Pilot("Human One", player=True)
        player_pilot_2 = Pilot("Human Two", player=True)
        sq.current_roster = [ai_pilot, player_pilot_1, player_pilot_2]
        sq.available_pilots = [ai_pilot, player_pilot_1, player_pilot_2]

        # Only the 1 AI pilot counts toward QRA capacity
        assert sq.available_qra_pilots == 1
        assert available_qra_pilots_for(sq) == 1
        fielded, _ = fielded_qra_by_squadron([sq])
        assert fielded["sq-test"] == 1

        # Even if 3 losses were passed, player pilots MUST NOT be killed
        sq.lose_pilots(3)
        assert not ai_pilot.alive
        assert player_pilot_1.alive
        assert player_pilot_2.alive
        assert player_pilot_1 in sq.available_pilots
        assert player_pilot_2 in sq.available_pilots


def test_qra_airframe_conservation_across_claim_return_and_reserve_edits() -> None:
    sq = Squadron.__new__(Squadron)
    sq.owned_aircraft = 8
    sq.max_size = 12
    sq.intercept_reserve = 2
    sq.current_roster = []
    sq.available_pilots = []

    sq.return_all_pilots_and_aircraft()
    assert sq.untasked_aircraft == 6

    # Claim 2 flights of 2 (ATO planning)
    sq.claim_inventory(2)
    sq.claim_inventory(2)
    assert sq.untasked_aircraft == 2

    # Raise QRA reserve from 2 -> 4 (benches remaining 2 untasked)
    sq.set_intercept_reserve(4)
    assert sq.intercept_reserve == 4
    assert sq.untasked_aircraft == 0

    # Rebuild / Clear cancels both 2-ship flights
    sq.untasked_aircraft += 2
    sq.untasked_aircraft += 2
    assert sq.untasked_aircraft == 4
    assert sq.untasked_aircraft + sq.intercept_reserve == sq.owned_aircraft


def test_intercept_lua_data_emits_ewrj_fields_and_runs_qra_filter_lua() -> None:
    root = LuaData("dcsRetribution")
    populate_intercept_lua(
        root,
        [
            InterceptEntry(
                squadron_id="sq-1",
                squadron_name="VF-1",
                airbase_name="Al Dhafra",
                template_prefix="Intercept|Al Dhafra|sq-1",
                coalition="BLUE",
                resource_count=2,
                engagement_range_nm=38,
                gci_max_radius_nm=60,
                comms_enabled=True,
                ewrj_enabled=True,
                ewrj_pod="SPJ",
            )
        ],
    )
    rendered = root.serialize()
    assert 'ewrjEnabled = "true"' in rendered
    assert 'ewrjPod = "SPJ"' in rendered

    # Execute the upstream Lua filter test suite under Lua 5.1
    repo_root = Path(__file__).resolve().parents[1]
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.globals().REPO_ROOT = str(repo_root).replace("\\", "/")
    filter_test = (repo_root / "tests/missiongenerator/qra_filter_test.lua").read_text(
        encoding="utf-8"
    )
    # Run qra_filter_test.lua with repo root as working path via dofile shim
    # and stub os.exit so Lua does not terminate the pytest process.
    lua.execute(f"""
        local orig_dofile = dofile
        function dofile(path)
            return orig_dofile(REPO_ROOT .. "/" .. path)
        end
        os = os or {{}}
        function os.exit(code)
            if code ~= 0 then
                error("qra_filter_test.lua exited with " .. tostring(code))
            end
        end
        {filter_test}
        """)


def test_intercept_config_registers_spawned_qra_units_with_ewrj() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    script = (repo_root / "resources/plugins/intercept/intercept-config.lua").read_text(
        encoding="utf-8"
    )
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        env = { info = function() end }
        timer = { getTime = function() return 0 end }
        world = { event = { S_EVENT_TAKEOFF = 3 }, onEvent = function() end }
        BASE = { CreateEventTakeoff = function() end }
        GROUP = { FindByName = function() return nil end }
        UNIT = { FindByName = function() return nil end }
        AIRBASE = { FindByName = function() return nil end }

        scheduled = {}
        mist = {
            scheduleFunction = function(fn, args, when)
                scheduled[#scheduled + 1] = fn
            end
        }

        registered_ewrj = {}
        function EWJamming(unitName, pod, canOffensive)
            registered_ewrj[#registered_ewrj + 1] = {
                unit = unitName, pod = pod, off = canOffensive
            }
        end

        SET_GROUP = {}
        function SET_GROUP:New()
            local o = {}
            function o:FilterCoalitions() return self end
            function o:FilterPrefixes() return self end
            function o:FilterStart() return self end
            return o
        end

        DETECTION_AREAS = { New = function() return {} end }

        spawn_hooks = {}
        AI_A2A_DISPATCHER = {}
        function AI_A2A_DISPATCHER:New()
            local d = { DefenderSquadrons = {} }
            function d:SetDefaultTakeoffInAir() end
            function d:SetDefaultTakeoffInAirAltitude() end
            function d:SetDefaultLandingAtEngineShutdown() end
            function d:SetIntercept() end
            function d:SetEngageRadius() end
            function d:SetTacticalDisplay() end
            function d:SetGciRadius() end
            function d:SetDisengageRadius() end
            function d:SetSendMessages() end
            function d:SetSquadronGci() end
            function d:SetSquadronGrouping() end
            function d:SetSquadronLanguage() end
            function d:SetSquadron(sq, airbase, prefixes, count)
                local sp = {}
                function sp:OnSpawnGroup(cb)
                    spawn_hooks[sq] = cb
                end
                self.DefenderSquadrons[sq] = { Spawn = { sp }, ResourceCount = count }
            end
            return d
        end

        dcsRetribution = {
            IADS = {
                BLUE = { Ewr = { { dcsGroupName = "0001 | EWR (EWR)" } } },
                RED = {},
            },
            Intercept = {
                BLUE = {
                    {
                        squadronId = "12345678-0000-0000-0000-000000000001",
                        squadronName = "VF-1",
                        airbaseName = "Al Dhafra",
                        templatePrefix = "Intercept|Al Dhafra|12345678",
                        resourceCount = "2",
                        engagementRangeNm = "38",
                        gciMaxRadiusNm = "60",
                        commsEnabled = "false",
                        ewrjEnabled = "true",
                        ewrjPod = "SPJ",
                    },
                    {
                        squadronId = "12345678-0000-0000-0000-000000000002",
                        squadronName = "VF-2",
                        airbaseName = "Al Dhafra",
                        templatePrefix = "Intercept|Al Dhafra|22222222",
                        resourceCount = "2",
                        engagementRangeNm = "38",
                        gciMaxRadiusNm = "60",
                        commsEnabled = "false",
                        ewrjEnabled = "false",
                        ewrjPod = "SPJ",
                    },
                },
                RED = {},
            },
        }
        """)
    lua.execute(script)
    # Run the deferred build_dispatcher callback (scheduled[1])
    lua.execute("""
        scheduled[1]()
        assert(spawn_hooks["VF-1 #12345678"] ~= nil, "expected OnSpawnGroup hook for ewrj-enabled QRA")
        assert(spawn_hooks["VF-2 #12345678"] == nil, "expected no hook when ewrjEnabled=false")
        local fake_group = {
            GetUnits = function()
                return {
                    { GetName = function() return "Intercept|Al Dhafra|12345678#001-01" end },
                    { GetName = function() return "Intercept|Al Dhafra|12345678#001-02" end },
                }
            end
        }
        spawn_hooks["VF-1 #12345678"](fake_group)
        assert(#registered_ewrj == 2, "expected 2 spawned QRA units registered with EWJamming")
        assert(registered_ewrj[1].unit == "Intercept|Al Dhafra|12345678#001-01")
        assert(registered_ewrj[1].pod == "SPJ")
        assert(registered_ewrj[1].off == false)
        """)


def test_qra_non_airfield_squadrons_are_not_benched_or_fielded() -> None:
    from game.squadrons.airwing import AirWing
    from game.theater.controlpoint import Carrier

    carrier = Carrier.__new__(Carrier)
    sq = Squadron.__new__(Squadron)
    sq.id = "cvn-sq"  # type: ignore[assignment]
    sq.location = carrier
    sq.owned_aircraft = 12
    sq.max_size = 12
    sq.intercept_reserve = 2
    sq.current_roster = []
    sq.available_pilots = []
    sq.settings = Settings()
    sq.aircraft = MagicMock()
    sq.aircraft.capable_of.side_effect = lambda task: task is FlightType.BARCAP

    assert not sq.qra_capable
    # Even if an old save had intercept_reserve=2 on a carrier squadron,
    # return_all_pilots_and_aircraft never benches carrier airframes.
    sq.return_all_pilots_and_aircraft()
    assert sq.untasked_aircraft == 12

    # fielded_qra_by_squadron excludes non-airfield squadrons.
    fielded, _ = fielded_qra_by_squadron([sq])
    assert "cvn-sq" not in fielded

    # Repropagation does not seed QRA on carrier squadrons.
    sq.intercept_reserve = 0
    wing = AirWing.__new__(AirWing)
    wing.squadrons = {sq.aircraft: [sq]}
    assert wing.repropagate_qra_reserve(0, 4) is False
    assert sq.intercept_reserve == 0
    assert sq.untasked_aircraft == 12


def test_qra_mid_turn_repropagation_respects_tasked_airframes() -> None:
    from game.squadrons.airwing import AirWing
    from game.theater.controlpoint import Airfield

    airfield = Airfield.__new__(Airfield)
    sq = Squadron.__new__(Squadron)
    sq.id = "af-sq"  # type: ignore[assignment]
    sq.location = airfield
    sq.owned_aircraft = 8
    sq.max_size = 12
    sq.intercept_reserve = 0
    sq.untasked_aircraft = 2  # 6 already tasked in ATO
    sq.current_roster = []
    sq.available_pilots = []
    sq.settings = Settings()
    sq.aircraft = MagicMock()
    sq.aircraft.capable_of.side_effect = lambda task: task is FlightType.BARCAP

    wing = AirWing.__new__(AirWing)
    wing.squadrons = {sq.aircraft: [sq]}

    # Raising default 0 -> 4 caps at the 2 unplanned airframes (6 tasked + 2 QRA = 8).
    changed = wing.repropagate_qra_reserve(0, 4)
    assert changed is True
    assert sq.intercept_reserve == 2
    assert sq.untasked_aircraft == 0

    # Lowering reserve 2 -> 0 restores exactly 2 untasked (never fabricates 4).
    sq.set_intercept_reserve(0)
    assert sq.intercept_reserve == 0
    assert sq.untasked_aircraft == 2


def test_qra_two_ship_engine_shutdown_conserves_resources_in_lua() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    script = (repo_root / "resources/plugins/intercept/intercept-config.lua").read_text(
        encoding="utf-8"
    )
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        env = { info = function() end }
        timer = { getTime = function() return 0 end }
        world = { event = { S_EVENT_TAKEOFF = 3 }, onEvent = function() end }
        BASE = { CreateEventTakeoff = function() end }
        mist = { scheduleFunction = function() end }
        dcsRetribution = {}

        -- Faithful minimal replica of vendored Moose.lua AI_A2A_DISPATCHER:OnEventEngineShutdown
        AI_A2A_DISPATCHER = {
            Landing = { AtEngineShutdown = 1 }
        }
        function AI_A2A_DISPATCHER:GetSquadronFromDefender(def)
            return def._sq
        end
        function AI_A2A_DISPATCHER:GetSquadronLanding()
            return AI_A2A_DISPATCHER.Landing.AtEngineShutdown
        end
        function AI_A2A_DISPATCHER:RemoveDefenderFromSquadron(sq, def)
            sq.ResourceCount = sq.ResourceCount + def:GetSize()
        end
        function AI_A2A_DISPATCHER:ParkDefender() end
        function AI_A2A_DISPATCHER:OnEventEngineShutdown(EventData)
            local DefenderUnit = EventData.IniUnit
            local Defender = EventData.IniGroup
            local Squadron = self:GetSquadronFromDefender(Defender)
            if Squadron then
                local LandingMethod = self:GetSquadronLanding(Squadron.Name)
                if LandingMethod == AI_A2A_DISPATCHER.Landing.AtEngineShutdown
                        and not DefenderUnit:InAir() then
                    local DefenderSize = Defender:GetSize()
                    if DefenderSize == 1 then
                        self:RemoveDefenderFromSquadron(Squadron, Defender)
                    end
                    DefenderUnit:Destroy()
                    self:ParkDefender(Squadron)
                end
            end
        end
        """)
    lua.execute(script)
    lua.execute("""
        -- Case 1: Surviving 2-ship RTB (ResourceCount starts at 4, 2 spawned -> 2 parked)
        local sq = { Name = "VF-1", ResourceCount = 2 }
        local size = 2
        local grp = {
            _sq = sq,
            GetSize = function() return size end,
        }
        local function make_unit()
            return {
                InAir = function() return false end,
                Destroy = function() size = size - 1 end,
            }
        end
        -- Jet #1 shuts down -> ResourceCount becomes 3, size becomes 1
        AI_A2A_DISPATCHER:OnEventEngineShutdown({ IniUnit = make_unit(), IniGroup = grp })
        assert(sq.ResourceCount == 3, "expected ResourceCount=3 after jet #1 shutdown, got " .. tostring(sq.ResourceCount))
        -- Jet #2 shuts down -> ResourceCount becomes 4, size becomes 0
        AI_A2A_DISPATCHER:OnEventEngineShutdown({ IniUnit = make_unit(), IniGroup = grp })
        assert(sq.ResourceCount == 4, "expected ResourceCount=4 after jet #2 shutdown, got " .. tostring(sq.ResourceCount))

        -- Case 2: 2-ship where jet #1 died in combat (size=1) and jet #2 RTBs
        local sq2 = { Name = "VF-2", ResourceCount = 2 }
        local size2 = 1
        local grp2 = {
            _sq = sq2,
            GetSize = function() return size2 end,
        }
        local unit2 = {
            InAir = function() return false end,
            Destroy = function() size2 = size2 - 1 end,
        }
        AI_A2A_DISPATCHER:OnEventEngineShutdown({ IniUnit = unit2, IniGroup = grp2 })
        assert(sq2.ResourceCount == 3, "expected ResourceCount=3 (1 loss) after solo survivor shutdown, got " .. tostring(sq2.ResourceCount))
        """)


def test_qra_losses_persist_in_debriefing_history_and_destroyed_aircraft() -> None:
    from game.debriefing import AirLosses, Debriefing, GroundLosses, StateData
    from game.debriefing_history import TurnDebriefRecord
    from game.sim.missionresultsprocessor import MissionResultsProcessor
    from game.theater.controlpoint import Airfield

    airfield = Airfield.__new__(Airfield)
    sq = Squadron.__new__(Squadron)
    sq.id = "qra-hist"  # type: ignore[assignment]
    sq.name = "VF-101"
    sq.nickname = "Grim Reapers"
    sq.location = airfield
    sq.coalition = SimpleNamespace(player=Player.BLUE)  # type: ignore[assignment]
    sq.aircraft = MagicMock(name="F-14B")
    sq.intercept_reserve = 4
    sq.owned_aircraft = 4
    sq.destroyed_aircraft = 0
    sq.settings = Settings()
    sq.settings.enable_squadron_pilot_limits = False
    sq.available_pilots = [Pilot(f"AI {i}") for i in range(4)]

    blue_coalition = SimpleNamespace(
        faction=SimpleNamespace(country=SimpleNamespace(name="USA")),
        air_wing=SimpleNamespace(iter_squadrons=lambda: [sq]),
        ato=SimpleNamespace(packages=[]),
    )
    red_coalition = SimpleNamespace(
        faction=SimpleNamespace(country=SimpleNamespace(name="Russia")),
        air_wing=SimpleNamespace(iter_squadrons=lambda: []),
        ato=SimpleNamespace(packages=[]),
    )
    game = SimpleNamespace(
        blue=blue_coalition,
        red=red_coalition,
        coalitions=[blue_coalition, red_coalition],
        turn=5,
        date=None,
    )

    debrief = Debriefing.__new__(Debriefing)
    debrief.game = game  # type: ignore[assignment]
    debrief.player_country = "USA"
    debrief.enemy_country = "Russia"
    debrief.state_data = StateData(
        mission_ended=True,
        killed_aircraft=[],
        killed_ground_units=[],
        destroyed_statics=[],
        base_capture_events=[],
        intercept_survivors={"qra-hist": 1},
    )
    debrief.air_losses = AirLosses(player=[], enemy=[])
    debrief.ground_losses = GroundLosses()
    debrief.base_captures = []
    debrief.qra_losses_by_squadron = debrief._snapshot_qra_losses()

    # Pre-commit reports 3 QRA losses
    assert debrief.loss_counts(Player.BLUE).aircraft == 3

    # Commit mutates owned_aircraft 4 -> 1 and increments destroyed_aircraft 0 -> 3
    processor = MissionResultsProcessor(game)  # type: ignore[arg-type]
    processor.commit_intercept_losses(debrief)
    assert sq.owned_aircraft == 1
    assert sq.destroyed_aircraft == 3

    # Post-commit debriefing history STILL records all 3 QRA losses (not erased!)
    record = TurnDebriefRecord.from_debriefing(debrief)
    assert record.blue.aircraft_losses == 3
    assert record.squadron_losses[str(sq)] == 3


def test_airwing_config_carrier_to_airfield_relocation_preserves_qra_reserve() -> None:
    from game.theater.controlpoint import Airfield, Carrier
    from qt_ui.windows.AirWingConfigurationDialog import SquadronConfigurationBox

    carrier = Carrier.__new__(Carrier)
    airfield = Airfield.__new__(Airfield)
    sq = Squadron.__new__(Squadron)
    sq.name = "VF-41"
    sq.nickname = None
    sq.location = carrier
    sq.owned_aircraft = 0
    sq.untasked_aircraft = 0
    sq.max_size = 12
    sq.intercept_reserve = 0
    sq.settings = Settings()
    sq.primary_task = FlightType.BARCAP

    # Exercise SquadronConfigurationBox.apply() directly with lightweight stub controls
    box = SquadronConfigurationBox.__new__(SquadronConfigurationBox)
    box.squadron = sq
    box.name_edit = SimpleNamespace(text=lambda: "VF-41")  # type: ignore[assignment]
    box.nickname_edit = SimpleNamespace(text=lambda: "")  # type: ignore[assignment]
    box.max_size_selector = SimpleNamespace(value=lambda: 12)  # type: ignore[assignment]
    box.qra_reserve_selector = SimpleNamespace(value=lambda: 4)  # type: ignore[assignment]
    box.primary_task_selector = SimpleNamespace(selected_task=FlightType.BARCAP)  # type: ignore[assignment]
    box.base_selector = SimpleNamespace(currentData=lambda: airfield)  # type: ignore[assignment]
    box.mission_types = SimpleNamespace(auto_assignable_mission_types={FlightType.BARCAP})  # type: ignore[assignment]
    box.return_players_to_squadron = lambda: None  # type: ignore[method-assign]
    sq.assign_to_base = lambda base: setattr(sq, "location", base)  # type: ignore[method-assign]
    sq.set_auto_assignable_mission_types = lambda mission_types: None  # type: ignore[method-assign]

    box.apply()
    assert sq.location is airfield
    assert sq.intercept_reserve == 4


def test_settings_window_done_propagates_qra_and_notifies_dirty_signal() -> None:
    from PySide6.QtWidgets import QApplication
    from qt_ui.windows.GameUpdateSignal import GameUpdateSignal
    from qt_ui.windows.settings.QSettingsWindow import QSettingsWindow

    app = QApplication.instance() or QApplication([])
    assert app is not None

    settings = Settings()
    settings.ownfor_default_qra_reserve = 0
    settings.opfor_default_qra_reserve = 0
    reprop_calls: list[tuple[int, int]] = []
    fake_game = SimpleNamespace(
        settings=settings,
        repropagate_qra_reserves=lambda old_own, old_op: reprop_calls.append(
            (old_own, old_op)
        ),
    )

    dirty_hits: list[bool] = []
    sig = GameUpdateSignal()
    sig.packages_rebuild_dirty_changed.connect(lambda: dirty_hits.append(True))

    win = QSettingsWindow.__new__(QSettingsWindow)
    win.game = fake_game  # type: ignore[assignment]
    win._qra_reserve_baseline = (0, 0)

    # Simulate user raising OWNFOR QRA default 0 -> 4 and dismissing with Escape (done/reject)
    settings.ownfor_default_qra_reserve = 4
    win._propagate_qra_reserve_changes()
    # Second call (e.g., if closeEvent also fires after done) must be idempotent
    win._propagate_qra_reserve_changes()

    assert reprop_calls == [(0, 0)]
    assert len(dirty_hits) == 1
    assert win._qra_reserve_baseline == (4, 0)
