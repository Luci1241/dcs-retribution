from __future__ import annotations

import logging
import random
from collections.abc import Mapping
from enum import Enum
from typing import List, Optional, TYPE_CHECKING
from uuid import UUID

from game.data.units import UnitClass
from game.dcs.groundunittype import GroundUnitType
from game.theater.player import Player
from .combat_stance import CombatStance

if TYPE_CHECKING:
    from game import Game
    from game.theater import ControlPoint

MAX_COMBAT_GROUP_PER_CP = 10


class CombatGroupRole(Enum):
    TANK = 1
    APC = 2
    IFV = 3
    ARTILLERY = 4
    SHORAD = 5
    LOGI = 6
    INFANTRY = 7
    ATGM = 8
    RECON = 9


DISTANCE_FROM_FRONTLINE = {
    CombatGroupRole.TANK: (2200, 3200),
    CombatGroupRole.APC: (2700, 3700),
    CombatGroupRole.IFV: (2700, 3700),
    CombatGroupRole.ARTILLERY: (16000, 18000),
    CombatGroupRole.SHORAD: (5000, 8000),
    CombatGroupRole.LOGI: (18000, 20000),
    CombatGroupRole.INFANTRY: (2800, 3300),
    CombatGroupRole.ATGM: (5200, 6200),
    CombatGroupRole.RECON: (2000, 3000),
}

GROUP_SIZES_BY_COMBAT_STANCE = {
    CombatStance.DEFENSIVE: [2, 4, 6],
    CombatStance.AGGRESSIVE: [2, 4, 6],
    CombatStance.RETREAT: [2, 4, 6, 8],
    CombatStance.BREAKTHROUGH: [4, 6, 6, 8],
    CombatStance.ELIMINATION: [2, 4, 4, 4, 6],
    CombatStance.AMBUSH: [1, 1, 2, 2, 2, 2, 4],
}


class CombatGroup:
    def __init__(
        self, role: CombatGroupRole, unit_type: GroundUnitType, size: int
    ) -> None:
        self.unit_type = unit_type
        self.size = size
        self.role = role
        self.start_position = None

    def __str__(self) -> str:
        s = f"ROLE : {self.role}\n"
        if self.size:
            s += f"UNITS {self.unit_type} * {self.size}"
        return s


# Unit classes plan_groundwar maps to a front-line role; any other class is
# skipped (never deployed). Partitioned into three tactical buckets so a base
# with a surplus of rear-area artillery deploys primarily maneuver armor with a
# small artillery/support complement, backfilling extra artillery only when
# maneuver and screen units cannot fill the supply cap.
_MANEUVER_UNIT_CLASSES = frozenset(
    {
        UnitClass.TANK,
        UnitClass.IFV,
        UnitClass.APC,
        UnitClass.ATGM,
    }
)
_SCREEN_UNIT_CLASSES = frozenset(
    {
        UnitClass.SHORAD,
        UnitClass.AAA,
        UnitClass.RECON,
    }
)
_SUPPORT_UNIT_CLASSES = frozenset(
    {
        UnitClass.ARTILLERY,
        UnitClass.LOGISTICS,
    }
)
_BUCKET_SPECS: tuple[tuple[frozenset[UnitClass], int], ...] = (
    (_MANEUVER_UNIT_CLASSES, 70),
    (_SCREEN_UNIT_CLASSES, 15),
    (_SUPPORT_UNIT_CLASSES, 15),
)
_BUCKET_WEIGHT_TOTAL = sum(weight for _, weight in _BUCKET_SPECS)
_DEPLOYABLE_UNIT_CLASSES = (
    _MANEUVER_UNIT_CLASSES | _SCREEN_UNIT_CLASSES | _SUPPORT_UNIT_CLASSES
)


def is_hostile_control_point(cp: ControlPoint, other: ControlPoint) -> bool:
    return (
        cp.captured != Player.NEUTRAL
        and other.captured != Player.NEUTRAL
        and other.captured != cp.captured
    )


