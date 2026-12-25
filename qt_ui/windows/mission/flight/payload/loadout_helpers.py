"""Shared UI helpers for filtering loadouts, categorizing pylon weapons, and searching."""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Type

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QCompleter
from dcs import lua
from dcs.payloads import PayloadDirectories
from dcs.planes import FA_18C_hornet
from dcs.unittype import FlyingType

from game.ato.loadouts import Loadout
from game.data.weapons import Weapon, WeaponType
from game.dcs.aircrafttype import AircraftType
from pydcs_extensions.ch_aim174b import (
    format_hornet_aim174b_weapon_name,
    is_ch_aim174b_active,
)

TOP_LEVEL_MENU_ORDER: tuple[str, ...] = (
    "AA MISSILES",
    "AG MISSILES",
    "BOMBS",
    "PODS",
    "ROCKETS",
    "FUEL TANKS",
    "DECOYS & SPECIAL",
    "OTHER",
)

BOMB_SUBCATEGORY_ORDER: tuple[str, ...] = ("CBU", "GBU", "MK", "Training")
POD_SUBCATEGORY_ORDER: tuple[str, ...] = ("Targeting / NAV", "EW / ECM", "Other Pods")
ROCKET_SUBCATEGORY_ORDER: tuple[str, ...] = (
    "APKWS",
    "Hydra / 70mm",
    "Zuni / Heavy",
    "Other Rockets",
)


@dataclass(frozen=True)
class WeaponMenuNode:
    """Node in a DCS-style cascading weapon selection tree."""

    label: str
    weapon: Optional[Weapon] = None
    children: tuple[WeaponMenuNode, ...] = ()


# Explicit readable labels for special stations on modded/complex jets.
EXPLICIT_PYLON_LABELS: dict[str, dict[int, str]] = {
    "F-16C_50": {
        10: "HTS/NAV",
        11: "TGP",
        12: "Smoke",
        13: "CFT",
        14: "AUX",
        15: "PIDS+",
    },
}

_R_SERIES_AA_RE = re.compile(
    r"\br-(?:3|13|23|24|27|33|37|40|60|73|77)(?:[a-z]{0,2}\d?)\b"
)
_S_SERIES_ROCKET_RE = re.compile(r"\bs-(?:5|8|13|24|25)\b")
_GUN_WORD_RE = re.compile(r"\b(?:gun|guns|gunpod|minigun|doorgun|cannon|guv|sppu)\b")
_ASM_WORD_RE = re.compile(r"\b(?:asm|harm)\b")
_PAYLOAD_FILE_UNIT_RE = re.compile(r'\["unitType"]\s*=\s*"([^"]*)')
_NATURAL_SPLIT_RE = re.compile(r"(\d+)")

# Strip rack/quantity prefixes so multi-rack variants cluster under their weapon family.
_RACK_PREFIX_RE = re.compile(
    r"^(?:"
    r"BRU-[0-9A-Z/]+\s+(?:with|-|:)\s*\d+\s*x\s+|"
    r"TER-[0-9A-Z/]+\s*(?:with|-|:)\s*\d+\s*x\s+|"
    r"LAU-115:\s*\d+\s*x\s*LAU-127\s*-\s*\d+\s*x\s+|"
    r"LAU-115C\s*-\s*|"
    r"LAU-117\s*-\s*|"
    r"LAU-88\s*-\s*\d+\s*x\s+|"
    r"LAU-(?:3|10|61|68|131)\s*-\s*\d+\s*x\s+|"
    r"AMBER\s+\d+\s*x\s+|"
    r"\d+\s*x\s+"
    r")",
    re.IGNORECASE,
)

