from typing import Set

from dcs import task
from dcs.planes import PlaneType
from dcs.weapons_data import Weapons

from game.modsupport import planemod
from pydcs_extensions.weapon_injector import inject_weapons


class F15EXWeapons:
    F15EX_AIM_200A = {
        "clsid": "{AIM-200A}",
        "name": "AIM-200A - Active Radar AAM",
        "weight": 157.85,
    }
    F15EX_AIM_9X2 = {
        "clsid": "{AIM-9X2}",
        "name": "AIM-9X-2 Sidewinder IR AAM",
        "weight": 85.5,
    }
    F15EX_AIM200_4XRACK = {
        "clsid": "{AIM200-4XRACK}",
        "name": "BRU-61C - 4 x AIM-200A - Active Radar AAM",
        "weight": 681.4,
    }
    F15EX_AMBER_2xAIM120C5 = {
        "clsid": "{AMBER_2xAIM120C5}",
        "name": "AMBER 2x AIM-120C-5 AMRAAM - Active Radar AAM",
        "weight": 372.96,
    }
    F15EX_AMBER_2xAIM120C7 = {
        "clsid": "{AMBER_2xAIM120C7}",
        "name": "AMBER 2x AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 372.96,
    }
    F15EX_AMBER_2xAIM120C8 = {
        "clsid": "{AMBER_2xAIM120C8}",
        "name": "AMBER 2x AIM-120C-8 AMRAAM - Active Radar AAM",
        "weight": 383.4482,
    }
    F15EX_AMBER_2xAIM120D_P3I = {
        "clsid": "{AMBER_2xAIM120D_P3I}",
        "name": "AMBER 2x AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 374.8,
    }
    F15EX_AMBER_2xAIM120D = {
        "clsid": "{AMBER_2xAIM120D}",
        "name": "AMBER 2x AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 374.8,
    }
    F15EX_AMBER_2xAIM260A = {
        "clsid": "{AMBER_2xAIM260A}",
        "name": "AMBER 2x AIM-260A - Active Radar AAM",
        "weight": 405.6,
    }
    F15EX_ASG_34_LegionPod = {
        "clsid": "{ASG-34_LegionPod}",
        "name": "AN/ASG-34 Legion IRST Pod (Cosmetic)",
        "weight": 208,
    }
    F15EX_AIM_120C5_IN_O = {
        "clsid": "{F-15EX_AIM-120C5_IN_O}",
        "name": "2 x AIM-120C AMRAAM - Active Radar AAM",
        "weight": 324.8,
    }
    F15EX_AIM_120C5_IN = {
        "clsid": "{F-15EX_AIM-120C5_IN}",
        "name": "2 x AIM-120C AMRAAM - Active Radar AAM",
        "weight": 324.8,
    }
    F15EX_AIM_120C7_IN_O = {
        "clsid": "{F-15EX_AIM-120C7_IN_O}",
        "name": "2x AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 322.96,
    }
    F15EX_AIM_120C7_IN = {
        "clsid": "{F-15EX_AIM-120C7_IN}",
        "name": "2x AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 322.96,
    }
    F15EX_AIM_120C8_IN_O = {
        "clsid": "{F-15EX_AIM-120C8_IN_O}",
        "name": "2x AIM-120C-8 AMRAAM - Active Radar AAM",
        "weight": 333.4482,
    }
    F15EX_AIM_120C8_IN = {
        "clsid": "{F-15EX_AIM-120C8_IN}",
        "name": "2x AIM-120C-8 AMRAAM - Active Radar AAM",
        "weight": 333.4482,
    }
    F15EX_AIM_120D3_IN_O = {
        "clsid": "{F-15EX_AIM-120D3_IN_O}",
        "name": "2x AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 324.8,
    }
    F15EX_AIM_120D3_IN = {
        "clsid": "{F-15EX_AIM-120D3_IN}",
        "name": "2x AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 324.8,
    }
    F15EX_AIM_120D_IN_O = {
        "clsid": "{F-15EX_AIM-120D_IN_O}",
        "name": "2x AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 324.8,
    }
    F15EX_AIM_120D_IN = {
        "clsid": "{F-15EX_AIM-120D_IN}",
        "name": "2x AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 324.8,
    }
    F15EX_AIM_260A_IN_O = {
        "clsid": "{F-15EX_AIM-260A_IN_O}",
        "name": "2x AIM-260A - Active Radar AAM",
        "weight": 355.6,
    }
    F15EX_AIM_260A_IN = {
        "clsid": "{F-15EX_AIM-260A_IN}",
        "name": "2x AIM-260A - Active Radar AAM",
        "weight": 355.6,
    }
    F15EX_AIM_9X_IN_O = {
        "clsid": "{F-15EX_AIM-9X_IN_O}",
        "name": "2x AIM-9X-2 Sidewinder IR AAM",
        "weight": 171,
    }
    F15EX_AIM_9X_IN = {
        "clsid": "{F-15EX_AIM-9X_IN}",
        "name": "2x AIM-9X-2 Sidewinder IR AAM",
        "weight": 171,
    }
    F15EX_AIM_9X_O = {
        "clsid": "{F-15EX_AIM-9X_O}",
        "name": "2x AIM-9X-2 Sidewinder IR AAM",
        "weight": 321,
    }
    F15EX_AIM120C_CFT = {
        "clsid": "{F-15EX_AIM120C_CFT}",
        "name": "2 x AIM-120C AMRAAM - Active Radar AAM",
        "weight": 324.8,
    }
    F15EX_AIM120C_TANDEM_L = {
        "clsid": "{F-15EX_AIM120C_TANDEM_L}",
        "name": "2 x AIM-120C AMRAAM - Active Radar AAM",
        "weight": 324.8,
    }
    F15EX_AIM120C_TANDEM_R = {
        "clsid": "{F-15EX_AIM120C_TANDEM_R}",
        "name": "2 x AIM-120C AMRAAM - Active Radar AAM",
        "weight": 324.8,
    }
    F15EX_MAWS_Legion = {
        "clsid": "{F-15EX_MAWS_Legion}",
        "name": "AN/ASG-34 Legion IRST Pod + F-15EX Fairings",
        "weight": 349,
    }
    F15EX_MAWS_Litening = {
        "clsid": "{F-15EX_MAWS_Litening}",
        "name": "AN/AAQ-28 Litening Targeting Pod + F-15EX Fairings",
        "weight": 349,
    }
    F15EX_MAWS_Sniper = {
        "clsid": "{F-15EX_MAWS_Sniper}",
        "name": "AN/AAQ-33 Sniper XR Targeting Pod + F-15EX Fairings",
        "weight": 349,
    }
    F15EX_MAWS = {
        "clsid": "{F-15EX_MAWS}",
        "name": "F-15EX Fairings",
        "weight": 150,
    }
    F15EX_2xAIM_120C_5 = {
        "clsid": "{F15EX_2xAIM-120C-5}",
        "name": "2 x AIM-120C AMRAAM - Active Radar AAM",
        "weight": 374.8,
    }
    F15EX_2xAIM_120C_7 = {
        "clsid": "{F15EX_2xAIM-120C-7}",
        "name": "2x AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 372.96,
    }
    F15EX_2xAIM_120C_8 = {
        "clsid": "{F15EX_2xAIM-120C-8}",
        "name": "2x AIM-120C-8 AMRAAM - Active Radar AAM",
        "weight": 383.4482,
    }
    F15EX_2xAIM_120D_3 = {
        "clsid": "{F15EX_2xAIM-120D-3}",
        "name": "2x AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 374.8,
    }
    F15EX_2xAIM_120D = {
        "clsid": "{F15EX_2xAIM-120D}",
        "name": "2x AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 374.8,
    }
    F15EX_2xAIM_260A = {
        "clsid": "{F15EX_2xAIM-260A}",
        "name": "2x AIM-260A - Active Radar AAM",
        "weight": 405.6,
    }
    F15EX_AIM_120C_5_CFT_A = {
        "clsid": "{F15EX_AIM-120C-5_CFT_A}",
        "name": "AIM-120C-5 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_5_CFT_F = {
        "clsid": "{F15EX_AIM-120C-5_CFT_F}",
        "name": "AIM-120C-5 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_5_CFT_RA = {
        "clsid": "{F15EX_AIM-120C-5_CFT_RA}",
        "name": "AIM-120C-5 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_5_FUS_LA = {
        "clsid": "{F15EX_AIM-120C-5_FUS_LA}",
        "name": "AIM-120C-5 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_5_FUS_LF = {
        "clsid": "{F15EX_AIM-120C-5_FUS_LF}",
        "name": "AIM-120C-5 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_5_FUS_RA = {
        "clsid": "{F15EX_AIM-120C-5_FUS_RA}",
        "name": "AIM-120C-5 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_5_FUS_RF = {
        "clsid": "{F15EX_AIM-120C-5_FUS_RF}",
        "name": "AIM-120C-5 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_5_STA11A = {
        "clsid": "{F15EX_AIM-120C-5_STA11A}",
        "name": "AIM-120C-5 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_5_STA11B = {
        "clsid": "{F15EX_AIM-120C-5_STA11B}",
        "name": "AIM-120C-5 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_5_STA2A = {
        "clsid": "{F15EX_AIM-120C-5_STA2A}",
        "name": "AIM-120C-5 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_5_STA2B = {
        "clsid": "{F15EX_AIM-120C-5_STA2B}",
        "name": "AIM-120C-5 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_5 = {
        "clsid": "{F15EX_AIM-120C-5}",
        "name": "AIM-120C-5 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_7_CFT_A = {
        "clsid": "{F15EX_AIM-120C-7_CFT_A}",
        "name": "AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_7_CFT_F = {
        "clsid": "{F15EX_AIM-120C-7_CFT_F}",
        "name": "AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_7_CFT_RA = {
        "clsid": "{F15EX_AIM-120C-7_CFT_RA}",
        "name": "AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_7_FUS_LA = {
        "clsid": "{F15EX_AIM-120C-7_FUS_LA}",
        "name": "AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_7_FUS_LF = {
        "clsid": "{F15EX_AIM-120C-7_FUS_LF}",
        "name": "AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_7_FUS_RA = {
        "clsid": "{F15EX_AIM-120C-7_FUS_RA}",
        "name": "AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_7_FUS_RF = {
        "clsid": "{F15EX_AIM-120C-7_FUS_RF}",
        "name": "AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_7_STA11A = {
        "clsid": "{F15EX_AIM-120C-7_STA11A}",
        "name": "AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_7_STA11B = {
        "clsid": "{F15EX_AIM-120C-7_STA11B}",
        "name": "AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_7_STA2A = {
        "clsid": "{F15EX_AIM-120C-7_STA2A}",
        "name": "AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_7_STA2B = {
        "clsid": "{F15EX_AIM-120C-7_STA2B}",
        "name": "AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_7 = {
        "clsid": "{F15EX_AIM-120C-7}",
        "name": "AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F15EX_AIM_120C_8_CFT_A = {
        "clsid": "{F15EX_AIM-120C-8_CFT_A}",
        "name": "AIM-120C-8 AMRAAM - Active Radar AAM",
        "weight": 166.7241,
    }
    F15EX_AIM_120C_8_CFT_F = {
        "clsid": "{F15EX_AIM-120C-8_CFT_F}",
        "name": "AIM-120C-8 AMRAAM - Active Radar AAM",
        "weight": 166.7241,
    }
    F15EX_AIM_120C_8_CFT_RA = {
        "clsid": "{F15EX_AIM-120C-8_CFT_RA}",
        "name": "AIM-120C-8 AMRAAM - Active Radar AAM",
        "weight": 166.7241,
    }
    F15EX_AIM_120C_8_FUS_LA = {
        "clsid": "{F15EX_AIM-120C-8_FUS_LA}",
        "name": "AIM-120C-8 AMRAAM - Active Radar AAM",
        "weight": 166.7241,
    }
    F15EX_AIM_120C_8_FUS_LF = {
        "clsid": "{F15EX_AIM-120C-8_FUS_LF}",
        "name": "AIM-120C-8 AMRAAM - Active Radar AAM",
        "weight": 166.7241,
    }
    F15EX_AIM_120C_8_FUS_RA = {
        "clsid": "{F15EX_AIM-120C-8_FUS_RA}",
        "name": "AIM-120C-8 AMRAAM - Active Radar AAM",
        "weight": 166.7241,
    }
    F15EX_AIM_120C_8_FUS_RF = {
        "clsid": "{F15EX_AIM-120C-8_FUS_RF}",
        "name": "AIM-120C-8 AMRAAM - Active Radar AAM",
        "weight": 166.7241,
    }
    F15EX_AIM_120C_8_STA11A = {
        "clsid": "{F15EX_AIM-120C-8_STA11A}",
        "name": "AIM-120C-8 AMRAAM - Active Radar AAM",
        "weight": 166.7241,
    }
    F15EX_AIM_120C_8_STA11B = {
        "clsid": "{F15EX_AIM-120C-8_STA11B}",
        "name": "AIM-120C-8 AMRAAM - Active Radar AAM",
        "weight": 166.7241,
    }
    F15EX_AIM_120C_8_STA2A = {
        "clsid": "{F15EX_AIM-120C-8_STA2A}",
        "name": "AIM-120C-8 AMRAAM - Active Radar AAM",
        "weight": 166.7241,
    }
    F15EX_AIM_120C_8_STA2B = {
        "clsid": "{F15EX_AIM-120C-8_STA2B}",
        "name": "AIM-120C-8 AMRAAM - Active Radar AAM",
        "weight": 166.7241,
    }
    F15EX_AIM_120C_8 = {
        "clsid": "{F15EX_AIM-120C-8}",
        "name": "AIM-120C-8 - AMRAAM - Active Radar AAM",
        "weight": 166.7241,
    }
    F15EX_AIM_120D_3_CFT_A = {
        "clsid": "{F15EX_AIM-120D-3_CFT_A}",
        "name": "AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 165,
    }
    F15EX_AIM_120D_3_CFT_F = {
        "clsid": "{F15EX_AIM-120D-3_CFT_F}",
        "name": "AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 165,
    }
    F15EX_AIM_120D_3_CFT_RA = {
        "clsid": "{F15EX_AIM-120D-3_CFT_RA}",
        "name": "AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 165,
    }
    F15EX_AIM_120D_3_FUS_LA = {
        "clsid": "{F15EX_AIM-120D-3_FUS_LA}",
        "name": "AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 165,
    }
    F15EX_AIM_120D_3_FUS_LF = {
        "clsid": "{F15EX_AIM-120D-3_FUS_LF}",
        "name": "AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 165,
    }
    F15EX_AIM_120D_3_FUS_RA = {
        "clsid": "{F15EX_AIM-120D-3_FUS_RA}",
        "name": "AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 165,
    }
    F15EX_AIM_120D_3_FUS_RF = {
        "clsid": "{F15EX_AIM-120D-3_FUS_RF}",
        "name": "AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 165,
    }
    F15EX_AIM_120D_3_STA11A = {
        "clsid": "{F15EX_AIM-120D-3_STA11A}",
        "name": "AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 165,
    }
    F15EX_AIM_120D_3_STA11B = {
        "clsid": "{F15EX_AIM-120D-3_STA11B}",
        "name": "AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 165,
    }
    F15EX_AIM_120D_3_STA2A = {
        "clsid": "{F15EX_AIM-120D-3_STA2A}",
        "name": "AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 165,
    }
    F15EX_AIM_120D_3_STA2B = {
        "clsid": "{F15EX_AIM-120D-3_STA2B}",
        "name": "AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 165,
    }
    F15EX_AIM_120D_3 = {
        "clsid": "{F15EX_AIM-120D-3}",
        "name": "AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 162.4,
    }
    F15EX_AIM_120D_CFT_A = {
        "clsid": "{F15EX_AIM-120D_CFT_A}",
        "name": "AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 162.4,
    }
    F15EX_AIM_120D_CFT_F = {
        "clsid": "{F15EX_AIM-120D_CFT_F}",
        "name": "AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 162.4,
    }
    F15EX_AIM_120D_CFT_RA = {
        "clsid": "{F15EX_AIM-120D_CFT_RA}",
        "name": "AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 162.4,
    }
    F15EX_AIM_120D_FUS_LA = {
        "clsid": "{F15EX_AIM-120D_FUS_LA}",
        "name": "AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 162.4,
    }
    F15EX_AIM_120D_FUS_LF = {
        "clsid": "{F15EX_AIM-120D_FUS_LF}",
        "name": "AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 162.4,
    }
    F15EX_AIM_120D_FUS_RA = {
        "clsid": "{F15EX_AIM-120D_FUS_RA}",
        "name": "AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 162.4,
    }
    F15EX_AIM_120D_FUS_RF = {
        "clsid": "{F15EX_AIM-120D_FUS_RF}",
        "name": "AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 162.4,
    }
    F15EX_AIM_120D_STA11A = {
        "clsid": "{F15EX_AIM-120D_STA11A}",
        "name": "AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 162.4,
    }
    F15EX_AIM_120D_STA11B = {
        "clsid": "{F15EX_AIM-120D_STA11B}",
        "name": "AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 162.4,
    }
    F15EX_AIM_120D_STA2A = {
        "clsid": "{F15EX_AIM-120D_STA2A}",
        "name": "AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 162.4,
    }
    F15EX_AIM_120D_STA2B = {
        "clsid": "{F15EX_AIM-120D_STA2B}",
        "name": "AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 162.4,
    }
    F15EX_AIM_120D = {
        "clsid": "{F15EX_AIM-120D}",
        "name": "AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 162.4,
    }
    F15EX_AIM_174B_CFT = {
        "clsid": "{F15EX_AIM-174B_CFT}",
        "name": "AIM-174B Gunslinger - Active Radar ULRAAM (CFT)",
        "weight": 860,
    }
    F15EX_AIM_174B = {
        "clsid": "{F15EX_AIM-174B}",
        "name": "AIM-174B Gunslinger - Active Radar ULRAAM",
        "weight": 910,
    }
    F15EX_AIM_200A_CFT_A = {
        "clsid": "{F15EX_AIM-200A_CFT_A}",
        "name": "AIM-200A - Active Radar AAM",
        "weight": 157.85,
    }
    F15EX_AIM_200A_CFT_F = {
        "clsid": "{F15EX_AIM-200A_CFT_F}",
        "name": "AIM-200A - Active Radar AAM",
        "weight": 157.85,
    }
    F15EX_AIM_200A_CFT_RA = {
        "clsid": "{F15EX_AIM-200A_CFT_RA}",
        "name": "AIM-200A - Active Radar AAM",
        "weight": 157.85,
    }
    F15EX_AIM_200A_FUS_LA = {
        "clsid": "{F15EX_AIM-200A_FUS_LA}",
        "name": "AIM-200A - Active Radar AAM",
        "weight": 157.85,
    }
    F15EX_AIM_200A_FUS_LF = {
        "clsid": "{F15EX_AIM-200A_FUS_LF}",
        "name": "AIM-200A - Active Radar AAM",
        "weight": 157.85,
    }
    F15EX_AIM_200A_FUS_RA = {
        "clsid": "{F15EX_AIM-200A_FUS_RA}",
        "name": "AIM-200A - Active Radar AAM",
        "weight": 157.85,
    }
    F15EX_AIM_200A_FUS_RF = {
        "clsid": "{F15EX_AIM-200A_FUS_RF}",
        "name": "AIM-200A - Active Radar AAM",
        "weight": 157.85,
    }
    F15EX_AIM_260A_CFT_A = {
        "clsid": "{F15EX_AIM-260A_CFT_A}",
        "name": "AIM-260A - Active Radar AAM",
        "weight": 177.8,
    }
    F15EX_AIM_260A_CFT_F = {
        "clsid": "{F15EX_AIM-260A_CFT_F}",
        "name": "AIM-260A - Active Radar AAM",
        "weight": 177.8,
    }
    F15EX_AIM_260A_CFT_RA = {
        "clsid": "{F15EX_AIM-260A_CFT_RA}",
        "name": "AIM-260A - Active Radar AAM",
        "weight": 177.8,
    }
    F15EX_AIM_260A_FUS_LA = {
        "clsid": "{F15EX_AIM-260A_FUS_LA}",
        "name": "AIM-260A - Active Radar AAM",
        "weight": 177.8,
    }
    F15EX_AIM_260A_FUS_LF = {
        "clsid": "{F15EX_AIM-260A_FUS_LF}",
        "name": "AIM-260A - Active Radar AAM",
        "weight": 177.8,
    }
    F15EX_AIM_260A_FUS_RA = {
        "clsid": "{F15EX_AIM-260A_FUS_RA}",
        "name": "AIM-260A - Active Radar AAM",
        "weight": 177.8,
    }
    F15EX_AIM_260A_FUS_RF = {
        "clsid": "{F15EX_AIM-260A_FUS_RF}",
        "name": "AIM-260A - Active Radar AAM",
        "weight": 177.8,
    }
    F15EX_AIM_260A_STA11A = {
        "clsid": "{F15EX_AIM-260A_STA11A}",
        "name": "AIM-260A - Active Radar AAM",
        "weight": 177.8,
    }
    F15EX_AIM_260A_STA11B = {
        "clsid": "{F15EX_AIM-260A_STA11B}",
        "name": "AIM-260A - Active Radar AAM",
        "weight": 177.8,
    }
    F15EX_AIM_260A_STA2A = {
        "clsid": "{F15EX_AIM-260A_STA2A}",
        "name": "AIM-260A - Active Radar AAM",
        "weight": 177.8,
    }
    F15EX_AIM_260A_STA2B = {
        "clsid": "{F15EX_AIM-260A_STA2B}",
        "name": "AIM-260A - Active Radar AAM",
        "weight": 177.8,
    }
    F15EX_AIM_260A = {
        "clsid": "{F15EX_AIM-260A}",
        "name": "AIM-260A - Active Radar AAM",
        "weight": 177.8,
    }
    F15EX_AIM_9X_ED_STA11A = {
        "clsid": "{F15EX_AIM-9X-ED_STA11A}",
        "name": "AIM-9X Sidewinder IR AAM (ED)",
        "weight": 85.5,
    }
    F15EX_AIM_9X_ED_STA11B = {
        "clsid": "{F15EX_AIM-9X-ED_STA11B}",
        "name": "AIM-9X Sidewinder IR AAM (ED)",
        "weight": 85.5,
    }
    F15EX_AIM_9X_ED_STA2A = {
        "clsid": "{F15EX_AIM-9X-ED_STA2A}",
        "name": "AIM-9X Sidewinder IR AAM (ED)",
        "weight": 85.5,
    }
    F15EX_AIM_9X_ED_STA2B = {
        "clsid": "{F15EX_AIM-9X-ED_STA2B}",
        "name": "AIM-9X Sidewinder IR AAM (ED)",
        "weight": 85.5,
    }
    F15EX_AIM_9X_STA11A = {
        "clsid": "{F15EX_AIM-9X_STA11A}",
        "name": "AIM-9X-2 Sidewinder IR AAM",
        "weight": 85.5,
    }
    F15EX_AIM_9X_STA11B = {
        "clsid": "{F15EX_AIM-9X_STA11B}",
        "name": "AIM-9X-2 Sidewinder IR AAM",
        "weight": 85.5,
    }
    F15EX_AIM_9X_STA2A = {
        "clsid": "{F15EX_AIM-9X_STA2A}",
        "name": "AIM-9X-2 Sidewinder IR AAM",
        "weight": 85.5,
    }
    F15EX_AIM_9X_STA2B = {
        "clsid": "{F15EX_AIM-9X_STA2B}",
        "name": "AIM-9X-2 Sidewinder IR AAM",
        "weight": 85.5,
    }
    F15EX_LAU_115_2xAIM_120C_5 = {
        "clsid": "{F15EX_LAU_115_2xAIM-120C-5}",
        "name": "LAU-115 with 2 x LAU-127 AIM-120C-5 AMRAAM - Active Radar AAM",
        "weight": 372.96,
    }
    F15EX_LAU_115_2xAIM_120C_7 = {
        "clsid": "{F15EX_LAU_115_2xAIM-120C-7}",
        "name": "LAU-115 with 2 x LAU-127 AIM-120C-7 AMRAAM - Active Radar AAM",
        "weight": 372.96,
    }
    F15EX_LAU_115_2xAIM_120C_8 = {
        "clsid": "{F15EX_LAU_115_2xAIM-120C-8}",
        "name": "LAU-115 with 2 x LAU-127 AIM-120C-8 AMRAAM - Active Radar AAM",
        "weight": 383.4482,
    }
    F15EX_LAU_115_2xAIM_120D_3 = {
        "clsid": "{F15EX_LAU_115_2xAIM-120D-3}",
        "name": "LAU-115 with 2 x LAU-127 AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 374.8,
    }
    F15EX_LAU_115_2xAIM_120D = {
        "clsid": "{F15EX_LAU_115_2xAIM-120D}",
        "name": "LAU-115 with 2 x LAU-127 AIM-120D P3I AMRAAM - Active Radar AAM",
        "weight": 374.8,
    }
    F15EX_LAU_115_2xAIM_260A = {
        "clsid": "{F15EX_LAU_115_2xAIM-260A}",
        "name": "2x AIM-260A - Active Radar AAM",
        "weight": 405.6,
    }
    F15EX_PYTHON_5_STA11A = {
        "clsid": "{F15EX_PYTHON-5_STA11A}",
        "name": "Python-5 IR AAM",
        "weight": 105,
    }
    F15EX_PYTHON_5_STA11B = {
        "clsid": "{F15EX_PYTHON-5_STA11B}",
        "name": "Python-5 IR AAM",
        "weight": 105,
    }
    F15EX_PYTHON_5_STA2A = {
        "clsid": "{F15EX_PYTHON-5_STA2A}",
        "name": "Python-5 IR AAM",
        "weight": 105,
    }
    F15EX_PYTHON_5_STA2B = {
        "clsid": "{F15EX_PYTHON-5_STA2B}",
        "name": "Python-5 IR AAM",
        "weight": 105,
    }
    F15EX_F15IA_PYTHON_5_IN_O = {
        "clsid": "{F15IA_PYTHON-5_IN_O}",
        "name": "2 x Python-5 IR AAM",
        "weight": 210,
    }
    F15EX_F15IA_PYTHON_5_IN = {
        "clsid": "{F15IA_PYTHON-5_IN}",
        "name": "2 x Python-5 IR AAM",
        "weight": 210,
    }
    F15EX_F15IA_PYTHON_5 = {
        "clsid": "{F15IA_PYTHON-5}",
        "name": "2 x Python-5 IR AAM",
        "weight": 315,
    }
    F15EX_F15_AIM_9X = {
        "clsid": "{F15_AIM-9X}",
        "name": "AIM-9X F-15",
        "weight": 86.5,
    }
    F15EX_F15_PYTHON_5 = {
        "clsid": "{F15_PYTHON-5}",
        "name": "Python-5 IR AAM",
        "weight": 105,
    }
    F15EX_LAU_115_2xAIM_9X_2 = {
        "clsid": "{LAU_115_2xAIM-9X-2}",
        "name": "2x AIM-9X-2 Sidewinder IR AAM",
        "weight": 221,
    }
    F15EX_LAU_127_AIM_9X_2 = {
        "clsid": "{LAU_127_AIM-9X-2}",
        "name": "LAU-127 AIM-9X Block II Sidewinder",
        "weight": 135.5,
    }
    F15EX_OUTER_AIM_9X = {
        "clsid": "{OUTER_AIM-9X}",
        "name": "Outer Wing Launcher 2* AIM-9X",
        "weight": 321,
    }
    F15EX_SP_LAU127_AIM_120C_5 = {
        "clsid": "{SP_LAU127_AIM-120C-5}",
        "name": "LAU-127 AIM-120C-5 AMRAAM",
        "weight": 211.48,
    }
    F15EX_SP_LAU127_AIM_120C_7 = {
        "clsid": "{SP_LAU127_AIM-120C-7}",
        "name": "LAU-127 AIM-120C-7 AMRAAM",
        "weight": 211.48,
    }
    F15EX_SP_LAU127_AIM_120C_8 = {
        "clsid": "{SP_LAU127_AIM-120C-8}",
        "name": "LAU-127 AIM-120C-8 AMRAAM",
        "weight": 216.7241,
    }
    F15EX_SP_LAU127_AIM_120D_3 = {
        "clsid": "{SP_LAU127_AIM-120D-3}",
        "name": "LAU-127 AIM-120D-3 AMRAAM",
        "weight": 212.4,
    }
    F15EX_SP_LAU127_AIM_120D = {
        "clsid": "{SP_LAU127_AIM-120D}",
        "name": "LAU-127 AIM-120D P3I AMRAAM",
        "weight": 212.4,
    }
    F15EX_SP_LAU127_AIM_260A = {
        "clsid": "{SP_LAU127_AIM-260A}",
        "name": "LAU-127 AIM-260A JATM",
        "weight": 227.8,
    }
    F15EX_f15ex_AIM_9X = {
        "clsid": "{f15ex_AIM-9X}",
        "name": "2 x AIM-9X Sidewinder IR AAM",
        "weight": 171,
    }


