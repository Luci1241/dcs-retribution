from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from lupa.lua51 import LuaRuntime

from game.ato import FlightType
from game.data.weapons import WeaponType
from game.missiongenerator.aircraft.ewrj import member_ew_capabilities
from game.missiongenerator.aircraft.waypoints.splitpoint import SplitPointBuilder
from game.settings import Settings

REPO_ROOT = Path(__file__).resolve().parents[2]
SD3_DIR = REPO_ROOT / "resources" / "plugins" / "splashdamage3"
EWRJ_DIR = REPO_ROOT / "resources" / "plugins" / "ewrj"


def _make_dcs_lua_env() -> LuaRuntime:
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        _env_infos = {}
        _env_errors = {}
        _scheduled = {}
        _handlers = {}
        _user_flags = {}
        _radio_menus = {}
        _group_roe_calls = {}
        _now = 100
        _get_groups_calls = 0
        _get_sam_groups_calls = 0

        env = {
            info = function(msg) _env_infos[#_env_infos + 1] = tostring(msg) end,
            error = function(msg) _env_errors[#_env_errors + 1] = tostring(msg) end,
        }
        timer = {
            getTime = function() return _now end,
            scheduleFunction = function(fn, arg, t)
                _scheduled[#_scheduled + 1] = { fn = fn, arg = arg, t = t }
                return #_scheduled
            end,
        }
        world = {
            event = {
                S_EVENT_SHOT = 1,
                S_EVENT_HIT = 2,
                S_EVENT_DEAD = 8,
                S_EVENT_KILL = 28,
                S_EVENT_BIRTH = 15,
            },
            VolumeType = { SPHERE = 0 },
            addEventHandler = function(h) _handlers[#_handlers + 1] = h end,
            removeEventHandler = function(h) end,
            searchObjects = function() end,
        }
        trigger = {
            action = {
                outText = function() end,
                explosion = function() end,
                setUserFlag = function(k, v) _user_flags[k] = v end,
            },
            misc = {
                getUserFlag = function(k) return _user_flags[k] or 0 end,
            },
        }
        missionCommands = {
            addSubMenu = function(name, parent)
                local m = { name = name, parent = parent }
                _radio_menus[#_radio_menus + 1] = m
                return m
            end,
            addCommand = function(name, parent, fn, ...) end,
            removeItem = function(item) end,
        }
        land = {
            getHeight = function() return 0 end,
            isVisible = function() return true end,
        }
        coalition = {
            side = { NEUTRAL = 0, RED = 1, BLUE = 2 },
            getGroups = function(side, cat)
                _get_groups_calls = _get_groups_calls + 1
                if cat == Group.Category.GROUND or cat == Group.Category.SHIP then
                    _get_sam_groups_calls = _get_sam_groups_calls + 1
                end
                return (_mock_groups and _mock_groups[side] and _mock_groups[side][cat]) or {}
            end,
            getStaticObjects = function() return {} end,
        }
        Group = {
            Category = { AIRPLANE = 0, HELICOPTER = 1, GROUND = 2, SHIP = 3 },
            getByName = function(name) return _mock_groups_by_name and _mock_groups_by_name[name] or nil end,
        }
        Unit = {
            Category = { AIRPLANE = 0, HELICOPTER = 1, GROUND_UNIT = 2, SHIP = 3, STRUCTURE = 4 },
            SensorType = { RADAR = 1, AS = 2 },
            getByName = function(name) return _mock_units_by_name and _mock_units_by_name[name] or nil end,
        }
        Object = {
            Category = { UNIT = 1, WEAPON = 2, STATIC = 3, BASE = 4, SCENERY = 5, CARGO = 6 },
        }
        Weapon = {
            Category = { SHELL = 0, MISSILE = 1, ROCKET = 2, BOMB = 3 },
            GuidanceType = { INS = 1, IR = 2, RADAR_ACTIVE = 3, RADAR_SEMI_ACTIVE = 4, RADAR_PASSIVE = 5, LASER = 7 },
            MissileCategory = { AAM = 1, SAM = 2 },
        }
        AI = {
            Option = {
                Air = {
                    id = { ECM_USING = 13 },
                    val = { ECM_USING = { NEVER_USE = 0, USE_IF_DETECTED_LOCK_BY_RADAR = 2 } },
                },
                Ground = {
                    id = { ROE = 0 },
                    val = { ROE = { WEAPON_HOLD = 4, OPEN_FIRE = 2 } },
                },
                Naval = {
                    id = { ROE = 0 },
                    val = { ROE = { WEAPON_HOLD = 4, OPEN_FIRE = 2 } },
                },
            },
        }
        _mock_groups = {}
        _mock_groups_by_name = {}
        _mock_units_by_name = {}
    """)
    return lua


@pytest.mark.parametrize("plugin_dir", [SD3_DIR, EWRJ_DIR])
def test_plugin_json_valid_and_no_typos(plugin_dir: Path) -> None:
    data = json.loads((plugin_dir / "plugin.json").read_text(encoding="utf-8"))
    assert "Multipler" not in data["nameInUI"]
    assert "Scipt" not in data["nameInUI"]
    for opt in data["specificOptions"]:
        assert re.fullmatch(r"[A-Za-z0-9_]+", opt["mnemonic"]), opt["mnemonic"]
        assert "Multipler" not in opt["nameInUI"], opt["nameInUI"]
        assert "Scipt" not in opt["nameInUI"], opt["nameInUI"]
    for wo in data["scriptsWorkOrders"] + data["configurationWorkOrders"]:
        assert (plugin_dir / wo["file"]).is_file(), wo["file"]


def test_splashdamage_347_lua_and_config_wiring() -> None:
    lua = _make_dcs_lua_env()
    lua.execute("""
        dcsRetribution = {
            plugins = {
                splashdamage3 = {
                    game_messages = false,
                    debug = false,
                    weapon_missing_message = false,
                    enable_radio_menu = true,
                    wave_explosions = true,
                    larger_explosions = true,
                    use_dynamic_blast_radius = true,
                    dynamic_blast_radius_modifier = 200,
                    damage_model = true,
                    static_damage_boost = 2000,
                    overall_scaling = 100,
                    unit_disabled_health = 30,
                    unit_cant_fire_health = 40,
                    infantry_cant_fire_health = 60,
                    cluster_enabled = false,
                    cluster_bomblet_reduction_modifier = false,
                    cluster_bomblet_damage_modifier = 2,
                    rocket_multiplier = 130,
                    shipRadarDamageEnable = true,
                    oca_aircraft_damage_boost = 2500,
                    ordnance_protection = true,
                    ordnance_protection_radius = 20,
                    detect_ordnance_destruction = true,
                    snap_to_ground_if_destroyed_by_large_explosion = false,
                    max_snapped_height = 80,
                    recent_large_explosion_snap = true,
                    recent_large_explosion_range = 100,
                    recent_large_explosion_time = 4,
                    track_groundunitordnance = true,
                    groundunitordnance_damage_modifier = 1,
                    groundunitordnance_blastwave_modifier = 4,
                    track_pre_explosion_agl_gate = true,
                    track_pre_explosion_agl_limit = 1000,
                    napalm_continuousdamage_enable = false,
                    cookoff_final_explosion_enabled = false,
                    only_players_weapons = false,
                    CriticalComponent = false,
                    CriticalComponent_Chance = 0.01,
                    CriticalComponent_Explosion_Power = 50,
                },
            },
        }
    """)
    sd_src = (SD3_DIR / "Splash_Damage_3.4.7_Standard_Retribution.lua").read_text(
        encoding="utf-8"
    )
    cfg_src = (SD3_DIR / "sd3-config.lua").read_text(encoding="utf-8")
    lua.execute(sd_src)
    assert lua.eval("#_radio_menus") == 0
    lua.execute(cfg_src)

    opts = lua.globals().splash_damage_options
    assert opts["overall_scaling"] == pytest.approx(1.0)
    assert opts["rocket_multiplier"] == pytest.approx(1.3)
    assert opts["dynamic_blast_radius_modifier"] == pytest.approx(2.0)
    assert opts["cluster_bomblet_reductionmodifier"] is False
    assert opts["cluster_bomblet_damage_modifier"] == 2
    assert opts["shipRadarDamageEnable"] is True
    assert opts["oca_aircraft_damage_boost"] == 2500
    assert opts["ordnance_protection_radius"] == 20
    assert opts["track_groundunitordnance"] is True
    assert opts["track_pre_explosion_agl_gate"] is True
    assert opts["track_pre_explosion_agl_limit"] == 1000
    assert opts["napalm_continuousdamage_enable"] is False
    assert opts["cookoff_final_explosion_enabled"] is False
    assert opts["only_players_weapons"] is False
    assert lua.eval("#_radio_menus") > 0

    # Ensure airborne low-flying aircraft do not get OCA parked boost and getAGL returns nil on error
    assert (
        "if (okAir and not inAir) or (not okAir and agl ~= nil and agl < 2) then"
        in sd_src
    )
    assert "if not okp or not p then return nil end" in sd_src


def test_splashdamage_347_ag_weapons_and_siaw_arm_ship_radar() -> None:
    lua = _make_dcs_lua_env()
    lua.execute("""
        net = { get_player_list = function() return {} end }
        dcsRetribution = {
            plugins = {
                splashdamage3 = {
                    game_messages = false,
                    debug = false,
                    weapon_missing_message = false,
                    enable_radio_menu = false,
                    wave_explosions = true,
                    larger_explosions = true,
                    use_dynamic_blast_radius = true,
                    dynamic_blast_radius_modifier = 200,
                    damage_model = true,
                    static_damage_boost = 2000,
                    overall_scaling = 100,
                    unit_disabled_health = 30,
                    unit_cant_fire_health = 40,
                    infantry_cant_fire_health = 60,
                    cluster_enabled = false,
                    cluster_bomblet_reduction_modifier = false,
                    cluster_bomblet_damage_modifier = 2,
                    rocket_multiplier = 130,
                    shipRadarDamageEnable = true,
                    oca_aircraft_damage_boost = 2500,
                    ordnance_protection = false,
                    ordnance_protection_radius = 20,
                    detect_ordnance_destruction = false,
                    snap_to_ground_if_destroyed_by_large_explosion = false,
                    max_snapped_height = 80,
                    recent_large_explosion_snap = false,
                    recent_large_explosion_range = 100,
                    recent_large_explosion_time = 4,
                    track_groundunitordnance = true,
                    groundunitordnance_damage_modifier = 1,
                    groundunitordnance_blastwave_modifier = 4,
                    track_pre_explosion_agl_gate = false,
                    track_pre_explosion_agl_limit = 1000,
                    napalm_continuousdamage_enable = false,
                    cookoff_final_explosion_enabled = false,
                    only_players_weapons = false,
                    CriticalComponent = false,
                    CriticalComponent_Chance = 0.01,
                    CriticalComponent_Explosion_Power = 50,
                },
            },
        }
    """)
    sd_src = (SD3_DIR / "Splash_Damage_3.4.7_Standard_Retribution.lua").read_text(
        encoding="utf-8"
    )
    cfg_src = (SD3_DIR / "sd3-config.lua").read_text(encoding="utf-8")
    lua.execute(sd_src)
    lua.execute(cfg_src)

    expl = lua.globals().explTable
    assert expl["POBIT_F16V_SIAW"]["explosive"] == 70
    assert expl["POBIT_F16V_SIAW"]["groundordnance"] is None

    assert expl["M30"]["explosive"] == 0
    assert expl["M30"]["cluster"] is True
    assert expl["M30"]["submunition_count"] == 644
    assert expl["M30"]["submunition_explosive"] == pytest.approx(0.1)
    assert expl["M30"]["submunition_name"] == "M77"
    assert expl["M30"]["Skip_larger_explosions"] is True
    assert expl["M30"]["Skip_damage_model"] is True
    assert expl["M30"]["groundordnance"] is True

    assert expl["M31"]["explosive"] == 91
    assert expl["M31"]["groundordnance"] is True

    assert expl["M270A1_GMLRS"]["explosive"] == 91
    assert expl["M270A1_GMLRS"]["groundordnance"] is True

    # Simulate S_EVENT_SHOT for all 4 weapons + impact paths & config branches
    lua.execute("""
        land.getIP = function() return nil end
        _explosions = {}
        trigger.action.explosion = function(pt, power)
            _explosions[#_explosions + 1] = { pt = pt, power = power }
        end
        _ship_emission = true
        local mock_ship = {
            isExist = function() return true end,
            getCategory = function() return Object.Category.UNIT end,
            getDesc = function()
                return {
                    category = Unit.Category.SHIP,
                    box = {
                        min = { x = -10, y = -3, z = -4 },
                        max = { x = 10, y = 8, z = 4 },
                    },
                }
            end,
            getPoint = function() return { x = 10, y = 0, z = 0 } end,
            getTypeName = function() return "MOSCOW" end,
            enableEmission = function(_, flag) _ship_emission = flag end,
        }
        world.searchObjects = function(cats, vol, fn)
            if type(cats) == "table" then
                fn(mock_ship)
            end
        end

        local function make_weapon(id, type_name, cat, missile_cat)
            local alive = true
            return {
                id_ = id,
                _kill = function() alive = false end,
                isExist = function() return alive end,
                getTypeName = function() return type_name end,
                getCategory = function() return cat end,
                getDesc = function()
                    return {
                        category = cat,
                        MissileCategory = missile_cat,
                    }
                end,
                getPoint = function() return { x = 0, y = 0, z = 0 } end,
                getPosition = function()
                    return {
                        p = { x = 0, y = 0, z = 0 },
                        x = { x = 1, y = 0, z = 0 },
                    }
                end,
                getVelocity = function() return { x = 300, y = -50, z = 0 } end,
            }
        end

        local function make_initiator(type_name, player_name)
            return {
                isExist = function() return true end,
                getTypeName = function() return type_name end,
                getName = function() return type_name .. "_1" end,
                getPlayerName = function() return player_name end,
                getID = function() return 100 end,
            }
        end

        local handler = _handlers[1]
        assert(handler and handler.onEvent, "SD3 event handler not registered")

        _siaw = make_weapon(9001, "POBIT_F16V_SIAW", Weapon.Category.MISSILE, 6)
        _m30 = make_weapon(9002, "M30", Weapon.Category.MISSILE, 6)
        _m31 = make_weapon(9003, "M31", Weapon.Category.MISSILE, 6)
        _m270 = make_weapon(9004, "M270A1_GMLRS", Weapon.Category.MISSILE, 6)

        handler:onEvent({ id = world.event.S_EVENT_SHOT, initiator = make_initiator("F-16C_50", "Viper1"), weapon = _siaw })
        handler:onEvent({ id = world.event.S_EVENT_SHOT, initiator = make_initiator("CHAP_M142_GMLRS_M30", nil), weapon = _m30 })
        handler:onEvent({ id = world.event.S_EVENT_SHOT, initiator = make_initiator("CHAP_M142_GMLRS_M31", nil), weapon = _m31 })
        handler:onEvent({ id = world.event.S_EVENT_SHOT, initiator = make_initiator("CH_M270A1_GMLRS", nil), weapon = _m270 })
    """)

    tracked = lua.globals().tracked_weapons
    assert tracked[9001] is not None
    assert tracked[9001]["isGroundUnitOrdnance"] is None
    # M30 is silently skipped when cluster_enabled = false (no 0-power puff, no ground slot wasted)
    assert tracked[9002] is None
    assert tracked[9003] is not None
    assert tracked[9003]["isGroundUnitOrdnance"] is True
    assert tracked[9004] is not None
    assert tracked[9004]["isGroundUnitOrdnance"] is True

    infos = list(lua.globals()._env_infos.values())
    assert not any("missing from script" in msg for msg in infos), infos

    # 1. Impact M31 & M270A1_GMLRS: power == 91, cleared from tracked_weapons, no ARM ship radar disable
    lua.execute("""
        _explosions = {}
        _m31._kill()
        _m270._kill()
        track_wpns()
    """)
    assert tracked[9003] is None
    assert tracked[9004] is None
    assert lua.globals()._ship_emission is True
    gmlrs_powers = [e["power"] for e in lua.globals()._explosions.values()]
    assert gmlrs_powers == [pytest.approx(91.0), pytest.approx(91.0)]

    # 2. Impact M30 with cluster_enabled = false (Retribution default): skipped cleanly, no cluster scan, no explosion
    lua.execute("""
        _explosions = {}
        _scheduled_before_m30_off = #_scheduled
        _m30._kill()
        track_wpns()
    """)
    assert tracked[9002] is None
    assert len(list(lua.globals()._explosions.values())) == 0
    sched_after_off = list(lua.globals()._scheduled.values())[
        lua.globals()._scheduled_before_m30_off :
    ]
    assert not any(
        s["arg"] is not None and s["arg"][3] == "M30" for s in sched_after_off
    )

    # 3. Impact M30 with cluster_enabled = true: schedules track_wpns_cluster_scan with M77 submunitions, no standard blast
    lua.execute("""
        splash_damage_options.cluster_enabled = true
        _explosions = {}
        _scheduled_before_m30_on = #_scheduled
        local handler = _handlers[1]
        local m30_cluster = {
            id_ = 9005,
            _alive = true,
            isExist = function(self) return self._alive end,
            getTypeName = function() return "M30" end,
            getCategory = function() return Weapon.Category.MISSILE end,
            getDesc = function() return { category = Weapon.Category.MISSILE, MissileCategory = 6 } end,
            getPoint = function() return { x = 0, y = 0, z = 0 } end,
            getPosition = function() return { p = { x = 0, y = 0, z = 0 }, x = { x = 1, y = 0, z = 0 } } end,
            getVelocity = function() return { x = 300, y = -50, z = 0 } end,
        }
        handler:onEvent({
            id = world.event.S_EVENT_SHOT,
            initiator = {
                isExist = function() return true end,
                getTypeName = function() return "CHAP_M142_GMLRS_M30" end,
                getName = function() return "HIMARS_2" end,
                getPlayerName = function() return nil end,
                getID = function() return 101 end,
            },
            weapon = m30_cluster,
        })
        m30_cluster._alive = false
        track_wpns()
        splash_damage_options.cluster_enabled = false
    """)
    assert len(list(lua.globals()._explosions.values())) == 0
    cluster_scans = [
        s
        for s in list(lua.globals()._scheduled.values())[
            lua.globals()._scheduled_before_m30_on :
        ]
        if s["arg"] is not None and s["arg"][3] == "M30"
    ]
    assert len(cluster_scans) == 1
    scan_args = cluster_scans[0]["arg"]
    assert scan_args[3] == "M30"
    assert scan_args[4] == "M77"
    assert scan_args[5] == 644
    assert scan_args[6] == pytest.approx(0.2)

    # 4. Impact POBIT_F16V_SIAW near mock ship -> must trigger antiRadiationMissiles ship radar disable
    lua.execute("""
        _siaw._kill()
        track_wpns()
    """)
    assert tracked[9001] is None
    assert lua.globals()._ship_emission is False
    infos_after = list(lua.globals()._env_infos.values())
    assert any("BDA: MOSCOW radar disabled" in msg for msg in infos_after), infos_after

    # 5. track_groundunitordnance = false -> GMLRS weapons not tracked and NOT logged missing, SIAW still tracked
    lua.execute("""
        splash_damage_options.track_groundunitordnance = false
        local handler = _handlers[1]
        local function fire_one(id, wname, init_type, pname)
            local w = {
                id_ = id,
                isExist = function() return true end,
                getTypeName = function() return wname end,
                getCategory = function() return Weapon.Category.MISSILE end,
                getDesc = function() return { category = Weapon.Category.MISSILE, MissileCategory = 6 } end,
                getPoint = function() return { x = 0, y = 0, z = 0 } end,
                getPosition = function() return { p = { x = 0, y = 0, z = 0 }, x = { x = 1, y = 0, z = 0 } } end,
                getVelocity = function() return { x = 300, y = -50, z = 0 } end,
            }
            handler:onEvent({
                id = world.event.S_EVENT_SHOT,
                initiator = {
                    isExist = function() return true end,
                    getTypeName = function() return init_type end,
                    getName = function() return init_type .. "_2" end,
                    getPlayerName = function() return pname end,
                    getID = function() return 102 end,
                },
                weapon = w,
            })
        end
        fire_one(9011, "POBIT_F16V_SIAW", "F-16C_50", "Viper1")
        fire_one(9012, "M30", "CHAP_M142_GMLRS_M30", nil)
        fire_one(9013, "M31", "CHAP_M142_GMLRS_M31", nil)
        fire_one(9014, "M270A1_GMLRS", "CH_M270A1_GMLRS", nil)
    """)
    assert tracked[9011] is not None
    assert tracked[9012] is None
    assert tracked[9013] is None
    assert tracked[9014] is None

    all_infos = list(lua.globals()._env_infos.values())
    all_errors = list(lua.globals()._env_errors.values())
    assert not any("missing from script" in msg for msg in all_infos), all_infos
    assert not any("Error in track_wpns" in msg for msg in all_infos), all_infos
    assert all_errors == [], all_errors


def test_somon_ew_defaults_modded_sams_mako_cache_and_handshake() -> None:
    lua = _make_dcs_lua_env()
    somon_src = (EWRJ_DIR / "Somon_EW_Jamming_AI.lua").read_text(encoding="utf-8")
    cfg_src = (EWRJ_DIR / "ewrj_config.lua").read_text(encoding="utf-8")
    lua.execute(somon_src)
    lua.execute(cfg_src)

    ew = lua.globals().EWJam
    s = ew["settings"]
    assert s["pointDefenseEnabled"] is False
    assert s["gpsJamEnabled"] is False
    assert s["enemyJammerEnabled"] is False
    assert s["maldCounterEnabled"] is False
    assert s["debugToScreen"] is False
    assert s["ecmStatusHud"] is False
    assert s["jammerStartupReport"] is False
    assert s["maldEnabled"] is True
    assert s["samRescanInterval"] == 60
    assert ew["podProfiles"]["SPJ"]["maxTargets"] == 1

    # Modded SAM / ship / EWR recognition and exclusions
    recognized = lua.eval("""
        function(tn, attrs, has_radar)
            local u = {
                isExist = function() return true end,
                getLife = function() return 100 end,
                getTypeName = function() return tn end,
                hasAttribute = function(_, a) return attrs and attrs[a] == true or false end,
                hasSensors = function(_, st) return has_radar == true end,
            }
            return EWJam.isSamThreatUnit(u), EWJam.samMultiplier(tn), EWJam.isShoradType(tn)
        end
    """)
    for tn, expected_mult, expected_shorad in [
        ("USS_Arleigh_Burke_IIa", 0.45, False),
        ("TICONDEROG", 0.45, False),
        ("MOSCOW", 0.55, False),
        ("SAMPT_MRI_ARABEL", 0.40, False),
        ("SA-17 Buk M1-2 LN 9A310M1-2", 0.65, False),
        ("EWR 1L119 Nebo-SVU", 0.55, False),
        ("CH_MIM104_LTAMDS", 0.35, False),
        ("CH_S350_50N6", 0.45, False),
        ("CH_HQ22_STR", 0.45, False),
        ("CH_F124", 0.42, False),
        ("CH_BoxerSkyranger", 0.70, True),
        ("CH_SkySabreGiraffe", 0.50, False),
        ("CHAP_IRISTSLM_STR", 0.50, False),
    ]:
        ok, mult, shorad = recognized(tn, None, False)
        assert ok is True, tn
        assert mult == pytest.approx(expected_mult), tn
        assert shorad is expected_shorad, tn

    # Command posts excluded
    for excluded in ("S-400 54K6 cp", "Patriot cp"):
        ok, _, _ = recognized(excluded, lua.table_from({"SAM TR": True}), True)
        assert ok is False, excluded

    # Attribute/sensor-based fallback recognizes unknown modded SAM
    ok, _, _ = recognized("FutureModRadar9000", lua.table_from({"SAM SR": True}), False)
    assert ok is True

    # MAKO_A2G_C classified as forced offensive anti-radiation munition, NOT trackedMissiles
    lua.execute("""
        local mako = {
            isExist = function() return true end,
            getTypeName = function() return "MAKO_A2G_C" end,
            getPoint = function() return { x = 5000, y = 5000, z = 0 } end,
            getDesc = function()
                return {
                    category = Weapon.Category.MISSILE,
                    missileCategory = Weapon.MissileCategory.AAM,
                    guidance = Weapon.GuidanceType.RADAR_ACTIVE,
                    displayName = "Mako A2G",
                }
            end,
        }
        local shooter = {
            getCoalition = function() return coalition.side.BLUE end,
            getTypeName = function() return "F-22A" end,
            getPlayerName = function() return "Pilot" end,
        }
        EWJam.eventHandler:onEvent({ id = world.event.S_EVENT_SHOT, weapon = mako, initiator = shooter })
    """)
    assert lua.eval("#EWJam.trackedMissiles") == 0
    assert lua.eval("#EWJam.trackedHarms") == 1
    assert lua.eval("EWJam.trackedHarms[1].isAntiRadar") is True

    # Cache reuse (zero extra coalition.getGroups calls in collectThreatGroups),
    # per-coalition packageBonusBySide, Skynet handshake, and S_EVENT_DEAD pruning.
    lua.execute("""
        math.random = function() return 0.0 end
        local function make_unit(name, tn, side, x, y, z, grp_ref)
            return {
                isExist = function() return true end,
                getName = function() return name end,
                getTypeName = function() return tn end,
                getCoalition = function() return side end,
                getLife = function() return 100 end,
                getPoint = function() return { x = x, y = y, z = z } end,
                getPlayerName = function() return nil end,
                getGroup = function() return grp_ref() end,
                hasAttribute = function() return false end,
                hasSensors = function() return false end,
            }
        end
        local function make_group(name, cat, side, units)
            local g
            g = {
                getName = function() return name end,
                getCategory = function() return cat end,
                getCoalition = function() return side end,
                isExist = function() return true end,
                getUnits = function() return units end,
                getController = function()
                    return {
                        setOption = function(_, id, val) _group_roe_calls[name] = val end,
                    }
                end,
            }
            return g
        end

        local red_sam_u = make_unit("red_sam_1", "SNR_75V", coalition.side.RED, 10000, 0, 0, function() return _mock_groups_by_name["RED_SA2"] end)
        local red_sam_g = make_group("RED_SA2", Group.Category.GROUND, coalition.side.RED, { red_sam_u })
        local blue_j1 = make_unit("blue_f16_1", "F-16C_50", coalition.side.BLUE, 0, 6000, 0, function() return _mock_groups_by_name["BLUE_SEAD"] end)
        local blue_j2 = make_unit("blue_f16_2", "F-16C_50", coalition.side.BLUE, 500, 6000, 0, function() return _mock_groups_by_name["BLUE_SEAD"] end)
        local blue_g = make_group("BLUE_SEAD", Group.Category.AIRPLANE, coalition.side.BLUE, { blue_j1, blue_j2 })

        _mock_groups_by_name["RED_SA2"] = red_sam_g
        _mock_groups_by_name["BLUE_SEAD"] = blue_g
        _mock_units_by_name["blue_f16_1"] = blue_j1
        _mock_units_by_name["blue_f16_2"] = blue_j2
        _mock_groups = {
            [coalition.side.RED] = { [Group.Category.GROUND] = { red_sam_g } },
            [coalition.side.BLUE] = { [Group.Category.AIRPLANE] = { blue_g } },
        }

        EWJamming("blue_f16_1", "ALQ-99", true)
        EWJamming("blue_f16_2", "ALQ-99", true)
        EWJam.refreshSamCache(_now, true)
        _get_groups_calls = 0
        _get_sam_groups_calls = 0
        EWJam.runOffensiveTick()
        _calls_after_tick = _get_sam_groups_calls
        _blue_bonus = EWJam.packageBonusBySide[coalition.side.BLUE]
        _red_bonus = EWJam.packageBonusBySide[coalition.side.RED]
        _handshake_active = _G.JammedLaunchers["RED_SA2"] ~= nil and _G.JammedLaunchers["RED_SA2"].by == "SomonEW"

        -- S_EVENT_DEAD prunes RED_SA2 and clears handshake
        EWJam.eventHandler:onEvent({ id = world.event.S_EVENT_DEAD, initiator = red_sam_u })
        _handshake_after_dead = _G.JammedLaunchers["RED_SA2"]
        _sam_cache_after_dead = #EWJam.samCache[coalition.side.RED]

        -- Re-register and suppress RED_SA2 again, then toggle Skynet Safe Mode mid-mission
        EWJam.refreshSamCache(_now + 100, true)
        _group_roe_calls["RED_SA2"] = nil
        EWJam.runOffensiveTick()
        _roe_before_safe = _group_roe_calls["RED_SA2"]
        _handshake_before_safe = _G.JammedLaunchers["RED_SA2"] ~= nil

        EWJam.settings.useSkynetIntegration = true
        EWJam.runOffensiveTick()
        _roe_on_safe_toggle = _group_roe_calls["RED_SA2"]
        _handshake_in_safe_mode = _G.JammedLaunchers["RED_SA2"]

        -- Subsequent tick in Skynet Safe Mode makes zero ROE writes
        _group_roe_calls["RED_SA2"] = nil
        EWJam.runOffensiveTick()
        _roe_in_safe_mode = _group_roe_calls["RED_SA2"]

        -- stopEWjamm / stopIAdefjamming override auto-detected EWJAM_* group
        EWJam.settings.useSkynetIntegration = false
        local auto_u = make_unit("auto_growler_1", "EA-18G", coalition.side.BLUE, 0, 6000, 0, function() return _mock_groups_by_name["EWJAM_Auto"] end)
        local auto_g = make_group("EWJAM_Auto", Group.Category.AIRPLANE, coalition.side.BLUE, { auto_u })
        _mock_groups_by_name["EWJAM_Auto"] = auto_g
        _mock_units_by_name["auto_growler_1"] = auto_u
        _mock_groups[coalition.side.BLUE][Group.Category.AIRPLANE] = { blue_g, auto_g }
        stopEWjamm("auto_growler_1")
        stopIAdefjamming("auto_growler_1")
        _auto_override_count = 0
        -- Trigger scan via runOffensiveTick with no active offensive jammers
        EWJam.registeredUnits["blue_f16_1"].canOffensive = false
        EWJam.registeredUnits["blue_f16_2"].canOffensive = false
        _group_roe_calls["RED_SA2"] = nil
        EWJam.runOffensiveTick()
        _roe_after_stop_auto = _group_roe_calls["RED_SA2"]
    """)
    assert lua.globals()._calls_after_tick == 0
    assert lua.globals()._blue_bonus > 0
    assert lua.globals()._red_bonus == 0
    assert lua.globals()._handshake_active is True
    assert lua.globals()._handshake_after_dead is None
    assert lua.globals()._sam_cache_after_dead == 0
    assert lua.globals()._roe_before_safe == 4  # WEAPON_HOLD
    assert lua.globals()._handshake_before_safe is True
    assert lua.globals()._roe_on_safe_toggle == 2  # OPEN_FIRE released
    assert lua.globals()._handshake_in_safe_mode is None
    assert lua.globals()._roe_in_safe_mode is None
    assert lua.globals()._roe_after_stop_auto is None

    # Partial registry overrides on auto-detected units preserve the untouched flag
    lua.execute("""
        local function make_auto(name, grp_name)
            local u = {
                isExist = function() return true end,
                getName = function() return name end,
                getTypeName = function() return "EA-18G" end,
                getCoalition = function() return coalition.side.BLUE end,
                getLife = function() return 100 end,
                getPoint = function() return { x = 0, y = 6000, z = 0 } end,
                getPlayerName = function() return nil end,
                getGroup = function() return _mock_groups_by_name[grp_name] end,
            }
            local g = {
                getName = function() return grp_name end,
                getCategory = function() return Group.Category.AIRPLANE end,
                getCoalition = function() return coalition.side.BLUE end,
                isExist = function() return true end,
                getUnits = function() return { u } end,
            }
            _mock_groups_by_name[grp_name] = g
            _mock_units_by_name[name] = u
            return g
        end
        local g1 = make_auto("ag_off_stop", "EWJAM_G1")
        local g2 = make_auto("ag_def_stop", "EWJAM_G2")
        local g3 = make_auto("ag_ngj_start", "EWJAM_G3")
        _mock_groups[coalition.side.BLUE][Group.Category.AIRPLANE] = { g1, g2, g3 }
        EWJam.registeredUnits = {}
        stopEWjamm("ag_off_stop")
        stopIAdefjamming("ag_def_stop")
        startEWjamm("ag_ngj_start", "NGJ")
        _partial_results = {}
        for _, j in ipairs(EWJam.getJammers(_now + 500)) do
            _partial_results[j.unit:getName()] = {
                def = j.canDefensive,
                off = j.canOffensive,
                pod = j.pod,
            }
        end
    """)
    pr = lua.globals()._partial_results
    assert pr["ag_off_stop"]["def"] is True
    assert pr["ag_off_stop"]["off"] is False
    assert pr["ag_def_stop"]["def"] is False
    assert pr["ag_def_stop"]["off"] is True
    assert pr["ag_ngj_start"]["def"] is True
    assert pr["ag_ngj_start"]["off"] is True
    assert pr["ag_ngj_start"]["pod"] == "NGJ"


def test_ew_capabilities_and_splitpoint_primary_sead() -> None:
    def _mock_member(
        def_pod: bool = False, off_pod: bool = False, clsid: str = ""
    ) -> MagicMock:
        m = MagicMock()
        m.is_player = True
        m.loadout.has_weapon_of_type.side_effect = lambda wt: (
            (def_pod and wt == WeaponType.JAMMER)
            or (off_pod and wt == WeaponType.OFFENSIVE_JAMMER)
        )
        m.loadout.pylons = (
            {3: SimpleNamespace(clsid=clsid, name=clsid)} if clsid else {}
        )
        return m

    def _mock_flight(
        ft: FlightType, builtin_ecm: bool, builtin_jam: bool = False
    ) -> MagicMock:
        f = MagicMock()
        f.flight_type = ft
        f.squadron.aircraft.has_built_in_ecm = builtin_ecm
        f.squadron.aircraft.has_built_in_jamming = builtin_jam
        return f

    # F-22A / F-15EX / F/A-18C (builtin ECM): defensive on CAP, SPJ offensive on SEAD/DEAD
    assert member_ew_capabilities(
        _mock_flight(FlightType.BARCAP, True), _mock_member(), True
    ) == (True, False, "SPJ")
    for ft in (FlightType.SEAD, FlightType.SEAD_ESCORT, FlightType.DEAD):
        assert member_ew_capabilities(_mock_flight(ft, True), _mock_member(), True) == (
            True,
            True,
            "SPJ",
        )

    # F-16C_50 with PoBit/ALQ-184 pod gets defensive + SPJ offensive on SEAD
    assert member_ew_capabilities(
        _mock_flight(FlightType.SEAD, False), _mock_member(def_pod=True), True
    ) == (True, True, "SPJ")
    # F-16C_50 without pod blocked when ecm_required=True
    assert member_ew_capabilities(
        _mock_flight(FlightType.SEAD, False), _mock_member(), True
    ) == (False, False, "SPJ")
    # Growler ALQ-249 NGJ pod resolves NGJ profile
    assert member_ew_capabilities(
        _mock_flight(FlightType.SEAD_ESCORT, True),
        _mock_member(off_pod=True, clsid="{SUPERHORNET_PYLON_03_MB_ALQ_249_MID_BAND}"),
        True,
    ) == (True, True, "NGJ")

    # SplitPointBuilder emits stopEWjamm / stopIAdefjamming even for primary SEAD flight
    flight = _mock_flight(FlightType.SEAD, True)
    flight.is_helo = False
    flight.squadron.coalition.game.settings.ai_unlimited_fuel = False
    flight.coalition.doctrine.rtb_speed.meters_per_second = 250.0
    flight.coalition.game.settings.plugins.get.return_value = True
    flight.coalition.game.settings.plugin_option.side_effect = (
        lambda k: k == "ewrj.ai_jammer_enabled"
    )
    ai_member = _mock_member()
    ai_member.is_player = False
    flight.iter_members.return_value = [ai_member]

    builder = object.__new__(SplitPointBuilder)
    builder.flight = flight
    builder.package = SimpleNamespace(primary_flight=flight)  # type: ignore[assignment]
    unit = SimpleNamespace(name="SEAD 1-1")
    builder.group = SimpleNamespace(units=[unit], points=[])  # type: ignore[assignment]
    wp = SimpleNamespace(tasks=[], speed_locked=False, ETA_locked=True, speed=0.0)
    builder.add_tasks(wp)  # type: ignore[arg-type]

    commands = [
        t.params["action"]["params"]["command"]
        for t in wp.tasks
        if hasattr(t, "params")
        and isinstance(t.params.get("action"), dict)
        and isinstance(t.params["action"].get("params"), dict)
        and "command" in t.params["action"]["params"]
    ]
    assert any('stopEWjamm("SEAD 1-1")' in c for c in commands)
    assert any('stopIAdefjamming("SEAD 1-1")' in c for c in commands)


def test_settings_setstate_migrates_legacy_ewrj_and_sd3_keys() -> None:
    s = Settings()
    s.__setstate__(
        {
            "plugins": {
                "ewrj": True,
                "ewrj.DEBUG_OFFENSIVE": True,
                "ewrj.DEBUG_DEFENSIVE": False,
                "ewrj.DEBUG_ADVANCED": False,
                "ewrj.MISSILE_JAM_SCALE": 0.6,
                "splashdamage3": True,
                "splashdamage3.overall_scaling": 3,
                "splashdamage3.ordnance_protection_radius": 800,
            }
        }
    )
    assert "ewrj.DEBUG_OFFENSIVE" not in s.plugins
    assert "ewrj.DEBUG_DEFENSIVE" not in s.plugins
    assert "ewrj.DEBUG_ADVANCED" not in s.plugins
    assert s.plugins["ewrj.MISSILE_JAM_SCALE"] == pytest.approx(1.0)
    assert s.plugins["splashdamage3.overall_scaling"] == 100
    assert s.plugins["splashdamage3.ordnance_protection_radius"] == 20

    # Other legacy overall_scaling values < 10 are also migrated to 100
    s_legacy = Settings()
    s_legacy.__setstate__(
        {
            "plugins": {
                "splashdamage3": True,
                "splashdamage3.overall_scaling": 5,
            }
        }
    )
    assert s_legacy.plugins["splashdamage3.overall_scaling"] == 100

    # Explicit user choices on already-migrated saves are preserved
    s2 = Settings()
    s2.__setstate__(
        {
            "plugins": {
                "ewrj": True,
                "ewrj.MISSILE_JAM_SCALE": 0.6,
                "splashdamage3": True,
                "splashdamage3.track_groundunitordnance": True,
                "splashdamage3.overall_scaling": 75,
            }
        }
    )
    assert s2.plugins["ewrj.MISSILE_JAM_SCALE"] == pytest.approx(0.6)
    assert s2.plugins["splashdamage3.overall_scaling"] == 75
