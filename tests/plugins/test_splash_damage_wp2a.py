from __future__ import annotations

import re
from pathlib import Path

import pytest
from lupa.lua51 import LuaRuntime

REPO_ROOT = Path(__file__).resolve().parents[2]
SD3_DIR = REPO_ROOT / "resources" / "plugins" / "splashdamage3"
SD3_LUA = SD3_DIR / "Splash_Damage_3.4.7_Standard_Retribution.lua"
SD3_CFG = SD3_DIR / "sd3-config.lua"


def _make_sd3_env() -> LuaRuntime:
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        _env_infos = {}
        _env_errors = {}
        _scheduled = {}
        _handlers = {}
        _explosions = {}
        _user_flags = {}
        _now = 100
        _ship_emission = true

        net = { get_player_list = function() return {} end }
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
                explosion = function(pt, power)
                    _explosions[#_explosions + 1] = { pt = pt, power = power }
                end,
                setUserFlag = function(k, v) _user_flags[k] = v end,
            },
            misc = {
                getUserFlag = function(k) return _user_flags[k] or 0 end,
            },
        }
        missionCommands = {
            addSubMenu = function(name, parent) return { name = name, parent = parent } end,
            addCommand = function() end,
            removeItem = function() end,
        }
        land = {
            getHeight = function() return 0 end,
            getIP = function() return nil end,
            isVisible = function() return true end,
        }
        coalition = {
            side = { NEUTRAL = 0, RED = 1, BLUE = 2 },
            getGroups = function() return {} end,
            getStaticObjects = function() return {} end,
        }
        Group = {
            Category = { AIRPLANE = 0, HELICOPTER = 1, GROUND = 2, SHIP = 3 },
            getByName = function() return nil end,
        }
        Unit = {
            Category = { AIRPLANE = 0, HELICOPTER = 1, GROUND_UNIT = 2, SHIP = 3, STRUCTURE = 4 },
            SensorType = { RADAR = 1, AS = 2 },
            getByName = function() return nil end,
        }
        Object = {
            Category = { UNIT = 1, WEAPON = 2, STATIC = 3, BASE = 4, SCENERY = 5, CARGO = 6 },
        }
        Weapon = {
            Category = { SHELL = 0, MISSILE = 1, ROCKET = 2, BOMB = 3 },
            GuidanceType = { INS = 1, IR = 2, RADAR_ACTIVE = 3, RADAR_SEMI_ACTIVE = 4, RADAR_PASSIVE = 5, LASER = 7 },
            MissileCategory = { AAM = 1, SAM = 2 },
        }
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
    lua.execute(SD3_LUA.read_text(encoding="utf-8"))
    lua.execute(SD3_CFG.read_text(encoding="utf-8"))
    lua.execute("""
        function _make_weapon(id, type_name, cat, missile_cat, class_name)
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
                        missileCategory = missile_cat,
                        class_name = class_name,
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

        function _make_initiator(type_name, player_name)
            return {
                isExist = function() return true end,
                getTypeName = function() return type_name end,
                getName = function() return type_name .. "_1" end,
                getPlayerName = function() return player_name end,
                getID = function() return 100 end,
            }
        end

        function _fire(wpn, init_type, player_name)
            local handler = _handlers[1]
            handler:onEvent({
                id = world.event.S_EVENT_SHOT,
                initiator = _make_initiator(init_type, player_name),
                weapon = wpn,
            })
        end
    """)
    return lua


def test_lua51_syntax_and_no_duplicate_expltable_keys() -> None:
    src = SD3_LUA.read_text(encoding="utf-8")
    lua = LuaRuntime()
    compiled = lua.eval("function(s) return loadstring(s) end")(src)
    assert compiled is not None

    match = re.search(r"explTable\s*=\s*\{(.*?)\n\}", src, re.S)
    assert match is not None
    keys: list[str] = []
    for line in match.group(1).splitlines():
        stripped = line.strip()
        if stripped.startswith("--"):
            continue
        km = re.match(r'\["([^"]+)"\]\s*=', stripped)
        if km:
            keys.append(km.group(1))
    dups = sorted({k for k in keys if keys.count(k) > 1})
    assert dups == []


