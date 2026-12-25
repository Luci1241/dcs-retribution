from abc import abstractmethod
from typing import Any, Callable, Generic, Optional, TypeVar

from game import Game
from game.coalition import Coalition
from game.dcs.aircrafttype import AircraftType
from game.dcs.groundunittype import GroundUnitType
from game.dcs.unittype import UnitType
from game.squadrons import Squadron
from game.theater import ControlPoint, ParkingType

ItemType = TypeVar("ItemType")


class TransactionError(RuntimeError):
    def __init__(self, message: str) -> None:
        super().__init__(message)


class PurchaseAdapter(Generic[ItemType]):
    def __init__(self, coalition: Coalition) -> None:
        self.coalition = coalition

    def buy(self, item: ItemType, quantity: int) -> None:
        for _ in range(quantity):
            if self.has_pending_sales(item):
                if self.coalition.budget < self.price_of(item):
                    raise TransactionError(f"Cannot buy more {item}")
                self.do_cancel_sale(item)
            elif self.can_buy(item):
                self.do_purchase(item)
            else:
                raise TransactionError(f"Cannot buy more {item}")
            self.coalition.adjust_budget(-self.price_of(item))

    def buy_up_to(self, item: ItemType, max_quantity: int) -> int:
        bought = 0
        for _ in range(max_quantity):
            if not self.can_buy(item):
                break
            self.buy(item, 1)
            bought += 1
        return bought

    def sell_up_to(self, item: ItemType, max_quantity: int) -> int:
        sold = 0
        for _ in range(max_quantity):
            if not self.can_sell_or_cancel(item):
                break
            self.sell(item, 1)
            sold += 1
        return sold

    def sell(self, item: ItemType, quantity: int) -> None:
        for _ in range(quantity):
            if self.has_pending_orders(item):
                self.do_cancel_purchase(item)
            elif self.can_sell(item):
                self.do_sale(item)
            else:
                raise TransactionError(f"Cannot sell more {item}")
            self.coalition.adjust_budget(self.price_of(item))

    def has_pending_orders(self, item: ItemType) -> bool:
        return self.pending_delivery_quantity(item) > 0

    def has_pending_sales(self, item: ItemType) -> bool:
        return self.pending_delivery_quantity(item) < 0

    @abstractmethod
    def current_quantity_of(self, item: ItemType) -> int: ...

    @abstractmethod
    def pending_delivery_quantity(self, item: ItemType) -> int: ...

    def expected_quantity_next_turn(self, item: ItemType) -> int:
        return self.current_quantity_of(item) + self.pending_delivery_quantity(item)

    def can_buy(self, item: ItemType) -> bool:
        return self.coalition.budget >= self.price_of(item)

    def can_sell_or_cancel(self, item: ItemType) -> bool:
        return self.can_sell(item) or self.has_pending_orders(item)

    @abstractmethod
    def can_sell(self, item: ItemType) -> bool: ...

    @abstractmethod
    def do_purchase(self, item: ItemType) -> None: ...

    @abstractmethod
    def do_cancel_purchase(self, item: ItemType) -> None: ...

    @abstractmethod
    def do_sale(self, item: ItemType) -> None: ...

    @abstractmethod
    def do_cancel_sale(self, item: ItemType) -> None: ...

    @abstractmethod
    def price_of(self, item: ItemType) -> int: ...

    @abstractmethod
    def name_of(self, item: ItemType, multiline: bool = False) -> str: ...

    @abstractmethod
    def unit_type_of(self, item: ItemType) -> UnitType[Any]: ...


