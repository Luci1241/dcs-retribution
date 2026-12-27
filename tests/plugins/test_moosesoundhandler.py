from __future__ import annotations

import json
from pathlib import Path

from lupa.lua51 import LuaRuntime

REPO_ROOT = Path(__file__).resolve().parents[2]
PLUGIN_DIR = REPO_ROOT / "resources" / "plugins" / "MooseSoundhandler"
PLUGIN_JSON = PLUGIN_DIR / "plugin.json"
PLUGIN_LUA = PLUGIN_DIR / "Plugin_Soundhandler.lua"
SOUND_DIR = PLUGIN_DIR / "SoundFiles"


def _make_moose_soundhandler_env(
    *, with_client_menu_manager: bool = True, with_moose: bool = True
) -> LuaRuntime:
    lua = LuaRuntime(unpack_returned_tuples=True)
    moose_block = (
        """
        BASE = {
            I = function(_, msg) _env_infos[#_env_infos + 1] = tostring(msg) end,
        }
        UTILS = {
            OneLineSerialize = function(t) return tostring(t) end,
        }
        EVENTS = {
            Shot = 1,
            Kill = 28,
            Dead = 8,
            ShootingStart = 23,
        }
        EVENTHANDLER = {
            New = function()
                local eh = { _events = {} }
                function eh:HandleEvent(ev) self._events[ev] = true end
                return eh
            end,
        }
        USERSOUND = {
            New = function(_, filename)
                local snd = { filename = filename }
                function snd:ToGroup(grp)
                    -- Mirror real MOOSE USERSOUND:ToGroup -> trigger.action.outSoundForGroup(Group:GetID(), ...)
                    local dcs = grp and grp.GetDCSObject and grp:GetDCSObject() or nil
                    local gid = dcs and dcs.getID and dcs:getID() or nil
                    assert(type(gid) == "number", "outSoundForGroup requires numeric group ID, got " .. tostring(gid))
                    _played_to_group[#_played_to_group + 1] = {
                        filename = self.filename,
                        group = grp and grp:GetName() or nil,
                        gid = gid,
                    }
                end
                function snd:ToCoalition(side)
                    _played_to_coalition[#_played_to_coalition + 1] = {
                        filename = self.filename,
                        side = side,
                    }
                end
                return snd
            end,
        }
        GROUP = {
            FindByName = function(_, name) return _groups[name] end,
        }
        UNIT = {
            FindByName = function(_, name) return _units[name] end,
            Find = function(_, dcsUnit) return dcsUnit end,
        }
        CLIENT = {
            FindByName = function(_, name) return _clients[name] end,
        }
        TIMER = {
            New = function(_, fn)
                local t = { fn = fn, started = false, delay = nil }
                function t:Start(delay)
                    self.started = true
                    self.delay = delay
                    _timers[#_timers + 1] = self
                    return self
                end
                return t
            end,
        }
        SET_CLIENT = {
            New = function()
                local s = { coalitions = {} }
                function s:FilterCoalitions(c) self.coalitions[#self.coalitions + 1] = c; return self end
                function s:FilterStart() self.started = true; return self end
                return s
            end,
        }
        """
        if with_moose
        else ""
    )
    cmm_block = (
        """
        CLIENTMENUMANAGER = {
            New = function(_, clientSet, title, sideNum)
                -- Match real Moose.lua CLIENTMENUMANAGER:New default (coalition.side.BLUE)
                local m = {
                    clientSet = clientSet,
                    title = title,
                    Coalition = sideNum or coalition.side.BLUE,
                    entries = {},
                    propagated = false,
                    auto = false,
                }
                function m:NewEntry(text, parent, fn, ...)
                    local e = { text = text, parent = parent, fn = fn, args = { ... } }
                    self.entries[#self.entries + 1] = e
                    return e
                end
                function m:Propagate() self.propagated = true end
                function m:InitAutoPropagation() self.auto = true end
                _menu_managers[#_menu_managers + 1] = m
                return m
            end,
        }
        """
        if (with_moose and with_client_menu_manager)
        else "CLIENTMENUMANAGER = nil"
    )
    lua.execute(f"""
        _env_infos = {{}}
        _out_texts = {{}}
        _out_texts_for_group = {{}}
        _played_to_group = {{}}
        _played_to_coalition = {{}}
        _timers = {{}}
        _menu_managers = {{}}
        _groups = {{}}
        _units = {{}}
        _clients = {{}}

        env = {{
            info = function(msg) _env_infos[#_env_infos + 1] = tostring(msg) end,
        }}
        coalition = {{
            side = {{ NEUTRAL = 0, RED = 1, BLUE = 2 }},
        }}
        timer = {{
            getTime = function() return _now or 100 end,
        }}
        trigger = {{
            action = {{
                outText = function(msg, dur)
                    _out_texts[#_out_texts + 1] = {{ msg = msg, dur = dur }}
                end,
                outTextForGroup = function(gid, msg, dur)
                    _out_texts_for_group[#_out_texts_for_group + 1] = {{ gid = gid, msg = msg, dur = dur }}
                end,
            }},
        }}
        {moose_block}
        {cmm_block}
        dcsRetribution = {{
            plugins = {{
                MooseSoundhandler = {{
                    SoundToGroupOnly = true,
                    ShipSamSounds = true,
                    PlayOwnShootingGuns = true,
                    PlayOpForShootingGuns = true,
                    BallisticLaunchSounds = false,
                    SoundDebug = false,
                }},
            }},
        }}
        """)
    return lua


