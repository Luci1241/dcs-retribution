"""End-to-end Lua 5.1 regression tests executing REAL Moose.lua + CTLD.lua +
ctld-config.lua + Plugin_Autolase_JTAC.lua under a controlled DCS sandbox.

Covers WP-2D:
  (a) CTLD troop drop with jtac=1 (24-man squad) -> 0 ctld.JTACAutoLase calls,
      registered in MooseAutolase, F10 menu built immediately, non-1688/non-8
      laser code applied to all 24 units (and updated across all units via F10
      menu), no FLIGHTGROUP error; plus RED coalition, non-JTAC ignore, and
      0.2s TIMER fallback when GROUP:FindByName hasn't indexed mist.dynAdd yet.
  (b) CTLD crate unpack of JTAC vehicle ("Hummer") -> crate visible in F10 menu
      via ctld.JTAC_handoffToMoose, unpack makes 0 ctld.JTACAutoLase calls,
      registered in MooseAutolase with F10 menu and nearest frontline (or nil
      fallback when no frontlines exist); non-JTAC crate ignored.
  (c) Airborne drone _ReplaceOrbitAt calls fg:AddMission(newOrbit) BEFORE
      oldOrbit:AddConditionSuccess / oldOrbit:Cancel with 0 RTB and 0
      AUFTRAG:FAILED against real MOOSE OPSGROUP/AUFTRAG code.
  (d) CTLD standalone behavior unchanged when MooseAutolase is disabled.
"""

from __future__ import annotations

from pathlib import Path

from lupa.lua51 import LuaRuntime

REPO_ROOT = Path(__file__).resolve().parents[2]
MOOSE_LUA = REPO_ROOT / "resources" / "plugins" / "base" / "Moose.lua"
CTLD_LUA = REPO_ROOT / "resources" / "plugins" / "ctld" / "CTLD.lua"
CTLD_CONFIG_LUA = REPO_ROOT / "resources" / "plugins" / "ctld" / "ctld-config.lua"
MOOSE_AUTOLASE_LUA = (
    REPO_ROOT / "resources" / "plugins" / "MooseAutolase" / "Plugin_Autolase_JTAC.lua"
)

# Cache file contents across tests so each test only pays Lua parse/exec time.
_MOOSE_SRC = MOOSE_LUA.read_text(encoding="utf-8")
_CTLD_SRC = CTLD_LUA.read_text(encoding="utf-8")
_CTLD_CONFIG_SRC = CTLD_CONFIG_LUA.read_text(encoding="utf-8")
_MOOSE_AUTOLASE_SRC = MOOSE_AUTOLASE_LUA.read_text(encoding="utf-8")

