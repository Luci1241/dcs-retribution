# Requires Turkey Military Assets for DCS by CurrentHill:
# https://www.currenthill.com/turkey
#

from typing import Set

from dcs import task
from dcs.planes import PlaneType

from game.modsupport import planemod
from pydcs_extensions.weapon_injector import inject_weapons


class WeaponsTUR:
    MAM_C_15_lb_Laser_guided_Bomb = {
        "clsid": "{MAMC}",
        "name": "MAM-C 15 lb Laser-guided Bomb",
        "weight": 6.5,
    }
    MAM_L_50_lb_Laser_guided_Bomb = {
        "clsid": "{MAML}",
        "name": "MAM-L 50 lb Laser-guided Bomb",
        "weight": 22,
    }


inject_weapons(WeaponsTUR)


@planemod
class TB_2_UCAV(PlaneType):
    id = "TB-2 UCAV"
    group_size_max = 1
    height = 4.77
    width = 10
    length = 11
    fuel_max = 200
    max_speed = 220
    eplrs = True

    livery_name = "TB-2 UCAV"  # from type

    class Pylon1:
        MAM_C_15_lb_Laser_guided_Bomb = (1, WeaponsTUR.MAM_C_15_lb_Laser_guided_Bomb)

    class Pylon2:
        MAM_C_15_lb_Laser_guided_Bomb = (2, WeaponsTUR.MAM_C_15_lb_Laser_guided_Bomb)
        MAM_L_50_lb_Laser_guided_Bomb = (2, WeaponsTUR.MAM_L_50_lb_Laser_guided_Bomb)

    class Pylon3:
        MAM_C_15_lb_Laser_guided_Bomb = (3, WeaponsTUR.MAM_C_15_lb_Laser_guided_Bomb)
        MAM_L_50_lb_Laser_guided_Bomb = (3, WeaponsTUR.MAM_L_50_lb_Laser_guided_Bomb)

    class Pylon4:
        MAM_C_15_lb_Laser_guided_Bomb = (4, WeaponsTUR.MAM_C_15_lb_Laser_guided_Bomb)

    pylons: Set[int] = {1, 2, 3, 4}

    tasks = [task.GroundAttack, task.CAS, task.AFAC, task.Reconnaissance]
    task_default = task.Reconnaissance