def test_moosesoundhandler_plugin_json_and_lua_sounds_exist_on_disk() -> None:
    """Every otherResourceFiles entry and every Lua Sounds.* entry must exist on disk as .ogg."""
    data = json.loads(PLUGIN_JSON.read_text(encoding="utf-8"))
    resource_files: list[str] = data["otherResourceFiles"]
    assert resource_files

    missing_on_disk = [
        rel for rel in resource_files if not (PLUGIN_DIR / rel).is_file()
    ]
    assert missing_on_disk == [], f"Missing sound files: {missing_on_disk}"

    lua = _make_moose_soundhandler_env(with_client_menu_manager=True)
    lua.execute(PLUGIN_LUA.read_text(encoding="utf-8-sig"))

    declared_names = {Path(rel).name for rel in resource_files}
    disk_names = {p.name for p in SOUND_DIR.glob("*.ogg")}

    sounds_tbl = lua.globals().Sounds
    missing_from_disk: list[tuple[str, str]] = []
    missing_from_json: list[tuple[str, str]] = []
    for tbl_name, entries in sounds_tbl.items():
        for _, sound_name in entries.items():
            ogg_name = f"{sound_name}.ogg"
            if ogg_name not in disk_names:
                missing_from_disk.append((tbl_name, ogg_name))
            if ogg_name not in declared_names:
                missing_from_json.append((tbl_name, ogg_name))

    assert missing_from_disk == []
    assert missing_from_json == []


def test_moosesoundhandler_loads_standalone_with_correct_blue_and_red_coalitions() -> (
    None
):
    """Loading without EnsureMooseClientFolder must build BLUE (2) and RED (1) CLIENTMENUMANAGERs cleanly."""
    lua = _make_moose_soundhandler_env(with_client_menu_manager=True)
    # Pre-seed an empty MooseClientMenus table without .bySide to verify nil-guard.
    lua.execute("MooseClientMenus = {}")
    lua.execute(PLUGIN_LUA.read_text(encoding="utf-8-sig"))

    res = lua.eval("""
        (function()
            local mgr_count = #_menu_managers
            local coalitions = {}
            for i, m in ipairs(_menu_managers) do
                coalitions[i] = m.Coalition
            end
            local blue_built = MooseClientMenus and MooseClientMenus.bySide.blue and MooseClientMenus.bySide.blue.built.Soundhandler or false
            local red_built = MooseClientMenus and MooseClientMenus.bySide.red and MooseClientMenus.bySide.red.built.Soundhandler or false
            for _, t in ipairs(_timers) do t.fn() end
            local all_prop = true
            for _, m in ipairs(_menu_managers) do
                if not (m.propagated and m.auto) then all_prop = false end
            end
            return {
                mgr_count = mgr_count,
                blue_coalition = coalitions[1],
                red_coalition = coalitions[2],
                blue_built = blue_built,
                red_built = red_built,
                all_prop = all_prop,
                end_logged = _env_infos[#_env_infos],
            }
        end)()
    """)
    assert res["mgr_count"] == 2
    assert res["blue_coalition"] == 2
    assert res["red_coalition"] == 1
    assert res["blue_built"] is True
    assert res["red_built"] is True
    assert res["all_prop"] is True
    assert "configuration end" in res["end_logged"]


def test_moosesoundhandler_delegates_to_external_ensure_moose_client_folder() -> None:
    """When EnsureMooseClientFolder is pre-loaded externally (even with nil reg.built), Plugin_Soundhandler delegates cleanly."""
    lua = _make_moose_soundhandler_env(with_client_menu_manager=True)
    lua.execute("""
        _external_calls = {}
        local fake_mgr = {
            entries = {},
            NewEntry = function(self, text, parent, fn, ...)
                local e = { text = text, parent = parent }
                self.entries[#self.entries + 1] = e
                return e
            end,
        }
        local fake_regs = {}
        function EnsureMooseClientFolder(sideNum, folderName)
            _external_calls[#_external_calls + 1] = { side = sideNum, folder = folderName }
            -- Intentionally omit .built on first return to verify nil-guard
            fake_regs[sideNum] = fake_regs[sideNum] or {}
            return { text = folderName }, fake_mgr, fake_regs[sideNum]
        end
    """)
    lua.execute(PLUGIN_LUA.read_text(encoding="utf-8-sig"))

    res = lua.eval("""
        {
            ext_count = #_external_calls,
            fallback_mgrs = #_menu_managers,
        }
    """)
    assert res["ext_count"] == 2
    assert res["fallback_mgrs"] == 0


