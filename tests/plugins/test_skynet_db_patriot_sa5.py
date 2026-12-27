from __future__ import annotations

from pathlib import Path

from lupa.lua51 import LuaRuntime

from tests.plugins.test_wp8c_skynet_somon_integration import (
    _make_combined_dcs_lua_env,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SKYNET_COMPILED = (
    REPO_ROOT / "resources" / "plugins" / "skynetiads" / "skynet-iads-compiled.lua"
)
SKYNET_CONFIG = (
    REPO_ROOT / "resources" / "plugins" / "skynetiads" / "skynetiads-config.lua"
)


def _load_skynet(lua: LuaRuntime) -> None:
    lua.execute(SKYNET_COMPILED.read_text(encoding="utf-8-sig"))


def test_skynet_accepts_all_ch_usa_patriot_variants_mixed_kat1_and_point_defenses() -> (
    None
):
    """Turn 26 Blue CH USA Patriot batteries (stationary, HEMTT, KAT1, mixed) + PD links must be accepted."""
    lua = _make_combined_dcs_lua_env()
    _load_skynet(lua)

    lua.execute("""
        _created_iads = {}
        local orig_create = SkynetIADS.create
        function SkynetIADS:create(name)
            local inst = orig_create(self, name)
            _created_iads[name or "default"] = inst
            return inst
        end

        -- 5 Blue CH Patriot site compositions (matching BABIRUSA, TARSIER, OPOSSUM, IRUKANDJI, RAGDOLL)
        -- plus legacy unprefixed MIM104_*, pure KAT1, and mixed HEMTT+KAT1 batteries.
        local sites = {
            {
                name = "0337 | BABIRUSA (Patriot)",
                units = {
                    _make_mock_unit({ name = "BAB-LTAMDS", type_name = "CH_MIM104_LTAMDS", side = 2, radar_range = 180000 }),
                    _make_mock_unit({ name = "BAB-ECS", type_name = "CH_MIM104_ECS", side = 2 }),
                    _make_mock_unit({ name = "BAB-EPP", type_name = "CH_MIM104_EPP", side = 2 }),
                    _make_mock_unit({ name = "BAB-PAC2", type_name = "CH_MIM104_M903_PAC2", side = 2, missiles = 4, weapon_range = 160000 }),
                    _make_mock_unit({ name = "BAB-PAC3", type_name = "CH_MIM104_M903_PAC3", side = 2, missiles = 16, weapon_range = 40000 }),
                },
            },
            {
                name = "0386 | TARSIER (Patriot)",
                units = {
                    _make_mock_unit({ name = "TAR-MPQ65A", type_name = "CH_MIM104_ANMPQ65A", side = 2, radar_range = 170000 }),
                    _make_mock_unit({ name = "TAR-ECS", type_name = "CH_MIM104_ECS", side = 2 }),
                    _make_mock_unit({ name = "TAR-EPP", type_name = "CH_MIM104_EPP", side = 2 }),
                    _make_mock_unit({ name = "TAR-PAC2", type_name = "CH_MIM104_M903_PAC2", side = 2, missiles = 4, weapon_range = 160000 }),
                },
            },
            {
                name = "0402 | OPOSSUM (Patriot)",
                units = {
                    _make_mock_unit({ name = "OPO-MPQ65", type_name = "CH_MIM104_ANMPQ65", side = 2, radar_range = 160000 }),
                    _make_mock_unit({ name = "OPO-PAC3", type_name = "CH_MIM104_M903_PAC3", side = 2, missiles = 16, weapon_range = 40000 }),
                },
            },
            {
                name = "0404 | IRUKANDJI (Patriot)",
                units = {
                    _make_mock_unit({ name = "IRU-LTAMDS-H", type_name = "CH_MIM104_LTAMDS_HEMTT", side = 2, radar_range = 180000 }),
                    _make_mock_unit({ name = "IRU-MPQ65A-H", type_name = "CH_MIM104_ANMPQ65A_HEMTT", side = 2, radar_range = 170000 }),
                    _make_mock_unit({ name = "IRU-PAC2-H", type_name = "CH_MIM104_M903_PAC2_HEMTT", side = 2, missiles = 4, weapon_range = 160000 }),
                    _make_mock_unit({ name = "IRU-PAC3-H", type_name = "CH_MIM104_M903_PAC3_HEMTT", side = 2, missiles = 16, weapon_range = 40000 }),
                },
            },
            {
                name = "0406 | RAGDOLL (Patriot)",
                units = {
                    _make_mock_unit({ name = "RAG-MPQ65-H", type_name = "CH_MIM104_ANMPQ65_HEMTT", side = 2, radar_range = 160000 }),
                    _make_mock_unit({ name = "RAG-PAC2-H", type_name = "CH_MIM104_M903_PAC2_HEMTT", side = 2, missiles = 4, weapon_range = 160000 }),
                },
            },
            {
                name = "0407 | LEGACY (Patriot)",
                units = {
                    _make_mock_unit({ name = "LEG-MPQ65A", type_name = "MIM104_ANMPQ65A", side = 2, radar_range = 170000 }),
                    _make_mock_unit({ name = "LEG-PAC2", type_name = "MIM104_M903_PAC2", side = 2, missiles = 4, weapon_range = 160000 }),
                },
            },
            {
                name = "0408 | PURE-KAT1 (Patriot)",
                units = {
                    _make_mock_unit({ name = "KAT-SR", type_name = "CH_MIM104_ANMPQ53_KAT1", side = 2, radar_range = 160000 }),
                    _make_mock_unit({ name = "KAT-ECS", type_name = "CH_MIM104_ECS_KAT1", side = 2 }),
                    _make_mock_unit({ name = "KAT-EPP", type_name = "CH_MIM104_EPP_KAT1", side = 2 }),
                    _make_mock_unit({ name = "KAT-LN", type_name = "CH_MIM104_M901_PAC2_KAT1", side = 2, missiles = 4, weapon_range = 160000 }),
                },
            },
            {
                name = "0409 | MIXED-KAT1-SR-HEMTT-LN (Patriot)",
                units = {
                    _make_mock_unit({ name = "MX1-KAT-SR", type_name = "CH_MIM104_ANMPQ53_KAT1", side = 2, radar_range = 160000 }),
                    _make_mock_unit({ name = "MX1-HEM-LN", type_name = "CH_MIM104_M903_PAC2_HEMTT", side = 2, missiles = 4, weapon_range = 160000 }),
                },
            },
            {
                name = "0410 | MIXED-4WAY (Patriot)",
                units = {
                    _make_mock_unit({ name = "MX4-HEM-SR", type_name = "CH_MIM104_LTAMDS_HEMTT", side = 2, radar_range = 180000 }),
                    _make_mock_unit({ name = "MX4-KAT-SR", type_name = "CH_MIM104_ANMPQ53_KAT1", side = 2, radar_range = 160000 }),
                    _make_mock_unit({ name = "MX4-KAT-LN", type_name = "CH_MIM104_M901_PAC2_KAT1", side = 2, missiles = 4, weapon_range = 160000 }),
                    _make_mock_unit({ name = "MX4-HEM-LN", type_name = "CH_MIM104_M903_PAC3_HEMTT", side = 2, missiles = 16, weapon_range = 40000 }),
                },
            },
        }

        local sam_entries = {}
        for _, s in ipairs(sites) do
            _make_mock_group(s.name, Group.Category.GROUND, 2, s.units)
            sam_entries[#sam_entries + 1] = {
                dcsGroupName = s.name,
                can_engage_harm = true,
                harm_detection_chance = 90,
            }
        end

        local cram_u = _make_mock_unit({ name = "BAB-CRAM", type_name = "CH_Centurion_C_RAM", side = 2, radar_range = 20000, shells = 1500, weapon_range = 2000 })
        _make_mock_group("0338 | BABIRUSA (PD)", Group.Category.GROUND, 2, { cram_u })
        local lav_u = _make_mock_unit({ name = "TAR-LAVAD", type_name = "CH_LAVAD", side = 2, missiles = 8, weapon_range = 5000 })
        _make_mock_group("0387 | TARSIER (PD)", Group.Category.GROUND, 2, { lav_u })

        sam_entries[1].PD = { "0338 | BABIRUSA (PD)" }
        sam_entries[2].PD = { "0387 | TARSIER (PD)" }

        dcsRetribution = {
            plugins = {
                skynetiads = {
                    createRedIADS = false,
                    createBlueIADS = true,
                    includeRedInRadio = false,
                    includeBlueInRadio = false,
                    debugRED = false,
                    debugBLUE = false,
                    adjustGoLiveRange = true,
                    adjustGoLiveRange_SA10 = 85,
                },
            },
            IADS = {
                BLUE = {
                    Ewr = {},
                    Sam = sam_entries,
                    CommandCenter = {},
                    SamAsEwr = {},
                },
                RED = { Ewr = {}, Sam = {}, CommandCenter = {}, SamAsEwr = {} },
            },
            AWACs = {},
        }
    """)
    lua.execute(SKYNET_CONFIG.read_text(encoding="utf-8-sig"))

    infos = list(lua.globals()._env_infos.values())
    rejected = [m for m in infos if "can not handle" in m]
    assert rejected == [], f"Unexpected Skynet SAM rejections: {rejected}"

    res = lua.eval("""
        (function()
            local blueIADS = _created_iads["IADS"]
            local sams = blueIADS:getSAMSites()
            local bab = blueIADS:getSAMSiteByGroupName("0337 | BABIRUSA (Patriot)")
            local tar = blueIADS:getSAMSiteByGroupName("0386 | TARSIER (Patriot)")
            local iru = blueIADS:getSAMSiteByGroupName("0404 | IRUKANDJI (Patriot)")
            local leg = blueIADS:getSAMSiteByGroupName("0407 | LEGACY (Patriot)")
            local kat = blueIADS:getSAMSiteByGroupName("0408 | PURE-KAT1 (Patriot)")
            local mx1 = blueIADS:getSAMSiteByGroupName("0409 | MIXED-KAT1-SR-HEMTT-LN (Patriot)")
            local mx4 = blueIADS:getSAMSiteByGroupName("0410 | MIXED-4WAY (Patriot)")
            return {
                total = #sams,
                bab_nato = bab and bab:getNatoName() or nil,
                bab_pds = bab and #bab:getPointDefences() or 0,
                bab_harm = bab and bab:getHARMDetectionChance() or 0,
                bab_golive = bab and bab:getGoLiveRangeInPercent() or 0,
                tar_pds = tar and #tar:getPointDefences() or 0,
                iru_radars = iru and #iru:getSearchRadars() or 0,
                iru_launchers = iru and #iru:getLaunchers() or 0,
                leg_nato = leg and leg:getNatoName() or nil,
                kat_nato = kat and kat:getNatoName() or nil,
                mx1_nato = mx1 and mx1:getNatoName() or nil,
                mx4_radars = mx4 and #mx4:getSearchRadars() or 0,
                mx4_launchers = mx4 and #mx4:getLaunchers() or 0,
            }
        end)()
    """)
    # 9 Patriot batteries + 2 point-defense sites = 11 SAM sites in blueIADS
    assert res["total"] == 11
    assert res["bab_nato"] == "SAM-10"
    assert res["bab_pds"] == 1
    assert res["bab_harm"] == 90
    assert res["bab_golive"] == 85
    assert res["tar_pds"] == 1
    assert res["iru_radars"] == 2
    assert res["iru_launchers"] == 2
    assert res["leg_nato"] == "SAM-10"
    assert res["kat_nato"] == "SAM-10"
    assert res["mx1_nato"] == "SAM-10"
    assert res["mx4_radars"] == 2
    assert res["mx4_launchers"] == 2


def test_skynet_accepts_sa5_p14_sr_and_bar_lock_and_keeps_standalone_ewrs() -> None:
    """Turn 26 Red SA-5 site with P14_SR (and EWR P-37 BAR LOCK) must be accepted without breaking standalone EWRs."""
    lua = _make_combined_dcs_lua_env()
    _load_skynet(lua)

    lua.execute("""
        _created_iads = {}
        local orig_create = SkynetIADS.create
        function SkynetIADS:create(name)
            local inst = orig_create(self, name)
            _created_iads[name or "default"] = inst
            return inst
        end

        -- Turn 26 LOBSTER SA-5 group: P14_SR + RPC_5N62V + S-200_Launcher + UAZ-469
        local lobster_units = {
            _make_mock_unit({ name = "LOB-P14", type_name = "P14_SR", side = 1, radar_range = 350000 }),
            _make_mock_unit({ name = "LOB-TR", type_name = "RPC_5N62V", side = 1, radar_range = 250000 }),
            _make_mock_unit({ name = "LOB-LN", type_name = "S-200_Launcher", side = 1, missiles = 6, weapon_range = 250000 }),
            _make_mock_unit({ name = "LOB-UAZ", type_name = "UAZ-469", side = 1 }),
        }
        _make_mock_group("0077 | LOBSTER (SAM)", Group.Category.GROUND, 1, lobster_units)

        -- SA-5 variant with EWR P-37 BAR LOCK search radar (radar_range = 0 so fallback_range = 350000 is exercised)
        local barlock_units = {
            _make_mock_unit({ name = "BL-SR", type_name = "EWR P-37 BAR LOCK", side = 1, radar_range = 0 }),
            _make_mock_unit({ name = "BL-TR", type_name = "RPC_5N62V", side = 1, radar_range = 250000 }),
            _make_mock_unit({ name = "BL-LN", type_name = "S-200_Launcher", side = 1, missiles = 6, weapon_range = 250000 }),
        }
        _make_mock_group("0078 | BARLOCK SA5 (SAM)", Group.Category.GROUND, 1, barlock_units)

        -- Standalone P14_SR EWR and standalone EWR P-37 BAR LOCK (radar_range = 0 -> fallback_range = 350000)
        local solo_p14 = _make_mock_unit({ name = "EWR-P14-UNIT", type_name = "P14_SR", side = 1, radar_range = 350000 })
        _make_mock_group("0079 | EWR P14", Group.Category.GROUND, 1, { solo_p14 })
        local solo_p37 = _make_mock_unit({ name = "EWR-P37-UNIT", type_name = "EWR P-37 BAR LOCK", side = 1, radar_range = 0 })
        _make_mock_group("0080 | EWR P37", Group.Category.GROUND, 1, { solo_p37 })

        dcsRetribution = {
            plugins = {
                skynetiads = {
                    createRedIADS = true,
                    createBlueIADS = false,
                    includeRedInRadio = false,
                    includeBlueInRadio = false,
                    debugRED = false,
                    debugBLUE = false,
                    adjustGoLiveRange = true,
                    adjustGoLiveRange_SA5 = 80,
                },
            },
            IADS = {
                RED = {
                    Ewr = {
                        { dcsGroupName = "EWR-P14-UNIT" },
                        { dcsGroupName = "EWR-P37-UNIT" },
                    },
                    Sam = {
                        { dcsGroupName = "0077 | LOBSTER (SAM)" },
                        { dcsGroupName = "0078 | BARLOCK SA5 (SAM)" },
                    },
                    CommandCenter = {},
                    SamAsEwr = {},
                },
                BLUE = { Ewr = {}, Sam = {}, CommandCenter = {}, SamAsEwr = {} },
            },
            AWACs = {},
        }
    """)
    lua.execute(SKYNET_CONFIG.read_text(encoding="utf-8-sig"))

    infos = list(lua.globals()._env_infos.values())
    rejected = [m for m in infos if "can not handle" in m]
    assert rejected == [], f"Unexpected Skynet rejections: {rejected}"

    res = lua.eval("""
        (function()
            local redIADS = _created_iads["IADS"]
            local sa5_lobster = redIADS:getSAMSiteByGroupName("0077 | LOBSTER (SAM)")
            local sa5_barlock = redIADS:getSAMSiteByGroupName("0078 | BARLOCK SA5 (SAM)")
            local ew_p14 = redIADS:getEarlyWarningRadarByUnitName("EWR-P14-UNIT")
            local ew_p37 = redIADS:getEarlyWarningRadarByUnitName("EWR-P37-UNIT")
            return {
                lobster_nato = sa5_lobster and sa5_lobster:getNatoName() or nil,
                lobster_sr = sa5_lobster and #sa5_lobster:getSearchRadars() or 0,
                lobster_tr = sa5_lobster and #sa5_lobster:getTrackingRadars() or 0,
                lobster_ln = sa5_lobster and #sa5_lobster:getLaunchers() or 0,
                lobster_golive = sa5_lobster and sa5_lobster:getGoLiveRangeInPercent() or 0,
                barlock_nato = sa5_barlock and sa5_barlock:getNatoName() or nil,
                barlock_sr = sa5_barlock and #sa5_barlock:getSearchRadars() or 0,
                barlock_sr_range = sa5_barlock and sa5_barlock:getSearchRadars()[1]:getMaxRangeFindingTarget() or 0,
                ew_p14_nato = ew_p14 and ew_p14:getNatoName() or nil,
                ew_p14_harm = ew_p14 and ew_p14:getHARMDetectionChance() or 0,
                ew_p37_nato = ew_p37 and ew_p37:getNatoName() or nil,
                ew_p37_harm = ew_p37 and ew_p37:getHARMDetectionChance() or 0,
                ew_p37_range = ew_p37 and ew_p37:getSearchRadars()[1]:getMaxRangeFindingTarget() or 0,
            }
        end)()
    """)
    assert res["lobster_nato"] == "SA-5"
    assert res["lobster_sr"] == 1
    assert res["lobster_tr"] == 1
    assert res["lobster_ln"] == 1
    assert res["lobster_golive"] == 80
    assert res["barlock_nato"] == "SA-5"
    assert res["barlock_sr"] == 1
    assert res["barlock_sr_range"] == 350000
    assert res["ew_p14_nato"] == "Tall King"
    assert res["ew_p14_harm"] == 60
    assert res["ew_p37_nato"] == "Bar Lock"
    assert res["ew_p37_harm"] == 60
    assert res["ew_p37_range"] == 350000
