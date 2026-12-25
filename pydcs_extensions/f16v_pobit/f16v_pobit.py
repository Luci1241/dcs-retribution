from dcs.planes import F_16C_50
from dcs.weapons_data import Weapons

from pydcs_extensions.pylon_injector import eject_pylon, inject_pylon
from pydcs_extensions.weapon_injector import inject_weapons

PIDS_PLUS_SETTINGS = [
    {
        "id": "F16V_PIDS_L_CHAFF",
        "label": "Left chaff",
        "control": "spinbox",
        "defValue": 60,
        "min": 0,
        "max": 90,
    },
    {
        "id": "F16V_PIDS_L_FLARE",
        "label": "Left flares",
        "control": "spinbox",
        "defValue": 30,
        "min": 0,
        "max": 90,
    },
    {
        "id": "F16V_PIDS_R_CHAFF",
        "label": "Right chaff",
        "control": "spinbox",
        "defValue": 30,
        "min": 0,
        "max": 90,
    },
    {
        "id": "F16V_PIDS_R_FLARE",
        "label": "Right flares",
        "control": "spinbox",
        "defValue": 60,
        "min": 0,
        "max": 90,
    },
]


class WeaponsF16VPoBit:
    F16V_AIM120D = {
        "clsid": "{POBIT_F16V_AIM120D}",
        "name": "AIM-120D-3 AMRAAM - Active Radar AAM",
        "weight": 161.48,
    }
    F16V_AIM120C7 = {
        "clsid": "{POBIT_F16V_AIM120C7}",
        "name": "AIM-260A - Active Radar AAM",
        "weight": 160.0,
    }
    F16V_AIM260A = F16V_AIM120C7
    F16V_AIM2000 = {
        "clsid": "{POBIT_F16V_AIM2000}",
        "name": "AIM-2000 - IRIS-T, Short Range IR Guided Missile",
        "weight": 112.49,
    }
    F16V_AGM88E = {
        "clsid": "{POBIT_F16V_AGM88E}",
        "name": "AGM-88E HARM - High Speed Anti-Radiation Missile",
        "weight": 406.4,
    }
    F16V_AGM88F = {
        "clsid": "{POBIT_F16V_AGM88F}",
        "name": "AGM-88F HARM - High Speed Anti-Radiation Missile",
        "weight": 406.4,
    }
    F16V_SIAW = {
        "clsid": "{POBIT_F16V_SIAW}",
        "name": "AGM-88J HARM - High Speed Anti-Radiation Missile",
        "weight": 418.0,
    }
    F16V_BRU61_1_GBU39 = {
        "clsid": "{F16V_BRU61_1*GBU39}",
        "name": "BRU-61/A with 1 x GBU-39/B SDB",
        "weight": 275,
    }
    F16V_BRU61_2_GBU39 = {
        "clsid": "{F16V_BRU61_2*GBU39}",
        "name": "BRU-61/A with 2 x GBU-39/B SDB",
        "weight": 405,
    }
    F16V_BRU61_3_GBU39 = {
        "clsid": "{F16V_BRU61_3*GBU39}",
        "name": "BRU-61/A with 3 x GBU-39/B SDB",
        "weight": 535,
    }
    F16V_BRU61_4_GBU39 = {
        "clsid": "{F16V_BRU61_4*GBU39}",
        "name": "BRU-61/A with 4 x GBU-39/B SDB",
        "weight": 665,
    }
    F16V_GBU_SDB_BRU61_1_GBU39 = {
        "clsid": "{F16V_GBU_SDB_BRU61_1_GBU39}",
        "name": "BRU-61/A with 1 x GBU-39/B SDB",
        "weight": 275,
    }
    F16V_GBU_SDB_BRU61_2_GBU39 = {
        "clsid": "{F16V_GBU_SDB_BRU61_2_GBU39}",
        "name": "BRU-61/A with 2 x GBU-39/B SDB",
        "weight": 405,
    }
    F16V_GBU_SDB_BRU61_3_GBU39 = {
        "clsid": "{F16V_GBU_SDB_BRU61_3_GBU39}",
        "name": "BRU-61/A with 3 x GBU-39/B SDB",
        "weight": 535,
    }
    F16V_GBU_SDB_BRU61_4_GBU39 = {
        "clsid": "{F16V_GBU_SDB_BRU61_4_GBU39}",
        "name": "BRU-61/A with 4 x GBU-39/B SDB",
        "weight": 665,
    }
    F16V_BRU61_1_GBU53 = {
        "clsid": "{F16V_BRU61_1*GBU53}",
        "name": "BRU-61/A with 1 x GBU-53/B SDB II",
        "weight": 275,
        "settings": Weapons.LAU_131___7_x_Laser_Guided_Rkts__70_mm_Hydra_70_M151_HE_APKWS[
            "settings"
        ],
    }
    F16V_BRU61_2_GBU53 = {
        "clsid": "{F16V_BRU61_2*GBU53}",
        "name": "BRU-61/A with 2 x GBU-53/B SDB II",
        "weight": 405,
        "settings": Weapons.LAU_131___7_x_Laser_Guided_Rkts__70_mm_Hydra_70_M151_HE_APKWS[
            "settings"
        ],
    }
    F16V_BRU61_3_GBU53 = {
        "clsid": "{F16V_BRU61_3*GBU53}",
        "name": "BRU-61/A with 3 x GBU-53/B SDB II",
        "weight": 535,
        "settings": Weapons.LAU_131___7_x_Laser_Guided_Rkts__70_mm_Hydra_70_M151_HE_APKWS[
            "settings"
        ],
    }
    F16V_BRU61_4_GBU53 = {
        "clsid": "{F16V_BRU61_4*GBU53}",
        "name": "BRU-61/A with 4 x GBU-53/B SDB II",
        "weight": 665,
        "settings": Weapons.LAU_131___7_x_Laser_Guided_Rkts__70_mm_Hydra_70_M151_HE_APKWS[
            "settings"
        ],
    }
    F16V_GBU_SDB_BRU61_1_GBU53 = {
        "clsid": "{F16V_GBU_SDB_BRU61_1_GBU53}",
        "name": "BRU-61/A with 1 x GBU-53/B SDB II",
        "weight": 275,
        "settings": Weapons.LAU_131___7_x_Laser_Guided_Rkts__70_mm_Hydra_70_M151_HE_APKWS[
            "settings"
        ],
    }
    F16V_GBU_SDB_BRU61_2_GBU53 = {
        "clsid": "{F16V_GBU_SDB_BRU61_2_GBU53}",
        "name": "BRU-61/A with 2 x GBU-53/B SDB II",
        "weight": 405,
        "settings": Weapons.LAU_131___7_x_Laser_Guided_Rkts__70_mm_Hydra_70_M151_HE_APKWS[
            "settings"
        ],
    }
    F16V_GBU_SDB_BRU61_3_GBU53 = {
        "clsid": "{F16V_GBU_SDB_BRU61_3_GBU53}",
        "name": "BRU-61/A with 3 x GBU-53/B SDB II",
        "weight": 535,
        "settings": Weapons.LAU_131___7_x_Laser_Guided_Rkts__70_mm_Hydra_70_M151_HE_APKWS[
            "settings"
        ],
    }
    F16V_GBU_SDB_BRU61_4_GBU53 = {
        "clsid": "{F16V_GBU_SDB_BRU61_4_GBU53}",
        "name": "BRU-61/A with 4 x GBU-53/B SDB II",
        "weight": 665,
        "settings": Weapons.LAU_131___7_x_Laser_Guided_Rkts__70_mm_Hydra_70_M151_HE_APKWS[
            "settings"
        ],
    }
    F16V_GBU54 = {
        "clsid": "{POBIT_F16V_GBU54}",
        "name": "GBU-54 - LJDAM, 500lb Laser & GPS Guided Bomb",
        "weight": 253,
        "settings": Weapons.GBU_54_V_1_B___LJDAM__500lb_Laser__GPS_Guided_Bomb_LD[
            "settings"
        ],
    }
    F16V_BRU57_2_GBU54 = {
        "clsid": "{POBIT_F16V_BRU57_2_GBU54}",
        "name": "BRU-57 with 2 x GBU-54 - LJDAM, 500lb Laser & GPS Guided Bomb",
        "weight": 597,
        "settings": Weapons.GBU_54_V_1_B___LJDAM__500lb_Laser__GPS_Guided_Bomb_LD[
            "settings"
        ],
    }
    F16V_TER9_3_GBU54 = {
        "clsid": "{POBIT_F16V_TER9_3_GBU54}",
        "name": "TER-9/A with 3 x GBU-54 - LJDAM",
        "weight": 806.6,
        "settings": Weapons.GBU_54_V_1_B___LJDAM__500lb_Laser__GPS_Guided_Bomb_LD[
            "settings"
        ],
    }
    F16V_TER9_3_GBU38 = {
        "clsid": "{POBIT_F16V_TER9_3_GBU38}",
        "name": "TER-9/A with 3 x GBU-38 - JDAM",
        "weight": 770.6,
        "settings": Weapons.GBU_38_V_1_B___JDAM__500lb_GPS_Guided_Bomb["settings"],
    }
    F16V_LJDAM_ER = {
        "clsid": "{POBIT_F16V_LJDAM_ER}",
        "name": "GBU-62 - LJDAM-ER, 500lb Laser & GPS Guided Bomb",
        "weight": 241,
        "settings": Weapons.GBU_54_V_1_B___LJDAM__500lb_Laser__GPS_Guided_Bomb_LD[
            "settings"
        ],
    }
    F16V_BRU57_2_LJDAM_ER = {
        "clsid": "{POBIT_F16V_BRU57_2_LJDAM_ER}",
        "name": "BRU-57 with 2 x GBU-62 - LJDAM-ER, 500lb Laser & GPS Guided Bomb",
        "weight": 594,
        "settings": Weapons.GBU_54_V_1_B___LJDAM__500lb_Laser__GPS_Guided_Bomb_LD[
            "settings"
        ],
    }
    F16V_BRU57_2_GBU12 = {
        "clsid": "{POBIT_F16V_BRU57_2_GBU12}",
        "name": "BRU-57 with 2 x GBU-12 - 500lb Laser Guided Bomb",
        "weight": 645,
        "settings": Weapons.GBU_12___500lb_Laser_Guided_Bomb["settings"],
    }
    F16V_AGM158 = {
        "clsid": "{POBIT_F16V_AGM158}",
        "name": "AGM-158B",
        "weight": 675,
    }
    F16V_AGM154C = {
        "clsid": "{POBIT_F16V_AGM154C}",
        "name": "AGM-154C - JSOW",
        "weight": 485,
    }
    F16V_BRU57_2_AGM154C = {
        "clsid": "{POBIT_F16V_BRU57_2_AGM154C}",
        "name": "BRU-57 with 2 x AGM-154C - JSOW",
        "weight": 1082,
    }
    F16V_AGM84H = {
        "clsid": "{POBIT_F16V_AGM84H}",
        "name": "AGM-84H SLAM-ER",
        "weight": 675,
    }
    F16V_AGM84K = {
        "clsid": "{POBIT_F16V_AGM84K}",
        "name": "AGM-84K SLAM-ER",
        "weight": 675,
    }
    F16V_APKWS_M151 = {
        "clsid": "{POBIT_F16V_APKWS_M151}",
        "name": "TER-9/A with 1 x LAU-131 - 7 x APKWS M151 HE",
        "weight": 182.1,
        "settings": Weapons.LAU_131___7_x_Laser_Guided_Rkts__70_mm_Hydra_70_M151_HE_APKWS[
            "settings"
        ],
    }
    F16V_APKWS_M151_BRU42_2L = {
        "clsid": "{POBIT_F16V_APKWS_M151_BRU42_2L}",
        "name": "TER-9/A with 2 x LAU-131 - 14 x APKWS M151 HE",
        "weight": 316.6,
        "settings": Weapons.LAU_131___7_x_Laser_Guided_Rkts__70_mm_Hydra_70_M151_HE_APKWS[
            "settings"
        ],
    }
    F16V_APKWS_M151_BRU42_2R = {
        "clsid": "{POBIT_F16V_APKWS_M151_BRU42_2R}",
        "name": "TER-9/A with 2 x LAU-131 - 14 x APKWS M151 HE",
        "weight": 316.6,
        "settings": Weapons.LAU_131___7_x_Laser_Guided_Rkts__70_mm_Hydra_70_M151_HE_APKWS[
            "settings"
        ],
    }
    F16V_APKWS_M151_BRU42_3 = {
        "clsid": "{POBIT_F16V_APKWS_M151_BRU42_3}",
        "name": "TER-9/A with 3 x LAU-131 - 21 x APKWS M151 HE",
        "weight": 451.1,
        "settings": Weapons.LAU_131___7_x_Laser_Guided_Rkts__70_mm_Hydra_70_M151_HE_APKWS[
            "settings"
        ],
    }
    F16V_APKWS_M282 = {
        "clsid": "{POBIT_F16V_APKWS_M282}",
        "name": "TER-9/A with 1 x LAU-131 - 7 x APKWS M282 MPP",
        "weight": 196.1,
        "settings": Weapons.LAU_131___7_x_Laser_Guided_Rkts__70_mm_Hydra_70_M151_HE_APKWS[
            "settings"
        ],
    }
    F16V_APKWS_M282_BRU42_2L = {
        "clsid": "{POBIT_F16V_APKWS_M282_BRU42_2L}",
        "name": "TER-9/A with 2 x LAU-131 - 14 x APKWS M282 MPP",
        "weight": 344.6,
        "settings": Weapons.LAU_131___7_x_Laser_Guided_Rkts__70_mm_Hydra_70_M151_HE_APKWS[
            "settings"
        ],
    }
    F16V_APKWS_M282_BRU42_2R = {
        "clsid": "{POBIT_F16V_APKWS_M282_BRU42_2R}",
        "name": "TER-9/A with 2 x LAU-131 - 14 x APKWS M282 MPP",
        "weight": 344.6,
        "settings": Weapons.LAU_131___7_x_Laser_Guided_Rkts__70_mm_Hydra_70_M151_HE_APKWS[
            "settings"
        ],
    }
    F16V_APKWS_M282_BRU42_3 = {
        "clsid": "{POBIT_F16V_APKWS_M282_BRU42_3}",
        "name": "TER-9/A with 3 x LAU-131 - 21 x APKWS M282 MPP",
        "weight": 493.1,
        "settings": Weapons.LAU_131___7_x_Laser_Guided_Rkts__70_mm_Hydra_70_M151_HE_APKWS[
            "settings"
        ],
    }
    F16V_AWW13 = {
        "clsid": "{POBIT_F16V_AWW13}",
        "name": "AN/AWW-13 Data Link Pod",
        "weight": 200,
    }
    F16V_AAQ13_POD = {
        "clsid": "{F16V_aaq13_pod}",
        "name": "AN/AAQ-13 NAV Pod",
        "weight": 204.6,
    }
    F16V_CFT_03 = {
        "clsid": "{F16V_cft_03}",
        "name": "3060 lb FUEL (CFT)",
        "weight": 1796.2,
    }
    F16V_AUX_02 = {
        "clsid": "{F16V_aux_02}",
        "name": "AUX Type 1 (Internal ECM)",
        "weight": 0,
    }
    F16V_AUX_TYPE2 = {
        "clsid": "{POBIT_F16V_AUX_TYPE2}",
        "name": "AUX Type 2 (Internal ECM)",
        "weight": 0,
    }
    F16V_AUX_TYPE3 = {
        "clsid": "{POBIT_F16V_AUX_TYPE3}",
        "name": "AUX Type 3 (Internal ECM)",
        "weight": 0,
    }
    F16V_AUX_2ECM_ORIGINAL = {
        "clsid": "{F16V_aux_2ecm_original}",
        "name": "AUX (Internal ECM)",
        "weight": 0,
    }
    F16V_PIDS_PLUS_EWNS = {
        "clsid": "{F16V_pids_plus_EWNS}",
        "name": "PIDS+ - JMER ALQ165 MWS AAR57",
        "weight": 0,
        "settings": PIDS_PLUS_SETTINGS,
    }
    F16V_PIDSU_FUM = {
        "clsid": "{POBIT_F16V_PIDSU_FUM}",
        "name": "PIDSU FUM",
        "weight": 0,
        "settings": PIDS_PLUS_SETTINGS,
    }