# Full DCS + MIST minimal runtime harness capable of loading unmodified Moose.lua
# and CTLD.lua and simulating dynamic group spawning, troop drops, crate unpacks,
# scheduled timers, and F10 missionCommands menus.
_DCS_HARNESS_LUA = r"""
_sim_time = 100.0
_scheduled = {}
_next_sched_id = 1
_env_logs = {}
_env_errors = {}
_menu_submenus = {}
_menu_commands = {}
_menu_callbacks = {}
_out_texts = {}
_dcs_groups = {}
_dcs_units = {}
_dcs_statics = {}
_dcs_players = { [1] = {}, [2] = {} }
_event_handlers = {}
_world_airbases = {}
_next_object_id = 5000

env = {
    info = function(msg) _env_logs[#_env_logs + 1] = tostring(msg) end,
    warning = function(msg) _env_logs[#_env_logs + 1] = "WARN: " .. tostring(msg) end,
    error = function(msg) _env_errors[#_env_errors + 1] = tostring(msg) end,
    setErrorMessageBoxEnabled = function() end,
    getValueDictByKey = function(k) return k end,
    mission = {
        theatre = "Caucasus",
        date = { Year = 2024, Month = 6, Day = 1 },
        start_time = 28800,
        coalition = {
            blue = { country = {} },
            red = { country = {} },
            neutrals = { country = {} },
        },
        triggers = { zones = {} },
    },
}

timer = {
    getTime = function() return _sim_time end,
    getAbsTime = function() return 28800 + _sim_time end,
    getTime0 = function() return 28800 end,
    scheduleFunction = function(fn, arg, when)
        local id = _next_sched_id
        _next_sched_id = _next_sched_id + 1
        _scheduled[id] = { id = id, fn = fn, arg = arg, when = when or _sim_time }
        return id
    end,
    removeFunction = function(id)
        _scheduled[id] = nil
    end,
}

function _advance_time(target_time)
    while true do
        local best_id, best_when = nil, nil
        for id, item in pairs(_scheduled) do
            if item.when <= target_time then
                if not best_when or item.when < best_when or (item.when == best_when and id < best_id) then
                    best_id = id
                    best_when = item.when
                end
            end
        end
        if not best_id then
            break
        end
        local item = _scheduled[best_id]
        _scheduled[best_id] = nil
        _sim_time = math.max(_sim_time, item.when)
        local ok, next_time = pcall(item.fn, item.arg, _sim_time)
        if ok and type(next_time) == "number" then
            _scheduled[best_id] = { id = best_id, fn = item.fn, arg = item.arg, when = next_time }
        elseif not ok then
            _env_errors[#_env_errors + 1] = "TIMER ERROR: " .. tostring(next_time)
        end
    end
    _sim_time = math.max(_sim_time, target_time)
end

coalition = {
    side = { NEUTRAL = 0, RED = 1, BLUE = 2 },
    service = { ATC = 0, AWACS = 1, TANKER = 2, FAC = 3 },
    getGroups = function(side, cat)
        local out = {}
        for _, g in pairs(_dcs_groups) do
            if g._alive and (not side or g._side == side) and (not cat or g._cat == cat) then
                out[#out + 1] = g
            end
        end
        return out
    end,
    getStaticObjects = function(side)
        local out = {}
        for _, s in pairs(_dcs_statics) do
            if s._alive and (not side or s._side == side) then
                out[#out + 1] = s
            end
        end
        return out
    end,
    getAirbases = function() return {} end,
    getPlayers = function(side)
        local out = {}
        for _, u in pairs(_dcs_players[side] or {}) do
            if u._alive then out[#out + 1] = u end
        end
        return out
    end,
    addGroup = function(countryId, groupCategory, groupData)
        return _register_dcs_group(groupData, countryId, groupCategory)
    end,
    addStaticObject = function(countryId, staticData)
        return _register_dcs_static(staticData, countryId)
    end,
}

country = {
    id = {
        RUSSIA = 0, UKRAINE = 1, USA = 2, TURKEY = 3, UK = 4, FRANCE = 5,
        GERMANY = 6, AGGRESSORS = 7, CANADA = 8, SPAIN = 9, THE_NETHERLANDS = 10,
        BELGIUM = 11, NORWAY = 12, DENMARK = 13, ISRAEL = 15, GEORGIA = 16,
        INSURGENTS = 17, ABKHAZIA = 18, SOUTH_OSSETIA = 19, ITALY = 20,
        AUSTRALIA = 21, SWITZERLAND = 22, AUSTRIA = 23, BELARUS = 24,
        BULGARIA = 25, CHEZH_REPUBLIC = 26, CHINA = 27, CROATIA = 28,
        EGYPT = 29, FINLAND = 30, GREECE = 31, HUNGARY = 32, INDIA = 33,
        IRAN = 34, IRAQ = 35, JAPAN = 36, KAZAKHSTAN = 37, NORTH_KOREA = 38,
        PAKISTAN = 39, POLAND = 40, ROMANIA = 41, SAUDI_ARABIA = 42, SERBIA = 43,
        SLOVAKIA = 44, SOUTH_KOREA = 45, SWEDEN = 46, SYRIA = 47, YEMEN = 48,
        VIETNAM = 49, VENEZUELA = 50, TUNISIA = 51, THAILAND = 52, SUDAN = 53,
        PHILIPPINES = 54, MOROCCO = 55, MEXICO = 56, MALAYSIA = 57, LIBYA = 58,
        JORDAN = 59, INDONESIA = 60, HONDURAS = 61, ETHIOPIA = 62, CHILE = 63,
        BRAZIL = 64, BAHRAIN = 65, THIRDREICH = 66, YUGOSLAVIA = 67, USSR = 68,
        ITALIAN_SOCIAL_REPUBLIC = 69, ALGERIA = 70, KUWAIT = 71, QATAR = 72,
        OMAN = 73, UNITED_ARAB_EMIRATES = 74, SOUTH_AFRICA = 75, CUBA = 76,
        PORTUGAL = 77, GDR = 78, LEBANON = 79, CJTF_BLUE = 80, CJTF_RED = 81,
        UN_PEACEKEEPERS = 82, ARGENTINA = 83, CYPRUS = 84, SLOVENIA = 85,
    },
    name = {},
}
for k, v in pairs(country.id) do country.name[v] = k end

Object = {
    Category = {
        UNIT = 1, WEAPON = 2, STATIC = 3, BASE = 4, SCENERY = 5, CARGO = 6,
    },
}

Group = {
    Category = {
        AIRPLANE = 0, HELICOPTER = 1, GROUND = 2, SHIP = 3, TRAIN = 4,
    },
    getByName = function(name)
        local g = _dcs_groups[name]
        if g and g._alive then return g end
        return nil
    end,
}

Unit = {
    Category = {
        AIRPLANE = 0, HELICOPTER = 1, GROUND_UNIT = 2, SHIP = 3, STRUCTURE = 4,
    },
    RefuelingSystem = { BOOM_AND_RECEPTACLE = 0, PROBE_AND_DROGUE = 1 },
    SensorType = { OPTIC = 0, RADAR = 1, IRST = 2, RWR = 3 },
    OpticType = { TV = 0, LLTV = 1, IR = 2 },
    getByName = function(name)
        local u = _dcs_units[name]
        if u and u._alive then return u end
        return nil
    end,
}

StaticObject = {
    getByName = function(name)
        local s = _dcs_statics[name]
        if s and s._alive then return s end
        return nil
    end,
}

Airbase = {
    Category = { AIRDROME = 0, HELIPAD = 1, SHIP = 2 },
    getByName = function() return nil end,
}

Weapon = {
    Category = { SHELL = 0, MISSILE = 1, ROCKET = 2, BOMB = 3 },
    GuidanceType = {},
    MissileCategory = {},
    WarheadType = {},
}

Spot = {
    Category = { INFRA_RED = 0, LASER = 1 },
    createLaser = function(source, localRef, point, code)
        return {
            _point = point, _code = code, _alive = true,
            setPoint = function(self, p) self._point = p end,
            setCode = function(self, c) self._code = c end,
            getCode = function(self) return self._code end,
            destroy = function(self) self._alive = false end,
        }
    end,
    createInfraRed = function(source, localRef, point)
        return {
            _point = point, _alive = true,
            setPoint = function(self, p) self._point = p end,
            destroy = function(self) self._alive = false end,
        }
    end,
}

radio = { modulation = { AM = 0, FM = 1 } }

AI = {
    Task = {
        OrbitPattern = { CIRCLE = "Circle", RACE_TRACK = "Race-Track" },
        Designation = { NO = "No", WP = "WP", IR_POINTER = "IR-Pointer", LASER = "Laser", AUTO = "Auto" },
        TurnMethod = { FLY_OVER_POINT = "Fly Over Point", FIN_POINT = "Fin Point" },
        VehicleFormation = {
            VEE = "Vee", ECHELON_RIGHT = "EchelonR", OFF_ROAD = "Off Road",
            RANK = "Rank", ECHELON_LEFT = "EchelonL", ON_ROAD = "On Road",
            CONE = "Cone", DIAMOND = "Diamond",
        },
        AltitudeType = { BARO = "BARO", RADIO = "RADIO" },
        WaypointType = {
            TAKEOFF = "TakeOff", TAKEOFF_PARKING = "TakeOffParking",
            TURNING_POINT = "Turning Point", TAKEOFF_PARKING_HOT = "TakeOffParkingHot",
            LAND = "Land",
        },
        WeaponExpend = { QUARTER = "Quarter", TWO = "Two", ONE = "One", FOUR = "Four", HALF = "Half", ALL = "All" },
    },
    Skill = { PLAYER = "Player", CLIENT = "Client", AVERAGE = "Average", GOOD = "Good", HIGH = "High", EXCELLENT = "Excellent" },
    Option = {
        Air = {
            id = {
                ROE = 0, REACTION_ON_THREAT = 1, RADAR_USING = 3, FLARE_USING = 4,
                FORMATION = 5, RTB_ON_BINGO = 6, SILENCE = 7, RTB_ON_OUT_OF_AMMO = 10,
                ECM_USING = 13, PROHIBIT_AA = 14, PROHIBIT_JETT = 15, PROHIBIT_AB = 16,
                PROHIBIT_AG = 17, MISSILE_ATTACK = 18, PROHIBIT_WP_PASS_REPORT = 19,
                OPTION_RADIO_USAGE_CONTACT = 21, OPTION_RADIO_USAGE_ENGAGE = 22,
                OPTION_RADIO_USAGE_KILL = 23, JETT_TANKS_IF_EMPTY = 25,
                FORCED_ATTACK = 26, PREFER_VERTICAL = 32,
            },
            val = {
                ROE = { WEAPON_FREE = 0, OPEN_FIRE_WEAPON_FREE = 1, OPEN_FIRE = 2, RETURN_FIRE = 3, WEAPON_HOLD = 4 },
                REACTION_ON_THREAT = { NO_REACTION = 0, PASSIVE_DEFENCE = 1, EVADE_FIRE = 2, BYPASS_AND_ESCAPE = 3, ALLOW_ABORT_MISSION = 4 },
                RADAR_USING = { NEVER = 0, FOR_ATTACK_ONLY = 1, FOR_SEARCH_IF_REQUIRED = 2, FOR_CONTINUOUS_SEARCH = 3 },
                FLARE_USING = { NEVER = 0, AGAINST_FIRED_MISSILE = 1, WHEN_FLYING_IN_SAM_WEZ = 2, WHEN_FLYING_NEAR_ENEMIES = 3 },
                ECM_USING = { NEVER_USE = 0, USE_IF_ONLY_LOCK_BY_RADAR = 1, USE_IF_DETECTED_LOCK_BY_RADAR = 2, ALWAYS_USE = 3 },
                MISSILE_ATTACK = { MAX_RANGE = 0, NEZ_RANGE = 1, HALF_WAY_RMAX_NEZ = 2, TARGET_THREAT_EST = 3, RANDOM_RANGE = 4 },
            },
        },
        Ground = {
            id = {
                ROE = 0, FORMATION = 5, DISPERSE_ON_ATTACK = 8, ALARM_STATE = 9,
                ENGAGE_AIR_WEAPONS = 20, AC_ENGAGEMENT_RANGE_RESTRICTION = 24,
                EVASION_OF_ARM = 31,
            },
            val = {
                ROE = { OPEN_FIRE = 2, RETURN_FIRE = 3, WEAPON_HOLD = 4 },
                ALARM_STATE = { AUTO = 0, GREEN = 1, RED = 2 },
            },
        },
        Naval = {
            id = { ROE = 0 },
            val = { ROE = { OPEN_FIRE = 2, RETURN_FIRE = 3, WEAPON_HOLD = 4 } },
        },
    },
}

Controller = {
    Detection = { VISUAL = 1, OPTIC = 2, RADAR = 4, IRST = 8, RWR = 16, DLINK = 32 },
    setOption = function(ctrl, ...) if ctrl and ctrl.setOption then return ctrl:setOption(...) end end,
    setTask = function(ctrl, ...) if ctrl and ctrl.setTask then return ctrl:setTask(...) end end,
}

land = {
    SurfaceType = { LAND = 1, SHALLOW_WATER = 2, WATER = 3, ROAD = 4, RUNWAY = 5 },
    getHeight = function(vec2) return 0 end,
    getSurfaceType = function(vec2) return 1 end,
    isVisible = function(p1, p2) return true end,
    getIP = function(origin, dir, dist) return origin end,
}

coord = {
    LOtoLL = function(pos)
        local lat = 42.0 + (pos.x or 0) / 111000.0
        local lon = 42.0 + (pos.z or 0) / 85000.0
        return lat, lon, pos.y or 0
    end,
    LLtoLO = function(lat, lon, alt)
        return { x = (lat - 42.0) * 111000.0, y = alt or 0, z = (lon - 42.0) * 85000.0 }
    end,
    LLtoMGRS = function(lat, lon)
        return { UTMZone = "37T", MGRSDigraph = "GG", Easting = 12345, Northing = 54321 }
    end,
    MGRStoLL = function() return 42.0, 42.0 end,
}

world = {
    event = {
        S_EVENT_INVALID = 0, S_EVENT_SHOT = 1, S_EVENT_HIT = 2, S_EVENT_TAKEOFF = 3,
        S_EVENT_LAND = 4, S_EVENT_CRASH = 5, S_EVENT_EJECTION = 6, S_EVENT_REFUELING = 7,
        S_EVENT_DEAD = 8, S_EVENT_PILOT_DEAD = 9, S_EVENT_BASE_CAPTURED = 10,
        S_EVENT_MISSION_START = 11, S_EVENT_MISSION_END = 12, S_EVENT_TOOK_CONTROL = 13,
        S_EVENT_REFUELING_STOP = 14, S_EVENT_BIRTH = 15, S_EVENT_HUMAN_FAILURE = 16,
        S_EVENT_DETAILED_FAILURE = 17, S_EVENT_ENGINE_STARTUP = 18,
        S_EVENT_ENGINE_SHUTDOWN = 19, S_EVENT_PLAYER_ENTER_UNIT = 20,
        S_EVENT_PLAYER_LEAVE_UNIT = 21, S_EVENT_PLAYER_COMMENT = 22,
        S_EVENT_SHOOTING_START = 23, S_EVENT_SHOOTING_END = 24, S_EVENT_MARK_ADDED = 25,
        S_EVENT_MARK_CHANGE = 26, S_EVENT_MARK_REMOVED = 27, S_EVENT_KILL = 28,
        S_EVENT_SCORE = 29, S_EVENT_UNIT_LOST = 30, S_EVENT_LANDING_AFTER_EJECTION = 31,
        S_EVENT_PARATROOPER_LENDING = 32, S_EVENT_DISCARD_CHAIR_AFTER_EJECTION = 33,
        S_EVENT_WEAPON_ADD = 34, S_EVENT_TRIGGER_ZONE = 35, S_EVENT_LANDING_QUALITY_MARK = 36,
        S_EVENT_BDA = 37, S_EVENT_AI_ABORT_MISSION = 38, S_EVENT_DAYNIGHT = 39,
        S_EVENT_FLIGHT_TIME = 40, S_EVENT_PLAYER_SELF_KILL_OTHER_PLAYER = 41,
        S_EVENT_PLAYER_CRASH_OTHER_PLAYER = 42, S_EVENT_EJECTING_PLAYER_CAPTURED = 43,
        S_EVENT_EMERGENCY_LANDING = 44, S_EVENT_UNIT_CREATE_TASK = 45,
        S_EVENT_UNIT_DELETE_TASK = 46, S_EVENT_SIMULATION_START = 47,
        S_EVENT_WEAPON_REARM = 48, S_EVENT_WEAPON_DROP = 49, S_EVENT_UNIT_TASK_TIMEOUT = 50,
        S_EVENT_UNIT_TASK_STAGE = 51, S_EVENT_MAX = 52,
    },
    VolumeType = { SEGMENT = 0, BOX = 1, SPHERE = 2, PYRAMID = 3 },
    addEventHandler = function(h) _event_handlers[#_event_handlers + 1] = h end,
    removeEventHandler = function() end,
    onEvent = function(evt)
        for _, h in ipairs(_event_handlers) do
            if h and h.onEvent then pcall(h.onEvent, h, evt) end
        end
    end,
    getAirbases = function() return _world_airbases end,
    getPlayer = function() return nil end,
    searchObjects = function() end,
    getMarkPanels = function() return {} end,
}

trigger = {
    smokeColor = { Green = 0, Red = 1, White = 2, Orange = 3, Blue = 4 },
    flareColor = { Green = 0, Red = 1, White = 2, Yellow = 3 },
    action = {
        outText = function(text) _out_texts[#_out_texts + 1] = text end,
        outTextForCoalition = function(side, text) _out_texts[#_out_texts + 1] = text end,
        outTextForGroup = function(gid, text) _out_texts[#_out_texts + 1] = text end,
        outTextForUnit = function(uid, text) _out_texts[#_out_texts + 1] = text end,
        outSound = function() end,
        outSoundForCoalition = function() end,
        outSoundForGroup = function() end,
        smoke = function() end,
        signalFlare = function() end,
        illuminationBomb = function() end,
        explosion = function() end,
        setUnitInternalCargo = function() end,
        setUserFlag = function() end,
        radioTransmission = function() end,
        markToAll = function() end,
        markToCoalition = function() end,
        markToGroup = function() end,
        removeMark = function() end,
    },
    misc = {
        getZone = function(name) return nil end,
        getUserFlag = function(f) return 0 end,
    },
}

local function _menu_path(parent, text)
    local p = {}
    for _, part in ipairs(parent or {}) do p[#p + 1] = part end
    p[#p + 1] = text
    return p
end

missionCommands = {
    addSubMenu = function(text, parent)
        local p = _menu_path(parent, text)
        _menu_submenus["mission:" .. table.concat(p, "/")] = p
        return p
    end,
    addSubMenuForCoalition = function(side, text, parent)
        local p = _menu_path(parent, text)
        _menu_submenus["coalition" .. tostring(side) .. ":" .. table.concat(p, "/")] = p
        return p
    end,
    addSubMenuForGroup = function(gid, text, parent)
        local p = _menu_path(parent, text)
        _menu_submenus["group" .. tostring(gid) .. ":" .. table.concat(p, "/")] = p
        return p
    end,
    addCommand = function(text, parent, fn, arg)
        local p = _menu_path(parent, text)
        local key = "mission:" .. table.concat(p, "/")
        _menu_commands[key] = true
        _menu_callbacks[key] = function() return fn(arg) end
        return p
    end,
    addCommandForCoalition = function(side, text, parent, fn, arg)
        local p = _menu_path(parent, text)
        local key = "coalition" .. tostring(side) .. ":" .. table.concat(p, "/")
        _menu_commands[key] = true
        _menu_callbacks[key] = function() return fn(arg) end
        return p
    end,
    addCommandForGroup = function(gid, text, parent, fn, arg)
        local p = _menu_path(parent, text)
        local key = "group" .. tostring(gid) .. ":" .. table.concat(p, "/")
        _menu_commands[key] = true
        _menu_callbacks[key] = function() return fn(arg) end
        return p
    end,
    removeItem = function() end,
    removeItemForCoalition = function() end,
    removeItemForGroup = function(gid, path)
        if type(path) == "table" then
            local prefix = "group" .. tostring(gid) .. ":" .. table.concat(path, "/")
            for k in pairs(_menu_commands) do
                if k == prefix or k:sub(1, #prefix + 1) == prefix .. "/" then
                    _menu_commands[k] = nil
                    _menu_callbacks[k] = nil
                end
            end
            for k in pairs(_menu_submenus) do
                if k == prefix or k:sub(1, #prefix + 1) == prefix .. "/" then
                    _menu_submenus[k] = nil
                end
            end
        end
    end,
}

-- Helpers to construct DCS-like Group/Unit/StaticObject instances.
function _make_controller()
    return {
        _tasks = {},
        setTask = function(self, t) self._tasks[#self._tasks + 1] = t end,
        pushTask = function(self, t) self._tasks[#self._tasks + 1] = t end,
        popTask = function() end,
        hasTask = function() return false end,
        resetTask = function() end,
        setOption = function() end,
        setCommand = function() end,
        setOnOff = function() end,
        getDetectedTargets = function() return {} end,
        knowTarget = function() end,
    }
end

function _register_dcs_unit(uData, grpObj, countryId, side, groupCat)
    _next_object_id = _next_object_id + 1
    local objId = uData.unitId or _next_object_id
    local x = uData.x or 0
    local z = uData.y or uData.z or 0
    local alt = uData.alt or 0
    local inAir = (groupCat == Group.Category.AIRPLANE or (groupCat == Group.Category.HELICOPTER and alt > 5))
    local ctrl = _make_controller()
    local unitObj = {
        id_ = objId,
        _name = uData.name,
        _type = uData.type or "Soldier M4",
        _side = side,
        _country = countryId,
        _group = grpObj,
        _cat = groupCat,
        _alive = true,
        _inAir = uData._inAir ~= nil and uData._inAir or inAir,
        _playerName = uData._playerName,
        _point = { x = x, y = alt, z = z },
        _vel = { x = 0, y = 0, z = 0 },
        _ctrl = ctrl,
        _desc = {
            category = groupCat,
            attributes = (groupCat == Group.Category.GROUND) and { ["Ground Units"] = true, ["Infantry"] = true } or { ["Planes"] = true },
            displayName = uData.type or "Unit",
            life = 10,
            speedMax = (groupCat == Group.Category.GROUND) and 5 or 100,
            fuelMassMax = 1000,
        },
        isExist = function(self) return self._alive end,
        isActive = function(self) return self._alive end,
        getName = function(self) return self._name end,
        getID = function(self) return self.id_ end,
        getTypeName = function(self) return self._type end,
        getCoalition = function(self) return self._side end,
        getCountry = function(self) return self._country end,
        getGroup = function(self) return self._group end,
        getCategory = function(self) return Object.Category.UNIT, self._cat end,
        getCategoryEx = function(self) return self._cat end,
        getPoint = function(self) return { x = self._point.x, y = self._point.y, z = self._point.z } end,
        getPosition = function(self)
            return {
                p = { x = self._point.x, y = self._point.y, z = self._point.z },
                x = { x = 1, y = 0, z = 0 },
                y = { x = 0, y = 1, z = 0 },
                z = { x = 0, y = 0, z = 1 },
            }
        end,
        getVelocity = function(self) return { x = self._vel.x, y = self._vel.y, z = self._vel.z } end,
        inAir = function(self) return self._inAir end,
        getLife = function(self) return self._alive and 10 or 0 end,
        getLife0 = function(self) return 10 end,
        getFuel = function(self) return 0.9 end,
        getPlayerName = function(self) return self._playerName end,
        getCallsign = function(self) return self._name end,
        getNumber = function(self) return uData._number or 1 end,
        getDesc = function(self) return self._desc end,
        hasAttribute = function(self, attr) return self._desc.attributes[attr] == true end,
        getController = function(self) return self._ctrl end,
        getAmmo = function() return {} end,
        getSensors = function() return {} end,
        getRadar = function() return false, nil end,
        destroy = function(self) self._alive = false end,
    }
    _dcs_units[unitObj._name] = unitObj
    if mist and mist.DBs and mist.DBs.unitsById then
        mist.DBs.unitsById[tonumber(unitObj.id_)] = {
            unitId = unitObj.id_,
            unitName = unitObj._name,
            groupId = grpObj.id_,
            groupName = grpObj._name,
        }
    end
    if unitObj._playerName then
        table.insert(_dcs_players[side], unitObj)
    end
    return unitObj
end

function _register_dcs_group(gData, countryId, groupCat, sideOverride)
    _next_object_id = _next_object_id + 1
    local gid = gData.groupId or _next_object_id
    local side = sideOverride or ((countryId == country.id.RUSSIA or countryId == country.id.CJTF_RED) and coalition.side.RED or coalition.side.BLUE)
    local cat = groupCat
    if cat == nil then cat = Group.Category.GROUND end
    local ctrl = _make_controller()
    local grpObj = {
        id_ = gid,
        _name = gData.name,
        _side = side,
        _country = countryId or country.id.USA,
        _cat = cat,
        _alive = true,
        _units = {},
        _ctrl = ctrl,
        isExist = function(self) return self._alive end,
        getName = function(self) return self._name end,
        getID = function(self) return self.id_ end,
        getCoalition = function(self) return self._side end,
        getCategory = function(self) return self._cat end,
        getSize = function(self)
            local n = 0
            for _, u in ipairs(self._units) do if u._alive then n = n + 1 end end
            return n
        end,
        getInitialSize = function(self) return #self._units end,
        getUnits = function(self)
            local out = {}
            for _, u in ipairs(self._units) do if u._alive then out[#out + 1] = u end end
            return out
        end,
        getUnit = function(self, idx)
            local alive = self:getUnits()
            return alive[idx]
        end,
        getController = function(self) return self._ctrl end,
        destroy = function(self)
            self._alive = false
            for _, u in ipairs(self._units) do u._alive = false end
        end,
    }
    for i, uData in ipairs(gData.units or {}) do
        uData._number = i
        local u = _register_dcs_unit(uData, grpObj, grpObj._country, side, cat)
        grpObj._units[#grpObj._units + 1] = u
    end
    _dcs_groups[grpObj._name] = grpObj
    return grpObj
end

function _register_dcs_static(sData, countryId, sideOverride)
    _next_object_id = _next_object_id + 1
    local side = sideOverride or ((countryId == country.id.RUSSIA or countryId == country.id.CJTF_RED) and coalition.side.RED or coalition.side.BLUE)
    local x = sData.x or 0
    local z = sData.y or sData.z or 0
    local obj = {
        id_ = sData.unitId or _next_object_id,
        _name = sData.name,
        _side = side,
        _alive = true,
        _point = { x = x, y = 0, z = z },
        _mass = sData.mass or 500,
        isExist = function(self) return self._alive end,
        getName = function(self) return self._name end,
        getCoalition = function(self) return self._side end,
        getPoint = function(self) return { x = self._point.x, y = self._point.y, z = self._point.z } end,
        getPosition = function(self)
            return {
                p = { x = self._point.x, y = self._point.y, z = self._point.z },
                x = { x = 1, y = 0, z = 0 }, y = { x = 0, y = 1, z = 0 }, z = { x = 0, y = 0, z = 1 },
            }
        end,
        getCargoWeight = function(self) return self._mass end,
        getLife = function(self) return self._alive and 10 or 0 end,
        inAir = function() return false end,
        destroy = function(self) self._alive = false end,
    }
    _dcs_statics[obj._name] = obj
    return obj
end

-- Minimal MIST runtime required by CTLD.lua (vec, utils, dynAdd, getHeading, DBs).
_delay_moose_index_on_dynadd = false
mist = {
    DBs = {
        unitsById = {},
        unitsByName = {},
        groupsById = {},
        groupsByName = {},
    },
    vec = {
        mag = function(v)
            return math.sqrt((v.x or 0)^2 + (v.y or 0)^2 + (v.z or 0)^2)
        end,
    },
    ground = {
        buildWP = function(pt, form, speed)
            return { x = pt.x, y = pt.z or pt.y or 0, action = form or "Off Road", speed = speed or 10 }
        end,
    },
    goRoute = function() end,
    utils = {
        round = function(num, idp)
            local mult = 10^(idp or 0)
            return math.floor(num * mult + 0.5) / mult
        end,
        deepCopy = function(t)
            if type(t) ~= "table" then return t end
            local copy = {}
            for k, v in pairs(t) do copy[k] = mist.utils.deepCopy(v) end
            return copy
        end,
        tableShow = function(t) return tostring(t) end,
    },
    getHeading = function(unit) return 0 end,
    dynAdd = function(groupData)
        local countryId = groupData.country
        if type(countryId) == "string" then
            countryId = country.id[string.upper(countryId)] or country.id.USA
        end
        local cat = Group.Category.GROUND
        if groupData.category == "HELICOPTER" or groupData.category == Group.Category.HELICOPTER then
            cat = Group.Category.HELICOPTER
        elseif groupData.category == "AIRPLANE" or groupData.category == Group.Category.AIRPLANE then
            cat = Group.Category.AIRPLANE
        end
        local side = (countryId == country.id.RUSSIA or countryId == country.id.CJTF_RED)
            and coalition.side.RED or coalition.side.BLUE
        local grp = _register_dcs_group(groupData, countryId, cat, side)
        if not _delay_moose_index_on_dynadd and _DATABASE and _DATABASE.AddGroup then
            _DATABASE:AddGroup(grp:getName())
            for _, u in ipairs(grp:getUnits()) do
                if _DATABASE.AddUnit then _DATABASE:AddUnit(u:getName()) end
            end
        end
        return groupData
    end,
    dynAddStatic = function(staticData)
        local countryId = staticData.country
        if type(countryId) == "string" then
            countryId = country.id[string.upper(countryId)] or country.id.USA
        end
        _register_dcs_static(staticData, countryId)
        return staticData
    end,
}
"""


