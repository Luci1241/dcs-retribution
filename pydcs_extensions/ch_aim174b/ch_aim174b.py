from typing import Optional

CH_AIM174B_WING_STATIONS: frozenset[int] = frozenset({2, 3, 7, 8})
CH_AIM174B_DISALLOWED_CHEEK_STATIONS: frozenset[int] = frozenset({4, 6})
CH_AIM174B_WING_CLSIDS: frozenset[str] = frozenset(
    {
        "LAU-115_2*LAU-127_AIM-120B",
        "{LAU-115 - AIM-120B}",
        "{LAU-115 - AIM-120B_R}",
    }
)
CH_AIM174B_CHEEK_CLSID: str = "{C8E06185-7CD6-4C90-959F-044679E90751}"
CH_AIM174B_ALL_CLSIDS: frozenset[str] = CH_AIM174B_WING_CLSIDS | {
    CH_AIM174B_CHEEK_CLSID
}

_CH_AIM174B_ACTIVE: bool = False


def set_ch_aim174b_active(enabled: bool) -> None:
    global _CH_AIM174B_ACTIVE
    _CH_AIM174B_ACTIVE = bool(enabled)


def is_ch_aim174b_active() -> bool:
    return _CH_AIM174B_ACTIVE


def format_hornet_aim174b_weapon_name(
    clsid: str, default_name: str, pylon_number: Optional[int] = None
) -> str:
    if (
        _CH_AIM174B_ACTIVE
        and clsid in CH_AIM174B_WING_CLSIDS
        and (pylon_number is None or pylon_number in CH_AIM174B_WING_STATIONS)
    ):
        if "AIM-120B AMRAAM" in default_name:
            return default_name.replace("AIM-120B AMRAAM", "AIM-174B")
        return default_name.replace("AIM-120B", "AIM-174B")
    return default_name