inject_weapons(WeaponsF16VPoBit)


class F16VPoBitPylon1:
    F16V_AIM120D = (1, WeaponsF16VPoBit.F16V_AIM120D)
    F16V_AIM120C7 = (1, WeaponsF16VPoBit.F16V_AIM120C7)
    F16V_AIM2000 = (1, WeaponsF16VPoBit.F16V_AIM2000)


class F16VPoBitPylon2:
    F16V_AIM120D = (2, WeaponsF16VPoBit.F16V_AIM120D)
    F16V_AIM120C7 = (2, WeaponsF16VPoBit.F16V_AIM120C7)
    F16V_AIM2000 = (2, WeaponsF16VPoBit.F16V_AIM2000)


class F16VPoBitPylon3:
    F16V_AIM120D = (3, WeaponsF16VPoBit.F16V_AIM120D)
    F16V_AIM120C7 = (3, WeaponsF16VPoBit.F16V_AIM120C7)
    F16V_AIM2000 = (3, WeaponsF16VPoBit.F16V_AIM2000)
    F16V_AGM88E = (3, WeaponsF16VPoBit.F16V_AGM88E)
    F16V_AGM88F = (3, WeaponsF16VPoBit.F16V_AGM88F)
    F16V_SIAW = (3, WeaponsF16VPoBit.F16V_SIAW)
    F16V_BRU61_1_GBU39 = (3, WeaponsF16VPoBit.F16V_BRU61_1_GBU39)
    F16V_BRU61_2_GBU39 = (3, WeaponsF16VPoBit.F16V_BRU61_2_GBU39)
    F16V_BRU61_3_GBU39 = (3, WeaponsF16VPoBit.F16V_BRU61_3_GBU39)
    F16V_BRU61_4_GBU39 = (3, WeaponsF16VPoBit.F16V_BRU61_4_GBU39)
    F16V_BRU61_1_GBU53 = (3, WeaponsF16VPoBit.F16V_BRU61_1_GBU53)
    F16V_BRU61_2_GBU53 = (3, WeaponsF16VPoBit.F16V_BRU61_2_GBU53)
    F16V_BRU61_3_GBU53 = (3, WeaponsF16VPoBit.F16V_BRU61_3_GBU53)
    F16V_BRU61_4_GBU53 = (3, WeaponsF16VPoBit.F16V_BRU61_4_GBU53)
    F16V_GBU54 = (3, WeaponsF16VPoBit.F16V_GBU54)
    F16V_BRU57_2_GBU54 = (3, WeaponsF16VPoBit.F16V_BRU57_2_GBU54)
    F16V_TER9_3_GBU54 = (3, WeaponsF16VPoBit.F16V_TER9_3_GBU54)
    F16V_TER9_3_GBU38 = (3, WeaponsF16VPoBit.F16V_TER9_3_GBU38)
    F16V_LJDAM_ER = (3, WeaponsF16VPoBit.F16V_LJDAM_ER)
    F16V_BRU57_2_LJDAM_ER = (3, WeaponsF16VPoBit.F16V_BRU57_2_LJDAM_ER)
    F16V_BRU57_2_GBU12 = (3, WeaponsF16VPoBit.F16V_BRU57_2_GBU12)
    F16V_AGM158 = (3, WeaponsF16VPoBit.F16V_AGM158)
    F16V_AGM154C = (3, WeaponsF16VPoBit.F16V_AGM154C)
    F16V_BRU57_2_AGM154C = (3, WeaponsF16VPoBit.F16V_BRU57_2_AGM154C)
    F16V_AGM84H = (3, WeaponsF16VPoBit.F16V_AGM84H)
    F16V_AGM84K = (3, WeaponsF16VPoBit.F16V_AGM84K)
    F16V_APKWS_M151 = (3, WeaponsF16VPoBit.F16V_APKWS_M151)
    F16V_APKWS_M151_BRU42_2L = (3, WeaponsF16VPoBit.F16V_APKWS_M151_BRU42_2L)
    F16V_APKWS_M151_BRU42_3 = (3, WeaponsF16VPoBit.F16V_APKWS_M151_BRU42_3)
    F16V_APKWS_M282 = (3, WeaponsF16VPoBit.F16V_APKWS_M282)
    F16V_APKWS_M282_BRU42_2L = (3, WeaponsF16VPoBit.F16V_APKWS_M282_BRU42_2L)
    F16V_APKWS_M282_BRU42_3 = (3, WeaponsF16VPoBit.F16V_APKWS_M282_BRU42_3)