def _boot_full_env(
    *,
    moose_autolase_enabled: bool = True,
    load_moose_autolase_script: bool = True,
    frontlines_lua: str = """{
        ["Frontline North"] = { a = { x = 10000, y = 0 }, b = { x = 10000, y = 20000 } },
        ["Frontline South"] = { a = { x = 50000, y = 0 }, b = { x = 50000, y = 20000 } },
    }""",
    jtacs_lua: str = "{}",
    extra_setup_lua: str = "",
) -> LuaRuntime:
    """Load real Moose.lua + CTLD.lua + ctld-config.lua (+ optionally Plugin_Autolase_JTAC.lua)."""
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(_DCS_HARNESS_LUA)

    # Pre-populate mission with BLUE/RED transport helicopters and active BLUE/RED player clients
    lua.execute(f"""
        -- Active BLUE transport heli + player pilot inside the AO (x=10500, z=5000)
        _blue_heli_grp = _register_dcs_group({{
            name = "Blue Transport 1",
            groupId = 101,
            units = {{{{
                name = "Blue Pilot 1",
                type = "UH-1H",
                x = 10500,
                y = 5000,
                alt = 0,
                _inAir = false,
                _playerName = "BluePlayer1",
            }}}},
        }}, country.id.USA, Group.Category.HELICOPTER, coalition.side.BLUE)
        _blue_heli = _blue_heli_grp:getUnit(1)

        -- Active RED transport heli + player pilot inside the AO (x=11000, z=5000)
        _red_heli_grp = _register_dcs_group({{
            name = "Red Transport 1",
            groupId = 201,
            units = {{{{
                name = "Red Pilot 1",
                type = "Mi-8MT",
                x = 11000,
                y = 5000,
                alt = 0,
                _inAir = false,
                _playerName = "RedPlayer1",
            }}}},
        }}, country.id.RUSSIA, Group.Category.HELICOPTER, coalition.side.RED)
        _red_heli = _red_heli_grp:getUnit(1)

        -- Register mission editor templates so Moose _DATABASE populates clients on load
        env.mission.coalition.blue.country = {{
            {{
                id = country.id.USA,
                name = "USA",
                helicopter = {{
                    group = {{
                        {{
                            name = "Blue Transport 1",
                            groupId = 101,
                            units = {{{{ name = "Blue Pilot 1", unitId = _blue_heli:getID(), type = "UH-1H", skill = "Client", x = 10500, y = 5000, alt = 0 }}}},
                        }},
                    }},
                }},
            }},
        }}
        env.mission.coalition.red.country = {{
            {{
                id = country.id.RUSSIA,
                name = "Russia",
                helicopter = {{
                    group = {{
                        {{
                            name = "Red Transport 1",
                            groupId = 201,
                            units = {{{{ name = "Red Pilot 1", unitId = _red_heli:getID(), type = "Mi-8MT", skill = "Client", x = 11000, y = 5000, alt = 0 }}}},
                        }},
                    }},
                }},
            }},
        }}

        {extra_setup_lua}
        """)

    # 1. Load REAL Moose.lua
    lua.execute(_MOOSE_SRC)

    # Ensure player clients are registered as active in _DATABASE.CLIENTS
    lua.execute("""
        for _, cname in ipairs({ "Blue Pilot 1", "Red Pilot 1" }) do
            local c = _DATABASE:FindClient(cname) or _DATABASE:AddClient(cname)
            if c then
                c.ClientAlive2 = true
                c:AddPlayer(cname)
            end
        end
        """)

    # 2. Load REAL CTLD.lua
    lua.execute(_CTLD_SRC)

    # Spy on ctld.JTACAutoLase so we can count/inspect calls while still verifying gating
    lua.execute("""
        _ctld_autolase_calls = {}
        _orig_ctld_JTACAutoLase = ctld.JTACAutoLase
        function ctld.JTACAutoLase(_jtacGroupName, _laserCode, _smoke, _lock, _colour, _radio)
            _ctld_autolase_calls[#_ctld_autolase_calls + 1] = {
                groupName = _jtacGroupName,
                laserCode = _laserCode,
                smoke = _smoke,
            }
        end
        """)

    # 3. Populate dcsRetribution and execute REAL ctld-config.lua
    lua.execute(f"""
        dcsRetribution = {{
            enabledPlugins = {{
                ctld = true,
                MooseAutolase = {"true" if moose_autolase_enabled else "false"},
            }},
            Carriers = {{}},
            Logistics = {{
                transports = {{
                    {{ aircraft_type = "UH-1H", cabin_size = 24, crates = "true", troops = "true" }},
                    {{ aircraft_type = "Mi-8MT", cabin_size = 24, crates = "true", troops = "true" }},
                }},
                spawnable_crates = {{
                    {{ weight = 500, unit = "Hummer" }},
                    {{ weight = 510, unit = "M-1 Abrams" }},
                    {{ weight = 520, unit = "SKP-11" }},
                }},
                flights = {{
                    {{ pilot_names = {{ "Blue Pilot 1" }}, preload = "false", side = 2 }},
                    {{ pilot_names = {{ "Red Pilot 1" }}, preload = "false", side = 1 }},
                }},
                crates = {{}},
            }},
            JTACs = {{}},
            plugins = {{
                ctld = {{
                    debug = false,
                    slingload = false,
                    smoke = false,
                    tailorctld = true,
                    logisticunit = false,
                    autolase = true,
                    jtacsmoke = true,
                    fc3LaserCode = false,
                    airliftcrates = false,
                }},
                MooseAutolase = {{
                    DangerCloseNM = 1,
                    AutolaseSmokeDurationSec = 180,
                    MooseAutolaseDebug = true,
                    UseConvoyChaosSFX = false,
                    JtacSmoke = true,
                    JtacRadiusNM = 50,
                    DefaultCorridorM = 8000,
                    ArtilleryCorridorM = 18000,
                    UnitClasses = {{ ["T-72B"] = "Tank", ["SA-11 Buk LN 9A310M1"] = "TELAR" }},
                    Frontlines = {frontlines_lua},
                    JTACs = {jtacs_lua},
                }},
            }},
        }}
        """)
    lua.execute(_CTLD_CONFIG_SRC)

    # 4. Load REAL Plugin_Autolase_JTAC.lua synchronously at t=0 BEFORE
    #    ctld.initialize() (t+2s) and addF10MenuOptions (t+7s), matching real
    #    DCS MISSION START trigger execution order.
    if load_moose_autolase_script:
        lua.execute(_MOOSE_AUTOLASE_SRC)
        assert lua.eval("#ctld.callbacks") >= 1

    # Advance past ctld.initialize() (t+2s) and addF10MenuOptions (t+7s)
    lua.execute("_advance_time(110.0)")

    # Verify ctld.initialize() preserved callbacks registered at t=0
    if load_moose_autolase_script:
        assert lua.eval("ctld.alreadyInitialized") is True
        assert lua.eval("#ctld.callbacks") >= 1

    return lua


