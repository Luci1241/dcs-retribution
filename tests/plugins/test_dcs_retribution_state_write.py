from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lupa.lua51 import LuaRuntime

REPO_ROOT = Path(__file__).resolve().parents[2]
BASE_PLUGIN_DIR = REPO_ROOT / "resources" / "plugins" / "base"
JSON_LUA = BASE_PLUGIN_DIR / "json.lua"
DCS_RETRIBUTION_LUA = BASE_PLUGIN_DIR / "dcs_retribution.lua"


def _expected_state_path(install_dir: Path) -> Path:
    """Match dcs_retribution.lua's folderPath .. '\\\\state.json' across Windows and POSIX."""
    return Path(f"{install_dir.as_posix()}\\state.json")


def _make_retribution_lua_env(
    install_dir: Path,
    io_patch_lua: str = "",
) -> LuaRuntime:
    """Create a Lua 5.1 runtime with DCS/MIST stubs, optional io/os patches, json.lua, and dcs_retribution.lua."""
    install_dir.mkdir(parents=True, exist_ok=True)
    lua = LuaRuntime(unpack_returned_tuples=True)
    install_str = install_dir.as_posix()
    lua.execute(f"""
        _log_infos = {{}}
        _log_warns = {{}}
        _log_errors = {{}}
        _messages = {{}}
        _event_handlers = {{}}
        _scheduled = {{}}

        env = {{
            info = function(msg) _log_infos[#_log_infos + 1] = tostring(msg) end,
            warning = function(msg) _log_warns[#_log_warns + 1] = tostring(msg) end,
            error = function(msg) _log_errors[#_log_errors + 1] = tostring(msg) end,
        }}
        timer = {{
            getTime = function() return 10 end,
            scheduleFunction = function(fn, arg, t)
                _scheduled[#_scheduled + 1] = {{ fn = fn, arg = arg, t = t }}
            end,
        }}
        world = {{
            event = {{
                S_EVENT_CRASH = 5,
                S_EVENT_UNIT_LOST = 30,
                S_EVENT_KILL = 28,
                S_EVENT_HIT = 2,
                S_EVENT_DEAD = 8,
                S_EVENT_MISSION_END = 12,
            }},
        }}
        mist = {{
            Logger = {{
                new = function(_, _tag, _level)
                    return {{
                        info = function(_, msg) _log_infos[#_log_infos + 1] = tostring(msg) end,
                        warn = function(_, msg) _log_warns[#_log_warns + 1] = tostring(msg) end,
                        error = function(_, msg) _log_errors[#_log_errors + 1] = tostring(msg) end,
                    }}
                end,
            }},
            message = {{
                add = function(msg) _messages[#_messages + 1] = msg.text end,
            }},
            scheduleFunction = function(fn, args, t)
                _scheduled[#_scheduled + 1] = {{ fn = fn, args = args, t = t }}
            end,
            addEventHandler = function(fn)
                _event_handlers[#_event_handlers + 1] = fn
            end,
            getHeading = function(_) return 0 end,
            DBs = {{ groupsById = {{}} }},
        }}

        -- Isolate from host environment variables so discovery only targets dcsRetribution.installPath.
        local _orig_getenv = os.getenv
        os.getenv = function(key)
            if key == "RETRIBUTION_EXPORT_DIR"
                or key == "RETRIBUTION_EXPORT_STAMPED_STATE"
                or key == "TEMP"
            then
                return nil
            end
            return _orig_getenv(key)
        end

        dcsRetribution = {{
            installPath = {json.dumps(install_str)},
        }}
    """)
    if io_patch_lua:
        lua.execute(io_patch_lua)

    lua.execute(JSON_LUA.read_text(encoding="utf-8"))
    lua.execute(DCS_RETRIBUTION_LUA.read_text(encoding="utf-8"))
    return lua


def _lua_list(lua: LuaRuntime, global_name: str) -> list[Any]:
    tbl = lua.globals()[global_name]
    return [tbl[i] for i in range(1, len(tbl) + 1)]