def _select_proportional(
    pool: Mapping[GroundUnitType, int], cap: int
) -> dict[GroundUnitType, int]:
    """Deterministically select up to ``cap`` units using exact largest-remainder."""
    if cap <= 0 or not pool:
        return {}
    total = sum(pool.values())
    if total <= cap:
        return {ut: n for ut, n in pool.items() if n > 0}
    quotients: dict[GroundUnitType, int] = {}
    remainders: dict[GroundUnitType, int] = {}
    for ut, count in pool.items():
        q, r = divmod(count * cap, total)
        quotients[ut] = q
        remainders[ut] = r
    remaining = cap - sum(quotients.values())
    if remaining > 0:
        by_rem = sorted(
            pool,
            key=lambda ut: (
                -remainders[ut],
                -pool[ut],
                str(getattr(ut, "variant_id", "")),
            ),
        )
        for ut in by_rem[:remaining]:
            quotients[ut] += 1
    return {ut: n for ut, n in quotients.items() if n > 0}


def _allocate_bucket_quotas(
    avail_counts: tuple[int, int, int], limit: int
) -> tuple[int, int, int]:
    """Split ``limit`` across (maneuver, screen, support) with priority backfill."""
    quotas: list[int] = []
    remainders: list[int] = []
    for _, weight in _BUCKET_SPECS:
        q, r = divmod(limit * weight, _BUCKET_WEIGHT_TOTAL)
        quotas.append(q)
        remainders.append(r)
    rem = limit - sum(quotas)
    if rem > 0:
        order = sorted(range(len(_BUCKET_SPECS)), key=lambda i: (-remainders[i], i))
        for i in order[:rem]:
            quotas[i] += 1

    alloc = [min(quotas[i], avail_counts[i]) for i in range(len(_BUCKET_SPECS))]
    leftover = limit - sum(alloc)
    if leftover > 0:
        for i in range(len(_BUCKET_SPECS)):
            spare = avail_counts[i] - alloc[i]
            take = min(leftover, spare)
            alloc[i] += take
            leftover -= take
            if leftover == 0:
                break
    return (alloc[0], alloc[1], alloc[2])


def deployable_armor(cp: ControlPoint) -> dict[GroundUnitType, int]:
    """Per-type counts GroundPlanner.plan_groundwar deploys toward the front.

    When total deployable units exceed ``cp.frontline_unit_count_limit``, slots
    are budgeted armor-first (70% maneuver armor, 15% SHORAD/recon screen, 15%
    artillery/logistics support) with unused capacity backfilled in strict
    priority order (maneuver -> screen -> support) and deterministic
    largest-remainder variant selection within each bucket. No connected-enemy
    gate (reserve_armor_for applies it).
    """
    limit = cp.frontline_unit_count_limit
    pool = {
        unit_type: count
        for unit_type, count in cp.base.armor.items()
        if count > 0 and unit_type.unit_class in _DEPLOYABLE_UNIT_CLASSES
    }
    if limit <= 0 or not pool:
        return {}
    if sum(pool.values()) <= limit:
        return dict(pool)

    buckets: list[dict[GroundUnitType, int]] = [
        {ut: n for ut, n in pool.items() if ut.unit_class in bucket_classes}
        for bucket_classes, _ in _BUCKET_SPECS
    ]
    avail_counts = (
        sum(buckets[0].values()),
        sum(buckets[1].values()),
        sum(buckets[2].values()),
    )
    quotas = _allocate_bucket_quotas(avail_counts, limit)

    selected: dict[GroundUnitType, int] = {}
    for bucket_pool, bucket_cap in zip(buckets, quotas):
        selected.update(_select_proportional(bucket_pool, bucket_cap))

    return {ut: selected[ut] for ut in pool if ut in selected}