def test_wp2a_expltable_entries_present_and_calibrated() -> None:
    lua = _make_sd3_env()
    expl = lua.globals().explTable

    # Stock & Decoys
    assert expl["GBU_39"]["explosive"] == 23
    assert expl["ADM_141A"]["explosive"] == 0
    assert expl["ADM_141A"]["Skip_larger_explosions"] is True
    assert expl["ADM_141A"]["Skip_damage_model"] is True

    # All 12 newly added PoBit F-16V A/G weapons (+ existing SIAW)
    expected_pobit = {
        "POBIT_F16V_SIAW": 70,
        "POBIT_F16V_AGM88E": 68,
        "POBIT_F16V_AGM88F": 68,
        "POBIT_F16V_AGM158": 450,
        "POBIT_F16V_AGM154C": 305,
        "POBIT_F16V_AGM84H": 380,
        "POBIT_F16V_AGM84K": 380,
        "F16V_GBU39": 23,
        "F16V_GBU53": 20,
        "POBIT_F16V_GBU54": 100,
        "POBIT_F16V_LJDAM_ER": 100,
        "POBIT_F16V_APKWS_M151_ROUND": 8,
        "POBIT_F16V_APKWS_M282_ROUND": 8,
    }
    for key, power in expected_pobit.items():
        assert expl[key] is not None, key
        assert expl[key]["explosive"] == power, key
        assert expl[key]["groundordnance"] is None, key

    # F-22A custom A/G weapons
    assert expl["MAKO_A2G_C"]["explosive"] == 90
    assert expl["GBU32_JDAM"]["explosive"] == 202

    # DCS Core TechWeaponPack / CHAP_*
    assert expl["M48"]["explosive"] == 227
    assert expl["M48"]["groundordnance"] is True
    assert expl["9M723_HE"]["explosive"] == 480
    assert expl["9M723_HE"]["groundordnance"] is True
    assert expl["MO_10104M"]["explosive"] == 90
    assert expl["MO_10104M"]["groundordnance"] is True
    assert expl["X_555"]["explosive"] == 410
    assert expl["X_555"]["groundordnance"] is None

    # Cluster artillery optimization
    expected_clusters = {
        "M26": (644, 0.1),
        "M30": (644, 0.1),
        "M39A1": (300, 0.1),
        "9M723": (54, 0.5),
    }
    for key, (sub_count, sub_expl) in expected_clusters.items():
        entry = expl[key]
        assert entry is not None, key
        assert entry["explosive"] == 0, key
        assert entry["cluster"] is True, key
        assert entry["submunition_count"] == sub_count, key
        assert entry["submunition_explosive"] == pytest.approx(sub_expl), key
        assert entry["Skip_larger_explosions"] is True, key
        assert entry["Skip_damage_model"] is True, key
        assert entry["groundordnance"] is True, key

    # Priority-1 CH_USA ground/naval/air weapons
    expected_ch_usa_ground: dict[str, tuple[float, bool | None]] = {
        "M777LTH_M982": (22, None),
        "M777_M795": (60, None),
        "M270A1_ATACMS": (230, None),
        "M270A1_GLSDB": (93, None),
        "M2A3_BGM71E": (6, True),
        "M551_MGM51C": (7, True),
        "FGM-148 Direct attack": (8.4, True),
        "FGM-148": (8.4, True),
        "FGM_148_2_MISSILE": (8.4, True),
        "USInfantry_M933": (18, None),
        "ArleighBurkeIIA_RGM_109C_III": (450, None),
        "ArleighBurkeIII_RGM_109E_V": (450, None),
        "ArleighBurkeIII_RGM_109E_MST": (450, None),
        "Ticonderoga_RGM_109C_III": (450, None),
        "Ticonderoga_CMP_RGM_109E_V": (450, None),
        "Constellation_RGM_109E_V": (450, None),
        "Constellation_NSM": (125, None),
    }
    for key, (ground_power, shaped) in expected_ch_usa_ground.items():
        entry = expl[key]
        assert entry is not None, key
        assert entry["explosive"] == pytest.approx(ground_power), key
        assert entry["groundordnance"] is True, key
        assert entry["shaped_charge"] is shaped, key

    expected_ch_usa_air = {
        "B21_AGM158B_AIR": 450,
        "B21_AGM158C_AIR": 450,
        "B21_AGM88G_AARGMER": 70,
        "B21_GBU57": 2400,
    }
    for key, power in expected_ch_usa_air.items():
        assert expl[key] is not None, key
        assert expl[key]["explosive"] == power, key
        assert expl[key]["groundordnance"] is None, key

    # Verified JAS39 runtime keys (replacing broken UI display keys)
    expected_jas39: dict[str, float] = {
        "Brimstone Laser Guided Missile": 38,
        "JAS_BRIM_STONE": 38,
        "mar1": 90,
        "mar1_wvr": 90,
        "jas_sdb": 23,
        "SPEAR-3 Anti-Radiation Missile": 38,
        "JAS_SPEAR3_MISSILE": 38,
        "SPEAR-EW Decoy": 0,
        "JAS_SPEAREW_MISSILE": 0,
        "jas39_kepd350_arm": 480,
        "jas39_stormshadow_arm": 450,
        "jas_dws39_arm": 120,
        "jas_dws39_tv": 120,
        "JAS39_RBS15_MK4": 200,
        "jas39_rbs15_wvr": 300,
        "RBS-15 Mk4 AShM": 200,
        "jas_agm_65h": 57,
        "jas_agm_65k": 136,
        "jas39_gbu-10": 582,
        "jas39_gbu-12": 118,
        "jas39_gbu-16": 274,
        "jas_gbu-31": 582,
        "jas_gbu-31_blu109": 535,
        "jas_gbu-32": 202,
        "jas_gbu-38": 100,
        "jas_gbu-49": 100,
        "jas_m70bhe": 21.6,
        "jas_m70bap": 19.7,
        "jas39_M71HD": 55,
        "jas39_M71LD": 55,
    }
    for key, jas_power in expected_jas39.items():
        assert expl[key] is not None, key
        assert expl[key]["explosive"] == pytest.approx(jas_power), key
    for decoy_key in ("SPEAR-EW Decoy", "JAS_SPEAREW_MISSILE"):
        assert expl[decoy_key]["Skip_larger_explosions"] is True, decoy_key
        assert expl[decoy_key]["Skip_damage_model"] is True, decoy_key
    for broken_ui_key in (
        "Brimstone Laser Guided Missile x3",
        "MAR-1 High Speed Anti-Radiation Missile",
        "GBU-39 SDB 285lb Guided Glide-Bomb",
        "SPEAR-3 Air-to-Ground Glide Missile",
        "Spear EW",
    ):
        assert expl[broken_ui_key] is None, broken_ui_key