def test_write_state_succeeds_under_dcs_ed_luaopen_io_zero_return(
    tmp_path: Path,
) -> None:
    """DCS World's ED_luaopen_io returns zero values (nil, nil) from write() and close()."""
    ed_io_shim = """
        local _real_open = io.open
        io.open = function(path, mode)
            local real_fp, err = _real_open(path, mode)
            if not real_fp then
                return nil, err
            end
            return {
                write = function(_, data)
                    assert(real_fp:write(data))
                    -- ED_luaopen_io file:write() returns 0 values on success.
                end,
                close = function(_)
                    assert(real_fp:close())
                    -- ED_luaopen_io file:close() shares __gc and returns 0 values.
                end,
            }
        end
    """
    install_dir = tmp_path / "install"

    # 1) Fresh state.json (did not exist beforehand)
    lua = _make_retribution_lua_env(install_dir, io_patch_lua=ed_io_shim)
    state_file = Path(str(lua.globals().debriefing_file_location))
    tmp_file = Path(f"{state_file}.tmp")
    assert state_file.exists()
    assert not tmp_file.exists()
    assert lua.globals().dirty_state is False
    assert _lua_list(lua, "_log_errors") == []
    assert _lua_list(lua, "_messages") == []
    data = json.loads(state_file.read_text(encoding="utf-8"))
    assert data["mission_ended"] is False
    assert data["dead_events"] == []

    # 2) Dispatch S_EVENT_DEAD + S_EVENT_MISSION_END overwriting existing state.json
    lua.execute("""
        local handler = _event_handlers[1]
        handler({
            id = world.event.S_EVENT_DEAD,
            initiator = {
                getName = function() return "0012 | SA-10 SR" end,
                getPosition = function() return { p = { x = 10, y = 20, z = 30 } } end,
                getTypeName = function() return "S-300PS 64H6E sr" end,
            },
        })
        handler({
            id = world.event.S_EVENT_MISSION_END,
        })
    """)
    assert not tmp_file.exists()
    assert lua.globals().dirty_state is False
    assert _lua_list(lua, "_log_errors") == []
    updated = json.loads(state_file.read_text(encoding="utf-8"))
    assert updated["mission_ended"] is True
    assert updated["dead_events"] == ["0012 | SA-10 SR"]
    assert len(updated["destroyed_objects_positions"]) == 1


def test_write_state_succeeds_under_standard_lua_51_io(tmp_path: Path) -> None:
    """Standard Lua 5.1 io (close returns true) writes and overwrites atomically."""
    install_dir = tmp_path / "install"
    install_dir.mkdir()
    state_file = _expected_state_path(install_dir)
    tmp_file = Path(f"{state_file}.tmp")
    state_file.write_text('{"stale":true}', encoding="utf-8")

    lua = _make_retribution_lua_env(install_dir)
    assert state_file.exists()
    assert not tmp_file.exists()
    assert lua.globals().dirty_state is False
    assert _lua_list(lua, "_log_errors") == []
    data = json.loads(state_file.read_text(encoding="utf-8"))
    assert data["mission_ended"] is False
    assert "stale" not in data


def test_write_state_handles_close_error_and_logs_without_spam(
    tmp_path: Path,
) -> None:
    """A real file:close() error deletes .tmp, logs once, and re-logs if the error changes."""
    close_err_shim = """
        _close_ret = nil
        _close_error_msg = "I/O error on close"
        local _real_open = io.open
        io.open = function(path, mode)
            local real_fp, err = _real_open(path, mode)
            if not real_fp then
                return nil, err
            end
            if mode == "a" then
                return real_fp
            end
            return {
                write = function(_, data)
                    return real_fp:write(data)
                end,
                close = function(_)
                    real_fp:close()
                    return _close_ret, _close_error_msg
                end,
            }
        end
    """
    install_dir = tmp_path / "install"
    lua = _make_retribution_lua_env(install_dir, io_patch_lua=close_err_shim)
    tmp_file = Path(f"{lua.globals().debriefing_file_location}.tmp")

    assert not tmp_file.exists()
    assert lua.globals().dirty_state is True
    errors_1 = _lua_list(lua, "_log_errors")
    assert len(errors_1) == 1
    assert "I/O error on close" in errors_1[0]
    assert len(_lua_list(lua, "_messages")) == 1

    # Second tick with identical error must not spam dcs.log or messageAll
    lua.execute("write_state_error_handling()")
    assert len(_lua_list(lua, "_log_errors")) == 1
    assert len(_lua_list(lua, "_messages")) == 1

    # Explicit false with nil close_error formats as ": false" and logs once
    lua.execute(
        "_close_ret = false; _close_error_msg = nil; write_state_error_handling()"
    )
    errors_2 = _lua_list(lua, "_log_errors")
    assert len(errors_2) == 2
    assert "Unable to close temp state file: false" in errors_2[1]
    assert len(_lua_list(lua, "_messages")) == 1