def reserve_armor_for(cp: ControlPoint) -> dict[GroundUnitType, int]:
    """The not-deployed remainder of a CP's armor, by type.

    Deployed is empty for a CP with no connected enemy CP (nothing reaches the
    front, so all armor is reserve), matching plan_groundwar, which only sends
    units to a front where there is a connected enemy CP.
    """
    has_enemy = any(is_hostile_control_point(cp, p) for p in cp.connected_points)
    deployed = deployable_armor(cp) if has_enemy else {}
    reserve: dict[GroundUnitType, int] = {}
    for unit_type, count in cp.base.armor.items():
        remainder = count - deployed.get(unit_type, 0)
        if remainder > 0:
            reserve[unit_type] = remainder
    return reserve


class GroundPlanner:
    def __init__(self, cp: ControlPoint, game: Game) -> None:
        self.cp = cp
        self.game = game
        self.connected_enemy_cp = [
            other
            for other in self.cp.connected_points
            if is_hostile_control_point(self.cp, other)
        ]
        self.tank_groups: List[CombatGroup] = []
        self.apc_group: List[CombatGroup] = []
        self.ifv_group: List[CombatGroup] = []
        self.art_group: List[CombatGroup] = []
        self.atgm_group: List[CombatGroup] = []
        self.logi_groups: List[CombatGroup] = []
        self.shorad_groups: List[CombatGroup] = []
        self.recon_groups: List[CombatGroup] = []

        self.units_per_cp: dict[UUID, List[CombatGroup]] = {}
        for cp in self.connected_enemy_cp:
            self.units_per_cp[cp.id] = []
        self.reserve: List[CombatGroup] = []

    def _collection_and_role_for(
        self, unit_class: UnitClass
    ) -> Optional[tuple[List[CombatGroup], CombatGroupRole]]:
        if unit_class is UnitClass.TANK:
            return self.tank_groups, CombatGroupRole.TANK
        if unit_class is UnitClass.APC:
            return self.apc_group, CombatGroupRole.APC
        if unit_class is UnitClass.ARTILLERY:
            return self.art_group, CombatGroupRole.ARTILLERY
        if unit_class is UnitClass.IFV:
            return self.ifv_group, CombatGroupRole.IFV
        if unit_class is UnitClass.LOGISTICS:
            return self.logi_groups, CombatGroupRole.LOGI
        if unit_class is UnitClass.ATGM:
            return self.atgm_group, CombatGroupRole.ATGM
        if unit_class in (UnitClass.SHORAD, UnitClass.AAA):
            return self.shorad_groups, CombatGroupRole.SHORAD
        if unit_class is UnitClass.RECON:
            return self.recon_groups, CombatGroupRole.RECON
        return None

    def plan_groundwar(self) -> None:
        for unit_type, count in self.cp.base.armor.items():
            if count > 0 and unit_type.unit_class not in _DEPLOYABLE_UNIT_CLASSES:
                logging.warning(
                    f"Unused front line vehicle at base {unit_type}: unknown unit class"
                )

        # Create combat groups from deployable_armor() so deployed + reserve
        # stay strictly synchronized with MotorpoolPopulator.
        for unit_type, available in deployable_armor(self.cp).items():
            mapping = self._collection_and_role_for(unit_type.unit_class)
            if mapping is None:
                continue
            collection, role = mapping

            while available > 0:
                if len(self.connected_enemy_cp) > 0:
                    enemy_cp: ControlPoint = random.choice(self.connected_enemy_cp)
                    frontline_stance = self.cp.stances.get(enemy_cp.id)
                    if not frontline_stance:
                        logging.warning(
                            f"{self.cp.name} lost its frontline stance for {enemy_cp.name}"
                        )
                        frontline_stance = CombatStance.DEFENSIVE
                    group_size_choice = GROUP_SIZES_BY_COMBAT_STANCE[frontline_stance]
                    if role == CombatGroupRole.SHORAD:
                        count = 1
                    else:
                        choices = [s for s in group_size_choice if s <= available]
                        if not choices:
                            choices.append(1)
                        count = random.choice(choices)

                    available -= count
                    group = CombatGroup(role, unit_type, count)
                    self.units_per_cp[enemy_cp.id].append(group)
                else:
                    group = CombatGroup(role, unit_type, available)
                    self.reserve.append(CombatGroup(role, unit_type, available))
                    available = 0
                collection.append(group)