class AircraftPurchaseAdapter(PurchaseAdapter[Squadron]):
    def __init__(
        self,
        control_point: Optional[ControlPoint] = None,
        *,
        coalition: Optional[Coalition] = None,
    ) -> None:
        if control_point is None and coalition is None:
            raise ValueError(
                "AircraftPurchaseAdapter requires a control_point or coalition"
            )
        resolved_coalition = (
            coalition if coalition is not None else control_point.coalition  # type: ignore[union-attr]
        )
        super().__init__(resolved_coalition)
        self.control_point = control_point

    def target_control_point(self, item: Squadron) -> ControlPoint:
        return item.arrival

    def is_authorized(self, item: Squadron) -> bool:
        return item.player.is_blue or bool(
            getattr(item.coalition.game.settings, "enable_enemy_buy_sell", False)
        )

    def buy(self, item: Squadron, quantity: int) -> None:
        if not self.is_authorized(item):
            raise TransactionError(
                "OPFOR buy/sell actions are disabled in campaign settings."
            )
        for _ in range(quantity):
            if not self.can_buy(item):
                reason = self.cannot_buy_reason(item) or f"Cannot buy more {item}"
                raise TransactionError(reason)
            if self.has_pending_sales(item):
                self.do_cancel_sale(item)
            else:
                self.do_purchase(item)
            item.coalition.adjust_budget(-self.price_of(item))

    def sell(self, item: Squadron, quantity: int) -> None:
        if not self.is_authorized(item):
            raise TransactionError(
                "OPFOR buy/sell actions are disabled in campaign settings."
            )
        for _ in range(quantity):
            if self.has_pending_orders(item):
                self.do_cancel_purchase(item)
            elif self.can_sell(item):
                self.do_sale(item)
            else:
                reason = self.cannot_sell_reason(item) or f"Cannot sell more {item}"
                raise TransactionError(reason)
            item.coalition.adjust_budget(self.price_of(item))

    def pending_delivery_quantity(self, item: Squadron) -> int:
        return item.pending_deliveries

    def current_quantity_of(self, item: Squadron) -> int:
        return item.owned_aircraft

    def cannot_buy_reason(
        self,
        item: Squadron,
        *,
        unclaimed_parking_override: Optional[int] = None,
        total_parking_override: Optional[int] = None,
    ) -> Optional[str]:
        if not self.is_authorized(item):
            return (
                "Cannot buy: OPFOR buy/sell actions are disabled in campaign settings."
            )

        reasons: list[str] = []
        price = self.price_of(item)
        if item.coalition.budget < price:
            reasons.append(
                f"insufficient budget (${item.coalition.budget:.2f}M < ${price}M)"
            )

        # Cancelling a pending sale (pending_deliveries < 0) only requires
        # authorization and sufficient budget, matching PurchaseAdapter.buy().
        if not self.has_pending_sales(item):
            target_cp = self.target_control_point(item)
            prefix = "destination " if item.destination is not None else ""
            if total_parking_override is None or unclaimed_parking_override is None:
                parking_type = ParkingType().from_squadron(item)
                total_parking = (
                    target_cp.total_aircraft_parking(parking_type)
                    if total_parking_override is None
                    else total_parking_override
                )
                unclaimed_parking = (
                    target_cp.unclaimed_parking(parking_type)
                    if unclaimed_parking_override is None
                    else unclaimed_parking_override
                )
            else:
                total_parking = total_parking_override
                unclaimed_parking = unclaimed_parking_override

            if total_parking <= 0:
                reasons.append(f"no compatible parking at {prefix}{target_cp.name}")
            elif unclaimed_parking <= 0:
                reasons.append(f"no available parking at {prefix}{target_cp.name}")

            if not item.has_aircraft_capacity_for(1):
                reasons.append(f"squadron at max capacity ({item.max_size})")

        if not reasons:
            return None
        return "Cannot buy: " + "; ".join(reasons) + "."

    def cannot_sell_reason(self, item: Squadron) -> Optional[str]:
        if not self.is_authorized(item):
            return (
                "Cannot sell: OPFOR buy/sell actions are disabled in campaign settings."
            )
        if self.has_pending_orders(item) or self.can_sell(item):
            return None
        return "Cannot sell: no pending orders or idle aircraft."

    def can_buy(self, item: Squadron) -> bool:
        return self.cannot_buy_reason(item) is None

    def can_sell_or_cancel(self, item: Squadron) -> bool:
        return self.cannot_sell_reason(item) is None

    def can_sell(self, item: Squadron) -> bool:
        return item.untasked_aircraft > 0

    def do_purchase(self, item: Squadron) -> None:
        item.pending_deliveries += 1

    def do_cancel_purchase(self, item: Squadron) -> None:
        item.pending_deliveries -= 1

    def do_sale(self, item: Squadron) -> None:
        item.untasked_aircraft -= 1
        item.pending_deliveries -= 1

    def do_cancel_sale(self, item: Squadron) -> None:
        item.untasked_aircraft += 1
        item.pending_deliveries += 1

    def price_of(self, item: Squadron) -> int:
        return item.aircraft.price

    def name_of(self, item: Squadron, multiline: bool = False) -> str:
        if multiline:
            separator = "<br />"
        else:
            separator = " "
        return separator.join([item.aircraft.display_name, str(item)])

    def unit_type_of(self, item: Squadron) -> AircraftType:
        return item.aircraft


