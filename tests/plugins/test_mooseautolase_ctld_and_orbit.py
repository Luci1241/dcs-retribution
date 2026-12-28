from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest
from dcs import Mission
from dcs.action import DoScript
from lupa.lua51 import LuaRuntime

from game.missiongenerator.luagenerator import LuaGenerator
from game.pretense.pretenseluagenerator import PretenseLuaGenerator

REPO_ROOT = Path(__file__).resolve().parents[2]
CTLD_CONFIG_LUA = REPO_ROOT / "resources" / "plugins" / "ctld" / "ctld-config.lua"
MOOSE_AUTOLASE_LUA = (
    REPO_ROOT / "resources" / "plugins" / "MooseAutolase" / "Plugin_Autolase_JTAC.lua"
)
MOOSE_LUA = REPO_ROOT / "resources" / "plugins" / "base" / "Moose.lua"


def _minimal_lua_generator(cls: type[LuaGenerator]) -> LuaGenerator:
    mission = Mission()
    game = SimpleNamespace(
        coalitions=[],
        theater=SimpleNamespace(
            ground_objects=[],
            controlpoints=[],
            iads_network=SimpleNamespace(skynet_nodes=lambda _g: []),
        ),
        settings=SimpleNamespace(version="test"),
    )
    mission_data = SimpleNamespace(
        runways=[],
        carriers=[],
        tankers=[],
        awacs=[],
        jtacs=[],
        logistics=[],
        flights=[],
        escorts=[],
        player_frontline_groups=[],
        enemy_frontline_groups=[],
        intercept_entries=[],
    )
    return cls(game, mission, mission_data)  # type: ignore[arg-type]


@pytest.mark.parametrize("generator_cls", [LuaGenerator, PretenseLuaGenerator])
def test_generate_plugin_data_emits_enabled_plugins_table(
    generator_cls: type[LuaGenerator],
) -> None:
    fake_plugins = [
        SimpleNamespace(identifier="ctld", enabled=True),
        SimpleNamespace(identifier="MooseAutolase", enabled=True),
        SimpleNamespace(identifier="skynetiads", enabled=False),
    ]
    gen = _minimal_lua_generator(generator_cls)
    with patch(
        "game.missiongenerator.luagenerator.LuaPluginManager.plugins",
        return_value=fake_plugins,
    ):
        gen.generate_plugin_data()

    scripts: list[str] = []
    for trig in gen.mission.triggerrules.triggers:
        for action in trig.actions:
            if isinstance(action, DoScript):
                scripts.append(action.text.id)

    combined = "\n".join(scripts)
    assert "enabledPlugins" in combined

    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("env = { info = function() end }")
    lua.execute(combined)
    ep = lua.globals().dcsRetribution["enabledPlugins"]
    assert ep["ctld"] is True
    assert ep["MooseAutolase"] is True
    assert ep["skynetiads"] is False


def test_generate_emits_enabled_plugins_before_plugin_configs() -> None:
    """dcsRetribution.enabledPlugins must be injected before ctld-config runs."""
    order: list[str] = []

    class _FakePlugin:
        def __init__(self, identifier: str, enabled: bool) -> None:
            self.identifier = identifier
            self.enabled = enabled

        def inject_scripts(self, gen: LuaGenerator) -> None:
            order.append(f"script:{self.identifier}")

        def inject_configuration(self, gen: LuaGenerator) -> None:
            order.append(f"config:{self.identifier}")
            gen.inject_lua_trigger(
                f"-- {self.identifier} config", f"{self.identifier}-config"
            )

        def inject_other_resource_files(self, gen: LuaGenerator) -> None:
            pass

    fake_plugins = [
        _FakePlugin("ctld", True),
        _FakePlugin("MooseAutolase", True),
    ]
    gen = _minimal_lua_generator(LuaGenerator)
    with patch(
        "game.missiongenerator.luagenerator.LuaPluginManager.plugins",
        return_value=fake_plugins,
    ):
        gen.generate()

    trigger_comments = [t.comment for t in gen.mission.triggerrules.triggers]
    data_idx = trigger_comments.index("Set DCS Retribution data")
    ctld_cfg_idx = trigger_comments.index("ctld-config")
    moose_cfg_idx = trigger_comments.index("MooseAutolase-config")
    assert data_idx < ctld_cfg_idx < moose_cfg_idx
    assert order == [
        "script:ctld",
        "config:ctld",
        "script:MooseAutolase",
        "config:MooseAutolase",
    ]