class F16VPoBitPylon4:
    F16V_AGM88E = (4, WeaponsF16VPoBit.F16V_AGM88E)
    F16V_AGM88F = (4, WeaponsF16VPoBit.F16V_AGM88F)
    F16V_SIAW = (4, WeaponsF16VPoBit.F16V_SIAW)
    F16V_GBU54 = (4, WeaponsF16VPoBit.F16V_GBU54)
    F16V_BRU57_2_GBU54 = (4, WeaponsF16VPoBit.F16V_BRU57_2_GBU54)
    F16V_TER9_3_GBU54 = (4, WeaponsF16VPoBit.F16V_TER9_3_GBU54)
    F16V_TER9_3_GBU38 = (4, WeaponsF16VPoBit.F16V_TER9_3_GBU38)
    F16V_LJDAM_ER = (4, WeaponsF16VPoBit.F16V_LJDAM_ER)
    F16V_BRU57_2_GBU12 = (4, WeaponsF16VPoBit.F16V_BRU57_2_GBU12)
    F16V_AGM84H = (4, WeaponsF16VPoBit.F16V_AGM84H)
    F16V_AGM84K = (4, WeaponsF16VPoBit.F16V_AGM84K)
    F16V_APKWS_M151 = (4, WeaponsF16VPoBit.F16V_APKWS_M151)
    F16V_APKWS_M151_BRU42_2L = (4, WeaponsF16VPoBit.F16V_APKWS_M151_BRU42_2L)
    F16V_APKWS_M151_BRU42_3 = (4, WeaponsF16VPoBit.F16V_APKWS_M151_BRU42_3)
    F16V_APKWS_M282 = (4, WeaponsF16VPoBit.F16V_APKWS_M282)
    F16V_APKWS_M282_BRU42_2L = (4, WeaponsF16VPoBit.F16V_APKWS_M282_BRU42_2L)
    F16V_APKWS_M282_BRU42_3 = (4, WeaponsF16VPoBit.F16V_APKWS_M282_BRU42_3)
    F16V_BEAST_GBU38 = (4, Weapons.GBU_38_V_1_B___JDAM__500lb_GPS_Guided_Bomb)
    F16V_BEAST_BRU57_2_GBU38 = (
        4,
        Weapons.BRU_57_with_2_x_GBU_38___JDAM__500lb_GPS_Guided_Bomb,
    )
    F16V_BEAST_BRU57_2_CBU103 = (
        4,
        Weapons.BRU_57_with_2_x_CBU_103___202_x_CEM__CBU_with_WCMD,
    )
    F16V_BEAST_BRU57_2_CBU105 = (
        4,
        Weapons.BRU_57_with_2_x_CBU_105___10_x_SFW__CBU_with_WCMD,
    )
    F16V_BEAST_TER9A_2L_GBU12 = (
        4,
        Weapons.TER_9_A___2_x_GBU_12___500lb_Laser_Guided_Bomb,
    )
    F16V_BEAST_TER9A_2L_BDU50LGB = (
        4,
        Weapons.TER_9_A___2_x_BDU_50LGB___500lb_Laser_Guided_Inert_Practice_Bomb_LD,
    )