def test_troop_drop_with_jtac_hands_off_to_mooseautolase_all_24_units() -> None:
    """(a) Dropping Retribution Troops (24) with jtac=1 makes 0 ctld.JTACAutoLase
    calls, registers the ground group in MooseAutolase with no FLIGHTGROUP error,
    applies a non-1688/non-8 laser code to all 24 soldiers, builds the F10 pilot
    menu immediately for active BLUE clients (and not RED), and updates all 24
    soldiers when the pilot clicks Change laser code in F10."""
    lua = _boot_full_env(moose_autolase_enabled=True, load_moose_autolase_script=True)

    # Config flags set by ctld-config.lua
    assert lua.eval("ctld.JTAC_dropEnabled") is False
    assert lua.eval("ctld.JTAC_jtacStatusF10") is False
    assert lua.eval("ctld.JTAC_handoffToMoose") is True
    assert lua.eval("_G.__MooseAutolaseCtldHooked") is True

    # Track FLIGHTGROUP:New calls so we prove ground JTACs never touch FLIGHTGROUP
    lua.execute("""
        _flightgroup_new_calls = {}
        local _orig_fg_new = FLIGHTGROUP.New
        function FLIGHTGROUP:New(grp)
            _flightgroup_new_calls[#_flightgroup_new_calls + 1] = grp and grp:GetName() or "?"
            return _orig_fg_new(self, grp)
        end

        -- Load Retribution Troops (24) (index 6 in ctld.loadableGroups, has jtac=1)
        local squad24 = ctld.loadableGroups[6]
        assert(squad24.jtac == 1, "expected Retribution Troops (24) to have jtac = 1")
        local details = ctld.generateTroopTypes(coalition.side.BLUE, squad24, country.id.USA)
        ctld.inTransitTroops["Blue Pilot 1"] = { troops = details }

        -- Perform the real CTLD troop drop
        ctld.deployTroops(_blue_heli, true)
        """)

    # 0 ctld.JTACAutoLase calls and 0 FLIGHTGROUP:New calls and 0 env errors
    assert lua.eval("#_ctld_autolase_calls") == 0
    assert lua.eval("#_flightgroup_new_calls") == 0
    assert lua.eval("#_env_errors") == 0, list(lua.globals()._env_errors.values())

    # Registered in MooseAutolase with nearest frontline ("Frontline North" at x=10000)
    dropped_name = lua.eval("ctld.droppedTroopsBLUE[1]")
    assert dropped_name and "JTAC" in dropped_name
    assert lua.eval(f"_G.__MooseAutolaseRegisteredGroups[{dropped_name!r}] ~= nil")
    assert (
        lua.eval(
            f"_G.__MooseAutolaseRegisteredGroups[{dropped_name!r}]._frontlineRegion"
        )
        == "Frontline North"
    )
    assert lua.eval(
        f"_G.__MooseAutolaseRegisteredGroups[{dropped_name!r}]._currentOrbitAuftrag == nil"
    )

    # Verify non-1688, non-8 laser code AND SMOKECOLOR.Red applied across ALL 24 units
    code = lua.eval(f"""
        (function()
            local inst = _G.__MooseAutolaseRegisteredGroups[{dropped_name!r}]
            local g = GROUP:FindByName({dropped_name!r})
            local units = g:GetUnits()
            assert(#units == 24, "expected 24 units, got " .. tostring(#units))
            local firstCode = inst:GetLaserCode(units[1]:GetName())
            assert(firstCode ~= 1688, "code must not be 1688")
            assert(not tostring(firstCode):find("8", 1, true), "code must not contain digit 8: " .. tostring(firstCode))
            for i, u in ipairs(units) do
                local uname = u:GetName()
                assert(inst.RecceLaserCode[uname] == firstCode, "unit " .. i .. " missing laser code")
                assert(inst.RecceSmokeColor[uname] == SMOKECOLOR.Red, "unit " .. i .. " missing smoke color")
            end
            return firstCode
        end)()
        """)
    assert isinstance(code, int)
    assert code != 1688 and "8" not in str(code)

    # F10 pilot menu immediately populated for BLUE pilot (groupId 101), NOT RED (groupId 201)
    blue_submenus = [
        k for k in lua.globals()._menu_submenus.keys() if k.startswith("group101:")
    ]
    red_submenus = [
        k for k in lua.globals()._menu_submenus.keys() if k.startswith("group201:")
    ]
    assert any("JTAC - CTLD JTAC 1" in k for k in blue_submenus), blue_submenus
    assert not any("JTAC - CTLD JTAC 1" in k for k in red_submenus), red_submenus

    # Change laser code via F10 menu updates ALL 24 units (even if unit #1 is killed)
    lua.execute(f"""
        local inst = _G.__MooseAutolaseRegisteredGroups[{dropped_name!r}]
        inst:SetLaserCodes({{ {code}, 1677 }})
        -- Kill soldier #1 to verify SetPilotMenu still finds a live unit in the squad
        local dcsG = Group.getByName({dropped_name!r})
        dcsG._units[1]:destroy()
        inst:SetPilotMenu()
        local clicked = false
        for k, cb in pairs(_menu_callbacks) do
            if k:find("^group101:JTAC %- CTLD JTAC 1/Change laser code for .+/1677$") then
                cb()
                clicked = true
                break
            end
        end
        assert(clicked, "expected F10 Change laser code -> 1677 menu command")
        local g = GROUP:FindByName({dropped_name!r})
        for _, u in ipairs(g:GetUnits()) do
            assert(inst:GetLaserCode(u:GetName()) == 1677,
                "expected all alive squad units updated to 1677, got " .. tostring(inst:GetLaserCode(u:GetName())))
        end

        -- Ground JTAC callbacks with nil uhf/vhf and nil fg must not error
        local tgtCoord = g:GetCoordinate()
        inst:OnAfterLasing("Monitor", "Lasing", "Monitor", {{
            lasercode = 1677,
            coordinate = tgtCoord,
            unittype = "T-72B",
            reccename = g:GetUnit(1):GetName(),
        }})
        inst:OnAfterTargetLost("Monitor", "TargetLost", "Monitor", "EnemyTank1", g:GetUnit(1):GetName())
        inst:OnAfterTargetDestroyed("Monitor", "TargetDestroyed", "Monitor", "EnemyTank1", g:GetUnit(1):GetName())
        """)
    assert lua.eval("#_env_errors") == 0, list(lua.globals()._env_errors.values())

    # Non-JTAC troop drop (Retribution Troops (4), index 2) must NOT register in MooseAutolase
    lua.execute("""
        local squad4 = ctld.loadableGroups[2]
        assert(not squad4.jtac, "expected Retribution Troops (4) to have no jtac")
        local details4 = ctld.generateTroopTypes(coalition.side.BLUE, squad4, country.id.USA)
        ctld.inTransitTroops["Blue Pilot 1"] = { troops = details4 }
        ctld.deployTroops(_blue_heli, true)
        """)
    non_jtac_name = lua.eval("ctld.droppedTroopsBLUE[2]")
    assert non_jtac_name
    assert lua.eval(f"_G.__MooseAutolaseRegisteredGroups[{non_jtac_name!r}] == nil")
    assert lua.eval("#_ctld_autolase_calls") == 0