def test_moosesoundhandler_skips_gracefully_when_moose_or_clientmenumanager_absent() -> (
    None
):
    """If CLIENTMENUMANAGER or MOOSE itself (e.g., Pretense) is absent, plugin loads cleanly without throwing."""
    lua_no_cmm = _make_moose_soundhandler_env(
        with_client_menu_manager=False, with_moose=True
    )
    lua_no_cmm.execute(PLUGIN_LUA.read_text(encoding="utf-8-sig"))
    infos_no_cmm = list(lua_no_cmm.globals()._env_infos.values())
    assert any("configuration end" in m for m in infos_no_cmm)
    assert any("CLIENTMENUMANAGER unavailable" in m for m in infos_no_cmm)

    lua_no_moose = _make_moose_soundhandler_env(
        with_client_menu_manager=False, with_moose=False
    )
    lua_no_moose.execute("dcsRetribution.plugins.MooseSoundhandler.SoundDebug = true")
    lua_no_moose.execute(PLUGIN_LUA.read_text(encoding="utf-8-sig"))
    infos_no_moose = list(lua_no_moose.globals()._env_infos.values())
    assert any("MOOSE framework unavailable" in m for m in infos_no_moose)
    assert list(lua_no_moose.globals()._out_texts.values()) == []


def test_moosesoundhandler_runtime_events_delayed_dead_target_and_debug_text_gate() -> (
    None
):
    """Verify empty tables, Tomahawk Out.ogg, dead-target timer safety, and SoundDebug incoming-gun text gate."""
    lua = _make_moose_soundhandler_env(with_client_menu_manager=True)
    lua.execute(PLUGIN_LUA.read_text(encoding="utf-8-sig"))

    lua.execute("""
        -- 1. Friendly SAM firing with empty Friendly_SAM_Table must not crash
        local sam_grp = {
            GetName = function() return "BLUE-PATRIOT" end,
            IsSAM = function() return true end,
            IsAirPlane = function() return false end,
            IsShip = function() return false end,
        }
        _groups["BLUE-PATRIOT"] = sam_grp
        EventHandler:OnEventShot({
            IniCoalition = 2,
            IniGroup = sam_grp,
            IniGroupName = "BLUE-PATRIOT",
            Weapon = {
                getDesc = function() return { category = 1, guidance = 4, missileCategory = 2 } end,
                getTypeName = function() return "MIM_104" end,
            },
        })

        -- 2. Ship firing BGM_109B plays "Tomahawk Out.ogg"
        local ship_grp = {
            GetName = function() return "USS-BURKE" end,
            GetDCSObject = function() return { getID = function() return 101 end, isExist = function() return true end } end,
            IsSAM = function() return false end,
            IsAirPlane = function() return false end,
            IsShip = function() return true end,
        }
        _groups["USS-BURKE"] = ship_grp
        EventHandler:OnEventShot({
            IniCoalition = 2,
            IniGroup = ship_grp,
            IniGroupName = "USS-BURKE",
            Weapon = {
                getDesc = function() return { category = 1, guidance = 1, missileCategory = 5 } end,
                getTypeName = function() return "BGM_109B" end,
            },
        })

        -- 3. DelayedIncoming / DelayedSAMS must skip dead target groups and SoundHandler=false safely
        _timers = {}
        local doomed_alive = true
        local doomed_tgt = {
            GetName = function() return "DOOMED-TARGET" end,
            GetDCSObject = function()
                if not doomed_alive then return nil end
                return { getID = function() return 99 end, isExist = function() return doomed_alive end }
            end,
        }
        EventHandler:OnEventShot({
            IniCoalition = 1,
            IniGroup = sam_grp,
            IniGroupName = "BLUE-PATRIOT",
            TgtGroup = doomed_tgt,
            Weapon = {
                getDesc = function() return { category = 1, guidance = 4, missileCategory = 2 } end,
                getTypeName = function() return "SA_10" end,
            },
        })
        _delayed_timer_count = #_timers
        doomed_alive = false
        for _, t in ipairs(_timers) do t.fn() end

        -- Also verify SoundHandler=false suppresses delayed callbacks even on a live target
        doomed_alive = true
        SoundHandler = false
        for _, t in ipairs(_timers) do t.fn() end
        SoundHandler = true

        -- 4. Empty tables on Kill / Dead / Ballistic do not crash
        Sounds.FriendlyLosses = {}
        Sounds.Ground_Unit_Sound_Table = {}
        Sounds.Ballistic = {}
        BallisticLaunchSounds = true
        _clients["DEAD-PILOT"] = {}
        EventHandler:OnEventKill({ TgtCategory = 0, TgtUnitName = "DEAD-PILOT", TgtCoalition = 2 })
        EventHandler:OnEventDead({ IniObjectCategory = 3, IniCoalition = nil })
        EventHandler:OnEventShot({
            IniCoalition = nil,
            Weapon = {
                getDesc = function() return { category = 1, guidance = 1, missileCategory = 3 } end,
                getTypeName = function() return "SCUD_RAKETA" end,
            },
        })

        -- 5. Incoming guns with SoundDebug=false must NOT call trigger.action.outTextForGroup
        local shooter_grp = {
            GetName = function() return "RED-BANDIT" end,
            IsExist = function() return true end,
            IsAirPlane = function() return true end,
        }
        local shooter_unit = {
            IsExist = function() return true end,
            IsClient = function() return false end,
        }
        local victim_dcs_alive = true
        local victim_grp = {
            GetName = function() return "BLUE-PLAYER-GRP" end,
            GetDCSObject = function() return victim_dcs_alive and { getID = function() return 42 end } or nil end,
        }
        local victim_client = {
            GetGroup = function() return victim_grp end,
        }
        _groups["RED-BANDIT"] = shooter_grp
        _units["RED-BANDIT-1"] = shooter_unit
        _groups["BLUE-PLAYER-GRP"] = victim_grp
        _clients["BLUE-PLAYER-1"] = victim_client

        _now = 100
        ShootingEventHandler:OnEventShootingStart({
            time = 100,
            IniGroupName = "RED-BANDIT",
            IniUnitName = "RED-BANDIT-1",
            IniCoalition = 1,
            TgtCoalition = 2,
            TgtUnitName = "BLUE-PLAYER-1",
            TgtPlayerName = "Eric",
        })
        _debug_off_out_texts = #_out_texts_for_group

        -- 6. Incoming guns with SoundDebug=true calls outTextForGroup for numeric gid, skips nil DCS object
        SoundDebug = true
        _now = 200
        ShootingEventHandler:OnEventShootingStart({
            time = 200,
            IniGroupName = "RED-BANDIT",
            IniUnitName = "RED-BANDIT-1",
            IniCoalition = 1,
            TgtCoalition = 2,
            TgtUnitName = "BLUE-PLAYER-1",
            TgtPlayerName = "Eric",
        })
        _debug_on_live_out_texts = #_out_texts_for_group

        victim_dcs_alive = false
        _now = 300
        local before_dead_plays = #_played_to_group
        ShootingEventHandler:OnEventShootingStart({
            time = 300,
            IniGroupName = "RED-BANDIT",
            IniUnitName = "RED-BANDIT-1",
            IniCoalition = 1,
            TgtCoalition = 2,
            TgtUnitName = "BLUE-PLAYER-1",
            TgtPlayerName = "Eric",
        })
        _debug_on_nil_dcs_out_texts = #_out_texts_for_group
        _dead_victim_plays_delta = #_played_to_group - before_dead_plays

        -- 7. SoundHandler=false suppresses ShootingStart gun cues
        victim_dcs_alive = true
        SoundHandler = false
        _now = 400
        local before_off_plays = #_played_to_group
        ShootingEventHandler:OnEventShootingStart({
            time = 400,
            IniGroupName = "RED-BANDIT",
            IniUnitName = "RED-BANDIT-1",
            IniCoalition = 1,
            TgtCoalition = 2,
            TgtUnitName = "BLUE-PLAYER-1",
            TgtPlayerName = "Eric",
        })
        _sound_off_gun_plays_delta = #_played_to_group - before_off_plays
        SoundHandler = true
    """)

    played_to_group = list(lua.globals()._played_to_group.values())
    assert any(
        entry["filename"] == "Tomahawk Out.ogg" and entry["group"] == "USS-BURKE"
        for entry in played_to_group
    )
    assert lua.globals()._delayed_timer_count == 2
    assert not any(entry["group"] == "DOOMED-TARGET" for entry in played_to_group)
    assert any(entry["group"] == "BLUE-PLAYER-GRP" for entry in played_to_group)
    assert lua.globals()._debug_off_out_texts == 0
    assert lua.globals()._debug_on_live_out_texts == 1
    assert lua.globals()._debug_on_nil_dcs_out_texts == 1
    assert lua.globals()._dead_victim_plays_delta == 0
    assert lua.globals()._sound_off_gun_plays_delta == 0