# Normalize common weapon family names after stripping rack prefixes.
_FAMILY_NORMALIZE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"^GBU-53/B\s+SDB\s*II\b.*", re.IGNORECASE), "GBU-53/B SDB II"),
    (re.compile(r"^GBU-39/B\s+SDB\b.*", re.IGNORECASE), "GBU-39/B SDB"),
    (re.compile(r"^GBU-38(?:\(V\)\d+/B)?\b.*", re.IGNORECASE), "GBU-38"),
    (re.compile(r"^GBU-54\b.*", re.IGNORECASE), "GBU-54"),
    (re.compile(r"^GBU-62\b.*", re.IGNORECASE), "GBU-62"),
    (re.compile(r"^GBU-12\b.*", re.IGNORECASE), "GBU-12"),
    (re.compile(r"^GBU-16\b.*", re.IGNORECASE), "GBU-16"),
    (re.compile(r"^GBU-10\b.*", re.IGNORECASE), "GBU-10"),
    (re.compile(r"^GBU-24[A-Z/]*\b.*", re.IGNORECASE), "GBU-24"),
    (
        re.compile(r"^(GBU-31\(V\)\d+/B)\b.*", re.IGNORECASE),
        r"\1",
    ),
    (
        re.compile(r"^(GBU-32\(V\)\d+/B)\b.*", re.IGNORECASE),
        r"\1",
    ),
    (re.compile(r"^CBU-(87|97|99|103|105)\b.*", re.IGNORECASE), r"CBU-\1"),
    (re.compile(r"^Mk-20\s+Rockeye\b.*", re.IGNORECASE), "Mk-20 Rockeye"),
    (re.compile(r"^Mk-82\s+AIR\s+Ballute\b.*", re.IGNORECASE), "Mk-82 AIR Ballute"),
    (re.compile(r"^Mk-82\s+Snakeye\b.*", re.IGNORECASE), "Mk-82 Snakeye"),
    (re.compile(r"^Mk-82Y\b.*", re.IGNORECASE), "Mk-82Y"),
    (re.compile(r"^Mk-82\b.*", re.IGNORECASE), "Mk-82"),
    (re.compile(r"^Mk-83\s+AIR\b.*", re.IGNORECASE), "Mk-83 AIR"),
    (re.compile(r"^Mk-83\b.*", re.IGNORECASE), "Mk-83"),
    (re.compile(r"^Mk-84\s+AIR\b.*", re.IGNORECASE), "Mk-84 AIR"),
    (re.compile(r"^Mk-84\b.*", re.IGNORECASE), "Mk-84"),
    (re.compile(r"^(BDU-(?:33|45B?|50HD|50LD|50LGB))\b.*", re.IGNORECASE), r"\1"),
    (re.compile(r"^(AGM-65[DEFGHK])\b.*", re.IGNORECASE), r"\1"),
    (re.compile(r"^(AGM-154[ABC])\b.*", re.IGNORECASE), r"\1"),
    (re.compile(r"^(AGM-88[CEFJ])\b.*", re.IGNORECASE), r"\1"),
    (re.compile(r"^(AGM-84[DEHK])\b.*", re.IGNORECASE), r"\1"),
    (re.compile(r"^(AGM-158[AB]?)\b.*", re.IGNORECASE), r"\1"),
    (re.compile(r"^(AIM-120(?:C-[578]|D-3|D|B|C))\b.*", re.IGNORECASE), r"\1"),
    (re.compile(r"^(AIM-174B)\b.*", re.IGNORECASE), r"\1"),
    (re.compile(r"^(AIM-260A)\b.*", re.IGNORECASE), r"\1"),
    (re.compile(r"^(AIM-200A)\b.*", re.IGNORECASE), r"\1"),
    (re.compile(r"^(AIM-9[LMPX]\d?)\b.*", re.IGNORECASE), r"\1"),
    (re.compile(r"^Captive\s+AIM-9M\b.*", re.IGNORECASE), "Captive AIM-9M"),
    (re.compile(r"^ADM-141A\s+TALD\b.*", re.IGNORECASE), "ADM-141A TALD"),
    (re.compile(r"^ADM-160[A-Z]?\s+MALD\b.*", re.IGNORECASE), "ADM-160 MALD"),
    (re.compile(r"^APKWS\s+M151\s+HE\b.*", re.IGNORECASE), "APKWS M151 HE"),
    (re.compile(r"^APKWS\s+M282\s+MPP\b.*", re.IGNORECASE), "APKWS M282 MPP"),
    (
        re.compile(r"^UnGd\s+Rkts,\s*70\s*mm\s+Hydra\s+70\s+(.+)$", re.IGNORECASE),
        r"Hydra 70 \1",
    ),
    (
        re.compile(r"^UnGd\s+Rkts,\s*127\s*mm\s+Zuni\b.*$", re.IGNORECASE),
        "Zuni 127mm",
    ),
)