def test_mako_and_gbu32_tracked_despite_aam_missile_category() -> None:
    lua = _make_sd3_env()
    lua.execute("""
        _mako = _make_weapon(1001, "MAKO_A2G_C", Weapon.Category.MISSILE, 1)
        _gbu32 = _make_weapon(1002, "GBU32_JDAM", Weapon.Category.MISSILE, 1)
        _fire(_mako, "F-22A", "Raptor1")
        _fire(_gbu32, "F-22A", "Raptor1")
    """)

    tracked = lua.globals().tracked_weapons
    assert tracked[1001] is not None
    assert tracked[1002] is not None

    lua.execute("""
        _explosions = {}
        _mako._kill()
        _gbu32._kill()
        track_wpns()
    """)
    assert tracked[1001] is None
    assert tracked[1002] is None
    powers = sorted(e["power"] for e in lua.globals()._explosions.values())
    assert powers == [pytest.approx(90.0), pytest.approx(202.0)]

    infos = list(lua.globals()._env_infos.values())
    assert not any("missing from script" in m for m in infos), infos
    assert list(lua.globals()._env_errors.values()) == []


def test_aam_sam_and_decoy_suppression_no_missing_spam() -> None:
    lua = _make_sd3_env()
    lua.execute("""
        -- Unknown AAM (missileCategory == 1) and SAMs (missileCategory == 2)
        _fire(_make_weapon(2001, "AIM_120C", Weapon.Category.MISSILE, 1), "F-16C_50", "Viper1")
        _fire(_make_weapon(2002, "SM_2ER", Weapon.Category.MISSILE, 2), "USS_Arleigh_Burke_IIa", nil)
        _fire(_make_weapon(2003, "PAC-3 MSE", Weapon.Category.MISSILE, 2), "CH_MIM104_M903_PAC3", nil)
        _fire(_make_weapon(2004, "SA9M330", Weapon.Category.MISSILE, 2), "Tor 9A331", nil)
        -- Explicit explTable decoys (even if class_name is omitted by DCS)
        _fire(_make_weapon(2005, "ADM_141A", Weapon.Category.MISSILE, 6, nil), "F-16C_50", "Viper1")
        _fire(_make_weapon(2006, "SPEAR-EW Decoy", Weapon.Category.MISSILE, 6, nil), "JAS39Gripen", "Gripen1")
        _fire(_make_weapon(2007, "JAS_SPEAREW_MISSILE", Weapon.Category.MISSILE, 6, nil), "JAS39Gripen", "Gripen1")
        -- Unknown decoy identified via desc.class_name == "wAmmunitionDecoy"
        _fire(_make_weapon(2008, "FUTURE_MALD_X", Weapon.Category.MISSILE, 6, "wAmmunitionDecoy"), "F-16C_50", "Viper1")
    """)

    tracked = lua.globals().tracked_weapons
    for wid in range(2001, 2009):
        assert tracked[wid] is None, wid

    infos = list(lua.globals()._env_infos.values())
    assert not any("missing from script" in m for m in infos), infos

    # Genuinely unknown A/G weapons must still log "missing from script"
    lua.execute("""
        _fire(_make_weapon(2098, "UNKNOWN_AG_BOMB", Weapon.Category.BOMB, nil), "F-16C_50", "Viper1")
        _fire(_make_weapon(2099, "UNKNOWN_AG_MISSILE", Weapon.Category.MISSILE, 6), "F-16C_50", "Viper1")
    """)
    infos_after = list(lua.globals()._env_infos.values())
    assert any("UNKNOWN_AG_BOMB missing from script" in m for m in infos_after)
    assert any("UNKNOWN_AG_MISSILE missing from script" in m for m in infos_after)
    assert list(lua.globals()._env_errors.values()) == []