inject_weapons(F15EXWeapons)


@planemod
class F15EX(PlaneType):
    id = "F15EX"
    flyable = True
    height = 5.63
    width = 13.05
    length = 19.43
    fuel_max = 6146
    max_speed = 2664
    chaff = 120
    flare = 120
    charge_total = 360
    chaff_charge_size = 1
    flare_charge_size = 2
    eplrs = True
    category = "Interceptor"
    radio_frequency = 127.5
    livery_name = "F-15EX"

    class Pylon1:
        F15EX_2xAIM_260A = (1, F15EXWeapons.F15EX_2xAIM_260A)
        F15EX_2xAIM_120D_3 = (1, F15EXWeapons.F15EX_2xAIM_120D_3)
        F15EX_2xAIM_120D = (1, F15EXWeapons.F15EX_2xAIM_120D)
        F15EX_2xAIM_120C_8 = (1, F15EXWeapons.F15EX_2xAIM_120C_8)
        F15EX_2xAIM_120C_7 = (1, F15EXWeapons.F15EX_2xAIM_120C_7)
        F15EX_2xAIM_120C_5 = (1, F15EXWeapons.F15EX_2xAIM_120C_5)
        F15EX_AIM_9X_O = (1, F15EXWeapons.F15EX_AIM_9X_O)

    class Pylon2:
        Fuel_tank_610_gal_ = (2, Weapons.Fuel_tank_610_gal_)
        Fuel_tank_610_gal__Empty_ = (2, Weapons.Fuel_tank_610_gal__Empty_)
        F15EX_LAU_115_2xAIM_260A = (2, F15EXWeapons.F15EX_LAU_115_2xAIM_260A)
        F15EX_LAU_115_2xAIM_120C_7 = (2, F15EXWeapons.F15EX_LAU_115_2xAIM_120C_7)
        F15EX_LAU_115_2xAIM_120C_8 = (2, F15EXWeapons.F15EX_LAU_115_2xAIM_120C_8)
        F15EX_LAU_115_2xAIM_120D_3 = (2, F15EXWeapons.F15EX_LAU_115_2xAIM_120D_3)
        F15EX_LAU_115_2xAIM_120D = (2, F15EXWeapons.F15EX_LAU_115_2xAIM_120D)
        F15EX_LAU_115_2xAIM_120C_5 = (2, F15EXWeapons.F15EX_LAU_115_2xAIM_120C_5)
        F15EX_AIM_174B = (2, F15EXWeapons.F15EX_AIM_174B)

    class Pylon3:
        F15EX_AIM_120C_8_STA2A = (3, F15EXWeapons.F15EX_AIM_120C_8_STA2A)
        F15EX_AIM_120C_7_STA2A = (3, F15EXWeapons.F15EX_AIM_120C_7_STA2A)
        F15EX_AIM_120C_5_STA2A = (3, F15EXWeapons.F15EX_AIM_120C_5_STA2A)
        F15EX_AIM_120D_3_STA2A = (3, F15EXWeapons.F15EX_AIM_120D_3_STA2A)
        F15EX_AIM_120D_STA2A = (3, F15EXWeapons.F15EX_AIM_120D_STA2A)
        F15EX_AIM_260A_STA2A = (3, F15EXWeapons.F15EX_AIM_260A_STA2A)
        F15EX_AIM_9X_STA2A = (3, F15EXWeapons.F15EX_AIM_9X_STA2A)
        F15EX_AIM_9X_ED_STA2A = (3, F15EXWeapons.F15EX_AIM_9X_ED_STA2A)

    class Pylon4:
        F15EX_AIM_120C_8_STA2B = (4, F15EXWeapons.F15EX_AIM_120C_8_STA2B)
        F15EX_AIM_120C_7_STA2B = (4, F15EXWeapons.F15EX_AIM_120C_7_STA2B)
        F15EX_AIM_120C_5_STA2B = (4, F15EXWeapons.F15EX_AIM_120C_5_STA2B)
        F15EX_AIM_120D_3_STA2B = (4, F15EXWeapons.F15EX_AIM_120D_3_STA2B)
        F15EX_AIM_120D_STA2B = (4, F15EXWeapons.F15EX_AIM_120D_STA2B)
        F15EX_AIM_260A_STA2B = (4, F15EXWeapons.F15EX_AIM_260A_STA2B)
        F15EX_AIM_9X_STA2B = (4, F15EXWeapons.F15EX_AIM_9X_STA2B)
        F15EX_AIM_9X_ED_STA2B = (4, F15EXWeapons.F15EX_AIM_9X_ED_STA2B)

    class Pylon5:
        F15EX_AIM_120C_8_FUS_LF = (5, F15EXWeapons.F15EX_AIM_120C_8_FUS_LF)
        F15EX_AIM_120C_7_FUS_LF = (5, F15EXWeapons.F15EX_AIM_120C_7_FUS_LF)
        F15EX_AIM_120C_5_FUS_LF = (5, F15EXWeapons.F15EX_AIM_120C_5_FUS_LF)
        F15EX_AIM_120D_3_FUS_LF = (5, F15EXWeapons.F15EX_AIM_120D_3_FUS_LF)
        F15EX_AIM_120D_FUS_LF = (5, F15EXWeapons.F15EX_AIM_120D_FUS_LF)
        F15EX_AIM_260A_FUS_LF = (5, F15EXWeapons.F15EX_AIM_260A_FUS_LF)
        F15EX_AIM_200A_FUS_LF = (5, F15EXWeapons.F15EX_AIM_200A_FUS_LF)

    class Pylon6:
        F15EX_AIM_120C_8_FUS_LA = (6, F15EXWeapons.F15EX_AIM_120C_8_FUS_LA)
        F15EX_AIM_120C_7_FUS_LA = (6, F15EXWeapons.F15EX_AIM_120C_7_FUS_LA)
        F15EX_AIM_120C_5_FUS_LA = (6, F15EXWeapons.F15EX_AIM_120C_5_FUS_LA)
        F15EX_AIM_120D_3_FUS_LA = (6, F15EXWeapons.F15EX_AIM_120D_3_FUS_LA)
        F15EX_AIM_120D_FUS_LA = (6, F15EXWeapons.F15EX_AIM_120D_FUS_LA)
        F15EX_AIM_260A_FUS_LA = (6, F15EXWeapons.F15EX_AIM_260A_FUS_LA)
        F15EX_AIM_200A_FUS_LA = (6, F15EXWeapons.F15EX_AIM_200A_FUS_LA)

    class Pylon7:
        AN_AAQ_28_LITENING___Targeting_Pod_ = (
            7,
            Weapons.AN_AAQ_28_LITENING___Targeting_Pod_,
        )
        AN_AAQ_33___Advanced_Targeting_Pod = (
            7,
            Weapons.AN_AAQ_33___Advanced_Targeting_Pod,
        )
        AN_AAQ_14_LANTIRN_TGT_Pod = (7, Weapons.AN_AAQ_14_LANTIRN_TGT_Pod)

    class Pylon8:
        Fuel_tank_610_gal_ = (8, Weapons.Fuel_tank_610_gal_)
        Fuel_tank_610_gal__Empty_ = (8, Weapons.Fuel_tank_610_gal__Empty_)
        F15EX_ASG_34_LegionPod = (8, F15EXWeapons.F15EX_ASG_34_LegionPod)
        AN_AAQ_33___Advanced_Targeting_Pod = (
            8,
            Weapons.AN_AAQ_33___Advanced_Targeting_Pod,
        )

    class Pylon9:
        AN_AAQ_13_LANTIRN_NAV_POD = (9, Weapons.AN_AAQ_13_LANTIRN_NAV_POD)

    class Pylon10:
        F15EX_AIM_120C_8_FUS_RA = (10, F15EXWeapons.F15EX_AIM_120C_8_FUS_RA)
        F15EX_AIM_120C_7_FUS_RA = (10, F15EXWeapons.F15EX_AIM_120C_7_FUS_RA)
        F15EX_AIM_120C_5_FUS_RA = (10, F15EXWeapons.F15EX_AIM_120C_5_FUS_RA)
        F15EX_AIM_120D_3_FUS_RA = (10, F15EXWeapons.F15EX_AIM_120D_3_FUS_RA)
        F15EX_AIM_120D_FUS_RA = (10, F15EXWeapons.F15EX_AIM_120D_FUS_RA)
        F15EX_AIM_260A_FUS_RA = (10, F15EXWeapons.F15EX_AIM_260A_FUS_RA)
        F15EX_AIM_200A_FUS_RA = (10, F15EXWeapons.F15EX_AIM_200A_FUS_RA)

    class Pylon11:
        F15EX_AIM_120C_8_FUS_RF = (11, F15EXWeapons.F15EX_AIM_120C_8_FUS_RF)
        F15EX_AIM_120C_7_FUS_RF = (11, F15EXWeapons.F15EX_AIM_120C_7_FUS_RF)
        F15EX_AIM_120C_5_FUS_RF = (11, F15EXWeapons.F15EX_AIM_120C_5_FUS_RF)
        F15EX_AIM_120D_3_FUS_RF = (11, F15EXWeapons.F15EX_AIM_120D_3_FUS_RF)
        F15EX_AIM_120D_FUS_RF = (11, F15EXWeapons.F15EX_AIM_120D_FUS_RF)
        F15EX_AIM_260A_FUS_RF = (11, F15EXWeapons.F15EX_AIM_260A_FUS_RF)
        F15EX_AIM_200A_FUS_RF = (11, F15EXWeapons.F15EX_AIM_200A_FUS_RF)

    class Pylon12:
        F15EX_AIM_120C_8_STA11B = (12, F15EXWeapons.F15EX_AIM_120C_8_STA11B)
        F15EX_AIM_120C_7_STA11B = (12, F15EXWeapons.F15EX_AIM_120C_7_STA11B)
        F15EX_AIM_120C_5_STA11B = (12, F15EXWeapons.F15EX_AIM_120C_5_STA11B)
        F15EX_AIM_120D_3_STA11B = (12, F15EXWeapons.F15EX_AIM_120D_3_STA11B)
        F15EX_AIM_120D_STA11B = (12, F15EXWeapons.F15EX_AIM_120D_STA11B)
        F15EX_AIM_260A_STA11B = (12, F15EXWeapons.F15EX_AIM_260A_STA11B)
        F15EX_AIM_9X_STA11B = (12, F15EXWeapons.F15EX_AIM_9X_STA11B)
        F15EX_AIM_9X_ED_STA11B = (12, F15EXWeapons.F15EX_AIM_9X_ED_STA11B)

    class Pylon13:
        F15EX_AIM_120C_8_STA11A = (13, F15EXWeapons.F15EX_AIM_120C_8_STA11A)
        F15EX_AIM_120C_7_STA11A = (13, F15EXWeapons.F15EX_AIM_120C_7_STA11A)
        F15EX_AIM_120C_5_STA11A = (13, F15EXWeapons.F15EX_AIM_120C_5_STA11A)
        F15EX_AIM_120D_3_STA11A = (13, F15EXWeapons.F15EX_AIM_120D_3_STA11A)
        F15EX_AIM_120D_STA11A = (13, F15EXWeapons.F15EX_AIM_120D_STA11A)
        F15EX_AIM_260A_STA11A = (13, F15EXWeapons.F15EX_AIM_260A_STA11A)
        F15EX_AIM_9X_STA11A = (13, F15EXWeapons.F15EX_AIM_9X_STA11A)
        F15EX_AIM_9X_ED_STA11A = (13, F15EXWeapons.F15EX_AIM_9X_ED_STA11A)

    class Pylon14:
        Fuel_tank_610_gal_ = (14, Weapons.Fuel_tank_610_gal_)
        Fuel_tank_610_gal__Empty_ = (14, Weapons.Fuel_tank_610_gal__Empty_)
        F15EX_LAU_115_2xAIM_260A = (14, F15EXWeapons.F15EX_LAU_115_2xAIM_260A)
        F15EX_LAU_115_2xAIM_120C_7 = (14, F15EXWeapons.F15EX_LAU_115_2xAIM_120C_7)
        F15EX_LAU_115_2xAIM_120C_8 = (14, F15EXWeapons.F15EX_LAU_115_2xAIM_120C_8)
        F15EX_LAU_115_2xAIM_120D_3 = (14, F15EXWeapons.F15EX_LAU_115_2xAIM_120D_3)
        F15EX_LAU_115_2xAIM_120D = (14, F15EXWeapons.F15EX_LAU_115_2xAIM_120D)
        F15EX_LAU_115_2xAIM_120C_5 = (14, F15EXWeapons.F15EX_LAU_115_2xAIM_120C_5)
        F15EX_AIM_174B = (14, F15EXWeapons.F15EX_AIM_174B)

    class Pylon15:
        F15EX_AIM_9X_O = (15, F15EXWeapons.F15EX_AIM_9X_O)
        F15EX_2xAIM_260A = (15, F15EXWeapons.F15EX_2xAIM_260A)
        F15EX_2xAIM_120D_3 = (15, F15EXWeapons.F15EX_2xAIM_120D_3)
        F15EX_2xAIM_120D = (15, F15EXWeapons.F15EX_2xAIM_120D)
        F15EX_2xAIM_120C_8 = (15, F15EXWeapons.F15EX_2xAIM_120C_8)
        F15EX_2xAIM_120C_7 = (15, F15EXWeapons.F15EX_2xAIM_120C_7)
        F15EX_2xAIM_120C_5 = (15, F15EXWeapons.F15EX_2xAIM_120C_5)

    pylons: Set[int] = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15}

    tasks = [task.CAP, task.Escort, task.FighterSweep, task.Intercept]
    task_default = task.CAP