# Directory index cache: (dir_str, dir_mtime_ns) -> {unit_type_id: [lua_paths]}
_DIR_UNIT_FILES_CACHE: dict[tuple[str, int], dict[str, list[Path]]] = {}

# Cache parsed payload names keyed by (unit_type_id, ((path_str, mtime_ns), ...))
_PAYLOAD_NAMES_CACHE: dict[tuple[str, tuple[tuple[str, int], ...]], set[str]] = {}


def clear_payload_names_cache() -> None:
    """Reset module-level payload caches (useful for tests)."""
    _DIR_UNIT_FILES_CACHE.clear()
    _PAYLOAD_NAMES_CACHE.clear()


def _dir_unit_files_index(payload_dir: Path) -> dict[str, list[Path]]:
    try:
        dir_mtime_ns = payload_dir.stat().st_mtime_ns
    except OSError:
        return {}
    dir_str = str(payload_dir)
    key = (dir_str, dir_mtime_ns)
    cached = _DIR_UNIT_FILES_CACHE.get(key)
    if cached is not None:
        return cached
    for existing_key in [k for k in _DIR_UNIT_FILES_CACHE if k[0] == dir_str]:
        del _DIR_UNIT_FILES_CACHE[existing_key]
    index: dict[str, list[Path]] = {}
    for payload_path in sorted(payload_dir.glob("*.lua")):
        file_unit_id = _file_unit_type(payload_path)
        if file_unit_id is not None:
            index.setdefault(file_unit_id, []).append(payload_path)
    _DIR_UNIT_FILES_CACHE[key] = index
    return index


def _natural_sort_key(text: str) -> list[object]:
    parts = _NATURAL_SPLIT_RE.split(text.casefold())
    return [int(part) if part.isdigit() else part for part in parts]


def _ensure_unit_payload_globals() -> None:
    if FlyingType._UnitPayloadGlobals is None:
        from dcs import task

        FlyingType._UnitPayloadGlobals = {
            v.internal_name: v.id for _, v in task.MainTask.map.items()
        }


def _user_and_retribution_dirs() -> list[Path]:
    """Return unique existing payload directories for user-made and Retribution presets."""
    candidates: list[Optional[Path]] = [
        PayloadDirectories.preferred,
        PayloadDirectories.user(),
        PayloadDirectories.fallback,
    ]
    seen: set[Path] = set()
    result: list[Path] = []
    for path in candidates:
        if path is None or not path.exists():
            continue
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        result.append(resolved)
    return result