class F16VPoBitPylon5:
    F16V_AWW13 = (5, WeaponsF16VPoBit.F16V_AWW13)


class F16VPoBitPylon6:
    F16V_AGM88E = (6, WeaponsF16VPoBit.F16V_AGM88E)
    F16V_AGM88F = (6, WeaponsF16VPoBit.F16V_AGM88F)
    F16V_SIAW = (6, WeaponsF16VPoBit.F16V_SIAW)
    F16V_GBU54 = (6, WeaponsF16VPoBit.F16V_GBU54)
    F16V_BRU57_2_GBU54 = (6, WeaponsF16VPoBit.F16V_BRU57_2_GBU54)
    F16V_TER9_3_GBU54 = (6, WeaponsF16VPoBit.F16V_TER9_3_GBU54)
    F16V_TER9_3_GBU38 = (6, WeaponsF16VPoBit.F16V_TER9_3_GBU38)
    F16V_LJDAM_ER = (6, WeaponsF16VPoBit.F16V_LJDAM_ER)
    F16V_BRU57_2_GBU12 = (6, WeaponsF16VPoBit.F16V_BRU57_2_GBU12)
    F16V_AGM84H = (6, WeaponsF16VPoBit.F16V_AGM84H)
    F16V_AGM84K = (6, WeaponsF16VPoBit.F16V_AGM84K)
    F16V_APKWS_M151 = (6, WeaponsF16VPoBit.F16V_APKWS_M151)
    F16V_APKWS_M151_BRU42_2R = (6, WeaponsF16VPoBit.F16V_APKWS_M151_BRU42_2R)
    F16V_APKWS_M151_BRU42_3 = (6, WeaponsF16VPoBit.F16V_APKWS_M151_BRU42_3)
    F16V_APKWS_M282 = (6, WeaponsF16VPoBit.F16V_APKWS_M282)
    F16V_APKWS_M282_BRU42_2R = (6, WeaponsF16VPoBit.F16V_APKWS_M282_BRU42_2R)
    F16V_APKWS_M282_BRU42_3 = (6, WeaponsF16VPoBit.F16V_APKWS_M282_BRU42_3)
    F16V_BEAST_GBU38 = (6, Weapons.GBU_38_V_1_B___JDAM__500lb_GPS_Guided_Bomb)
    F16V_BEAST_BRU57_2_GBU38 = (
        6,
        Weapons.BRU_57_with_2_x_GBU_38___JDAM__500lb_GPS_Guided_Bomb,
    )
    F16V_BEAST_BRU57_2_CBU103 = (
        6,
        Weapons.BRU_57_with_2_x_CBU_103___202_x_CEM__CBU_with_WCMD,
    )
    F16V_BEAST_BRU57_2_CBU105 = (
        6,
        Weapons.BRU_57_with_2_x_CBU_105___10_x_SFW__CBU_with_WCMD,
    )
    F16V_BEAST_TER9A_2R_GBU12 = (
        6,
        Weapons.TER_9_A___2_x_GBU_12___500lb_Laser_Guided_Bomb_,
    )
    F16V_BEAST_TER9A_2R_BDU50LGB = (
        6,
        Weapons.TER_9_A___2_x_BDU_50LGB___500lb_Laser_Guided_Inert_Practice_Bomb_LD_,
    )