class GroundUnitPurchaseAdapter(PurchaseAdapter[GroundUnitType]):
    def __init__(
        self,
        control_point: ControlPoint,
        coalition: Coalition,
        game: Game,
        inventory_changed: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__(coalition)
        self.control_point = control_point
        self.game = game
        self.inventory_changed = inventory_changed

    def _authorized(self) -> bool:
        owner = self.control_point.captured
        return owner.is_blue or (
            owner.is_red and self.game.settings.enable_enemy_buy_sell
        )

    def buy(self, item: GroundUnitType, quantity: int) -> None:
        if not self._authorized():
            raise TransactionError("Ground unit purchases are not authorized")
        pending_before = self.pending_delivery_quantity(item)
        try:
            super().buy(item, quantity)
        finally:
            if self.pending_delivery_quantity(item) != pending_before:
                self._publish_motorpool_update()

    def sell(self, item: GroundUnitType, quantity: int) -> None:
        if not self._authorized():
            raise TransactionError("Ground unit sales are not authorized")
        pending_before = self.pending_delivery_quantity(item)
        try:
            super().sell(item, quantity)
        finally:
            if self.pending_delivery_quantity(item) != pending_before:
                self._publish_motorpool_update()

    def _publish_motorpool_update(self) -> None:
        from game.server import EventStream
        from game.sim import GameUpdateEvents

        # Serialization no longer reconciles motorpools, so the purchase order
        # refresh reconciles on the game thread before publishing.
        events = GameUpdateEvents()
        self.game.refresh_motorpools(self.control_point, events=events)
        EventStream.put_nowait(events)
        if self.inventory_changed is not None:
            self.inventory_changed()

    def pending_delivery_quantity(self, item: GroundUnitType) -> int:
        return self.control_point.ground_unit_orders.pending_orders(item)

    def current_quantity_of(self, item: GroundUnitType) -> int:
        return self.control_point.base.total_units_of_type(item)

    def can_buy(self, item: GroundUnitType) -> bool:
        return (
            self._authorized()
            and super().can_buy(item)
            and self.control_point.has_ground_unit_source(self.game)
        )

    def can_sell(self, item: GroundUnitType) -> bool:
        return False

    def can_sell_or_cancel(self, item: GroundUnitType) -> bool:
        return self._authorized() and super().can_sell_or_cancel(item)

    def do_purchase(self, item: GroundUnitType) -> None:
        if not self._authorized():
            raise TransactionError("Ground unit purchases are not authorized")
        self.control_point.ground_unit_orders.order({item: 1})

    def do_cancel_purchase(self, item: GroundUnitType) -> None:
        if not self._authorized():
            raise TransactionError("Ground unit sales are not authorized")
        self.control_point.ground_unit_orders.sell({item: 1})

    def do_sale(self, item: GroundUnitType) -> None:
        raise TransactionError("Sale of ground units not allowed")

    def do_cancel_sale(self, item: GroundUnitType) -> None:
        raise TransactionError("Sale of ground units not allowed")

    def price_of(self, item: GroundUnitType) -> int:
        return item.price

    def name_of(self, item: GroundUnitType, multiline: bool = False) -> str:
        return f"{item}"

    def unit_type_of(self, item: GroundUnitType) -> GroundUnitType:
        return item