def _file_unit_type(payload_path: Path) -> Optional[str]:
    try:
        with payload_path.open("r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                match = _PAYLOAD_FILE_UNIT_RE.search(line)
                if match:
                    return match.group(1)
    except OSError:
        logging.exception("Failed reading payload header from %s", payload_path)
    return None


def user_and_retribution_payload_names(unit_type: Type[FlyingType]) -> set[str]:
    """Return payload names defined in user UnitPayloads and Retribution customized_payloads."""
    unit_id = unit_type.id
    matching_files: list[tuple[Path, int]] = []
    for payload_dir in _user_and_retribution_dirs():
        for payload_path in _dir_unit_files_index(payload_dir).get(unit_id, ()):
            try:
                mtime_ns = payload_path.stat().st_mtime_ns
            except OSError:
                continue
            matching_files.append((payload_path, mtime_ns))

    cache_key = (
        unit_id,
        tuple((str(path), mtime_ns) for path, mtime_ns in matching_files),
    )
    cached = _PAYLOAD_NAMES_CACHE.get(cache_key)
    if cached is not None:
        return set(cached)

    _ensure_unit_payload_globals()
    names: set[str] = set()
    for payload_path, _ in matching_files:
        try:
            payload_main = lua.loads(
                payload_path.read_text(encoding="utf-8", errors="ignore"),
                _globals=FlyingType._UnitPayloadGlobals,
                unknown_variable_lookup=FlyingType._unknown_payload_global(
                    payload_path
                ),
            )
            unit_payloads = payload_main.get("unitPayloads", {})
            if unit_payloads.get("unitType") != unit_id:
                continue
            for load in unit_payloads.get("payloads", {}).values():
                name = load.get("name")
                if name:
                    names.add(str(name))
        except Exception:
            logging.exception("Failed to parse payload names from %s", payload_path)

    _PAYLOAD_NAMES_CACHE[cache_key] = set(names)
    return names


def allowed_ui_loadouts_for_aircraft(
    aircraft: AircraftType, current: Optional[Loadout] = None
) -> list[Loadout]:
    """Return sorted loadouts restricted to user-made and Retribution presets.

    Falls back to all loaded payloads if an aircraft has no user or Retribution
    presets, and preserves ``current`` if editing a flight that already carries
    a legacy DCS stock preset.
    """
    all_loadouts = list(Loadout.iter_for_aircraft(aircraft))
    allowed_names = user_and_retribution_payload_names(aircraft.dcs_unit_type)
    filtered = [lo for lo in all_loadouts if lo.name in allowed_names]
    if not filtered:
        filtered = all_loadouts

    if aircraft.dcs_unit_type is FA_18C_hornet and not is_ch_aim174b_active():
        filtered = [lo for lo in filtered if not lo.name.endswith(" (AIM-174B)")]

    if (
        current is not None
        and not current.is_custom
        and current.name
        and not any(lo.name == current.name for lo in filtered)
    ):
        filtered.append(current)

    return sorted(filtered, key=lambda lo: lo.name.casefold())


def _contains_any(text: str, keywords: tuple[str, ...]) -> bool:
    return any(keyword in text for keyword in keywords)


def categorize_weapon(weapon: Weapon) -> str:
    """Classify a weapon into a flat submenu category."""
    group_type = weapon.weapon_group.type
    if group_type in (
        WeaponType.TGP,
        WeaponType.JAMMER,
        WeaponType.OFFENSIVE_JAMMER,
    ):
        return "Pods & EW"
    if group_type is WeaponType.DECOY:
        return "Decoys & Special"
    if group_type is WeaponType.ARM:
        return "A-G Missiles"
    if group_type is WeaponType.LGB:
        return "GBU / Guided Bombs"

    # Match against display name first so rack/pylon prefixes in CLSIDs (e.g.
    # CFT_L_CBU_103, F15EX_AIM-260A_CFT_F, AIM_120C-7_IRST_LEFT) never misclassify.
    name = weapon.name.casefold()
    clsid = weapon.clsid.casefold()

    if _contains_any(name, ("mald", "tald", "adm-", "decoy", "cargo")):
        return "Decoys & Special"

    # Check A-A / A-G missiles & bombs before fuel/pod/gun keywords so e.g.
    # "AIM-174B Gunslinger" or "AIM-120C + IRST POD" stay in A-A Missiles.
    if _contains_any(
        name, ("cbu-", "mk-20", "rockeye", "rbk-", "kmgu", "bl-755", "cluster")
    ):
        return "CBU / Cluster"

    if _contains_any(
        name,
        (
            "gbu-",
            "sdb",
            "jdam",
            "ljdam",
            "paveway",
            "kab-",
            "ls-6",
            "spice",
            "guided bomb",
            "blu-107",
        ),
    ):
        return "GBU / Guided Bombs"

    if (
        _contains_any(
            name,
            (
                "aim-",
                "iris-t",
                "mica",
                "pl-5",
                "pl-8",
                "pl-12",
                "pl-15",
                "meteor",
                "magic",
                "sidewinder",
                "amraam",
                "sparrow",
                "phoenix",
                "aam",
            ),
        )
        or _R_SERIES_AA_RE.search(name) is not None
    ):
        return "A-A Missiles"

    if _contains_any(name, ("fuel", "tank", "cft", "gal", "ptb", "drop tank")):
        return "Fuel Tanks"

    # Check Pods & EW before A-G missiles so HTS ("HARM Targeting System") and
    # Fantasmagoria ELINT stay in Pods & EW; A-A/CBU/GBU already matched above.
    if _contains_any(
        name,
        (
            "tgp",
            "targeting",
            "litening",
            "atflir",
            "sniper",
            "lantirn",
            "aaq-",
            "hts",
            "asq-",
            "aww-",
            "data link",
            "datalink",
            "ecm",
            "alq-",
            "pids",
            "aux",
            "jammer",
            "irst",
            "legion",
            "nav pod",
            "smoke",
            "acmi",
            "tacts",
            "elint",
            "pod",
        ),
    ):
        return "Pods & EW"

    if (
        _contains_any(
            name,
            (
                "agm-",
                "kh-",
                "as-",
                "harpoon",
                "slam",
                "jassm",
                "jsow",
                "maverick",
                "aargm",
                "siaw",
                "hellfire",
                "brimstone",
                "alarm",
                "vikhr",
                "ataka",
                "shturm",
                "scud",
                "missile",
            ),
        )
        or _ASM_WORD_RE.search(name) is not None
    ):
        return "A-G Missiles"

    if _GUN_WORD_RE.search(name) is not None:
        return "Decoys & Special"

    text = f"{name} {clsid}"

    if (
        _contains_any(
            text,
            (
                "hydra",
                "apkws",
                "lau-3",
                "lau-68",
                "lau-131",
                "zuni",
                "rocket",
                "rkts",
                "b-8",
                "ub-",
                "b-13",
            ),
        )
        or _S_SERIES_ROCKET_RE.search(text) is not None
    ):
        return "Rockets"

    if _contains_any(
        text,
        (
            "mk-8",
            "mk-81",
            "mk-82",
            "mk-83",
            "mk-84",
            "m117",
            "fab-",
            "ofab",
            "betab",
            "bdu-",
            "blu-",
            "bomb",
            "gpb",
        ),
    ):
        return "Unguided Bombs"

    # Fallback CLSID check for pods whose display name omits "pod" (e.g. GPU-5, SUU-23, KG-600).
    if "pod" in clsid:
        return "Pods & EW"

    return "Other"


def _is_training_bomb(text: str) -> bool:
    return _contains_any(text, ("bdu-", "practice", "inert", "training")) or (
        " tp " in f" {text} " or text.endswith(" tp")
    )


def weapon_menu_path(weapon: Weapon) -> tuple[str, ...]:
    """Return the DCS-style Level-1 (and optional Level-2) menu path for ``weapon``."""
    text = f"{weapon.name} {weapon.clsid}".casefold()
    base_cat = categorize_weapon(weapon)

    if base_cat == "A-A Missiles":
        return ("AA MISSILES",)
    if base_cat == "A-G Missiles":
        return ("AG MISSILES",)
    if base_cat == "Fuel Tanks":
        return ("FUEL TANKS",)
    if base_cat == "Decoys & Special":
        return ("DECOYS & SPECIAL",)

    if base_cat in ("CBU / Cluster", "GBU / Guided Bombs", "Unguided Bombs"):
        if _is_training_bomb(text):
            return ("BOMBS", "Training")
        if base_cat == "CBU / Cluster":
            return ("BOMBS", "CBU")
        if base_cat == "GBU / Guided Bombs":
            return ("BOMBS", "GBU")
        return ("BOMBS", "MK")

    if base_cat == "Pods & EW":
        if _contains_any(
            text,
            (
                "tgp",
                "targeting",
                "litening",
                "atflir",
                "sniper",
                "lantirn",
                "aaq-",
                "nav pod",
                "irst",
                "legion",
                "hts",
                "asq-213",
                "aww-",
                "datalink",
                "data link",
            ),
        ):
            return ("PODS", "Targeting / NAV")
        if _contains_any(text, ("ecm", "alq-", "pids", "aux", "jammer")):
            return ("PODS", "EW / ECM")
        return ("PODS", "Other Pods")

    if base_cat == "Rockets":
        if "apkws" in text:
            return ("ROCKETS", "APKWS")
        if _contains_any(text, ("hydra", "lau-3", "lau-61", "lau-68", "lau-131")):
            return ("ROCKETS", "Hydra / 70mm")
        if _contains_any(text, ("zuni", "lau-10")):
            return ("ROCKETS", "Zuni / Heavy")
        return ("ROCKETS", "Other Rockets")

    return ("OTHER",)


def weapon_display_name(
    weapon: Weapon,
    dcs_unit_type: Optional[Type[FlyingType]] = None,
    pylon_number: Optional[int] = None,
) -> str:
    """Return UI display label for ``weapon`` without mutating pydcs data."""
    if dcs_unit_type is FA_18C_hornet:
        return format_hornet_aim174b_weapon_name(
            weapon.clsid, weapon.name, pylon_number
        )
    return weapon.name


def extract_weapon_family(weapon: Weapon, display_name: Optional[str] = None) -> str:
    """Normalize a weapon store string down to its family name for Level-3 grouping."""
    raw = (display_name if display_name is not None else weapon.name).strip()
    stripped = raw
    for _ in range(3):
        updated = _RACK_PREFIX_RE.sub("", stripped).strip()
        if updated == stripped:
            break
        stripped = updated

    for pattern, repl in _FAMILY_NORMALIZE_PATTERNS:
        if pattern.match(stripped):
            return pattern.sub(repl, stripped).strip()

    if " - " in stripped:
        return stripped.split(" - ", 1)[0].strip()
    return stripped


def _build_family_nodes(
    weapons: list[Weapon],
    display_name_fn: Optional[Callable[[Weapon], str]] = None,
) -> tuple[WeaponMenuNode, ...]:
    """Group stores with >= 2 variants into family submenus; keep singletons flat."""
    label_of = display_name_fn or (lambda w: w.name)
    by_family: dict[str, list[Weapon]] = {}
    for weapon in weapons:
        family = extract_weapon_family(weapon, label_of(weapon))
        by_family.setdefault(family, []).append(weapon)

    nodes: list[WeaponMenuNode] = []
    for family, items in by_family.items():
        sorted_items = sorted(items, key=lambda w: _natural_sort_key(label_of(w)))
        if len(sorted_items) >= 2:
            children = tuple(
                WeaponMenuNode(label=label_of(item), weapon=item)
                for item in sorted_items
            )
            nodes.append(
                WeaponMenuNode(
                    label=f"{family} ({len(sorted_items)})",
                    children=children,
                )
            )
        else:
            only = sorted_items[0]
            nodes.append(WeaponMenuNode(label=label_of(only), weapon=only))

    return tuple(sorted(nodes, key=lambda node: _natural_sort_key(node.label)))


def build_weapon_menu_tree(
    weapons: Iterable[Weapon],
    display_name_fn: Optional[Callable[[Weapon], str]] = None,
) -> list[WeaponMenuNode]:
    """Build a multi-level DCS-style weapon menu tree (Category -> Subcategory -> Family)."""
    by_top: dict[str, dict[Optional[str], list[Weapon]]] = {}
    for weapon in weapons:
        path = weapon_menu_path(weapon)
        top = path[0]
        sub = path[1] if len(path) > 1 else None
        by_top.setdefault(top, {}).setdefault(sub, []).append(weapon)

    sub_orders: dict[str, tuple[str, ...]] = {
        "BOMBS": BOMB_SUBCATEGORY_ORDER,
        "PODS": POD_SUBCATEGORY_ORDER,
        "ROCKETS": ROCKET_SUBCATEGORY_ORDER,
    }

    tree: list[WeaponMenuNode] = []
    for top in TOP_LEVEL_MENU_ORDER:
        sub_map = by_top.get(top)
        if not sub_map:
            continue

        real_subs = [sub for sub in sub_map.keys() if sub is not None]
        if not real_subs:
            flat_weapons = sub_map.get(None, [])
            tree.append(
                WeaponMenuNode(
                    label=top,
                    children=_build_family_nodes(flat_weapons, display_name_fn),
                )
            )
            continue

        # Flatten PODS / ROCKETS if only a single subcategory exists on this pylon,
        # but keep BOMBS subcategories (CBU / GBU / MK / Training) explicit like DCS ME.
        if top != "BOMBS" and len(real_subs) == 1:
            combined = [w for items in sub_map.values() for w in items]
            tree.append(
                WeaponMenuNode(
                    label=top,
                    children=_build_family_nodes(combined, display_name_fn),
                )
            )
            continue

        ordered_subs: list[str] = [
            s for s in sub_orders.get(top, ()) if s in sub_map and sub_map[s]
        ]
        for s in sorted(real_subs):
            if s not in ordered_subs:
                ordered_subs.append(s)

        sub_nodes = tuple(
            WeaponMenuNode(
                label=sub_name,
                children=_build_family_nodes(sub_map[sub_name], display_name_fn),
            )
            for sub_name in ordered_subs
        )
        tree.append(WeaponMenuNode(label=top, children=sub_nodes))

    return tree


def format_pylon_label(
    aircraft_dcs_id: str, pylon_number: int, allowed_weapons: Iterable[Weapon]
) -> str:
    """Return a readable pylon label, adding role suffixes for special stations."""
    explicit = EXPLICIT_PYLON_LABELS.get(aircraft_dcs_id, {}).get(pylon_number)
    if explicit is not None:
        return f"{pylon_number} ({explicit})"

    weapons = list(allowed_weapons)
    if weapons:
        categories = {categorize_weapon(w) for w in weapons}
        if categories == {"Fuel Tanks"}:
            return f"{pylon_number} (Fuel)"
        if categories == {"Pods & EW"}:
            return f"{pylon_number} (Pod)"
    return str(pylon_number)


class QSearchableLoadoutComboBox(QComboBox):
    """Editable, case-insensitive substring-searchable loadout dropdown."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.setMinimumContentsLength(24)
        self.setStyleSheet(
            "QComboBox { border: 1px solid #3B4656; }"
            "QComboBox:hover, QComboBox:focus { border: 1px solid #3592C4; }"
        )

        completer = QCompleter(self.model(), self)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.setCompleter(completer)
        line_edit = self.lineEdit()
        if line_edit is not None:
            line_edit.editingFinished.connect(self._sync_index_from_text)

    def _sync_index_from_text(self) -> None:
        text = self.currentText().strip()
        if not text:
            return
        cur_idx = self.currentIndex()
        if cur_idx >= 0 and self.itemText(cur_idx).strip() == text:
            return
        idx = self.findText(text, Qt.MatchFlag.MatchExactly)
        if idx == -1:
            idx = self.findText(text, Qt.MatchFlag.MatchFixedString)
        if idx >= 0 and idx != cur_idx:
            self.setCurrentIndex(idx)

    def select_loadout_by_name(self, name: str) -> None:
        """Select the matching item index so currentData stays synced with text."""
        idx = self.findText(name, Qt.MatchFlag.MatchExactly)
        if idx == -1:
            idx = self.findText(name, Qt.MatchFlag.MatchFixedString)
        if idx >= 0:
            self.setCurrentIndex(idx)
        else:
            self.setCurrentText(name)

    def current_loadout(self) -> Optional[Loadout]:
        """Return the displayed Loadout; return None for unmatched/cleared text."""
        text = self.currentText().strip()
        if not text:
            return None
        cur_idx = self.currentIndex()
        if cur_idx >= 0 and self.itemText(cur_idx).strip() == text:
            data = self.currentData()
            if isinstance(data, Loadout):
                return data
        idx = self.findText(text, Qt.MatchFlag.MatchExactly)
        if idx == -1:
            idx = self.findText(text, Qt.MatchFlag.MatchFixedString)
        if idx >= 0:
            matched = self.itemData(idx)
            if isinstance(matched, Loadout):
                return matched
        return None