class F16VPoBitPylon7:
    F16V_AIM120D = (7, WeaponsF16VPoBit.F16V_AIM120D)
    F16V_AIM120C7 = (7, WeaponsF16VPoBit.F16V_AIM120C7)
    F16V_AIM2000 = (7, WeaponsF16VPoBit.F16V_AIM2000)
    F16V_AGM88E = (7, WeaponsF16VPoBit.F16V_AGM88E)
    F16V_AGM88F = (7, WeaponsF16VPoBit.F16V_AGM88F)
    F16V_SIAW = (7, WeaponsF16VPoBit.F16V_SIAW)
    F16V_BRU61_1_GBU39 = (7, WeaponsF16VPoBit.F16V_BRU61_1_GBU39)
    F16V_BRU61_2_GBU39 = (7, WeaponsF16VPoBit.F16V_BRU61_2_GBU39)
    F16V_BRU61_3_GBU39 = (7, WeaponsF16VPoBit.F16V_BRU61_3_GBU39)
    F16V_BRU61_4_GBU39 = (7, WeaponsF16VPoBit.F16V_BRU61_4_GBU39)
    F16V_BRU61_1_GBU53 = (7, WeaponsF16VPoBit.F16V_BRU61_1_GBU53)
    F16V_BRU61_2_GBU53 = (7, WeaponsF16VPoBit.F16V_BRU61_2_GBU53)
    F16V_BRU61_3_GBU53 = (7, WeaponsF16VPoBit.F16V_BRU61_3_GBU53)
    F16V_BRU61_4_GBU53 = (7, WeaponsF16VPoBit.F16V_BRU61_4_GBU53)
    F16V_GBU54 = (7, WeaponsF16VPoBit.F16V_GBU54)
    F16V_BRU57_2_GBU54 = (7, WeaponsF16VPoBit.F16V_BRU57_2_GBU54)
    F16V_TER9_3_GBU54 = (7, WeaponsF16VPoBit.F16V_TER9_3_GBU54)
    F16V_TER9_3_GBU38 = (7, WeaponsF16VPoBit.F16V_TER9_3_GBU38)
    F16V_LJDAM_ER = (7, WeaponsF16VPoBit.F16V_LJDAM_ER)
    F16V_BRU57_2_LJDAM_ER = (7, WeaponsF16VPoBit.F16V_BRU57_2_LJDAM_ER)
    F16V_BRU57_2_GBU12 = (7, WeaponsF16VPoBit.F16V_BRU57_2_GBU12)
    F16V_AGM158 = (7, WeaponsF16VPoBit.F16V_AGM158)
    F16V_AGM154C = (7, WeaponsF16VPoBit.F16V_AGM154C)
    F16V_BRU57_2_AGM154C = (7, WeaponsF16VPoBit.F16V_BRU57_2_AGM154C)
    F16V_AGM84H = (7, WeaponsF16VPoBit.F16V_AGM84H)
    F16V_AGM84K = (7, WeaponsF16VPoBit.F16V_AGM84K)
    F16V_APKWS_M151 = (7, WeaponsF16VPoBit.F16V_APKWS_M151)
    F16V_APKWS_M151_BRU42_2R = (7, WeaponsF16VPoBit.F16V_APKWS_M151_BRU42_2R)
    F16V_APKWS_M151_BRU42_3 = (7, WeaponsF16VPoBit.F16V_APKWS_M151_BRU42_3)
    F16V_APKWS_M282 = (7, WeaponsF16VPoBit.F16V_APKWS_M282)
    F16V_APKWS_M282_BRU42_2R = (7, WeaponsF16VPoBit.F16V_APKWS_M282_BRU42_2R)
    F16V_APKWS_M282_BRU42_3 = (7, WeaponsF16VPoBit.F16V_APKWS_M282_BRU42_3)