def test_cluster_artillery_skipped_when_cluster_disabled_and_tracked_when_enabled() -> (
    None
):
    lua = _make_sd3_env()
    # Set ground cap to 1 to verify skipped cluster rockets consume zero slots
    lua.execute("""
        splash_damage_options.cluster_enabled = false
        splash_damage_options.track_groundunitordnance = true
        splash_damage_options.groundunitordnance_maxtrackedcount = 1

        _fire(_make_weapon(3001, "M30", Weapon.Category.MISSILE, 6), "CHAP_M142_GMLRS_M30", nil)
        _fire(_make_weapon(3002, "M39A1", Weapon.Category.MISSILE, 6), "CHAP_M142_ATACMS_M39A1", nil)
        _fire(_make_weapon(3003, "9M723", Weapon.Category.MISSILE, 6), "CHAP_9K720_Cluster", nil)
        _fire(_make_weapon(3004, "M26", Weapon.Category.MISSILE, 6), "MLRS", nil)
        -- Real HE missile must still fit in the single tracking slot
        _m48 = _make_weapon(3005, "M48", Weapon.Category.MISSILE, 6)
        _fire(_m48, "CHAP_M142_ATACMS_M48", nil)
    """)

    tracked = lua.globals().tracked_weapons
    for wid in (3001, 3002, 3003, 3004):
        assert tracked[wid] is None, wid
    assert tracked[3005] is not None
    assert tracked[3005]["isGroundUnitOrdnance"] is True

    infos = list(lua.globals()._env_infos.values())
    assert not any("missing from script" in m for m in infos), infos
    assert len(list(lua.globals()._explosions.values())) == 0

    # Clear M48 and enable cluster_enabled: all 4 cluster rockets are now tracked
    lua.execute("""
        _m48._kill()
        track_wpns()
        _explosions = {}
        _scheduled_before = #_scheduled
        splash_damage_options.cluster_enabled = true
        splash_damage_options.groundunitordnance_maxtrackedcount = 20

        _c_m30 = _make_weapon(3101, "M30", Weapon.Category.MISSILE, 6)
        _c_m39 = _make_weapon(3102, "M39A1", Weapon.Category.MISSILE, 6)
        _c_9m = _make_weapon(3103, "9M723", Weapon.Category.MISSILE, 6)
        _c_m26 = _make_weapon(3104, "M26", Weapon.Category.MISSILE, 6)
        _fire(_c_m30, "CHAP_M142_GMLRS_M30", nil)
        _fire(_c_m39, "CHAP_M142_ATACMS_M39A1", nil)
        _fire(_c_9m, "CHAP_9K720_Cluster", nil)
        _fire(_c_m26, "MLRS", nil)
    """)
    for wid in (3101, 3102, 3103, 3104):
        assert tracked[wid] is not None, wid
        assert tracked[wid]["isGroundUnitOrdnance"] is True, wid

    # Impact M30 under cluster_enabled=true -> cluster scan scheduled with 644 submunitions, zero standard blast
    lua.execute("""
        _c_m30._kill()
        track_wpns()
    """)
    assert tracked[3101] is None
    assert len(list(lua.globals()._explosions.values())) == 0
    new_sched = list(lua.globals()._scheduled.values())[
        lua.globals()._scheduled_before :
    ]
    m30_scans = [s for s in new_sched if s["arg"] is not None and s["arg"][3] == "M30"]
    assert len(m30_scans) == 1
    assert m30_scans[0]["arg"][5] == 644

    # Toggle cluster_enabled=false mid-flight before M39A1/9M723/M26 impact -> Skip flags prevent 0-power puffs
    lua.execute("""
        splash_damage_options.cluster_enabled = false
        _explosions = {}
        _c_m39._kill()
        _c_9m._kill()
        _c_m26._kill()
        track_wpns()
    """)
    assert len(list(lua.globals()._explosions.values())) == 0
    assert list(lua.globals()._env_errors.values()) == []