def test_red_troop_drop_and_delayed_moose_index_timer_fallback() -> None:
    """Verify RED coalition dynamic detection + 0.2s TIMER fallback when MOOSE
    GROUP:FindByName hasn't indexed mist.dynAdd yet, plus deduplication."""
    lua = _boot_full_env(moose_autolase_enabled=True, load_moose_autolase_script=True)

    lua.execute("""
        -- Simulate mist.dynAdd creating the DCS group before MOOSE indexes it,
        -- and stub _DATABASE:_RegisterDynamicGroup to fail on tick 0 so the 0.2s TIMER runs.
        _delay_moose_index_on_dynadd = true
        local orig_reg = _DATABASE._RegisterDynamicGroup
        local block_first = true
        function _DATABASE:_RegisterDynamicGroup(gname)
            if block_first then
                block_first = false
                return nil
            end
            return orig_reg(self, gname)
        end

        local squad24 = ctld.loadableGroups[6]
        local details = ctld.generateTroopTypes(coalition.side.RED, squad24, country.id.RUSSIA)
        ctld.inTransitTroops["Red Pilot 1"] = { troops = details }
        ctld.deployTroops(_red_heli, true)
        """)
    red_dropped = lua.eval("ctld.droppedTroopsRED[1]")
    assert red_dropped
    assert lua.eval("#_ctld_autolase_calls") == 0
    # Not yet registered at t=110.0; pending timer queued
    assert lua.eval(f"_G.__MooseAutolaseRegisteredGroups[{red_dropped!r}] == nil")
    assert lua.eval(f"_G.__MooseAutolasePendingGroups[{red_dropped!r}] == true")

    # Duplicate callback before timer fires must NOT double-schedule or increment counter
    counter_before = lua.eval("_G.__MooseAutolaseCtldCounter")
    lua.execute(f"""
        ctld.processCallback({{
            unit = _red_heli,
            unloaded = Group.getByName({red_dropped!r}),
            jtac = true,
            action = "dropped_troops",
        }})
        """)
    assert lua.eval("_G.__MooseAutolaseCtldCounter") == counter_before

    # Advance 0.3s -> 0.2s TIMER fires, indexes group, registers with RED coalition
    lua.execute("_advance_time(110.3)")
    assert lua.eval(f"_G.__MooseAutolaseRegisteredGroups[{red_dropped!r}] ~= nil")
    assert lua.eval(
        f"_G.__MooseAutolaseRegisteredGroups[{red_dropped!r}].coalition"
    ) == lua.eval("coalition.side.RED")
    red_submenus = [
        k for k in lua.globals()._menu_submenus.keys() if k.startswith("group201:")
    ]
    assert any("JTAC - CTLD JTAC 1" in k for k in red_submenus), red_submenus
    assert lua.eval("#_env_errors") == 0, list(lua.globals()._env_errors.values())
    env_logs = list(lua.globals()._env_logs.values())
    assert not any("Cannot get Vec3 of group" in m for m in env_logs), env_logs