class F16VPoBitPylon8:
    F16V_AIM120D = (8, WeaponsF16VPoBit.F16V_AIM120D)
    F16V_AIM120C7 = (8, WeaponsF16VPoBit.F16V_AIM120C7)
    F16V_AIM2000 = (8, WeaponsF16VPoBit.F16V_AIM2000)


class F16VPoBitPylon9:
    F16V_AIM120D = (9, WeaponsF16VPoBit.F16V_AIM120D)
    F16V_AIM120C7 = (9, WeaponsF16VPoBit.F16V_AIM120C7)
    F16V_AIM2000 = (9, WeaponsF16VPoBit.F16V_AIM2000)


class F16VPoBitPylon10:
    F16V_AAQ13_POD = (10, WeaponsF16VPoBit.F16V_AAQ13_POD)


class Pylon13:
    F16V_CFT_03 = (13, WeaponsF16VPoBit.F16V_CFT_03)


class Pylon14:
    F16V_AUX_02 = (14, WeaponsF16VPoBit.F16V_AUX_02)
    F16V_AUX_TYPE2 = (14, WeaponsF16VPoBit.F16V_AUX_TYPE2)
    F16V_AUX_TYPE3 = (14, WeaponsF16VPoBit.F16V_AUX_TYPE3)
    F16V_AUX_2ECM_ORIGINAL = (14, WeaponsF16VPoBit.F16V_AUX_2ECM_ORIGINAL)