@pytest.mark.parametrize(
    ("weapon_name", "expected_radar_disabled"),
    [
        ("LD-10", True),
        ("AGM_88C", True),
        ("X_31P", True),
        ("MAKO_A2G_C", True),
        ("POBIT_F16V_AGM88E", True),
        ("POBIT_F16V_AGM88F", True),
        ("B21_AGM88G_AARGMER", True),
        ("mar1", True),
        ("mar1_wvr", True),
        ("SPEAR-3 Anti-Radiation Missile", True),
        ("JAS_SPEAR3_MISSILE", True),
        ("jas_dws39_arm", True),
        ("jas39_kepd350_arm", True),
        ("jas39_stormshadow_arm", True),
        ("GBU32_JDAM", False),
    ],
)
def test_anti_radiation_missiles_ship_radar_suppression(
    weapon_name: str, expected_radar_disabled: bool
) -> None:
    lua = _make_sd3_env()
    lua.execute("""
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
    """)
    fire_and_impact = lua.eval("""
        function(wname)
            local w = _make_weapon(4001, wname, Weapon.Category.MISSILE, 1)
            _fire(w, "F-16C_50", "Viper1")
            w._kill()
            track_wpns()
            return _ship_emission
        end
    """)
    ship_emission = fire_and_impact(weapon_name)
    assert ship_emission is (not expected_radar_disabled), weapon_name
    assert list(lua.globals()._env_errors.values()) == []