def test_crate_unpack_jtac_vehicle_hands_off_to_mooseautolase() -> None:
    """(b) With MooseAutolase enabled, Hummer crate stays available in CTLD F10
    menu via ctld.JTAC_handoffToMoose; unpacking Hummer makes 0 ctld.JTACAutoLase
    calls and registers the Hummer group in MooseAutolase with immediate F10 menu.
    Also verifies nil frontline fallback when MooseAutolaseFrontlines is empty."""
    lua = _boot_full_env(
        moose_autolase_enabled=True,
        load_moose_autolase_script=True,
        frontlines_lua="{}",
    )

    # Hummer crate MUST appear in CTLD F10 spawnable crates menu even though JTAC_dropEnabled=false
    blue_commands = [
        k for k in lua.globals()._menu_commands.keys() if k.startswith("group101:")
    ]
    assert any("Retribution Crates/Hummer" in k for k in blue_commands), blue_commands
    assert not any("JTAC Status" in k for k in blue_commands), blue_commands

    # Spawn a Hummer crate near _blue_heli and unpack it via real ctld.unpackCrates
    lua.execute("""
        _flightgroup_new_calls = {}
        local _orig_fg_new = FLIGHTGROUP.New
        function FLIGHTGROUP:New(grp)
            _flightgroup_new_calls[#_flightgroup_new_calls + 1] = grp and grp:GetName() or "?"
            return _orig_fg_new(self, grp)
        end

        local crateStatic = _register_dcs_static({
            name = "Hummer Crate #1",
            x = 10520,
            y = 5000,
            mass = 500,
        }, country.id.USA, coalition.side.BLUE)
        ctld.spawnedCratesBLUE["Hummer Crate #1"] = {
            desc = "Hummer",
            unit = "Hummer",
            weight = 500,
        }

        ctld.unpackCrates({ "Blue Pilot 1" })
        """)

    assert lua.eval("#_ctld_autolase_calls") == 0
    assert lua.eval("#_flightgroup_new_calls") == 0
    assert lua.eval("#_env_errors") == 0, list(lua.globals()._env_errors.values())

    # Find the unpacked Hummer group name
    hummer_name = lua.eval("""
        (function()
            for name in pairs(_G.__MooseAutolaseRegisteredGroups) do
                if name:find("Hummer", 1, true) then return name end
            end
            return nil
        end)()
        """)
    assert hummer_name is not None
    # Frontlines was empty -> _frontlineSegment is nil (stock threat-priority fallback)
    assert lua.eval(
        f"_G.__MooseAutolaseRegisteredGroups[{hummer_name!r}]._frontlineSegment == nil"
    )
    code = lua.eval(f"""
        (function()
            local inst = _G.__MooseAutolaseRegisteredGroups[{hummer_name!r}]
            local g = GROUP:FindByName({hummer_name!r})
            return inst:GetLaserCode(g:GetUnit(1):GetName())
        end)()
        """)
    assert isinstance(code, int) and code != 1688 and "8" not in str(code)

    blue_submenus = [
        k for k in lua.globals()._menu_submenus.keys() if k.startswith("group101:")
    ]
    assert any("JTAC - CTLD JTAC 1" in k for k in blue_submenus), blue_submenus

    # Non-JTAC crate unpack ("M-1 Abrams") must NOT register in MooseAutolase
    lua.execute("""
        _register_dcs_static({
            name = "Abrams Crate #2",
            x = 10530,
            y = 5000,
            mass = 510,
        }, country.id.USA, coalition.side.BLUE)
        ctld.spawnedCratesBLUE["Abrams Crate #2"] = {
            desc = "M-1 Abrams",
            unit = "M-1 Abrams",
            weight = 510,
        }
        ctld.unpackCrates({ "Blue Pilot 1" })
        """)
    registered_names = list(lua.globals()._G["__MooseAutolaseRegisteredGroups"].keys())
    assert registered_names == [hummer_name], registered_names