def _run_ctld_config(
    *,
    ctld_autolase: bool,
    enabled_plugins_lua: str,
    moose_loaded: bool = True,
) -> tuple[list[tuple[Any, ...]], bool, list[str]]:
    lua = LuaRuntime(unpack_returned_tuples=True)
    moose_globals = (
        """
        GROUP = {}
        FLIGHTGROUP = {}
        AUFTRAG = {}
        AUTOLASE = {}
        SET_GROUP = {}
        SET_CLIENT = {}
        ZONE_GROUP = {}
        SMOKECOLOR = { Red = 1, Green = 2 }
        """
        if moose_loaded
        else ""
    )
    lua.execute(f"""
        {moose_globals}
        _env_infos = {{}}
        _jtac_calls = {{}}
        env = {{
            info = function(msg) _env_infos[#_env_infos + 1] = tostring(msg) end,
        }}
        timer = {{
            getTime = function() return 0 end,
            scheduleFunction = function() end,
        }}
        ctld = {{
            loadableGroups = {{}},
            spawnableCrates = {{}},
            transportPilotNames = {{}},
            pickupZones = {{}},
            dropOffZones = {{}},
            wpZones = {{}},
            logisticUnits = {{}},
            JTAC_jtacStatusF10 = true,
            JTACAutoLase = function(name, code, smoke, lock, colour, radio)
                _jtac_calls[#_jtac_calls + 1] = {{ name, code, smoke }}
            end,
        }}
        dcsRetribution = {{
            {enabled_plugins_lua}
            Carriers = {{}},
            Logistics = {{
                transports = {{}},
                spawnable_crates = {{}},
                flights = {{}},
                crates = {{}},
            }},
            JTACs = {{
                {{ dcsGroupName = "JTAC Alpha", laserCode = 1688, radio = 251, modulation = 0 }},
            }},
            plugins = {{
                ctld = {{
                    debug = false,
                    slingload = false,
                    smoke = false,
                    tailorctld = true,
                    logisticunit = false,
                    autolase = {"true" if ctld_autolase else "false"},
                    jtacsmoke = true,
                    fc3LaserCode = false,
                    airliftcrates = false,
                }},
            }},
        }}
    """)
    lua.execute(CTLD_CONFIG_LUA.read_text(encoding="utf-8"))
    calls = [tuple(c.values()) for c in lua.globals()._jtac_calls.values()]
    f10 = bool(lua.globals().ctld["JTAC_jtacStatusF10"])
    infos = list(lua.globals()._env_infos.values())
    return calls, f10, infos


def test_ctld_config_skips_jtac_autolase_when_mooseautolase_enabled() -> None:
    calls, f10, infos = _run_ctld_config(
        ctld_autolase=True,
        enabled_plugins_lua="enabledPlugins = { ctld = true, MooseAutolase = true },",
        moose_loaded=True,
    )
    assert calls == []
    assert f10 is False
    assert any(
        "skipping CTLD JTACAutoLase because MooseAutolase is enabled" in m
        for m in infos
    ), infos


def test_ctld_config_hides_f10_when_mooseautolase_enabled_and_ctld_autolase_off() -> (
    None
):
    calls, f10, infos = _run_ctld_config(
        ctld_autolase=False,
        enabled_plugins_lua="enabledPlugins = { ctld = true, MooseAutolase = true },",
        moose_loaded=True,
    )
    assert calls == []
    assert f10 is False
    assert not any("skipping CTLD JTACAutoLase" in m for m in infos), infos