class Pylon15:
    F16V_PIDS_PLUS_EWNS = (15, WeaponsF16VPoBit.F16V_PIDS_PLUS_EWNS)
    F16V_PIDSU_FUM = (15, WeaponsF16VPoBit.F16V_PIDSU_FUM)


_POBIT_ACTIVE: bool = False

POBIT_WEAPON_CLSIDS: frozenset[str] = frozenset(
    v["clsid"]
    for v in vars(WeaponsF16VPoBit).values()
    if isinstance(v, dict) and isinstance(v.get("clsid"), str)
)


def is_f16v_pobit_active() -> bool:
    return _POBIT_ACTIVE


def inject_f16v_pobit() -> None:
    global _POBIT_ACTIVE
    inject_pylon(F_16C_50.Pylon1, F16VPoBitPylon1)
    inject_pylon(F_16C_50.Pylon2, F16VPoBitPylon2)
    inject_pylon(F_16C_50.Pylon3, F16VPoBitPylon3)
    inject_pylon(F_16C_50.Pylon4, F16VPoBitPylon4)
    inject_pylon(F_16C_50.Pylon5, F16VPoBitPylon5)
    inject_pylon(F_16C_50.Pylon6, F16VPoBitPylon6)
    inject_pylon(F_16C_50.Pylon7, F16VPoBitPylon7)
    inject_pylon(F_16C_50.Pylon8, F16VPoBitPylon8)
    inject_pylon(F_16C_50.Pylon9, F16VPoBitPylon9)
    inject_pylon(F_16C_50.Pylon10, F16VPoBitPylon10)

    for num, pcls in ((13, Pylon13), (14, Pylon14), (15, Pylon15)):
        attr = f"Pylon{num}"
        existing = getattr(F_16C_50, attr, None)
        if existing is None or getattr(existing, "__module__", None) != __name__:
            new_cls = type(attr, (), {"__module__": __name__})
            if existing is not None:
                for k, v in existing.__dict__.items():
                    if not k.startswith("__") and isinstance(v, tuple):
                        setattr(new_cls, k, v)
            inject_pylon(new_cls, pcls)
            setattr(F_16C_50, attr, new_cls)
        else:
            inject_pylon(existing, pcls)

    F_16C_50.pylons = set(F_16C_50.pylons) | {13, 14, 15}
    _POBIT_ACTIVE = True


