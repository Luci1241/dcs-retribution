"""Shared UI helpers for filtering loadouts, categorizing pylon weapons, and searching."""

from __future__ import annotations

import logging
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Type

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QCompleter
from dcs import lua
from dcs.payloads import PayloadDirectories
from dcs.unittype import FlyingType

from game.ato.loadouts import Loadout
from game.data.weapons import Weapon, WeaponType
from game.dcs.aircrafttype import AircraftType

WEAPON_CATEGORIES: tuple[str, ...] = (
    "A-A Missiles",
    "A-G Missiles",
    "GBU / Guided Bombs",
    "CBU / Cluster",
    "Unguided Bombs",
    "Rockets",
    "Fuel Tanks",
    "Pods & EW",
    "Decoys & Special",
    "Other",
)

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

_R_SERIES_AA_RE = re.compile(r"\br-(?:3|13|23|24|27|33|37|40|60|73|77)\b")
_S_SERIES_ROCKET_RE = re.compile(r"\bs-(?:5|8|13|24|25)\b")
_PAYLOAD_FILE_UNIT_RE = re.compile(r'\["unitType"]\s*=\s*"([^"]*)')

# Cache parsed payload names keyed by (unit_type_id, ((path_str, mtime_ns), ...))
_PAYLOAD_NAMES_CACHE: dict[tuple[str, tuple[tuple[str, int], ...]], set[str]] = {}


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
        for payload_path in sorted(payload_dir.glob("*.lua")):
            if _file_unit_type(payload_path) == unit_id:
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
    """Classify a weapon into a DCS-style submenu category."""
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

    text = f"{weapon.name} {weapon.clsid}".casefold()

    if _contains_any(text, ("fuel", "tank", "cft", "gal", "ptb", "drop tank")):
        return "Fuel Tanks"

    # Check Pods & EW before missiles so AWW-13 / AAQ-13 / PIDS+ always land here.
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
            "hts",
            "asq-",
            "aww-",
            "data link",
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
            "pod",
        ),
    ):
        return "Pods & EW"

    if _contains_any(
        text, ("mald", "tald", "adm-", "decoy", "gun", "cannon", "guv", "sppu", "cargo")
    ):
        return "Decoys & Special"

    if _contains_any(
        text, ("cbu-", "mk-20", "rockeye", "rbk-", "kmgu", "bl-755", "cluster")
    ):
        return "CBU / Cluster"

    # Check guided bombs before unguided bombs so JDAM/SDB/LJDAM stay grouped cleanly.
    if _contains_any(
        text,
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
            text,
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
        or _R_SERIES_AA_RE.search(text) is not None
    ):
        return "A-A Missiles"

    if _contains_any(
        text,
        (
            "agm-",
            "kh-",
            "as-",
            "harpoon",
            "slam",
            "jassm",
            "jsow",
            "maverick",
            "harm",
            "aargm",
            "siaw",
            "hellfire",
            "brimstone",
            "alarm",
            "vikhr",
            "ataka",
            "shturm",
            "asm",
            "scud",
            "missile",
        ),
    ):
        return "A-G Missiles"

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

    return "Other"


def group_weapons_by_category(
    weapons: Iterable[Weapon],
) -> List[Tuple[str, List[Weapon]]]:
    """Group and alphabetically sort weapons by category in display order."""
    buckets: Dict[str, List[Weapon]] = {cat: [] for cat in WEAPON_CATEGORIES}
    for weapon in weapons:
        buckets[categorize_weapon(weapon)].append(weapon)
    return [
        (cat, sorted(items, key=lambda w: w.name.casefold()))
        for cat in WEAPON_CATEGORIES
        if (items := buckets[cat])
    ]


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

        completer = QCompleter(self.model(), self)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.setCompleter(completer)

    def current_loadout(self) -> Optional[Loadout]:
        """Return the currently selected Loadout, matching exact typed text if needed."""
        data = self.currentData()
        if isinstance(data, Loadout):
            return data
        text = self.currentText().strip()
        if not text:
            return None
        idx = self.findText(text, Qt.MatchFlag.MatchExactly)
        if idx == -1:
            idx = self.findText(text, Qt.MatchFlag.MatchFixedString)
        if idx >= 0:
            matched = self.itemData(idx)
            if isinstance(matched, Loadout):
                return matched
        return None