def test_pretense_moose_absent_preserves_ctld_jtac_and_f10_menu() -> None:
    """When MOOSE is absent (e.g. Pretense hard-blocking Moose.lua) even with
    both ctld and MooseAutolase enabled, CTLD must keep running JTACAutoLase
    and keep its F10 menu while MooseAutolase cleanly skips setup."""
    from game.plugins.mooseautolase import MooseAutolasePlugin

    calls, f10, infos = _run_ctld_config(
        ctld_autolase=True,
        enabled_plugins_lua="enabledPlugins = { ctld = true, MooseAutolase = true },",
        moose_loaded=False,
    )
    assert calls == [("JTAC Alpha", 1688, True)]
    assert f10 is True
    assert not any("skipping CTLD JTACAutoLase" in m for m in infos), infos

    # Verify MooseAutolase computed config + Plugin_Autolase_JTAC.lua leave F10 intact when MOOSE is absent
    plugin = MooseAutolasePlugin.from_json(
        "MooseAutolase",
        REPO_ROOT / "resources" / "plugins" / "MooseAutolase" / "plugin.json",
    )
    assert isinstance(plugin, MooseAutolasePlugin)
    triggers: list[str] = []
    fake_gen = SimpleNamespace(
        mission_data=SimpleNamespace(jtacs=[]),
        inject_lua_trigger=lambda lua_code, _comment: triggers.append(lua_code),
    )
    plugin._inject_computed_config(fake_gen)  # type: ignore[arg-type]

    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        _env_infos = {}
        env = { info = function(m) _env_infos[#_env_infos + 1] = tostring(m) end }
        ctld = { JTAC_jtacStatusF10 = true, JTAC_dropEnabled = true, JTAC_handoffToMoose = false }
        dcsRetribution = {
            enabledPlugins = { ctld = true, MooseAutolase = true },
            plugins = { MooseAutolase = {} },
        }
    """)
    for chunk in triggers:
        lua.execute(chunk)
    lua.execute(MOOSE_AUTOLASE_LUA.read_text(encoding="utf-8"))
    assert lua.globals().ctld["JTAC_jtacStatusF10"] is True
    assert lua.globals().ctld["JTAC_dropEnabled"] is True
    assert lua.globals().ctld["JTAC_handoffToMoose"] is False
    moose_infos = list(lua.globals()._env_infos.values())
    assert any(
        "MOOSE not loaded, skipping setup" in m for m in moose_infos
    ), moose_infos


@pytest.mark.parametrize(
    "enabled_plugins_lua",
    [
        "enabledPlugins = { ctld = true, MooseAutolase = false },",
        "",
    ],
)
def test_ctld_config_runs_jtac_autolase_when_mooseautolase_disabled_or_absent(
    enabled_plugins_lua: str,
) -> None:
    calls, f10, _infos = _run_ctld_config(
        ctld_autolase=True,
        enabled_plugins_lua=enabled_plugins_lua,
    )
    assert calls == [("JTAC Alpha", 1688, True)]
    assert f10 is True


def test_mooseautolase_moose_absent_guard() -> None:
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        _env_infos = {}
        env = { info = function(m) _env_infos[#_env_infos + 1] = tostring(m) end }
        dcsRetribution = {
            plugins = {
                MooseAutolase = {
                    JTACs = {
                        {
                            frontline = "A/B",
                            callsign = "Axeman 1",
                            groupName = "JTAC Alpha",
                            laserCode = 1688,
                            uhf = 251,
                            vhf = 124,
                            orbitAlt = 15000,
                            maxLasing = 1,
                        },
                    },
                },
            },
        }
    """)
    lua.execute(MOOSE_AUTOLASE_LUA.read_text(encoding="utf-8"))
    infos = list(lua.globals()._env_infos.values())
    assert any("MOOSE not loaded, skipping setup" in m for m in infos), infos


def test_mooseautolase_ctld_stop_and_orbit_dechurn_and_success_condition() -> None:
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        _env_infos = {}
        _ctld_stops = {}
        _ctld_cleanups = {}
        _missions_added = {}
        _orbit_events = {}
        _created_insts = {}
        _next_orbit_id = 0

        env = { info = function(m) _env_infos[#_env_infos + 1] = tostring(m) end }
        coalition = { side = { NEUTRAL = 0, RED = 1, BLUE = 2 } }
        SMOKECOLOR = { Red = 1, Green = 2 }
        MESSAGE = {
            New = function()
                local m = {}
                function m:ToAll() return self end
                function m:ToLog() return self end
                return m
            end,
        }

        ctld = {
            JTACAutoLaseStop = function(name) _ctld_stops[#_ctld_stops + 1] = name end,
            cleanupJTAC = function(name) _ctld_cleanups[#_ctld_cleanups + 1] = name end,
        }

        local function make_coord(x, y)
            return {
                x = x,
                y = y,
                Get2DDistance = function(self, other)
                    local dx = self.x - other.x
                    local dy = self.y - other.y
                    return math.sqrt(dx * dx + dy * dy)
                end,
                ToStringMGRS = function(self)
                    return string.format("MGRS(%d,%d)", self.x, self.y)
                end,
            }
        end
        _make_coord = make_coord

        GROUP = {
            FindByName = function(_, name)
                return {
                    GetName = function() return name end,
                    GetCoordinate = function() return make_coord(0, 0) end,
                    GetUnit = function()
                        return { GetName = function() return name .. "-1" end }
                    end,
                }
            end,
        }
        FLIGHTGROUP = {
            New = function(_, g)
                return {
                    missionqueue = {},
                    SetDefaultInvisible = function() end,
                    SetDefaultImmortal = function() end,
                    AddMission = function(self, auf)
                        _missions_added[#_missions_added + 1] = auf
                        table.insert(self.missionqueue, auf)
                    end,
                }
            end,
        }
        AUFTRAG = {
            NewORBIT_CIRCLE = function(_, coord, alt, speed)
                _next_orbit_id = _next_orbit_id + 1
                local id = _next_orbit_id
                local obj = {
                    _id = id,
                    _coord = coord,
                    _alt = alt,
                    _speed = speed,
                    _over = false,
                    _success_conds = {},
                    SetPriority = function() end,
                    IsOver = function(self) return self._over end,
                    AddConditionSuccess = function(self, fn)
                        self._success_conds[#self._success_conds + 1] = fn
                        _orbit_events[#_orbit_events + 1] = { id = id, event = "AddConditionSuccess", result = fn() }
                        return self
                    end,
                    Cancel = function(self)
                        self._over = true
                        _orbit_events[#_orbit_events + 1] = { id = id, event = "Cancel" }
                        return self
                    end,
                }
                return obj
            end,
        }
        SET_GROUP = {
            New = function()
                local s = { Set = {} }
                function s:FilterPrefixes() return self end
                function s:FilterCoalitions() return self end
                function s:FilterOnce() return self end
                function s:AddGroup(g) self.Set[1] = g; return self end
                return s
            end,
        }
        ZONE_GROUP = { New = function() return {} end }
        SET_CLIENT = {
            New = function()
                local s = {}
                function s:FilterCoalitions() return self end
                function s:FilterZones() return self end
                function s:FilterActive() return self end
                function s:FilterStart() return self end
                function s:ForEachClient() end
                return s
            end,
        }
        AUTOLASE = {
            New = function(_, set, side, alias, pilotSet)
                local inst = {
                    SetMaxLasingTargets = function(self) return self end,
                    SetLasingParameters = function(self) return self end,
                    SetNotifyPilots = function(self) return self end,
                    DisableThreatLevelMenu = function(self) return self end,
                    SetSmokeTargets = function(self) return self end,
                    EnableSmokeMenu = function(self) return self end,
                    SetLaserCodes = function(self) return self end,
                    SetRecceLaserCode = function(self) return self end,
                    SetRecceSmokeColor = function(self) return self end,
                }
                _created_insts[#_created_insts + 1] = inst
                return inst
            end,
        }
        dcsRetribution = {
            plugins = {
                MooseAutolase = {
                    MooseAutolaseDebug = true,
                    JTACs = {
                        {
                            frontline = "A/B",
                            callsign = "Axeman 1",
                            groupName = "JTAC Alpha",
                            laserCode = 1688,
                            uhf = 251,
                            vhf = 124,
                            orbitAlt = 15000,
                            maxLasing = 1,
                        },
                    },
                },
            },
        }
    """)
    lua.execute(MOOSE_AUTOLASE_LUA.read_text(encoding="utf-8"))

    # Belt-and-suspenders CTLD stop + cleanup ran for JTAC Alpha
    assert list(lua.globals()._ctld_stops.values()) == ["JTAC Alpha"]
    assert list(lua.globals()._ctld_cleanups.values()) == ["JTAC Alpha"]

    # Initial orbit #1 at (0,0) alt 15000
    assert lua.eval("#_missions_added") == 1
    assert lua.eval("_created_insts[1]._orbitAlt") == 15000

    # 1. First lase target at (500, 0), alt 16000 -> alt changed, replaces orbit #1 with #2
    lua.execute("""
        local inst = _created_insts[1]
        inst:_ReplaceOrbitAt(_make_coord(500, 0), inst._altTgtFt, "first lase")
    """)
    assert lua.eval("#_missions_added") == 2
    events = [dict(e) for e in lua.globals()._orbit_events.values()]
    assert events == [
        {"id": 1, "event": "AddConditionSuccess", "result": True},
        {"id": 1, "event": "Cancel"},
    ]

    # 2. Re-lase 240s later on same/adjacent target at (1900, 0) (1400m <= 1500m), same alt 16000 -> NO-OP
    lua.execute("""
        local inst = _created_insts[1]
        inst:_ReplaceOrbitAt(_make_coord(1900, 0), inst._altTgtFt, "relase within 1500m")
    """)
    assert lua.eval("#_missions_added") == 2
    assert lua.eval("#_orbit_events") == 2

    # 3. Target > 1500m away at (2500, 0) (2000m from 500,0), same alt 16000 -> replaces orbit #2 with #3
    lua.execute("""
        local inst = _created_insts[1]
        inst:_ReplaceOrbitAt(_make_coord(2500, 0), inst._altTgtFt, "distant target")
    """)
    assert lua.eval("#_missions_added") == 3
    events = [dict(e) for e in lua.globals()._orbit_events.values()]
    assert events[2:] == [
        {"id": 2, "event": "AddConditionSuccess", "result": True},
        {"id": 2, "event": "Cancel"},
    ]

    # 4. Current orbit ended externally (IsOver() == true) -> replaces even within 1500m at same alt,
    #    and MUST NOT re-cancel or attach AddConditionSuccess to the already-over orbit #3.
    events_before_step4 = lua.eval("#_orbit_events")
    lua.execute("""
        local inst = _created_insts[1]
        inst._currentOrbitAuftrag._over = true
        inst:_ReplaceOrbitAt(_make_coord(2600, 0), inst._altTgtFt, "ended orbit")
    """)
    assert lua.eval("#_missions_added") == 4
    assert lua.eval("#_orbit_events") == events_before_step4

    # 4b. Broken AUFTRAG whose IsOver() raises an error -> treated as over (replaced, not kept or re-cancelled)
    lua.execute("""
        local inst = _created_insts[1]
        inst._currentOrbitAuftrag.IsOver = function() error("corrupted orbit") end
        inst:_ReplaceOrbitAt(_make_coord(2650, 0), inst._altTgtFt, "corrupted orbit")
    """)
    assert lua.eval("#_missions_added") == 5
    assert lua.eval("#_orbit_events") == events_before_step4

    # 5. Return to home orbit (alt 15000 != 16000) -> replaces active orbit #5 with #6 cleanly
    lua.execute("""
        local inst = _created_insts[1]
        inst:_ReplaceOrbitAt(inst._homeCoord, inst._altHomeFt, "target destroyed")
    """)
    assert lua.eval("#_missions_added") == 6
    assert lua.eval("_created_insts[1]._orbitAlt") == 15000
    events = [dict(e) for e in lua.globals()._orbit_events.values()]
    assert events[-2:] == [
        {"id": 5, "event": "AddConditionSuccess", "result": True},
        {"id": 5, "event": "Cancel"},
    ]


def _extract_moose_function(src: str, signature: str) -> str:
    start = src.index(signature)
    depth = 0
    lines = src[start:].splitlines()
    out: list[str] = []
    # Match exact function block by counting Lua block openers/closers
    for line in lines:
        out.append(line)
        stripped = line.strip()
        # Count block openers and closers on non-comment lines
        if stripped.startswith("--"):
            continue
        depth += len(re.findall(r"\b(function|if|for|while|do)\b", stripped))
        # 'elseif' has 'if' inside? No, \bif\b does not match elseif; 'do' inside for/while:
        # subtract 'do' that pairs with 'for'/'while' on the same line
        if re.search(r"\b(for|while)\b.*\bdo\b", stripped):
            depth -= 1
        depth -= len(re.findall(r"\bend\b", stripped))
        if depth == 0:
            break
    assert depth == 0, f"Failed to extract {signature}"
    return "\n".join(out)


def test_real_moose_auftrag_evaluate_honors_add_condition_success() -> None:
    """Verify against the real Moose.lua AUFTRAG:Evaluate / AddConditionSuccess /
    EvalConditionsAny code that attaching AddConditionSuccess(function() return true end)
    turns a cancelled orbit AUFTRAG from failed! into success! in both:
    - Live coordinate-orbit state (Ntargets0==1, Ntargets==1, Nelements==1, Ncasualties==0)
    - Unassigned/empty-target state (Ntargets0==0, Nelements==0, Ncasualties==0)."""
    moose_src = MOOSE_LUA.read_text(encoding="utf-8")
    add_cond_src = _extract_moose_function(
        moose_src, "function AUFTRAG:AddConditionSuccess(ConditionFunction,...)"
    )
    eval_any_src = _extract_moose_function(
        moose_src, "function AUFTRAG:EvalConditionsAny(Conditions)"
    )
    evaluate_src = _extract_moose_function(moose_src, "function AUFTRAG:Evaluate()")

    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        AUFTRAG = {
            Type = {
                ORBIT = "Orbit",
                TROOPTRANSPORT = "Troop Transport",
                ESCORT = "Escort",
                CARGOTRANSPORT = "Cargo Transport",
                RESCUEHELO = "Rescue Helo",
            },
        }
        AUFTRAG.__index = AUFTRAG
    """)
    lua.execute(add_cond_src)
    lua.execute(eval_any_src)
    lua.execute(evaluate_src)

    lua.execute("""
        function _make_orbit_auftrag(num, n_elements, n_targets, n_targets0)
            local obj = setmetatable({
                auftragsnummer = num,
                type = AUFTRAG.Type.ORBIT,
                lid = "AUFTRAG #" .. tostring(num) .. " | ",
                verbose = 0,
                Ncasualties = 0,
                Nelements = n_elements,
                Nkills = 0,
                conditionSuccess = {},
                conditionFailure = {},
                conditionSuccessSet = false,
                conditionFailureSet = false,
                _logs = {},
                _outcome = nil,
                GetTargetDamage = function() return 0 end,
                CountMissionTargets = function() return n_targets end,
                GetTargetInitialNumber = function() return n_targets0 end,
                GetTargetLife = function() return n_targets end,
                GetTargetInitialLife = function() return n_targets0 end,
                I = function(self, msg) self._logs[#self._logs + 1] = msg end,
                Failed = function(self) self._outcome = "FAILED" end,
                Success = function(self) self._outcome = "SUCCESS" end,
            }, AUFTRAG)
            return obj
        end

        -- Real DCS coordinate-orbit state (TARGET.ObjectType.COORDINATE -> Ntargets0=1, Ntargets=1, Nelements=1)
        _coord_without = _make_orbit_auftrag(1, 1, 1, 1)
        _coord_without:Evaluate()

        _coord_with = _make_orbit_auftrag(2, 1, 1, 1)
        _coord_with:AddConditionSuccess(function() return true end)
        _coord_with:Evaluate()

        -- Unassigned/0-target fallback state (Nelements==0, Ncasualties==0, Ntargets0==0)
        _zero_without = _make_orbit_auftrag(3, 0, 0, 0)
        _zero_without:Evaluate()

        _zero_with = _make_orbit_auftrag(4, 0, 0, 0)
        _zero_with:AddConditionSuccess(function() return true end)
        _zero_with:Evaluate()
    """)

    # Without AddConditionSuccess: both fail
    assert lua.globals()._coord_without["_outcome"] == "FAILED"
    coord_without_logs = list(lua.globals()._coord_without["_logs"].values())
    assert any(
        "Mission 1 [Orbit] failed!" in m for m in coord_without_logs
    ), coord_without_logs

    assert lua.globals()._zero_without["_outcome"] == "FAILED"

    # With AddConditionSuccess(function() return true end): both succeed
    assert lua.globals()._coord_with["_outcome"] == "SUCCESS"
    coord_with_logs = list(lua.globals()._coord_with["_logs"].values())
    assert any(
        "Mission 2 [Orbit] success!" in m for m in coord_with_logs
    ), coord_with_logs
    assert not any("failed!" in m for m in coord_with_logs), coord_with_logs

    assert lua.globals()._zero_with["_outcome"] == "SUCCESS"
    zero_with_logs = list(lua.globals()._zero_with["_logs"].values())
    assert any(
        "Mission 4 [Orbit] success!" in m for m in zero_with_logs
    ), zero_with_logs
    assert not any("failed!" in m for m in zero_with_logs), zero_with_logs