def eject_f16v_pobit() -> None:
    global _POBIT_ACTIVE
    eject_pylon(F_16C_50.Pylon1, F16VPoBitPylon1)
    eject_pylon(F_16C_50.Pylon2, F16VPoBitPylon2)
    eject_pylon(F_16C_50.Pylon3, F16VPoBitPylon3)
    eject_pylon(F_16C_50.Pylon4, F16VPoBitPylon4)
    eject_pylon(F_16C_50.Pylon5, F16VPoBitPylon5)
    eject_pylon(F_16C_50.Pylon6, F16VPoBitPylon6)
    eject_pylon(F_16C_50.Pylon7, F16VPoBitPylon7)
    eject_pylon(F_16C_50.Pylon8, F16VPoBitPylon8)
    eject_pylon(F_16C_50.Pylon9, F16VPoBitPylon9)
    eject_pylon(F_16C_50.Pylon10, F16VPoBitPylon10)

    remaining_extra = set()
    for num, pcls in ((13, Pylon13), (14, Pylon14), (15, Pylon15)):
        attr = f"Pylon{num}"
        existing = getattr(F_16C_50, attr, None)
        if existing is not None:
            eject_pylon(existing, pcls)
            has_entries = any(
                not k.startswith("__") and isinstance(v, tuple)
                for k, v in existing.__dict__.items()
            )
            if has_entries:
                remaining_extra.add(num)
            else:
                delattr(F_16C_50, attr)

    F_16C_50.pylons = (set(F_16C_50.pylons) - {13, 14, 15}) | remaining_extra
    _POBIT_ACTIVE = False
