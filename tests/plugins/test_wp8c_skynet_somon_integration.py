from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock

import pytest
import yaml
from dcs import Point
from dcs.ships import Dry_cargo_ship_1, Stennis, TICONDEROG, USS_Arleigh_Burke_IIa
from dcs.vehicles import AirDefence
from lupa.lua51 import LuaRuntime

from game.data.groups import GroupTask
from game.dcs.groundunittype import SkynetProperties
from game.migrator import Migrator
from game.missiongenerator.luagenerator import LuaData, LuaValue
from game.point_with_heading import PointWithHeading
from game.sim import GameUpdateEvents
from game.theater.iadsnetwork.iadsnetwork import (
    IadsNetwork,
    IadsNetworkNode,
)
from game.theater.iadsnetwork.iadsrole import IadsRole
from game.theater.player import Player
from game.theater.presetlocation import PresetLocation
from game.theater.theatergroundobject import (
    CarrierGroundObject,
    EwrGroundObject,
    SamGroundObject,
)
from game.theater.theatergroup import IadsGroundGroup, TheaterUnit
from game.utils import Heading

REPO_ROOT = Path(__file__).resolve().parents[2]
SKYNET_DIR = REPO_ROOT / "resources" / "plugins" / "skynetiads"
EWRJ_DIR = REPO_ROOT / "resources" / "plugins" / "ewrj"
GROUND_UNITS_DIR = REPO_ROOT / "resources" / "units" / "ground_units"