@planemod
class F15EX_CFT(PlaneType):
    id = "F15EX_CFT"
    flyable = True
    height = 5.63
    width = 13.05
    length = 19.43
    fuel_max = 10571
    max_speed = 2664
    chaff = 120
    flare = 120
    charge_total = 360
    chaff_charge_size = 1
    flare_charge_size = 2
    eplrs = True
    category = "Interceptor"
    radio_frequency = 127.5
    livery_name = "F-15EX_CFT"

    class Pylon1:
        F15EX_2xAIM_260A = (1, F15EXWeapons.F15EX_2xAIM_260A)
        F15EX_2xAIM_120D_3 = (1, F15EXWeapons.F15EX_2xAIM_120D_3)
        F15EX_2xAIM_120D = (1, F15EXWeapons.F15EX_2xAIM_120D)
        F15EX_2xAIM_120C_8 = (1, F15EXWeapons.F15EX_2xAIM_120C_8)
        F15EX_2xAIM_120C_7 = (1, F15EXWeapons.F15EX_2xAIM_120C_7)
        F15EX_2xAIM_120C_5 = (1, F15EXWeapons.F15EX_2xAIM_120C_5)
        F15EX_AIM_9X_O = (1, F15EXWeapons.F15EX_AIM_9X_O)

    class Pylon2:
        Fuel_tank_610_gal_ = (2, Weapons.Fuel_tank_610_gal_)
        Fuel_tank_610_gal__Empty_ = (2, Weapons.Fuel_tank_610_gal__Empty_)
        F15EX_LAU_115_2xAIM_260A = (2, F15EXWeapons.F15EX_LAU_115_2xAIM_260A)
        F15EX_LAU_115_2xAIM_120C_7 = (2, F15EXWeapons.F15EX_LAU_115_2xAIM_120C_7)
        F15EX_LAU_115_2xAIM_120C_8 = (2, F15EXWeapons.F15EX_LAU_115_2xAIM_120C_8)
        F15EX_LAU_115_2xAIM_120D_3 = (2, F15EXWeapons.F15EX_LAU_115_2xAIM_120D_3)
        F15EX_LAU_115_2xAIM_120D = (2, F15EXWeapons.F15EX_LAU_115_2xAIM_120D)
        F15EX_LAU_115_2xAIM_120C_5 = (2, F15EXWeapons.F15EX_LAU_115_2xAIM_120C_5)
        F15EX_AIM200_4XRACK = (2, F15EXWeapons.F15EX_AIM200_4XRACK)
        F15EX_AIM_174B = (2, F15EXWeapons.F15EX_AIM_174B)

    class Pylon3:
        F15EX_AIM_120C_8_STA2A = (3, F15EXWeapons.F15EX_AIM_120C_8_STA2A)
        F15EX_AIM_120C_7_STA2A = (3, F15EXWeapons.F15EX_AIM_120C_7_STA2A)
        F15EX_AIM_120C_5_STA2A = (3, F15EXWeapons.F15EX_AIM_120C_5_STA2A)
        F15EX_AIM_120D_3_STA2A = (3, F15EXWeapons.F15EX_AIM_120D_3_STA2A)
        F15EX_AIM_120D_STA2A = (3, F15EXWeapons.F15EX_AIM_120D_STA2A)
        F15EX_AIM_260A_STA2A = (3, F15EXWeapons.F15EX_AIM_260A_STA2A)
        F15EX_AIM_9X_STA2A = (3, F15EXWeapons.F15EX_AIM_9X_STA2A)
        F15EX_AIM_9X_ED_STA2A = (3, F15EXWeapons.F15EX_AIM_9X_ED_STA2A)

    class Pylon4:
        F15EX_AIM_120C_8_STA2B = (4, F15EXWeapons.F15EX_AIM_120C_8_STA2B)
        F15EX_AIM_120C_7_STA2B = (4, F15EXWeapons.F15EX_AIM_120C_7_STA2B)
        F15EX_AIM_120C_5_STA2B = (4, F15EXWeapons.F15EX_AIM_120C_5_STA2B)
        F15EX_AIM_120D_3_STA2B = (4, F15EXWeapons.F15EX_AIM_120D_3_STA2B)
        F15EX_AIM_120D_STA2B = (4, F15EXWeapons.F15EX_AIM_120D_STA2B)
        F15EX_AIM_260A_STA2B = (4, F15EXWeapons.F15EX_AIM_260A_STA2B)
        F15EX_AIM_9X_STA2B = (4, F15EXWeapons.F15EX_AIM_9X_STA2B)
        F15EX_AIM_9X_ED_STA2B = (4, F15EXWeapons.F15EX_AIM_9X_ED_STA2B)

    class Pylon5:
        F15EX_AMBER_2xAIM120C8 = (5, F15EXWeapons.F15EX_AMBER_2xAIM120C8)
        F15EX_AMBER_2xAIM120C7 = (5, F15EXWeapons.F15EX_AMBER_2xAIM120C7)
        F15EX_AMBER_2xAIM120C5 = (5, F15EXWeapons.F15EX_AMBER_2xAIM120C5)
        F15EX_AMBER_2xAIM120D = (5, F15EXWeapons.F15EX_AMBER_2xAIM120D)
        F15EX_AMBER_2xAIM120D_P3I = (5, F15EXWeapons.F15EX_AMBER_2xAIM120D_P3I)
        F15EX_AMBER_2xAIM260A = (5, F15EXWeapons.F15EX_AMBER_2xAIM260A)
        F15EX_AIM_120C_8_CFT_F = (5, F15EXWeapons.F15EX_AIM_120C_8_CFT_F)
        F15EX_AIM_120C_7_CFT_F = (5, F15EXWeapons.F15EX_AIM_120C_7_CFT_F)
        F15EX_AIM_120C_5_CFT_F = (5, F15EXWeapons.F15EX_AIM_120C_5_CFT_F)
        F15EX_AIM_120D_3_CFT_F = (5, F15EXWeapons.F15EX_AIM_120D_3_CFT_F)
        F15EX_AIM_120D_CFT_F = (5, F15EXWeapons.F15EX_AIM_120D_CFT_F)
        F15EX_AIM_260A_CFT_F = (5, F15EXWeapons.F15EX_AIM_260A_CFT_F)
        F15EX_AIM_200A_CFT_F = (5, F15EXWeapons.F15EX_AIM_200A_CFT_F)
        F15EX_AIM200_4XRACK = (5, F15EXWeapons.F15EX_AIM200_4XRACK)
        F15EX_AIM_174B_CFT = (5, F15EXWeapons.F15EX_AIM_174B_CFT)

    class Pylon6:
        F15EX_AMBER_2xAIM120C8 = (6, F15EXWeapons.F15EX_AMBER_2xAIM120C8)
        F15EX_AMBER_2xAIM120C7 = (6, F15EXWeapons.F15EX_AMBER_2xAIM120C7)
        F15EX_AMBER_2xAIM120C5 = (6, F15EXWeapons.F15EX_AMBER_2xAIM120C5)
        F15EX_AMBER_2xAIM120D = (6, F15EXWeapons.F15EX_AMBER_2xAIM120D)
        F15EX_AMBER_2xAIM120D_P3I = (6, F15EXWeapons.F15EX_AMBER_2xAIM120D_P3I)
        F15EX_AMBER_2xAIM260A = (6, F15EXWeapons.F15EX_AMBER_2xAIM260A)
        F15EX_AIM200_4XRACK = (6, F15EXWeapons.F15EX_AIM200_4XRACK)
        F15EX_AIM_120C_8_CFT_A = (6, F15EXWeapons.F15EX_AIM_120C_8_CFT_A)
        F15EX_AIM_120C_7_CFT_A = (6, F15EXWeapons.F15EX_AIM_120C_7_CFT_A)
        F15EX_AIM_120C_5_CFT_A = (6, F15EXWeapons.F15EX_AIM_120C_5_CFT_A)
        F15EX_AIM_120D_3_CFT_A = (6, F15EXWeapons.F15EX_AIM_120D_3_CFT_A)
        F15EX_AIM_120D_CFT_A = (6, F15EXWeapons.F15EX_AIM_120D_CFT_A)
        F15EX_AIM_260A_CFT_A = (6, F15EXWeapons.F15EX_AIM_260A_CFT_A)
        F15EX_AIM_200A_CFT_A = (6, F15EXWeapons.F15EX_AIM_200A_CFT_A)

    class Pylon7:
        AN_AAQ_28_LITENING___Targeting_Pod_ = (
            7,
            Weapons.AN_AAQ_28_LITENING___Targeting_Pod_,
        )
        AN_AAQ_33___Advanced_Targeting_Pod = (
            7,
            Weapons.AN_AAQ_33___Advanced_Targeting_Pod,
        )
        AN_AAQ_14_LANTIRN_TGT_Pod = (7, Weapons.AN_AAQ_14_LANTIRN_TGT_Pod)

    class Pylon8:
        F15EX_AMBER_2xAIM120C8 = (8, F15EXWeapons.F15EX_AMBER_2xAIM120C8)
        F15EX_AMBER_2xAIM120C7 = (8, F15EXWeapons.F15EX_AMBER_2xAIM120C7)
        F15EX_AMBER_2xAIM120C5 = (8, F15EXWeapons.F15EX_AMBER_2xAIM120C5)
        F15EX_AMBER_2xAIM120D = (8, F15EXWeapons.F15EX_AMBER_2xAIM120D)
        F15EX_AMBER_2xAIM120D_P3I = (8, F15EXWeapons.F15EX_AMBER_2xAIM120D_P3I)
        F15EX_AMBER_2xAIM260A = (8, F15EXWeapons.F15EX_AMBER_2xAIM260A)
        F15EX_AIM200_4XRACK = (8, F15EXWeapons.F15EX_AIM200_4XRACK)
        Fuel_tank_610_gal_ = (8, Weapons.Fuel_tank_610_gal_)
        Fuel_tank_610_gal__Empty_ = (8, Weapons.Fuel_tank_610_gal__Empty_)
        F15EX_ASG_34_LegionPod = (8, F15EXWeapons.F15EX_ASG_34_LegionPod)

    class Pylon9:
        AN_AAQ_13_LANTIRN_NAV_POD = (9, Weapons.AN_AAQ_13_LANTIRN_NAV_POD)

    class Pylon10:
        F15EX_AMBER_2xAIM120C8 = (10, F15EXWeapons.F15EX_AMBER_2xAIM120C8)
        F15EX_AMBER_2xAIM120C7 = (10, F15EXWeapons.F15EX_AMBER_2xAIM120C7)
        F15EX_AMBER_2xAIM120C5 = (10, F15EXWeapons.F15EX_AMBER_2xAIM120C5)
        F15EX_AMBER_2xAIM120D = (10, F15EXWeapons.F15EX_AMBER_2xAIM120D)
        F15EX_AMBER_2xAIM120D_P3I = (10, F15EXWeapons.F15EX_AMBER_2xAIM120D_P3I)
        F15EX_AMBER_2xAIM260A = (10, F15EXWeapons.F15EX_AMBER_2xAIM260A)
        F15EX_AIM200_4XRACK = (10, F15EXWeapons.F15EX_AIM200_4XRACK)
        F15EX_AIM_120C_8_CFT_RA = (10, F15EXWeapons.F15EX_AIM_120C_8_CFT_RA)
        F15EX_AIM_120C_7_CFT_RA = (10, F15EXWeapons.F15EX_AIM_120C_7_CFT_RA)
        F15EX_AIM_120C_5_CFT_RA = (10, F15EXWeapons.F15EX_AIM_120C_5_CFT_RA)
        F15EX_AIM_120D_3_CFT_RA = (10, F15EXWeapons.F15EX_AIM_120D_3_CFT_RA)
        F15EX_AIM_120D_CFT_RA = (10, F15EXWeapons.F15EX_AIM_120D_CFT_RA)
        F15EX_AIM_260A_CFT_RA = (10, F15EXWeapons.F15EX_AIM_260A_CFT_RA)
        F15EX_AIM_200A_CFT_RA = (10, F15EXWeapons.F15EX_AIM_200A_CFT_RA)
        F15EX_AIM_120C_8_CFT_A = (10, F15EXWeapons.F15EX_AIM_120C_8_CFT_A)
        F15EX_AIM_120C_7_CFT_A = (10, F15EXWeapons.F15EX_AIM_120C_7_CFT_A)
        F15EX_AIM_120C_5_CFT_A = (10, F15EXWeapons.F15EX_AIM_120C_5_CFT_A)
        F15EX_AIM_120D_3_CFT_A = (10, F15EXWeapons.F15EX_AIM_120D_3_CFT_A)
        F15EX_AIM_120D_CFT_A = (10, F15EXWeapons.F15EX_AIM_120D_CFT_A)
        F15EX_AIM_260A_CFT_A = (10, F15EXWeapons.F15EX_AIM_260A_CFT_A)
        F15EX_AIM_200A_CFT_A = (10, F15EXWeapons.F15EX_AIM_200A_CFT_A)

    class Pylon11:
        F15EX_AMBER_2xAIM120C8 = (11, F15EXWeapons.F15EX_AMBER_2xAIM120C8)
        F15EX_AMBER_2xAIM120C7 = (11, F15EXWeapons.F15EX_AMBER_2xAIM120C7)
        F15EX_AMBER_2xAIM120C5 = (11, F15EXWeapons.F15EX_AMBER_2xAIM120C5)
        F15EX_AMBER_2xAIM120D = (11, F15EXWeapons.F15EX_AMBER_2xAIM120D)
        F15EX_AMBER_2xAIM120D_P3I = (11, F15EXWeapons.F15EX_AMBER_2xAIM120D_P3I)
        F15EX_AMBER_2xAIM260A = (11, F15EXWeapons.F15EX_AMBER_2xAIM260A)
        F15EX_AIM_120C_8_CFT_F = (11, F15EXWeapons.F15EX_AIM_120C_8_CFT_F)
        F15EX_AIM_120C_7_CFT_F = (11, F15EXWeapons.F15EX_AIM_120C_7_CFT_F)
        F15EX_AIM_120C_5_CFT_F = (11, F15EXWeapons.F15EX_AIM_120C_5_CFT_F)
        F15EX_AIM_120D_3_CFT_F = (11, F15EXWeapons.F15EX_AIM_120D_3_CFT_F)
        F15EX_AIM_120D_CFT_F = (11, F15EXWeapons.F15EX_AIM_120D_CFT_F)
        F15EX_AIM_260A_CFT_F = (11, F15EXWeapons.F15EX_AIM_260A_CFT_F)
        F15EX_AIM_200A_CFT_F = (11, F15EXWeapons.F15EX_AIM_200A_CFT_F)
        F15EX_AIM200_4XRACK = (11, F15EXWeapons.F15EX_AIM200_4XRACK)
        F15EX_AIM_174B_CFT = (11, F15EXWeapons.F15EX_AIM_174B_CFT)

    class Pylon12:
        F15EX_AIM_120C_8_STA11B = (12, F15EXWeapons.F15EX_AIM_120C_8_STA11B)
        F15EX_AIM_120C_7_STA11B = (12, F15EXWeapons.F15EX_AIM_120C_7_STA11B)
        F15EX_AIM_120C_5_STA11B = (12, F15EXWeapons.F15EX_AIM_120C_5_STA11B)
        F15EX_AIM_120D_3_STA11B = (12, F15EXWeapons.F15EX_AIM_120D_3_STA11B)
        F15EX_AIM_120D_STA11B = (12, F15EXWeapons.F15EX_AIM_120D_STA11B)
        F15EX_AIM_260A_STA11B = (12, F15EXWeapons.F15EX_AIM_260A_STA11B)
        F15EX_AIM_9X_STA11B = (12, F15EXWeapons.F15EX_AIM_9X_STA11B)
        F15EX_AIM_9X_ED_STA11B = (12, F15EXWeapons.F15EX_AIM_9X_ED_STA11B)

    class Pylon13:
        F15EX_AIM_120C_8_STA11A = (13, F15EXWeapons.F15EX_AIM_120C_8_STA11A)
        F15EX_AIM_120C_7_STA11A = (13, F15EXWeapons.F15EX_AIM_120C_7_STA11A)
        F15EX_AIM_120C_5_STA11A = (13, F15EXWeapons.F15EX_AIM_120C_5_STA11A)
        F15EX_AIM_120D_3_STA11A = (13, F15EXWeapons.F15EX_AIM_120D_3_STA11A)
        F15EX_AIM_120D_STA11A = (13, F15EXWeapons.F15EX_AIM_120D_STA11A)
        F15EX_AIM_260A_STA11A = (13, F15EXWeapons.F15EX_AIM_260A_STA11A)
        F15EX_AIM_9X_STA11A = (13, F15EXWeapons.F15EX_AIM_9X_STA11A)
        F15EX_AIM_9X_ED_STA11A = (13, F15EXWeapons.F15EX_AIM_9X_ED_STA11A)

    class Pylon14:
        Fuel_tank_610_gal_ = (14, Weapons.Fuel_tank_610_gal_)
        Fuel_tank_610_gal__Empty_ = (14, Weapons.Fuel_tank_610_gal__Empty_)
        F15EX_LAU_115_2xAIM_260A = (14, F15EXWeapons.F15EX_LAU_115_2xAIM_260A)
        F15EX_LAU_115_2xAIM_120C_7 = (14, F15EXWeapons.F15EX_LAU_115_2xAIM_120C_7)
        F15EX_LAU_115_2xAIM_120C_8 = (14, F15EXWeapons.F15EX_LAU_115_2xAIM_120C_8)
        F15EX_LAU_115_2xAIM_120D_3 = (14, F15EXWeapons.F15EX_LAU_115_2xAIM_120D_3)
        F15EX_LAU_115_2xAIM_120D = (14, F15EXWeapons.F15EX_LAU_115_2xAIM_120D)
        F15EX_LAU_115_2xAIM_120C_5 = (14, F15EXWeapons.F15EX_LAU_115_2xAIM_120C_5)
        F15EX_AIM200_4XRACK = (14, F15EXWeapons.F15EX_AIM200_4XRACK)
        F15EX_AIM_174B = (14, F15EXWeapons.F15EX_AIM_174B)

    class Pylon15:
        F15EX_AIM_9X_O = (15, F15EXWeapons.F15EX_AIM_9X_O)
        F15EX_2xAIM_260A = (15, F15EXWeapons.F15EX_2xAIM_260A)
        F15EX_2xAIM_120D_3 = (15, F15EXWeapons.F15EX_2xAIM_120D_3)
        F15EX_2xAIM_120D = (15, F15EXWeapons.F15EX_2xAIM_120D)
        F15EX_2xAIM_120C_8 = (15, F15EXWeapons.F15EX_2xAIM_120C_8)
        F15EX_2xAIM_120C_7 = (15, F15EXWeapons.F15EX_2xAIM_120C_7)
        F15EX_2xAIM_120C_5 = (15, F15EXWeapons.F15EX_2xAIM_120C_5)

    pylons: Set[int] = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15}

    tasks = [task.CAP, task.Escort, task.FighterSweep, task.Intercept]
    task_default = task.CAP