def test_airborne_drone_replace_orbit_adds_before_cancel_zero_rtb_zero_failed() -> None:
    """(c) Airborne drone _ReplaceOrbitAt calls fg:AddMission(newOrbit) BEFORE
    oldOrbit:AddConditionSuccess / oldOrbit:Cancel against real MOOSE OPSGROUP
    and AUFTRAG, keeping CountRemainingMissison >= 1 with 0 RTB and 0 FAILED."""
    drone_setup = """
        _drone_grp = _register_dcs_group({
            name = "JTAC Alpha",
            groupId = 301,
            units = {{
                name = "JTAC Alpha-1",
                type = "MQ-9 Reaper",
                x = 10000,
                y = 5000,
                alt = 4572,
                _inAir = true,
            }},
        }, country.id.USA, Group.Category.AIRPLANE, coalition.side.BLUE)
        table.insert(env.mission.coalition.blue.country[1], {})
        env.mission.coalition.blue.country[1].plane = {
            group = {
                {
                    name = "JTAC Alpha",
                    groupId = 301,
                    units = {{ name = "JTAC Alpha-1", unitId = _drone_grp:getUnit(1):getID(), type = "MQ-9 Reaper", skill = "High", x = 10000, y = 5000, alt = 4572, callsign = { [1] = 1, [2] = 1, [3] = 1, name = "Enfield11" } }},
                    frequency = 251,
                    modulation = 0,
                    communication = true,
                    route = { points = { { x = 10000, y = 5000, alt = 4572, speed = 60, action = "Turning Point", type = "Turning Point" } } },
                },
            },
        }
    """
    jtacs_lua = """{
        {
            frontline = "Frontline North",
            callsign = "Axeman 1",
            groupName = "JTAC Alpha",
            laserCode = 1687,
            uhf = 251,
            vhf = 124,
            orbitAlt = 15000,
            maxLasing = 1,
        },
    }"""
    lua = _boot_full_env(
        moose_autolase_enabled=True,
        load_moose_autolase_script=False,
        jtacs_lua=jtacs_lua,
        extra_setup_lua=drone_setup,
    )

    # Instrument REAL MOOSE FLIGHTGROUP/OPSGROUP/AUFTRAG methods BEFORE loading Plugin_Autolase_JTAC.lua
    lua.execute("""
        _call_log = {}
        _rtb_count = 0
        _failed_count = 0
        _success_count = 0
        _min_remaining_on_cancel = 999
        _created_fg = nil

        local orig_fg_new = FLIGHTGROUP.New
        function FLIGHTGROUP:New(grp)
            local fg = orig_fg_new(self, grp)
            _created_fg = fg
            local orig_add = fg.AddMission
            function fg:AddMission(m)
                _call_log[#_call_log + 1] = "AddMission:" .. tostring(m.auftragsnummer)
                return orig_add(self, m)
            end
            local orig_rtb = fg.RTB
            function fg:RTB(...)
                _rtb_count = _rtb_count + 1
                _call_log[#_call_log + 1] = "RTB"
                return orig_rtb(self, ...)
            end
            return fg
        end

        local orig_orbit = AUFTRAG.NewORBIT_CIRCLE
        function AUFTRAG:NewORBIT_CIRCLE(...)
            local auf = orig_orbit(self, ...)
            local orig_add_succ = auf.AddConditionSuccess
            function auf:AddConditionSuccess(...)
                _call_log[#_call_log + 1] = "AddConditionSuccess:" .. tostring(self.auftragsnummer)
                return orig_add_succ(self, ...)
            end
            local orig_cancel = auf.Cancel
            function auf:Cancel(...)
                _call_log[#_call_log + 1] = "Cancel:" .. tostring(self.auftragsnummer)
                if _created_fg then
                    local rem = _created_fg:CountRemainingMissison()
                    if rem < _min_remaining_on_cancel then
                        _min_remaining_on_cancel = rem
                    end
                end
                return orig_cancel(self, ...)
            end
            local orig_failed = auf.Failed
            function auf:Failed(...)
                _failed_count = _failed_count + 1
                _call_log[#_call_log + 1] = "AUFTRAG:FAILED:" .. tostring(self.auftragsnummer)
                if orig_failed then return orig_failed(self, ...) end
            end
            local orig_success = auf.Success
            function auf:Success(...)
                _success_count = _success_count + 1
                _call_log[#_call_log + 1] = "AUFTRAG:SUCCESS:" .. tostring(self.auftragsnummer)
                if orig_success then return orig_success(self, ...) end
            end
            return auf
        end
        """)

    lua.execute(_MOOSE_AUTOLASE_SRC)

    # Trigger _ReplaceOrbitAt to a distant target coord (x=15000, z=5000, alt=16000)
    lua.execute("""
        local inst = _G.__MooseAutolaseRegisteredGroups["JTAC Alpha"]
        assert(inst ~= nil, "JTAC Alpha should be registered")
        local oldOrbit = inst._currentOrbitAuftrag
        assert(oldOrbit ~= nil, "expected initial orbit AUFTRAG")
        _old_id = oldOrbit.auftragsnummer

        -- Clear initial AddMission log entry before testing replacement order
        _call_log = {}

        local tgtCoord = COORDINATE:NewFromVec3({ x = 15000, y = 0, z = 5000 })
        inst:_ReplaceOrbitAt(tgtCoord, inst._altTgtFt, "new lase")
        _new_id = inst._currentOrbitAuftrag.auftragsnummer

        -- Advance timers so OPSGROUP:_CheckGroupDone and AUFTRAG:Evaluate both execute
        _advance_time(115.0)
        -- Also evaluate oldOrbit explicitly in case AUFTRAG FSM deferred evaluation
        if _success_count == 0 and _failed_count == 0 then
            oldOrbit:Evaluate()
        end
        """)

    call_log: list[str] = list(lua.globals()._call_log.values())
    old_id = lua.globals()._old_id
    new_id = lua.globals()._new_id
    assert new_id != old_id

    add_idx = call_log.index(f"AddMission:{new_id}")
    cond_idx = call_log.index(f"AddConditionSuccess:{old_id}")
    cancel_idx = call_log.index(f"Cancel:{old_id}")
    assert add_idx < cond_idx < cancel_idx, call_log

    # CountRemainingMissison had at least 2 (old + new) right before oldOrbit:Cancel(), never 0
    assert lua.eval("_min_remaining_on_cancel") >= 2
    assert lua.eval("_rtb_count") == 0, call_log
    assert lua.eval("_failed_count") == 0, call_log
    assert lua.eval("_success_count") >= 1, call_log


def test_ctld_standalone_behavior_unchanged_when_mooseautolase_disabled() -> None:
    """(d) When MooseAutolase is disabled, CTLD keeps JTAC_dropEnabled=true,
    JTAC_jtacStatusF10=true, JTAC_handoffToMoose=false, shows JTAC crates in F10,
    and invokes ctld.JTACAutoLase on both troop drops (jtac=1) and Hummer unpack."""
    lua = _boot_full_env(
        moose_autolase_enabled=False,
        load_moose_autolase_script=False,
    )

    assert lua.eval("ctld.JTAC_dropEnabled") is True
    assert lua.eval("ctld.JTAC_jtacStatusF10") is True
    assert lua.eval("ctld.JTAC_handoffToMoose") is False

    # Hummer crate AND JTAC Status menu appear in CTLD F10 menus
    blue_commands = [
        k for k in lua.globals()._menu_commands.keys() if k.startswith("group101:")
    ]
    assert any("Retribution Crates/Hummer" in k for k in blue_commands), blue_commands

    # 1. Troop drop with jtac=1 triggers ctld.JTACAutoLase
    lua.execute("""
        local squad24 = ctld.loadableGroups[6]
        local details = ctld.generateTroopTypes(coalition.side.BLUE, squad24, country.id.USA)
        ctld.inTransitTroops["Blue Pilot 1"] = { troops = details }
        ctld.deployTroops(_blue_heli, true)
        """)
    assert lua.eval("#_ctld_autolase_calls") == 1
    assert lua.eval("_ctld_autolase_calls[1].groupName") == lua.eval(
        "ctld.droppedTroopsBLUE[1]"
    )
    assert isinstance(lua.eval("_ctld_autolase_calls[1].laserCode"), int)

    # 2. Crate unpack of Hummer triggers ctld.JTACAutoLase
    lua.execute("""
        _register_dcs_static({
            name = "Hummer Crate #1",
            x = 10520,
            y = 5000,
            mass = 500,
        }, country.id.USA, coalition.side.BLUE)
        ctld.spawnedCratesBLUE["Hummer Crate #1"] = {
            desc = "Hummer",
            unit = "Hummer",
            weight = 500,
        }
        ctld.unpackCrates({ "Blue Pilot 1" })
        """)
    assert lua.eval("#_ctld_autolase_calls") == 2
    assert "Hummer" in str(lua.eval("_ctld_autolase_calls[2].groupName"))
    assert lua.eval("#_env_errors") == 0, list(lua.globals()._env_errors.values())