def _make_combined_dcs_lua_env() -> LuaRuntime:
    """Create a Lua 5.1 DCS + MIST mock runtime capable of running Skynet + SOMON together."""
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        _env_infos = {}
        _env_warnings = {}
        _env_errors = {}
        _scheduled = {}
        _mist_scheduled = {}
        _handlers = {}
        _user_flags = {}
        _radio_menus = {}
        _now = 100
        _next_id = 1000

        env = {
            info = function(msg) _env_infos[#_env_infos + 1] = tostring(msg) end,
            warning = function(msg) _env_warnings[#_env_warnings + 1] = tostring(msg) end,
            error = function(msg) _env_errors[#_env_errors + 1] = tostring(msg) end,
        }
        timer = {
            getTime = function() return _now end,
            getAbsTime = function() return _now end,
            scheduleFunction = function(fn, arg, t)
                _scheduled[#_scheduled + 1] = { fn = fn, arg = arg, t = t }
                return #_scheduled
            end,
            removeFunction = function(id)
                if _scheduled[id] then _scheduled[id] = nil end
            end,
        }
        mist = {
            DBs = { unitsByName = {}, groupsByName = {}, zonesByName = {} },
            scheduleFunction = function(fn, args, t, rep)
                _mist_scheduled[#_mist_scheduled + 1] = { fn = fn, args = args, t = t, rep = rep }
                return #_mist_scheduled
            end,
            removeFunction = function(id)
                if _mist_scheduled[id] then _mist_scheduled[id] = nil end
            end,
            random = function(a, b) return a end,
            getHeading = function(u) return 0 end,
            terrainHeightDiff = function(p1, p2) return 0 end,
            utils = {
                deepCopy = function(tbl)
                    if type(tbl) ~= "table" then return tbl end
                    local copy = {}
                    for k, v in pairs(tbl) do copy[k] = v end
                    return copy
                end,
                get2DDist = function(p1, p2)
                    local dx = (p1.x or 0) - (p2.x or 0)
                    local dz = (p1.z or 0) - (p2.z or 0)
                    return math.sqrt(dx * dx + dz * dz)
                end,
                get3DDist = function(p1, p2)
                    local dx = (p1.x or 0) - (p2.x or 0)
                    local dy = (p1.y or 0) - (p2.y or 0)
                    local dz = (p1.z or 0) - (p2.z or 0)
                    return math.sqrt(dx * dx + dy * dy + dz * dz)
                end,
                metersToFeet = function(m) return m * 3.28084 end,
                metersToNM = function(m) return m / 1852 end,
                round = function(n, idp)
                    local mult = 10^(idp or 0)
                    return math.floor(n * mult + 0.5) / mult
                end,
                toDegree = function(rad) return rad * 180 / math.pi end,
            },
            vec = {
                mag = function(v)
                    return math.sqrt((v.x or 0)^2 + (v.y or 0)^2 + (v.z or 0)^2)
                end,
                sub = function(a, b)
                    return { x = a.x - b.x, y = a.y - b.y, z = a.z - b.z }
                end,
            },
        }
        world = {
            event = {
                S_EVENT_SHOT = 1,
                S_EVENT_HIT = 2,
                S_EVENT_DEAD = 8,
                S_EVENT_BIRTH = 15,
                S_EVENT_SHOOTING_END = 24,
                S_EVENT_KILL = 28,
            },
            VolumeType = { SPHERE = 0 },
            addEventHandler = function(h) _handlers[#_handlers + 1] = h end,
            removeEventHandler = function(h) end,
            searchObjects = function() end,
        }
        trigger = {
            action = {
                outText = function() end,
                outTextForCoalition = function() end,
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
            addSubMenuForCoalition = function(side, name, parent)
                local m = { side = side, name = name, parent = parent }
                _radio_menus[#_radio_menus + 1] = m
                return m
            end,
            addCommand = function() end,
            addCommandForCoalition = function() end,
            removeItem = function() end,
            removeItemForCoalition = function() end,
        }
        land = {
            getHeight = function() return 0 end,
            isVisible = function() return true end,
        }
        coalition = {
            side = { NEUTRAL = 0, RED = 1, BLUE = 2 },
            getGroups = function(side, cat)
                return (_mock_groups and _mock_groups[side] and _mock_groups[side][cat]) or {}
            end,
            getStaticObjects = function() return {} end,
        }
        Controller = {
            Detection = { VISUAL = 1, OPTIC = 2, RADAR = 4, IRST = 8, RWR = 16, DLINK = 32 },
        }
        Group = {
            Category = { AIRPLANE = 0, HELICOPTER = 1, GROUND = 2, SHIP = 3 },
            getByName = function(name) return _mock_groups_by_name[name] end,
        }
        Unit = {
            Category = { AIRPLANE = 0, HELICOPTER = 1, GROUND_UNIT = 2, SHIP = 3, STRUCTURE = 4 },
            SensorType = { OPTIC = 0, RADAR = 1, IRST = 2, RWR = 3 },
            RadarType = { AS = 0, SS = 1 },
            getByName = function(name) return _mock_units_by_name[name] end,
        }
        StaticObject = {
            getByName = function(name) return _mock_statics_by_name[name] end,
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
                    id = { ROE = 0, ECM_USING = 13 },
                    val = {
                        ROE = { WEAPON_FREE = 0, OPEN_FIRE_WEAPON_FREE = 1, OPEN_FIRE = 2, RETURN_FIRE = 3, WEAPON_HOLD = 4 },
                        ECM_USING = { NEVER_USE = 0, USE_IF_DETECTED_LOCK_BY_RADAR = 2 },
                    },
                },
                Ground = {
                    id = { ROE = 0, ALARM_STATE = 9, DISPERSE_ON_ATTACK = 8, ENGAGE_AIR_WEAPONS = 20, EVASION_OF_ARM = 31 },
                    val = {
                        ROE = { OPEN_FIRE = 2, RETURN_FIRE = 3, WEAPON_HOLD = 4 },
                        ALARM_STATE = { AUTO = 0, GREEN = 1, RED = 2 },
                    },
                },
                Naval = {
                    id = { ROE = 0, ALARM_STATE = 9 },
                    val = {
                        ROE = { OPEN_FIRE = 2, RETURN_FIRE = 3, WEAPON_HOLD = 4 },
                        ALARM_STATE = { AUTO = 0, GREEN = 1, RED = 2 },
                    },
                },
            },
        }
        _mock_groups = {}
        _mock_groups_by_name = {}
        _mock_units_by_name = {}
        _mock_statics_by_name = {}

        function _make_controller(name)
            local ctrl = {
                _options = {},
                _option_log = {},
                _emission = true,
                _on_off = true,
                _detected = {},
            }
            function ctrl:setOption(id, val)
                self._options[id] = val
                self._option_log[#self._option_log + 1] = { id = id, val = val }
            end
            function ctrl:setOnOff(val)
                self._on_off = val
            end
            function ctrl:getDetectedTargets(...)
                return self._detected
            end
            function ctrl:knowTarget(...)
            end
            return ctrl
        end

        function _make_mock_unit(spec)
            _next_id = _next_id + 1
            local u = {
                id_ = _next_id,
                _name = spec.name,
                _type = spec.type_name,
                _side = spec.side,
                _cat = spec.unit_cat or Unit.Category.GROUND_UNIT,
                _alive = spec.alive ~= false,
                _pos = spec.pos or { x = 0, y = 0, z = 0 },
                _vel = spec.vel or { x = 0, y = 0, z = 0 },
                _radar_range = spec.radar_range or 0,
                _weapon_range = spec.weapon_range or 0,
                _missiles = spec.missiles or 0,
                _shells = spec.shells or 0,
                _emission = true,
                _ctrl = spec.ctrl or _make_controller(spec.name),
                _group = nil,
                _attrs = spec.attrs or {},
            }
            function u:isExist() return self._alive end
            function u:isActive() return self._alive end
            function u:getName() return self._name end
            function u:getID() return self.id_ end
            function u:getTypeName() return self._type end
            function u:getCoalition() return self._side end
            function u:getLife() return self._alive and 100 or 0 end
            function u:getGroup() return self._group end
            function u:getController() return self._ctrl end
            function u:enableEmission(val) self._emission = val end
            function u:getPlayerName() return nil end
            function u:getCategory() return Object.Category.UNIT end
            function u:getPoint() return { x = self._pos.x, y = self._pos.y, z = self._pos.z } end
            function u:getVelocity() return { x = self._vel.x, y = self._vel.y, z = self._vel.z } end
            function u:getPosition()
                return {
                    p = { x = self._pos.x, y = self._pos.y, z = self._pos.z },
                    x = { x = 1, y = 0, z = 0 },
                    y = { x = 0, y = 1, z = 0 },
                    z = { x = 0, y = 0, z = 1 },
                }
            end
            function u:getDesc()
                return {
                    category = self._cat,
                    typeName = self._type,
                    displayName = self._type,
                    attributes = self._attrs,
                }
            end
            function u:hasAttribute(a) return self._attrs[a] == true end
            function u:hasSensors(st) return self._radar_range > 0 and st == Unit.SensorType.RADAR end
            function u:getSensors()
                if self._radar_range <= 0 then return nil end
                return {
                    [Unit.SensorType.RADAR] = {
                        {
                            type = Unit.SensorType.RADAR,
                            detectionDistanceAir = {
                                upperHemisphere = { headOn = self._radar_range, tailOn = self._radar_range },
                                lowerHemisphere = { headOn = self._radar_range, tailOn = self._radar_range },
                            },
                        },
                    },
                }
            end
            function u:getAmmo()
                local ammo = {}
                if self._missiles > 0 then
                    ammo[#ammo + 1] = {
                        count = self._missiles,
                        desc = {
                            category = Weapon.Category.MISSILE,
                            missileCategory = Weapon.MissileCategory.SAM,
                            rangeMaxAltMax = self._weapon_range,
                            rangeMaxAltMin = self._weapon_range,
                        },
                    }
                end
                if self._shells > 0 then
                    ammo[#ammo + 1] = {
                        count = self._shells,
                        desc = {
                            category = Weapon.Category.SHELL,
                            rangeMaxAltMax = self._weapon_range,
                        },
                    }
                end
                return ammo
            end
            _mock_units_by_name[u._name] = u
            return u
        end

        function _make_mock_group(name, cat, side, units)
            local ctrl = _make_controller(name)
            local grp = {
                _name = name,
                _cat = cat,
                _side = side,
                _units = units,
                _ctrl = ctrl,
                _emission = true,
            }
            setmetatable(grp, Group)
            for _, u in ipairs(units) do
                u._group = grp
                if cat == Group.Category.GROUND then
                    u._ctrl = ctrl
                end
            end
            function grp:isExist()
                for _, u in ipairs(self._units) do
                    if u:isExist() then return true end
                end
                return false
            end
            function grp:getName() return self._name end
            function grp:getCategory() return self._cat end
            function grp:getCoalition() return self._side end
            function grp:getUnits() return self._units end
            function grp:getUnit(i) return self._units[i] end
            function grp:getSize()
                local c = 0
                for _, u in ipairs(self._units) do
                    if u:isExist() then c = c + 1 end
                end
                return c
            end
            function grp:getController() return self._ctrl end
            function grp:enableEmission(val)
                self._emission = val
                for _, u in ipairs(self._units) do
                    u:enableEmission(val)
                end
            end
            _mock_groups_by_name[name] = grp
            _mock_groups[side] = _mock_groups[side] or {}
            _mock_groups[side][cat] = _mock_groups[side][cat] or {}
            table.insert(_mock_groups[side][cat], grp)
            return grp
        end
    """)
    return lua


def test_bundled_lua_syntax_versions_and_plugin_json_compat() -> None:
    lua = LuaRuntime(unpack_returned_tuples=True)
    scripts = [
        SKYNET_DIR / "skynet-iads-compiled.lua",
        SKYNET_DIR / "skynetiads-config.lua",
        EWRJ_DIR / "Somon_EW_Jamming_AI.lua",
        EWRJ_DIR / "ewrj_config.lua",
    ]
    for path in scripts:
        src = path.read_text(encoding="utf-8")
        # Lua 5.1 syntax compilation via loadstring
        ok, err = lua.eval(
            "function(code, name) local fn, err = loadstring(code, name); return fn ~= nil, err or '' end"
        )(src, path.name)
        assert ok is True, f"Lua 5.1 syntax error in {path.name}: {err}"

    skynet_src = (SKYNET_DIR / "skynet-iads-compiled.lua").read_text(encoding="utf-8")
    somon_src = (EWRJ_DIR / "Somon_EW_Jamming_AI.lua").read_text(encoding="utf-8")
    assert "Luci1241-3.2.0-retribution" in skynet_src
    assert "3.7.2-retribution" in somon_src

    # Verify plugin.json mnemonics remain intact for save compatibility
    skynet_json = json.loads((SKYNET_DIR / "plugin.json").read_text(encoding="utf-8"))
    skynet_mnemonics = {opt["mnemonic"] for opt in skynet_json["specificOptions"]}
    for required in {
        "createRedIADS",
        "createBlueIADS",
        "includeRedInRadio",
        "includeBlueInRadio",
        "debugRED",
        "debugBLUE",
        "actMobile",
        "actMobile_exclude_SA15",
        "actMobile_merad",
        "adjustGoLiveRange",
        "adjustGoLiveRange_SA5",
        "adjustGoLiveRange_SA10",
        "adjustGoLiveRange_SA17",
        "adjustGoLiveRange_SA20",
        "adjustGoLiveRange_SA23",
    }:
        assert required in skynet_mnemonics

    ewrj_json = json.loads((EWRJ_DIR / "plugin.json").read_text(encoding="utf-8"))
    ewrj_mnemonics = {opt["mnemonic"] for opt in ewrj_json["specificOptions"]}
    for required in {
        "ecm_required",
        "ai_jammer_enabled",
        "OFFENSIVE_POWER",
        "DEFENSIVE_POWER",
        "MISSILE_JAM_SCALE",
        "mald_enabled",
        "skynet_safe_mode",
        "DEBUG",
    }:
        assert required in ewrj_mnemonics


def test_all_modern_sam_yamls_emit_native_lua_types_and_clean_tokens() -> None:
    lua = LuaRuntime(unpack_returned_tuples=True)
    yaml_files = []
    for path in sorted(GROUND_UNITS_DIR.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "skynet_properties" in data:
            yaml_files.append((path.name, data["skynet_properties"]))

    assert len(yaml_files) >= 21, f"Expected >=21 SAM YAMLs, found {len(yaml_files)}"

    for filename, raw_props in yaml_files:
        props = SkynetProperties.from_data(raw_props)
        d = props.to_dict()
        # Native Python types + clean enum tokens (no raw Lua class prefix)
        if "can_engage_harm" in d:
            assert isinstance(d["can_engage_harm"], bool), filename
        if "can_engage_air_weapon" in d:
            assert isinstance(d["can_engage_air_weapon"], bool), filename
        if "go_live_range_in_percent" in d:
            assert isinstance(d["go_live_range_in_percent"], int), filename
        if "harm_detection_chance" in d:
            assert isinstance(d["harm_detection_chance"], int), filename
        if "engagement_zone" in d:
            assert d["engagement_zone"] in {
                "GO_LIVE_WHEN_IN_KILL_ZONE",
                "GO_LIVE_WHEN_IN_SEARCH_RANGE",
            }, filename
        if "autonomous_behaviour" in d:
            assert d["autonomous_behaviour"] in {
                "AUTONOMOUS_STATE_DCS_AI",
                "AUTONOMOUS_STATE_DARK",
            }, filename

        # Serialize through LuaData and parse in Lua 5.1
        root = LuaData("testElem")
        for key, val in d.items():
            root.add_key_value(key, val)
        lua_text = root.serialize()
        assert '"true"' not in lua_text, (filename, lua_text)
        assert '"false"' not in lua_text, (filename, lua_text)
        assert "SkynetIADSAbstractRadarElement." not in lua_text, (filename, lua_text)

        lua.execute(lua_text)
        tbl = lua.globals().testElem
        if "can_engage_harm" in d:
            assert tbl["can_engage_harm"] is d["can_engage_harm"]
        if "go_live_range_in_percent" in d:
            assert tbl["go_live_range_in_percent"] == d["go_live_range_in_percent"]
            assert lua.eval("type(testElem.go_live_range_in_percent)") == "number"
        if "harm_detection_chance" in d:
            assert tbl["harm_detection_chance"] == d["harm_detection_chance"]
            assert lua.eval("type(testElem.harm_detection_chance)") == "number"
        if "engagement_zone" in d:
            assert tbl["engagement_zone"] == d["engagement_zone"]
        if "autonomous_behaviour" in d:
            assert tbl["autonomous_behaviour"] == d["autonomous_behaviour"]

    # Legacy string-pickled SkynetProperties migrates cleanly in __setstate__
    legacy = object.__new__(SkynetProperties)
    legacy.__setstate__(
        {
            "can_engage_harm": "true",
            "can_engage_air_weapon": "false",
            "go_live_range_in_percent": "85",
            "harm_detection_chance": "75",
            "engagement_zone": "SkynetIADSAbstractRadarElement.GO_LIVE_WHEN_IN_SEARCH_RANGE",
            "autonomous_behaviour": "SkynetIADSAbstractRadarElement.AUTONOMOUS_STATE_DARK",
        }
    )
    assert legacy.to_dict() == {
        "can_engage_harm": True,
        "can_engage_air_weapon": False,
        "go_live_range_in_percent": 85,
        "harm_detection_chance": 75,
        "engagement_zone": "GO_LIVE_WHEN_IN_SEARCH_RANGE",
        "autonomous_behaviour": "AUTONOMOUS_STATE_DARK",
    }

    # Verify LuaValue handles bool before int (Python bool is subclass of int)
    assert LuaValue("flag_t", True).serialize() == "flag_t = true"
    assert LuaValue("flag_f", False).serialize() == "flag_f = false"
    assert LuaValue("num_i", 90).serialize() == "num_i = 90"


def test_skynet_config_property_resolution_actmobile_and_golive_families() -> None:
    lua = _make_combined_dcs_lua_env()
    skynet_src = (SKYNET_DIR / "skynet-iads-compiled.lua").read_text(encoding="utf-8")
    cfg_src = (SKYNET_DIR / "skynetiads-config.lua").read_text(encoding="utf-8")
    lua.execute(skynet_src)

    # Create mock SAM sites covering modern NATO / HDS / CurrentHill families
    lua.execute("""
        _make_mock_group("SAM_PATRIOT_NATIVE", Group.Category.GROUND, coalition.side.BLUE, {
            _make_mock_unit({ name = "pat_str", type_name = "Patriot str", side = coalition.side.BLUE, radar_range = 160000 }),
            _make_mock_unit({ name = "pat_ln", type_name = "Patriot ln", side = coalition.side.BLUE, weapon_range = 100000, missiles = 4 }),
        })
        _make_mock_group("SAM_PATRIOT_LEGACY", Group.Category.GROUND, coalition.side.BLUE, {
            _make_mock_unit({ name = "pat2_str", type_name = "Patriot str", side = coalition.side.BLUE, radar_range = 160000 }),
            _make_mock_unit({ name = "pat2_ln", type_name = "Patriot ln", side = coalition.side.BLUE, weapon_range = 100000, missiles = 4 }),
        })
        _make_mock_group("SAM_PATRIOT_FALSE", Group.Category.GROUND, coalition.side.BLUE, {
            _make_mock_unit({ name = "pat3_str", type_name = "Patriot str", side = coalition.side.BLUE, radar_range = 160000 }),
            _make_mock_unit({ name = "pat3_ln", type_name = "Patriot ln", side = coalition.side.BLUE, weapon_range = 100000, missiles = 4 }),
        })
        _make_mock_group("SAM_CH_MIM104", Group.Category.GROUND, coalition.side.BLUE, {
            _make_mock_unit({ name = "mim_str", type_name = "MIM104_LTAMDS", side = coalition.side.BLUE, radar_range = 200000 }),
            _make_mock_unit({ name = "mim_ecs", type_name = "MIM104_ECS", side = coalition.side.BLUE }),
            _make_mock_unit({ name = "mim_epp", type_name = "MIM104_EPP", side = coalition.side.BLUE }),
            _make_mock_unit({ name = "mim_ln", type_name = "MIM104_M903_PAC3", side = coalition.side.BLUE, weapon_range = 120000, missiles = 16 }),
        })
        _make_mock_group("SAM_S300PS", Group.Category.GROUND, coalition.side.RED, {
            _make_mock_unit({ name = "s300ps_sr", type_name = "S-300PS 64H6E sr", side = coalition.side.RED, radar_range = 200000 }),
            _make_mock_unit({ name = "s300ps_tr", type_name = "S-300PS 40B6M tr", side = coalition.side.RED, radar_range = 150000 }),
            _make_mock_unit({ name = "s300ps_ln", type_name = "S-300PS 5P85CE ln", side = coalition.side.RED, weapon_range = 120000, missiles = 4 }),
        })
        _make_mock_group("SAM_S300PMU1", Group.Category.GROUND, coalition.side.RED, {
            _make_mock_unit({ name = "pmu1_sr", type_name = "S-300PMU1 64N6E sr", side = coalition.side.RED, radar_range = 250000 }),
            _make_mock_unit({ name = "pmu1_tr", type_name = "S-300PMU1 30N6E tr", side = coalition.side.RED, radar_range = 180000 }),
            _make_mock_unit({ name = "pmu1_ln", type_name = "S-300PMU1 5P85CE ln", side = coalition.side.RED, weapon_range = 150000, missiles = 4 }),
        })
        _make_mock_group("SAM_S300PMU2", Group.Category.GROUND, coalition.side.RED, {
            _make_mock_unit({ name = "pmu2_sr", type_name = "S-300PMU2 64H6E2 sr", side = coalition.side.RED, radar_range = 300000 }),
            _make_mock_unit({ name = "pmu2_tr", type_name = "S-300PMU2 92H6E tr", side = coalition.side.RED, radar_range = 200000 }),
            _make_mock_unit({ name = "pmu2_ln", type_name = "S-300PMU2 5P85SE2 ln", side = coalition.side.RED, weapon_range = 200000, missiles = 4 }),
        })
        _make_mock_group("SAM_S400", Group.Category.GROUND, coalition.side.RED, {
            _make_mock_unit({ name = "s400_sr", type_name = "S-400 91N6E sr", side = coalition.side.RED, radar_range = 400000 }),
            _make_mock_unit({ name = "s400_tr", type_name = "S-400 92N6E tr", side = coalition.side.RED, radar_range = 250000 }),
            _make_mock_unit({ name = "s400_ln", type_name = "S-400 51P6A ln", side = coalition.side.RED, weapon_range = 250000, missiles = 4 }),
        })
        _make_mock_group("SAM_BUKM3", Group.Category.GROUND, coalition.side.RED, {
            _make_mock_unit({ name = "bm3_sr", type_name = "CH_BukM3_9S18M13", side = coalition.side.RED, radar_range = 150000 }),
            _make_mock_unit({ name = "bm3_tr", type_name = "CH_BukM3_9S36M", side = coalition.side.RED, radar_range = 120000 }),
            _make_mock_unit({ name = "bm3_cc", type_name = "CH_BukM3_9S510M", side = coalition.side.RED }),
            _make_mock_unit({ name = "bm3_ln", type_name = "CH_BukM3_9A317M", side = coalition.side.RED, weapon_range = 70000, missiles = 6 }),
        })
        _make_mock_group("SAM_HQ22", Group.Category.GROUND, coalition.side.RED, {
            _make_mock_unit({ name = "hq22_sr", type_name = "CH_HQ22_SR", side = coalition.side.RED, radar_range = 200000 }),
            _make_mock_unit({ name = "hq22_ln", type_name = "CH_HQ22_LN", side = coalition.side.RED, weapon_range = 100000, missiles = 4 }),
        })
        _make_mock_group("SAM_TOR_STOCK", Group.Category.GROUND, coalition.side.RED, {
            _make_mock_unit({ name = "tor_1", type_name = "Tor 9A331", side = coalition.side.RED, radar_range = 25000, weapon_range = 12000, missiles = 8 }),
        })
        _make_mock_group("SAM_TOR_M2", Group.Category.GROUND, coalition.side.RED, {
            _make_mock_unit({ name = "torm2_1", type_name = "CH_TorM2K", side = coalition.side.RED, radar_range = 32000, weapon_range = 16000, missiles = 16 }),
        })
        _make_mock_group("SAM_PANTSIR", Group.Category.GROUND, coalition.side.RED, {
            _make_mock_unit({ name = "pan_1", type_name = "CHAP_PantsirS1", side = coalition.side.RED, radar_range = 36000, weapon_range = 20000, missiles = 12 }),
        })
        _make_mock_group("SAM_HQ17A", Group.Category.GROUND, coalition.side.RED, {
            _make_mock_unit({ name = "hq17_1", type_name = "HQ17A", side = coalition.side.RED, radar_range = 32000, weapon_range = 15000, missiles = 8 }),
        })

        -- Spy on SkynetIADS instances created by skynetiads-config.lua
        _created_iads = {}
        local orig_create = SkynetIADS.create
        function SkynetIADS:create(name)
            local inst = orig_create(self, name)
            _created_iads[#_created_iads + 1] = inst
            return inst
        end

        dcsRetribution = {
            plugins = {
                skynetiads = {
                    createRedIADS = true,
                    createBlueIADS = true,
                    includeRedInRadio = false,
                    includeBlueInRadio = false,
                    debugRED = false,
                    debugBLUE = false,
                    actMobile = true,
                    actMobileMaxEmissionTime = 30,
                    actMobileMinimumScootDistance = 300,
                    actMobileMaximumScootDistance = 500,
                    actMobile_exclude_SA15 = true,
                    actMobile_merad = true,
                    actMobileMaxEmissionTime_merad = 120,
                    actMobileMinimumScootDistance_merad = 500,
                    actMobileMaximumScootDistance_merad = 3000,
                    adjustGoLiveRange = true,
                    adjustGoLiveRange_SA5 = 95,
                    adjustGoLiveRange_SA10 = 82,
                    adjustGoLiveRange_SA17 = 87,
                    adjustGoLiveRange_SA20 = 76,
                    adjustGoLiveRange_SA23 = 81,
                },
            },
            IADS = {
                BLUE = {
                    Sam = {
                        -- Native Lua booleans/numbers + bare enum tokens
                        {
                            dcsGroupName = "SAM_PATRIOT_NATIVE",
                            can_engage_harm = true,
                            can_engage_air_weapon = true,
                            go_live_range_in_percent = 91,
                            harm_detection_chance = 90,
                            engagement_zone = "GO_LIVE_WHEN_IN_KILL_ZONE",
                            autonomous_behaviour = "AUTONOMOUS_STATE_DCS_AI",
                        },
                        -- Legacy string booleans/numbers + Skynet-prefixed enum tokens
                        {
                            dcsGroupName = "SAM_PATRIOT_LEGACY",
                            can_engage_harm = "true",
                            can_engage_air_weapon = "true",
                            go_live_range_in_percent = "88",
                            harm_detection_chance = "77",
                            engagement_zone = "SkynetIADSAbstractRadarElement.GO_LIVE_WHEN_IN_SEARCH_RANGE",
                            autonomous_behaviour = "SkynetIADSAbstractRadarElement.AUTONOMOUS_STATE_DARK",
                        },
                        -- Explicit native boolean false must NOT be skipped
                        {
                            dcsGroupName = "SAM_PATRIOT_FALSE",
                            can_engage_air_weapon = false,
                            can_engage_harm = false,
                            autonomous_behaviour = "AUTONOMOUS_STATE_DARK",
                        },
                        { dcsGroupName = "SAM_CH_MIM104" },
                    },
                },
                RED = {
                    Sam = {
                        { dcsGroupName = "SAM_S300PS" },
                        { dcsGroupName = "SAM_S300PMU1" },
                        { dcsGroupName = "SAM_S300PMU2" },
                        { dcsGroupName = "SAM_S400" },
                        { dcsGroupName = "SAM_BUKM3" },
                        { dcsGroupName = "SAM_HQ22" },
                        { dcsGroupName = "SAM_TOR_STOCK" },
                        { dcsGroupName = "SAM_TOR_M2" },
                        { dcsGroupName = "SAM_PANTSIR" },
                        { dcsGroupName = "SAM_HQ17A" },
                    },
                },
            },
        }
    """)
    lua.execute(cfg_src)

    inspect = lua.eval("""
        function(iads_idx, group_name)
            local iads = _created_iads[iads_idx]
            local s = iads:getSAMSiteByGroupName(group_name)
            return {
                nato = s:getNatoName(),
                harm = s:getCanEngageHARM(),
                air = s:getCanEngageAirWeapons(),
                zone = s.goLiveRange,
                auto = s.autonomousBehaviour,
                pct = s:getGoLiveRangeInPercent(),
                chance = s.harmDetectionChance,
                mobile = s.actMobile == true,
            }
        end
    """)

    # BLUE is _created_iads[2], RED is _created_iads[1]
    pat_native = inspect(2, "SAM_PATRIOT_NATIVE")
    assert pat_native["harm"] is True
    assert pat_native["air"] is True  # NEVER inverted to False!
    assert pat_native["zone"] == 1  # GO_LIVE_WHEN_IN_KILL_ZONE
    assert pat_native["auto"] == 1  # AUTONOMOUS_STATE_DCS_AI (numeric, not string!)
    assert pat_native["chance"] == 90
    # adjustGoLiveRange_SA10 = 82 applies to Patriot + CH_MIM104
    assert pat_native["pct"] == 82

    pat_legacy = inspect(2, "SAM_PATRIOT_LEGACY")
    assert pat_legacy["harm"] is True
    assert pat_legacy["air"] is True
    assert pat_legacy["zone"] == 2  # GO_LIVE_WHEN_IN_SEARCH_RANGE
    assert pat_legacy["auto"] == 2  # AUTONOMOUS_STATE_DARK
    assert pat_legacy["chance"] == 77

    pat_false = inspect(2, "SAM_PATRIOT_FALSE")
    assert pat_false["air"] is False
    assert pat_false["harm"] is False
    assert pat_false["auto"] == 2

    ch_mim = inspect(2, "SAM_CH_MIM104")
    assert ch_mim["pct"] == 82

    # RED adjustGoLiveRange modern family matching
    assert inspect(1, "SAM_S300PS")["pct"] == 82  # SA-10B
    assert inspect(1, "SAM_S300PMU1")["pct"] == 76  # SA-20A
    assert inspect(1, "SAM_S300PMU2")["pct"] == 76  # SA-20B
    assert inspect(1, "SAM_S400")["pct"] == 76  # SA-21
    assert inspect(1, "SAM_BUKM3")["pct"] == 87  # SA-27
    assert inspect(1, "SAM_HQ22")["pct"] == 82  # HQ-22 (FK-3)

    # RED actMobile: actMobile_exclude_SA15 shadowing bug is FIXED (excludes SA-15 & SA-15C)
    assert inspect(1, "SAM_TOR_STOCK")["mobile"] is False
    assert inspect(1, "SAM_TOR_M2")["mobile"] is False
    assert inspect(1, "SAM_PANTSIR")["mobile"] is True  # SA-22
    assert inspect(1, "SAM_HQ17A")["mobile"] is True  # HQ-17A / SA-22
    assert inspect(1, "SAM_BUKM3")["mobile"] is True  # SA-27 MERAD

    # Now re-run with actMobile_exclude_SA15 = false and confirm SA-15 & SA-15D (CH_TorM2K) become mobile
    lua.execute("""
        _created_iads = {}
        dcsRetribution.plugins.skynetiads.actMobile_exclude_SA15 = false
        dcsRetribution.plugins.skynetiads.createBlueIADS = false
    """)
    lua.execute(cfg_src)
    assert inspect(1, "SAM_TOR_STOCK")["mobile"] is True
    assert inspect(1, "SAM_TOR_M2")["mobile"] is True


def test_multiship_naval_picket_registration_and_failover_in_skynet() -> None:
    lua = _make_combined_dcs_lua_env()
    skynet_src = (SKYNET_DIR / "skynet-iads-compiled.lua").read_text(encoding="utf-8")
    cfg_src = (SKYNET_DIR / "skynetiads-config.lua").read_text(encoding="utf-8")
    lua.execute(skynet_src)

    lua.execute("""
        _ship1 = _make_mock_unit({
            name = "2068 | DDG Arleigh Burke IIa",
            type_name = "USS_Arleigh_Burke_IIa",
            side = coalition.side.BLUE,
            unit_cat = Unit.Category.SHIP,
            pos = { x = 0, y = 0, z = 0 },
            radar_range = 150000,
        })
        _ship2 = _make_mock_unit({
            name = "2069 | DDG Arleigh Burke IIa",
            type_name = "USS_Arleigh_Burke_IIa",
            side = coalition.side.BLUE,
            unit_cat = Unit.Category.SHIP,
            pos = { x = 500, y = 0, z = 0 },
            radar_range = 150000,
        })
        _make_mock_group("NAVAL_DDG_GRP", Group.Category.SHIP, coalition.side.BLUE, { _ship1, _ship2 })

        _legacy_ewr = _make_mock_unit({
            name = "1178 | EWR 1L13",
            type_name = "1L13 EWR",
            side = coalition.side.BLUE,
            unit_cat = Unit.Category.GROUND_UNIT,
            pos = { x = 300000, y = 0, z = 0 },
            radar_range = 200000,
        })
        _make_mock_group("EWR_LEGACY_GRP", Group.Category.GROUND, coalition.side.BLUE, { _legacy_ewr })

        _blue_sam = _make_mock_group("BLUE_PATRIOT", Group.Category.GROUND, coalition.side.BLUE, {
            _make_mock_unit({ name = "bp_str", type_name = "Patriot str", side = coalition.side.BLUE, pos = { x = 10000, y = 0, z = 0 }, radar_range = 160000 }),
            _make_mock_unit({ name = "bp_ln", type_name = "Patriot ln", side = coalition.side.BLUE, pos = { x = 10050, y = 0, z = 0 }, weapon_range = 100000, missiles = 4 }),
        })

        _bandit = _make_mock_unit({
            name = "RED_SU27",
            type_name = "Su-27",
            side = coalition.side.RED,
            unit_cat = Unit.Category.AIRPLANE,
            pos = { x = 50000, y = 8000, z = 0 },
            vel = { x = -250, y = 0, z = 0 },
        })
        _make_mock_group("RED_CAP", Group.Category.AIRPLANE, coalition.side.RED, { _bandit })

        _created_iads = {}
        local orig_create = SkynetIADS.create
        function SkynetIADS:create(name)
            local inst = orig_create(self, name)
            _created_iads[#_created_iads + 1] = inst
            return inst
        end

        dcsRetribution = {
            plugins = {
                skynetiads = {
                    createRedIADS = false,
                    createBlueIADS = true,
                    includeRedInRadio = false,
                    includeBlueInRadio = false,
                    debugRED = false,
                    debugBLUE = false,
                },
            },
            IADS = {
                BLUE = {
                    Ewr = {
                        {
                            dcsGroupName = "2068 | DDG Arleigh Burke IIa",
                            dcsUnitNames = { "2068 | DDG Arleigh Burke IIa", "2069 | DDG Arleigh Burke IIa" },
                        },
                        -- Backward compatibility: single dcsGroupName only
                        {
                            dcsGroupName = "1178 | EWR 1L13",
                        },
                    },
                    Sam = {
                        { dcsGroupName = "BLUE_PATRIOT" },
                    },
                },
            },
        }
    """)
    lua.execute(cfg_src)

    # All 3 EWR units (both ships + legacy land EWR) registered
    assert lua.eval("#_created_iads[1]:getEarlyWarningRadars()") == 3
    sam = lua.eval('_created_iads[1]:getSAMSiteByGroupName("BLUE_PATRIOT")')
    assert sam.isActive(sam) is False

    # Sink ship 1; ship 2 survives and detects the bandit -> dark Patriot wakes up!
    lua.execute("""
        _ship1._alive = false
        _ship2:getController()._detected = { { object = _bandit } }
        SkynetIADS.evaluateContacts(_created_iads[1])
    """)
    assert sam.isActive(sam) is True


def test_combined_skynet_somon_bidirectional_handshake_zero_deadlock() -> None:
    """Full lifecycle check: dark SAM skipped -> live SAM jammed -> radar stays live w/o ROE overwrite
    -> SAM goes dark & SOMON clears stale lease w/o clobbering ROE -> SAM wakes unjammed & restores OPEN_FIRE.
    """
    lua = _make_combined_dcs_lua_env()
    skynet_src = (SKYNET_DIR / "skynet-iads-compiled.lua").read_text(encoding="utf-8")
    skynet_cfg = (SKYNET_DIR / "skynetiads-config.lua").read_text(encoding="utf-8")
    somon_src = (EWRJ_DIR / "Somon_EW_Jamming_AI.lua").read_text(encoding="utf-8")
    ewrj_cfg = (EWRJ_DIR / "ewrj_config.lua").read_text(encoding="utf-8")

    lua.execute(skynet_src)
    lua.execute(somon_src)

    lua.execute("""
        math.random = function() return 0.0 end

        _red_ewr_u = _make_mock_unit({
            name = "RED_EWR_1",
            type_name = "1L13 EWR",
            side = coalition.side.RED,
            pos = { x = 0, y = 0, z = 0 },
            radar_range = 300000,
        })
        _make_mock_group("RED_EWR_GRP", Group.Category.GROUND, coalition.side.RED, { _red_ewr_u })

        _red_sam_sr = _make_mock_unit({
            name = "red_sa11_sr",
            type_name = "SA-11 Buk SR 9S18M1",
            side = coalition.side.RED,
            pos = { x = 10000, y = 0, z = 0 },
            radar_range = 100000,
        })
        _red_sam_cc = _make_mock_unit({
            name = "red_sa11_cc",
            type_name = "SA-11 Buk CC 9S470M1",
            side = coalition.side.RED,
            pos = { x = 10025, y = 0, z = 0 },
        })
        _red_sam_ln = _make_mock_unit({
            name = "red_sa11_ln",
            type_name = "SA-11 Buk LN 9A310M1",
            side = coalition.side.RED,
            pos = { x = 10050, y = 0, z = 0 },
            radar_range = 50000,
            weapon_range = 45000,
            missiles = 4,
        })
        _red_sam_grp = _make_mock_group("RED_SA11", Group.Category.GROUND, coalition.side.RED, { _red_sam_sr, _red_sam_cc, _red_sam_ln })

        _blue_jammer_u = _make_mock_unit({
            name = "BLUE_GROWLER_1",
            type_name = "EA-18G",
            side = coalition.side.BLUE,
            unit_cat = Unit.Category.AIRPLANE,
            pos = { x = 25000, y = 8000, z = 0 },
            vel = { x = -220, y = 0, z = 0 },
        })
        _make_mock_group("BLUE_SEAD_ESCORT", Group.Category.AIRPLANE, coalition.side.BLUE, { _blue_jammer_u })

        _created_iads = {}
        local orig_create = SkynetIADS.create
        function SkynetIADS:create(name)
            local inst = orig_create(self, name)
            _created_iads[#_created_iads + 1] = inst
            return inst
        end

        dcsRetribution = {
            plugins = {
                skynetiads = {
                    createRedIADS = true,
                    createBlueIADS = false,
                    includeRedInRadio = false,
                    includeBlueInRadio = false,
                    debugRED = false,
                    debugBLUE = false,
                },
                ewrj = {
                    OFFENSIVE_POWER = 2.0,
                    DEFENSIVE_POWER = 1.0,
                    MISSILE_JAM_SCALE = 1.0,
                    mald_enabled = true,
                    skynet_safe_mode = false,
                    point_defense_enabled = false,
                    enemy_jammer_enabled = false,
                    gps_jam_enabled = false,
                    mald_counter_enabled = false,
                    ecm_status_hud = false,
                    DEBUG = false,
                },
            },
            IADS = {
                RED = {
                    Ewr = { { dcsGroupName = "RED_EWR_1" } },
                    Sam = { { dcsGroupName = "RED_SA11" } },
                },
            },
        }
    """)
    lua.execute(skynet_cfg)
    lua.execute(ewrj_cfg)

    # Phase 1: SAM starts dark -> _G.SkynetDarkGroups["RED_SA11"] == true -> SOMON skips it
    lua.execute("""
        EWJamming("BLUE_GROWLER_1", "ALQ-99", true)
        EWJam.refreshSamCache(_now, true)
        EWJam.runOffensiveTick()
    """)
    assert lua.eval('_G.SkynetDarkGroups["RED_SA11"]') is True
    assert lua.eval('_G.JammedLaunchers["RED_SA11"]') is None

    # Phase 2: EWR detects jammer in SAM kill zone -> Skynet wakes RED_SA11 live (OPEN_FIRE)
    lua.execute("""
        _now = _now + 6
        _red_ewr_u:getController()._detected = { { object = _blue_jammer_u } }
        SkynetIADS.evaluateContacts(_created_iads[1])
        -- Once live, RED_SA11's own search radar also tracks the jammer
        _red_sam_grp:getController()._detected = { { object = _blue_jammer_u } }
    """)
    assert (
        lua.eval('_created_iads[1]:getSAMSiteByGroupName("RED_SA11"):isActive()')
        is True
    )
    assert lua.eval('_G.SkynetDarkGroups["RED_SA11"]') is None
    assert (
        lua.eval("_red_sam_grp:getController()._options[AI.Option.Ground.id.ROE]") == 2
    )

    # Phase 3: SOMON offensive tick jams live RED_SA11 -> sets WEAPON_HOLD & _G.JammedLaunchers
    lua.execute("""
        _now = _now + 5
        EWJam.runOffensiveTick()
    """)
    assert lua.eval('_G.JammedLaunchers["RED_SA11"] ~= nil') is True
    assert (
        lua.eval("_red_sam_grp:getController()._options[AI.Option.Ground.id.ROE]") == 4
    )

    # Phase 4: Skynet evaluateContacts runs while jammed -> keeps radar live, does NOT overwrite WEAPON_HOLD
    lua.execute("""
        _now = _now + 6
        SkynetIADS.evaluateContacts(_created_iads[1])
    """)
    assert (
        lua.eval('_created_iads[1]:getSAMSiteByGroupName("RED_SA11"):isActive()')
        is True
    )
    assert (
        lua.eval("_red_sam_grp:getController()._options[AI.Option.Ground.id.ROE]") == 4
    )
    assert (
        lua.eval(
            '_created_iads[1]:getSAMSiteByGroupName("RED_SA11").roeDeferredByExternalJam'
        )
        is True
    )

    # Phase 5: Contact leaves -> Skynet sends RED_SA11 dark -> SOMON clears stale lease w/o clobbering ROE
    lua.execute("""
        _red_ewr_u:getController()._detected = {}
        _red_sam_grp:getController()._detected = {}
        _now = _now + 40
        -- Advance past cached contact max age so Skynet takes RED_SA11 dark
        SkynetIADS.evaluateContacts(_created_iads[1])
        _roe_log_before_somon = #_red_sam_grp:getController()._option_log
        EWJam.runOffensiveTick()
        _roe_log_after_somon = #_red_sam_grp:getController()._option_log
    """)
    assert (
        lua.eval('_created_iads[1]:getSAMSiteByGroupName("RED_SA11"):isActive()')
        is False
    )
    assert lua.eval('_G.SkynetDarkGroups["RED_SA11"]') is True
    assert lua.eval('_G.JammedLaunchers["RED_SA11"]') is None
    # SOMON must NOT have written OPEN_FIRE onto the dark group!
    assert lua.eval("_roe_log_after_somon == _roe_log_before_somon") is True

    # Phase 6: Jammer turns off offensive jamming; contact returns -> Skynet wakes SAM and restores OPEN_FIRE!
    lua.execute("""
        stopEWjamm("BLUE_GROWLER_1")
        _now = _now + 6
        _red_ewr_u:getController()._detected = { { object = _blue_jammer_u } }
        SkynetIADS.evaluateContacts(_created_iads[1])
    """)
    assert (
        lua.eval('_created_iads[1]:getSAMSiteByGroupName("RED_SA11"):isActive()')
        is True
    )
    assert lua.eval('_G.SkynetDarkGroups["RED_SA11"]') is None
    assert (
        lua.eval("_red_sam_grp:getController()._options[AI.Option.Ground.id.ROE]") == 2
    )
    assert (
        lua.eval(
            '_created_iads[1]:getSAMSiteByGroupName("RED_SA11").roeDeferredByExternalJam'
        )
        is False
    )


def _make_stub_cp(player: Player) -> Any:
    cp = MagicMock()
    cp.captured = player
    cp.coalition = SimpleNamespace(player=player)
    cp.is_friendly.side_effect = lambda p: not player.is_neutral and p == player
    return cp


def _make_stub_location(name: str, x: float, y: float) -> PresetLocation:
    return PresetLocation(
        name,
        Point(x, y, None),  # type: ignore[arg-type]
        Heading.from_degrees(0),
    )


def test_popup_lorad_ambush_ewr_coverage_aaa_guard_and_naval_units() -> None:
    # AAA is never mapped to EWR; LORAD defaults to SAM until IadsNetwork promotes uncovered LORADs
    assert IadsRole.for_task(GroupTask.AAA) is IadsRole.NO_BEHAVIOR
    assert IadsRole.for_task(GroupTask.LORAD) is IadsRole.SAM

    blue_cp = _make_stub_cp(Player.BLUE)
    red_cp = _make_stub_cp(Player.RED)

    # Friendly BLUE EWR at (0, 0) with 1L13 EWR (300 km detection range)
    blue_ewr = EwrGroundObject(
        "EWR-BLUE", _make_stub_location("EWR-BLUE", 0, 0), blue_cp
    )
    ewr_unit = TheaterUnit(
        1,
        "1L13 EWR",
        AirDefence.x_1L13_EWR,
        PointWithHeading.from_point(blue_ewr.position, Heading.from_degrees(0)),
        blue_ewr,
        alive=True,
    )
    ewr_grp = IadsGroundGroup(1, "EWR-BLUE", ewr_unit.position, [ewr_unit], blue_ewr)
    ewr_grp.iads_role = IadsRole.EWR
    blue_ewr.groups = [ewr_grp]

    # Covered BLUE LORAD at (50 km, 0) — well inside 300 km EWR coverage
    covered_lorad = SamGroundObject(
        "LORAD-COV",
        _make_stub_location("LORAD-COV", 50_000, 0),
        blue_cp,
        GroupTask.LORAD,
    )
    cov_unit = TheaterUnit(
        2,
        "Patriot str",
        AirDefence.Patriot_str,
        PointWithHeading.from_point(covered_lorad.position, Heading.from_degrees(0)),
        covered_lorad,
        alive=True,
    )
    cov_grp = IadsGroundGroup(
        2, "LORAD-COV", cov_unit.position, [cov_unit], covered_lorad
    )
    cov_grp.iads_role = IadsRole.SAM
    cov_grp.is_lorad = True
    covered_lorad.groups = [cov_grp]

    # Uncovered BLUE LORAD at (450 km, 0) — outside 300 km EWR coverage
    uncovered_lorad = SamGroundObject(
        "LORAD-UNCOV",
        _make_stub_location("LORAD-UNCOV", 450_000, 0),
        blue_cp,
        GroupTask.LORAD,
    )
    uncov_unit = TheaterUnit(
        3,
        "Patriot str",
        AirDefence.Patriot_str,
        PointWithHeading.from_point(uncovered_lorad.position, Heading.from_degrees(0)),
        uncovered_lorad,
        alive=True,
    )
    uncov_grp = IadsGroundGroup(
        3, "LORAD-UNCOV", uncov_unit.position, [uncov_unit], uncovered_lorad
    )
    uncov_grp.iads_role = IadsRole.SAM
    uncov_grp.is_lorad = True
    uncovered_lorad.groups = [uncov_grp]

    # RED LORAD right next to BLUE EWR at (10 km, 0) — enemy EWR must NOT cover RED LORAD!
    red_lorad = SamGroundObject(
        "LORAD-RED",
        _make_stub_location("LORAD-RED", 10_000, 0),
        red_cp,
        GroupTask.LORAD,
    )
    red_unit = TheaterUnit(
        4,
        "S-300PS",
        AirDefence.S_300PS_64H6E_sr,
        PointWithHeading.from_point(red_lorad.position, Heading.from_degrees(0)),
        red_lorad,
        alive=True,
    )
    red_grp = IadsGroundGroup(4, "LORAD-RED", red_unit.position, [red_unit], red_lorad)
    red_grp.iads_role = IadsRole.SAM
    red_grp.is_lorad = True
    red_lorad.groups = [red_grp]

    # Multi-ship Carrier + Escort naval TGO far away (700 km) so it does not cover LORAD-UNCOV
    cvn_tgo = CarrierGroundObject(
        "CVN-GROUP", _make_stub_location("CVN-GROUP", 700_000, 0), blue_cp
    )
    cvn_unit = TheaterUnit(
        10,
        "CVN-73",
        Stennis,
        PointWithHeading.from_point(cvn_tgo.position, Heading.from_degrees(0)),
        cvn_tgo,
        alive=True,
    )
    ddg_1 = TheaterUnit(
        11,
        "DDG-1",
        USS_Arleigh_Burke_IIa,
        PointWithHeading.from_point(cvn_tgo.position, Heading.from_degrees(0)),
        cvn_tgo,
        alive=True,
    )
    cg_1 = TheaterUnit(
        12,
        "CG-1",
        TICONDEROG,
        PointWithHeading.from_point(cvn_tgo.position, Heading.from_degrees(0)),
        cvn_tgo,
        alive=True,
    )
    cargo = TheaterUnit(
        13,
        "Cargo-1",
        Dry_cargo_ship_1,
        PointWithHeading.from_point(cvn_tgo.position, Heading.from_degrees(0)),
        cvn_tgo,
        alive=True,
    )
    cvn_grp = IadsGroundGroup(
        10, "CVN-GROUP (Carrier)", cvn_unit.position, [cvn_unit], cvn_tgo
    )
    cvn_grp.iads_role = IadsRole.EWR
    esc_grp = IadsGroundGroup(
        11, "CVN-GROUP (Escort)", ddg_1.position, [ddg_1, cg_1, cargo], cvn_tgo
    )
    esc_grp.iads_role = IadsRole.EWR
    cvn_tgo.groups = [cvn_grp, esc_grp]

    # Legacy AAA site erroneously marked EWR (pre-WP-7B save state)
    aaa_tgo = SamGroundObject(
        "AAA-LEGACY",
        _make_stub_location("AAA-LEGACY", 450_000, 1000),
        blue_cp,
        GroupTask.AAA,
    )
    aaa_unit = TheaterUnit(
        20,
        "SON-9",
        AirDefence.SON_9,
        PointWithHeading.from_point(aaa_tgo.position, Heading.from_degrees(0)),
        aaa_tgo,
        alive=True,
    )
    aaa_grp = IadsGroundGroup(20, "AAA-LEGACY", aaa_unit.position, [aaa_unit], aaa_tgo)
    aaa_grp.iads_role = IadsRole.EWR
    aaa_tgo.groups = [aaa_grp]

    net = IadsNetwork(advanced=True, iads_data=[])
    net.initialize_network(
        iter([blue_ewr, covered_lorad, uncovered_lorad, red_lorad, cvn_tgo, aaa_tgo])
    )

    def _role(grp: IadsGroundGroup) -> IadsRole:
        return grp.iads_role

    def _is_lorad(grp: IadsGroundGroup) -> bool | None:
        return grp.is_lorad

    # Covered BLUE LORAD stays SAM (pop-up ambush); uncovered BLUE LORAD & enemy-only RED LORAD become SAM_AS_EWR
    assert _role(cov_grp) == IadsRole.SAM
    assert _role(uncov_grp) == IadsRole.SAM_AS_EWR
    assert _role(red_grp) == IadsRole.SAM_AS_EWR

    mock_game = MagicMock()
    mock_game.iads_considerate_culling.return_value = False
    nodes = net.skynet_nodes(mock_game)
    by_name = {n.dcs_name: n for n in nodes}

    # Legacy AAA site is never emitted as EWR
    assert aaa_unit.unit_name not in by_name
    assert by_name[cov_grp.group_name].iads_role == IadsRole.SAM
    assert by_name[uncov_grp.group_name].iads_role == IadsRole.SAM_AS_EWR
    assert by_name[red_grp.group_name].iads_role == IadsRole.SAM_AS_EWR

    # Multi-ship naval picket emits all 3 alive radar-equipped ships and excludes unarmed cargo
    naval_node = by_name[cvn_unit.unit_name]
    assert naval_node.iads_role == IadsRole.EWR
    assert naval_node.dcs_unit_names == [
        cvn_unit.unit_name,
        ddg_1.unit_name,
        cg_1.unit_name,
    ]

    # When covering EWR is culled at mission gen, covered LORAD promotes to SAM_AS_EWR in .miz
    mock_game.iads_considerate_culling.side_effect = lambda go: go is blue_ewr
    culled_nodes = {n.dcs_name: n for n in net.skynet_nodes(mock_game)}
    assert culled_nodes[cov_grp.group_name].iads_role == IadsRole.SAM_AS_EWR

    # When covering EWR dies mid-campaign, update_tgo promotes covered LORAD to SAM_AS_EWR and emits event
    ewr_unit.alive = False
    events = GameUpdateEvents()
    net.update_tgo(blue_ewr, events)
    assert _role(cov_grp) == IadsRole.SAM_AS_EWR
    assert any(n.group is cov_grp for n in events.updated_iads)

    # When EWR revives, covered LORAD demotes back to SAM!
    ewr_unit.alive = True
    events2 = GameUpdateEvents()
    net.update_tgo(blue_ewr, events2)
    assert _role(cov_grp) == IadsRole.SAM

    # Migrator._update_iads cleans legacy AAA EWRs and marks legacy SAM_AS_EWR LORADs
    legacy_lorad = SamGroundObject(
        "LEGACY-PATRIOT",
        _make_stub_location("LEGACY-PATRIOT", 20_000, 0),
        blue_cp,
        GroupTask.SHORAD,
    )
    leg_unit = TheaterUnit(
        30,
        "Patriot str",
        AirDefence.Patriot_str,
        PointWithHeading.from_point(legacy_lorad.position, Heading.from_degrees(0)),
        legacy_lorad,
        alive=True,
    )
    leg_grp = IadsGroundGroup(
        30, "LEGACY-PATRIOT", leg_unit.position, [leg_unit], legacy_lorad
    )
    leg_grp.iads_role = IadsRole.SAM_AS_EWR
    leg_grp.is_lorad = None  # simulates pre-WP-8C pickle
    legacy_lorad.groups = [leg_grp]
    net.nodes.append(IadsNetworkNode(leg_grp))

    fake_game = SimpleNamespace(
        theater=SimpleNamespace(
            ground_objects=[blue_ewr, covered_lorad, aaa_tgo, legacy_lorad],
            iads_network=net,
        )
    )
    mig = object.__new__(Migrator)
    mig.game = cast(Any, fake_game)
    mig._update_iads()

    assert _role(aaa_grp) == IadsRole.NO_BEHAVIOR
    assert all(n.group is not aaa_grp for n in net.nodes)
    assert _is_lorad(leg_grp) is True
    assert _role(leg_grp) == IadsRole.SAM  # covered by BLUE EWR!


def test_player_bought_ewr_on_sam_slot_preserved_while_mixed_legacy_aaa_stripped() -> (
    None
):
    """Regression test for Stage 1 finding: an EWR bought onto a SamGroundObject slot
    must survive Migrator._update_iads(), cover LORADs, emit in skynet_nodes(), and appear
    in IadsNetworkJs, while legacy AAA sites (including pre-WP-7B P-14 + Shilka) are stripped.
    """
    from game.server.iadsnetwork.models import IadsNetworkJs

    blue_cp = _make_stub_cp(Player.BLUE)

    # Player bought a 1L13 EWR onto an AA Defense Site (SamGroundObject with task=AAA)
    bought_ewr_tgo = SamGroundObject(
        "BOUGHT-EWR",
        _make_stub_location("BOUGHT-EWR", 0, 0),
        blue_cp,
        GroupTask.AAA,
    )
    bought_ewr_unit = TheaterUnit(
        40,
        "1L13 EWR",
        AirDefence.x_1L13_EWR,
        PointWithHeading.from_point(bought_ewr_tgo.position, Heading.from_degrees(0)),
        bought_ewr_tgo,
        alive=True,
    )
    bought_ewr_grp = IadsGroundGroup(
        40,
        "BOUGHT-EWR (EWR)",
        bought_ewr_unit.position,
        [bought_ewr_unit],
        bought_ewr_tgo,
    )
    bought_ewr_grp.iads_role = IadsRole.EWR
    bought_ewr_tgo.groups = [bought_ewr_grp]

    # Legacy pre-WP-7B mixed AAA site (SearchRadar + ZSU-23-4 Shilka) erroneously marked EWR
    mixed_aaa_tgo = SamGroundObject(
        "SILKWORM-AAA",
        _make_stub_location("SILKWORM-AAA", 5_000, 0),
        blue_cp,
        GroupTask.AAA,
    )
    p14_unit = TheaterUnit(
        41,
        "P-14 SR",
        AirDefence.P14_SR,
        PointWithHeading.from_point(mixed_aaa_tgo.position, Heading.from_degrees(0)),
        mixed_aaa_tgo,
        alive=True,
    )
    shilka_unit = TheaterUnit(
        42,
        "ZSU-23-4 Shilka",
        AirDefence.ZSU_23_4_Shilka,
        PointWithHeading.from_point(mixed_aaa_tgo.position, Heading.from_degrees(0)),
        mixed_aaa_tgo,
        alive=True,
    )
    mixed_aaa_grp = IadsGroundGroup(
        41,
        "SILKWORM-AAA (AAA)",
        p14_unit.position,
        [p14_unit, shilka_unit],
        mixed_aaa_tgo,
    )
    mixed_aaa_grp.iads_role = IadsRole.EWR
    mixed_aaa_tgo.groups = [mixed_aaa_grp]

    # LORAD near BOUGHT-EWR (20 km away) — should be covered by BOUGHT-EWR!
    lorad_tgo = SamGroundObject(
        "PATRIOT-NEAR-BOUGHT",
        _make_stub_location("PATRIOT-NEAR-BOUGHT", 20_000, 0),
        blue_cp,
        GroupTask.LORAD,
    )
    pat_unit = TheaterUnit(
        43,
        "Patriot str",
        AirDefence.Patriot_str,
        PointWithHeading.from_point(lorad_tgo.position, Heading.from_degrees(0)),
        lorad_tgo,
        alive=True,
    )
    lorad_grp = IadsGroundGroup(
        43, "PATRIOT-NEAR-BOUGHT", pat_unit.position, [pat_unit], lorad_tgo
    )
    lorad_grp.iads_role = IadsRole.SAM_AS_EWR
    lorad_grp.is_lorad = True
    lorad_tgo.groups = [lorad_grp]

    # Comms node connected to bought_ewr_node so IadsNetworkJs produces a connection for it
    comms_tgo = SamGroundObject(
        "COMMS-NODE",
        _make_stub_location("COMMS-NODE", 1_000, 0),
        blue_cp,
        GroupTask.COMMS,
    )
    comms_unit = TheaterUnit(
        44,
        "Comms",
        AirDefence.x_1L13_EWR,
        PointWithHeading.from_point(comms_tgo.position, Heading.from_degrees(0)),
        comms_tgo,
        alive=True,
    )
    comms_grp = IadsGroundGroup(
        44, "COMMS-NODE", comms_unit.position, [comms_unit], comms_tgo
    )
    comms_grp.iads_role = IadsRole.CONNECTION_NODE
    comms_tgo.groups = [comms_grp]

    net = IadsNetwork(advanced=True, iads_data=[])
    ewr_node = IadsNetworkNode(bought_ewr_grp)
    ewr_node.add_connection_for_group(comms_grp)
    aaa_node = IadsNetworkNode(mixed_aaa_grp)
    aaa_node.add_connection_for_group(comms_grp)
    lorad_node = IadsNetworkNode(lorad_grp)
    net.nodes = [ewr_node, aaa_node, lorad_node]

    # Run Migrator._update_iads()
    fake_game = SimpleNamespace(
        theater=SimpleNamespace(
            ground_objects=[bought_ewr_tgo, mixed_aaa_tgo, lorad_tgo, comms_tgo],
            iads_network=net,
        )
    )
    mig = object.__new__(Migrator)
    mig.game = cast(Any, fake_game)
    mig._update_iads()

    def _role(grp: IadsGroundGroup) -> IadsRole:
        return grp.iads_role

    # Player-bought EWR survives migration, stays EWR, covers LORAD, emits in skynet_nodes & IadsNetworkJs
    assert _role(bought_ewr_grp) == IadsRole.EWR
    assert _role(mixed_aaa_grp) == IadsRole.NO_BEHAVIOR
    assert _role(lorad_grp) == IadsRole.SAM

    mock_game = MagicMock()
    mock_game.iads_considerate_culling.return_value = False
    emitted = {n.dcs_name: n for n in net.skynet_nodes(mock_game)}
    assert bought_ewr_unit.unit_name in emitted
    assert emitted[bought_ewr_unit.unit_name].iads_role == IadsRole.EWR
    assert p14_unit.unit_name not in emitted
    assert emitted[lorad_grp.group_name].iads_role == IadsRole.SAM

    # IadsNetworkJs retains player-bought EWR connections and excludes legacy AAA
    # Stub latlng() on positions for IadsConnectionJs
    for go in (bought_ewr_tgo, mixed_aaa_tgo, comms_tgo):
        go.position = cast(
            Any, SimpleNamespace(latlng=lambda: SimpleNamespace(lat=0.0, lng=0.0))
        )
    js = IadsNetworkJs.from_network(net)
    assert any(c.node == bought_ewr_tgo.id for c in js.connections)
    assert all(c.node != mixed_aaa_tgo.id for c in js.connections)