def test_write_state_closes_handle_and_cleans_tmp_on_write_error(
    tmp_path: Path,
) -> None:
    """Both (nil, err) returns and thrown exceptions from fp:write() close the handle and remove .tmp."""
    for mode_flag, expected_substr in [
        ("return_err", "No space left"),
        ("throw_err", "write exploded"),
    ]:
        subdir = tmp_path / mode_flag
        write_err_shim = f"""
            _closed_count = 0
            local _real_open = io.open
            io.open = function(path, mode)
                local real_fp, err = _real_open(path, mode)
                if not real_fp then
                    return nil, err
                end
                if mode == "a" then
                    return real_fp
                end
                return {{
                    write = function(_, _data)
                        if {json.dumps(mode_flag)} == "throw_err" then
                            error("write exploded")
                        end
                        return nil, "No space left"
                    end,
                    close = function(_)
                        _closed_count = _closed_count + 1
                        return real_fp:close()
                    end,
                }}
            end
        """
        lua = _make_retribution_lua_env(subdir, io_patch_lua=write_err_shim)
        assert not Path(f"{lua.globals().debriefing_file_location}.tmp").exists()
        assert lua.globals()._closed_count >= 1
        assert lua.globals().dirty_state is True
        errors = _lua_list(lua, "_log_errors")
        assert len(errors) == 1
        assert expected_substr in errors[0]


def test_write_state_falls_back_to_direct_write_when_rename_and_remove_blocked(
    tmp_path: Path,
) -> None:
    """If os.remove and os.rename fail (Windows reader lock without FILE_SHARE_DELETE), fall back to direct overwrite and throttle warnings."""
    install_dir = tmp_path / "install"
    install_dir.mkdir()
    state_file = _expected_state_path(install_dir)
    tmp_file = Path(f"{state_file}.tmp")
    state_file.write_text('{"old":true}', encoding="utf-8")

    lock_shim = """
        local _real_remove = os.remove
        os.remove = function(path)
            if path:sub(-4) ~= ".tmp" then
                return nil, "Permission denied"
            end
            return _real_remove(path)
        end
        os.rename = function(_src, _dst)
            return nil, "Permission denied"
        end
    """
    lua = _make_retribution_lua_env(install_dir, io_patch_lua=lock_shim)
    assert not tmp_file.exists()
    assert lua.globals().dirty_state is False
    assert _lua_list(lua, "_log_errors") == []
    warns = _lua_list(lua, "_log_warns")
    assert len(warns) == 1
    assert "falling back to direct write" in warns[0]
    data = json.loads(state_file.read_text(encoding="utf-8"))
    assert data["mission_ended"] is False
    assert "old" not in data

    # Second dirty write with same persistent rename error must not spam logger:warn
    lua.execute(
        "mission_ended = true; dirty_state = true; write_state_error_handling()"
    )
    assert lua.globals().dirty_state is False
    assert len(_lua_list(lua, "_log_warns")) == 1
    updated = json.loads(state_file.read_text(encoding="utf-8"))
    assert updated["mission_ended"] is True


def test_mission_end_logs_error_when_all_writes_fail(tmp_path: Path) -> None:
    """S_EVENT_MISSION_END logs via logger:error and keeps dirty_state=true if writing fails."""
    fail_after_discovery_shim = """
        _fail_writes = false
        local _real_open = io.open
        io.open = function(path, mode)
            if _fail_writes and mode == "w" then
                return nil, "Read-only filesystem"
            end
            return _real_open(path, mode)
        end
    """
    install_dir = tmp_path / "install"
    lua = _make_retribution_lua_env(install_dir, io_patch_lua=fail_after_discovery_shim)
    assert lua.globals().dirty_state is False
    assert _lua_list(lua, "_log_errors") == []

    lua.execute("""
        _fail_writes = true
        local handler = _event_handlers[1]
        handler({ id = world.event.S_EVENT_MISSION_END })
    """)
    assert lua.globals().mission_ended is True
    assert lua.globals().dirty_state is True
    errors = _lua_list(lua, "_log_errors")
    assert len(errors) == 1
    assert "mission end" in errors[0].lower()
    assert "Read-only filesystem" in errors[0]