def test_ctld_handoff_skips_digit_8_codes_and_falls_back_when_pool_empty() -> None:
    """Laser code cycling skips any code containing digit 8 (e.g. 1688) and falls
    back to valid non-8/9/0 codes starting from 1511+idx when the CTLD pool is empty."""
    lua = _boot_full_env(moose_autolase_enabled=True, load_moose_autolase_script=True)

    # First drop: pool has 1688 followed by 1533 -> must skip 1688 and pick 1533
    lua.execute("""
        ctld.jtacGeneratedLaserCodes = { 1688, 1533 }
        local squad24 = ctld.loadableGroups[6]
        local d1 = ctld.generateTroopTypes(coalition.side.BLUE, squad24, country.id.USA)
        ctld.inTransitTroops["Blue Pilot 1"] = { troops = d1 }
        ctld.deployTroops(_blue_heli, true)
        """)
    g1 = lua.eval("ctld.droppedTroopsBLUE[1]")
    code1 = lua.eval(
        f"_G.__MooseAutolaseRegisteredGroups[{g1!r}]:GetLaserCode(GROUP:FindByName({g1!r}):GetUnit(1):GetName())"
    )
    assert code1 == 1533

    # Second drop: pool emptied -> falls back to 1511 + 1 = 1512
    lua.execute("""
        ctld.jtacGeneratedLaserCodes = {}
        local squad24 = ctld.loadableGroups[6]
        local d2 = ctld.generateTroopTypes(coalition.side.BLUE, squad24, country.id.USA)
        ctld.inTransitTroops["Blue Pilot 1"] = { troops = d2 }
        ctld.deployTroops(_blue_heli, true)
        """)
    g2 = lua.eval("ctld.droppedTroopsBLUE[2]")
    code2 = lua.eval(
        f"_G.__MooseAutolaseRegisteredGroups[{g2!r}]:GetLaserCode(GROUP:FindByName({g2!r}):GetUnit(1):GetName())"
    )
    assert code2 == 1512
    assert lua.eval("#_ctld_autolase_calls") == 0
    assert lua.eval("#_env_errors") == 0, list(lua.globals()._env_errors.values())


def test_out_of_order_load_plugin_autolase_before_ctld_hooks_via_timer() -> None:
    """When Plugin_Autolase_JTAC.lua loads BEFORE CTLD.lua (reordered triggers),
    the deferred 3s TIMER hooks ctld.addCallback, sets CTLD handoff flags, and
    routes subsequent mid-mission JTAC drops/unpacks to MooseAutolase."""
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(_DCS_HARNESS_LUA)
    lua.execute("""
        _blue_heli_grp = _register_dcs_group({
            name = "Blue Transport 1",
            groupId = 101,
            units = {{
                name = "Blue Pilot 1",
                type = "UH-1H",
                x = 10500,
                y = 5000,
                alt = 0,
                _inAir = false,
                _playerName = "BluePlayer1",
            }},
        }, country.id.USA, Group.Category.HELICOPTER, coalition.side.BLUE)
        _blue_heli = _blue_heli_grp:getUnit(1)
        env.mission.coalition.blue.country = {
            {
                id = country.id.USA,
                name = "USA",
                helicopter = {
                    group = {
                        {
                            name = "Blue Transport 1",
                            groupId = 101,
                            units = {{ name = "Blue Pilot 1", unitId = _blue_heli:getID(), type = "UH-1H", skill = "Client", x = 10500, y = 5000, alt = 0 }},
                        },
                    },
                },
            },
        }
        dcsRetribution = {
            plugins = {
                MooseAutolase = {
                    MooseAutolaseDebug = true,
                    JtacSmoke = true,
                    JtacRadiusNM = 50,
                    Frontlines = {},
                    JTACs = {},
                },
            },
        }
        """)
    lua.execute(_MOOSE_SRC)
    lua.execute("""
        local c = _DATABASE:FindClient("Blue Pilot 1") or _DATABASE:AddClient("Blue Pilot 1")
        c.ClientAlive2 = true
        c:AddPlayer("Blue Pilot 1")
        """)

    # Load Plugin_Autolase_JTAC.lua BEFORE CTLD.lua (ctld is nil at t=0!)
    assert lua.eval("ctld == nil") is True
    lua.execute(_MOOSE_AUTOLASE_SRC)
    assert lua.eval("_G.__MooseAutolaseCtldHooked") is None

    # Now load CTLD.lua AFTER Plugin_Autolase_JTAC.lua (without ctld-config.lua)
    lua.execute(_CTLD_SRC)
    lua.execute("""
        _ctld_autolase_calls = {}
        function ctld.JTACAutoLase(name, code)
            _ctld_autolase_calls[#_ctld_autolase_calls + 1] = { name = name, code = code }
        end
        """)

    # Advance past t+2s (ctld.initialize) and t+3s (deferred _tryHookCtld timer)
    lua.execute("_advance_time(110.0)")
    assert lua.eval("_G.__MooseAutolaseCtldHooked") is True
    assert lua.eval("#ctld.callbacks") >= 1
    assert lua.eval("ctld.JTAC_dropEnabled") is False
    assert lua.eval("ctld.JTAC_jtacStatusF10") is False
    assert lua.eval("ctld.JTAC_handoffToMoose") is True

    # Troop drop with jtac=1 routes cleanly to MooseAutolase with 0 ctld.JTACAutoLase calls
    lua.execute("""
        local details = ctld.generateTroopTypes(coalition.side.BLUE, { inf = 2, jtac = 1 }, country.id.USA)
        ctld.inTransitTroops["Blue Pilot 1"] = { troops = details }
        ctld.deployTroops(_blue_heli, true)
        """)
    dropped = lua.eval("ctld.droppedTroopsBLUE[1]")
    assert dropped
    assert lua.eval("#_ctld_autolase_calls") == 0
    assert lua.eval(f"_G.__MooseAutolaseRegisteredGroups[{dropped!r}] ~= nil")
    assert lua.eval("#_env_errors") == 0, list(lua.globals()._env_errors.values())


def test_pilotset_seeding_registers_missing_database_unit_for_dynamic_player() -> None:
    """When an active player returned by coalition.getPlayers(side) is absent from
    both _DATABASE.CLIENTS and _DATABASE.UNITS, setupJtac registers the unit in
    _DATABASE before IsIncludeObject so the player still receives the F10 menu."""
    lua = _boot_full_env(moose_autolase_enabled=True, load_moose_autolase_script=True)

    lua.execute("""
        -- Spawn a dynamic BLUE player absent from _DATABASE.CLIENTS and _DATABASE.UNITS
        local dynGrp = _register_dcs_group({
            name = "Dynamic CAS 1",
            groupId = 401,
            units = {{
                name = "Dynamic Pilot 1",
                type = "F-16C_50",
                x = 10600,
                y = 5100,
                alt = 2000,
                _inAir = true,
                _playerName = "DynPlayer1",
            }},
        }, country.id.USA, Group.Category.AIRPLANE, coalition.side.BLUE)
        assert(_DATABASE:FindClient("Dynamic Pilot 1") == nil)
        assert(_DATABASE:FindUnit("Dynamic Pilot 1") == nil)

        local squad24 = ctld.loadableGroups[6]
        local details = ctld.generateTroopTypes(coalition.side.BLUE, squad24, country.id.USA)
        ctld.inTransitTroops["Blue Pilot 1"] = { troops = details }
        ctld.deployTroops(_blue_heli, true)
        """)

    assert lua.eval("_DATABASE:FindUnit('Dynamic Pilot 1') ~= nil") is True
    assert lua.eval("_DATABASE:FindClient('Dynamic Pilot 1') ~= nil") is True
    dyn_submenus = [
        k for k in lua.globals()._menu_submenus.keys() if k.startswith("group401:")
    ]
    assert any("JTAC - CTLD JTAC 1" in k for k in dyn_submenus), dyn_submenus
    assert lua.eval("#_env_errors") == 0, list(lua.globals()._env_errors.values())
