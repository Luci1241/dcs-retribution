from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Iterator, cast
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from PySide6.QtCore import QEvent, QModelIndex, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication, QStyleOptionViewItem, QWidget

from game.purchaseadapter import AircraftPurchaseAdapter, TransactionError
from game.theater import Player
from qt_ui.windows import AirWingDialog as air_wing_mod
from qt_ui.windows.AirWingDialog import (
    AirWingDialog,
    AirWingGroupingMode,
    GroupedAirWingModel,
    SquadronTreeDelegate,
    clear_session_tab_states,
)
from qt_ui.windows.GameUpdateSignal import GameUpdateSignal


def _make_fake_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return cast(QApplication, app)


def _make_signal() -> GameUpdateSignal:
    if GameUpdateSignal.instance is None:
        return GameUpdateSignal()
    return GameUpdateSignal.instance


class _FakeAirWing:
    def __init__(self, squadrons: list[Any]) -> None:
        self._squadrons = squadrons

    def iter_squadrons(self) -> Iterator[Any]:
        return iter(self._squadrons)

    @property
    def size(self) -> int:
        return len(self._squadrons)


class _FakeControlPoint:
    def __init__(self, name: str, total_parking: int) -> None:
        self.id = uuid4()
        self.name = name
        self._total_parking = total_parking
        self.coalition: Any = None

    def total_aircraft_parking(self, _parking_type: Any) -> int:
        return self._total_parking

    def allocated_aircraft(self, _parking_type: Any) -> Any:
        present = 0
        ordered = 0
        transferring = 0
        for sq in self.coalition.air_wing.iter_squadrons():
            if sq.location is self:
                present += sq.owned_aircraft
                if sq.destination is None:
                    ordered += sq.pending_deliveries
                else:
                    transferring -= sq.owned_aircraft
            if sq.destination is self:
                ordered += sq.pending_deliveries
                transferring += sq.owned_aircraft
        total = present + ordered + transferring
        return SimpleNamespace(
            total_present=present,
            total_ordered=ordered,
            total_transferring=transferring,
            total=total,
        )

    def unclaimed_parking(self, parking_type: Any) -> int:
        return (
            self.total_aircraft_parking(parking_type)
            - self.allocated_aircraft(parking_type).total
        )


class _FakeCoalition:
    def __init__(self, player: Player, budget: float, game: Any) -> None:
        self.player = player
        self.budget = budget
        self.game = game
        self.faction = SimpleNamespace(name=f"{player.name} Faction")
        self.ato = SimpleNamespace(packages=[])
        self.air_wing = _FakeAirWing([])

    def adjust_budget(self, amount: float) -> None:
        self.budget += amount


class _FakeSquadron:
    def __init__(
        self,
        name: str,
        coalition: _FakeCoalition,
        location: _FakeControlPoint,
        *,
        aircraft_name: str = "F-16C",
        variant_id: str = "F-16C",
        dcs_id: str = "F-16C_50",
        price: int = 20,
        owned: int = 4,
        untasked: int = 4,
        max_size: int = 12,
        pending: int = 0,
        destination: Any = None,
    ) -> None:
        self.id = uuid4()
        self.name = name
        self.nickname = None
        self.coalition = coalition
        self.location = location
        self.destination = destination
        self.aircraft = SimpleNamespace(
            display_name=aircraft_name,
            variant_id=variant_id,
            dcs_id=dcs_id,
            price=price,
            helicopter=False,
            lha_capable=False,
            flyable=True,
        )
        self.owned_aircraft = owned
        self.untasked_aircraft = untasked
        self.pending_deliveries = pending
        self.max_size = max_size
        self.living_pilots = [object()] * owned
        self.untasked_crewed_aircraft = untasked

    @property
    def player(self) -> Player:
        return self.coalition.player

    @property
    def arrival(self) -> _FakeControlPoint:
        return self.location if self.destination is None else self.destination

    def cancel_relocation(self) -> None:
        self.destination = None

    def has_aircraft_capacity_for(self, n: int) -> bool:
        if not self.coalition.game.settings.enable_squadron_aircraft_limits:
            return True
        return self.max_size - self.owned_aircraft - self.pending_deliveries >= n

    def __str__(self) -> str:
        return self.name


def _make_world(
    *,
    blue_budget: float = 100.0,
    red_budget: float = 80.0,
    enable_enemy_buy_sell: bool = False,
    enable_air_wing_adjustments: bool = True,
) -> tuple[Any, _FakeSquadron, _FakeSquadron, _FakeSquadron]:
    settings = SimpleNamespace(
        enable_enemy_buy_sell=enable_enemy_buy_sell,
        enable_air_wing_adjustments=enable_air_wing_adjustments,
        enable_squadron_aircraft_limits=True,
        ground_start_ai_planes=False,
    )
    game = SimpleNamespace(settings=settings, theater=SimpleNamespace(controlpoints=[]))
    blue = _FakeCoalition(Player.BLUE, blue_budget, game)
    red = _FakeCoalition(Player.RED, red_budget, game)
    game.blue = blue
    game.red = red
    game.coalition_for = lambda p: blue if p.is_blue else red
    game.air_wing_for = lambda p: game.coalition_for(p).air_wing

    cp_a = _FakeControlPoint("Al Dhafra", total_parking=10)
    cp_a.coalition = blue
    cp_b = _FakeControlPoint("Al Minhad", total_parking=12)
    cp_b.coalition = blue
    cp_red = _FakeControlPoint("Bandar Abbas", total_parking=10)
    cp_red.coalition = red

    b1 = _FakeSquadron(
        "77th FS", blue, cp_a, owned=4, untasked=4, price=20, max_size=12
    )
    b2 = _FakeSquadron(
        "480th FS",
        blue,
        cp_a,
        aircraft_name="A-10C",
        variant_id="A-10C",
        dcs_id="A-10C",
        owned=4,
        untasked=4,
        price=15,
        max_size=12,
    )
    r1 = _FakeSquadron(
        "101st TFS",
        red,
        cp_red,
        aircraft_name="Su-27",
        variant_id="Su-27",
        dcs_id="Su-27",
        owned=4,
        untasked=4,
        price=18,
        max_size=12,
    )
    blue.air_wing = _FakeAirWing([b1, b2])
    red.air_wing = _FakeAirWing([r1])
    return game, b1, b2, r1


def test_purchase_adapter_reasons_opfor_gate_and_relocation() -> None:
    game, b1_fake, b2_fake, r1_fake = _make_world(blue_budget=50.0, red_budget=50.0)
    b1 = cast(Any, b1_fake)
    b2 = cast(Any, b2_fake)
    r1 = cast(Any, r1_fake)
    adapter_blue = AircraftPurchaseAdapter(coalition=game.blue)
    adapter_red = AircraftPurchaseAdapter(coalition=game.red)

    # OPFOR blocked when enable_enemy_buy_sell is False
    assert not adapter_red.is_authorized(r1)
    assert not adapter_red.can_buy(r1)
    assert "disabled" in (adapter_red.cannot_buy_reason(r1) or "")
    with pytest.raises(TransactionError):
        adapter_red.buy(r1, 1)

    # OPFOR enabled when flag toggled
    game.settings.enable_enemy_buy_sell = True
    assert adapter_red.is_authorized(r1)
    assert adapter_red.buy_up_to(r1, 10) == 2
    assert r1.pending_deliveries == 2
    assert game.red.budget == 14.0
    assert game.blue.budget == 50.0

    # Zero-parking base vs full-parking base tooltips
    cp_zero = _FakeControlPoint("Zero FOB", total_parking=0)
    cp_zero.coalition = game.blue
    b_zero = cast(
        Any, _FakeSquadron("ZeroSq", game.blue, cp_zero, owned=0, untasked=0, price=10)
    )
    assert "no compatible parking" in (adapter_blue.cannot_buy_reason(b_zero) or "")

    # Relocating squadron validates against destination parking pool
    cp_dest_full = _FakeControlPoint("Full Dest", total_parking=4)
    cp_dest_full.coalition = game.blue
    b1.destination = cp_dest_full
    reason = adapter_blue.cannot_buy_reason(b1)
    assert reason is not None
    assert "destination Full Dest" in reason
    assert "no available parking" in reason
    b1.destination = None

    # No negative budget when cancelling pending sales
    game.blue.budget = 5.0
    b2.pending_deliveries = -2
    assert not adapter_blue.can_buy(b2)
    assert "insufficient budget" in (adapter_blue.cannot_buy_reason(b2) or "")
    with pytest.raises(TransactionError):
        adapter_blue.buy(b2, 1)
    assert game.blue.budget == 5.0

    # Cancelling a pending sale IS allowed when parking is full if budget suffices
    game.blue.budget = 50.0
    b_zero.pending_deliveries = -1
    assert adapter_blue.can_buy(b_zero)
    assert adapter_blue.buy_up_to(b_zero, 1) == 1
    assert b_zero.pending_deliveries == 0
    assert game.blue.budget == 40.0


def test_air_wing_dialog_grouping_session_inline_buy_and_budget(
    capsys: pytest.CaptureFixture[str],
) -> None:
    _make_fake_app()
    _make_signal()
    clear_session_tab_states()

    game, b1_fake, b2_fake, r1_fake = _make_world(
        blue_budget=100.0,
        red_budget=75.0,
        enable_enemy_buy_sell=False,
        enable_air_wing_adjustments=True,
    )
    b1 = cast(Any, b1_fake)
    b2 = cast(Any, b2_fake)
    r1 = cast(Any, r1_fake)
    game_model = SimpleNamespace(
        game=game,
        ato_model=SimpleNamespace(game=game, on_sim_update=MagicMock()),
        red_ato_model=SimpleNamespace(game=game, on_sim_update=MagicMock()),
        blue_air_wing_model=SimpleNamespace(player=Player.BLUE),
        red_air_wing_model=SimpleNamespace(player=Player.RED),
        sim_controller=MagicMock(),
    )

    class _DummyFactionUnits(QWidget):
        faction_changed = MagicMock()

        def __init__(self, *_args: Any, **_kwargs: Any) -> None:
            super().__init__()

    with patch.object(air_wing_mod, "QFactionUnits", _DummyFactionUnits):
        dlg = AirWingDialog(cast(Any, game_model), None)
        ownfor = dlg.tabs.ownfor_tab
        opfor = dlg.tabs.opfor_tab

        # Default: By Location, all collapsed
        assert ownfor.model.mode is AirWingGroupingMode.BY_LOCATION
        group_indices = ownfor.model.all_group_indices()
        assert len(group_indices) == 1
        assert not ownfor.tree.isExpanded(group_indices[0])

        # Expand group and verify session persistence on reopen
        ownfor.expand_all()
        assert ownfor.tree.isExpanded(group_indices[0])

        # Switch to By Airframe and back
        ownfor.grouping_combo.setCurrentIndex(
            ownfor.grouping_combo.findData(AirWingGroupingMode.BY_AIRFRAME)
        )
        assert ownfor.model.mode is cast(Any, AirWingGroupingMode.BY_AIRFRAME)
        assert len(ownfor.model.all_group_indices()) == 2
        assert ownfor.expand_all_button.isEnabled()

        # Flat mode disables expand/collapse buttons
        ownfor.grouping_combo.setCurrentIndex(
            ownfor.grouping_combo.findData(AirWingGroupingMode.FLAT)
        )
        assert not ownfor.expand_all_button.isEnabled()
        assert ownfor.model.rowCount() == 2

        # Back to By Location
        ownfor.grouping_combo.setCurrentIndex(
            ownfor.grouping_combo.findData(AirWingGroupingMode.BY_LOCATION)
        )
        assert ownfor.tree.isExpanded(ownfor.model.all_group_indices()[0])

        # Double-clicking group header must NOT open SquadronDialog
        with patch.object(air_wing_mod, "SquadronDialog") as mock_sq_dlg:
            ownfor.on_double_click(ownfor.model.all_group_indices()[0])
            mock_sq_dlg.assert_not_called()

            # Double-clicking squadron row DOES open SquadronDialog
            child_idx = ownfor.model.index(0, 0, ownfor.model.all_group_indices()[0])
            ownfor.on_double_click(child_idx)
            mock_sq_dlg.assert_called_once()

        # Budget footer tracks every tab + Inventory enemy checkbox
        assert "OWNFOR Available Budget" in dlg.budget_display.text()
        assert "$100.00M" in dlg.budget_display.text()

        dlg.tabs.setCurrentWidget(opfor)
        assert "OPFOR Available Budget" in dlg.budget_display.text()
        assert "$75.00M" in dlg.budget_display.text()

        dlg.tabs.setCurrentWidget(dlg.tabs.inventory_view)
        assert "OWNFOR Available Budget" in dlg.budget_display.text()
        dlg.tabs.inventory_view.enemy_info_cb.setChecked(True)
        assert "OPFOR Available Budget" in dlg.budget_display.text()

        assert dlg.tabs.cheats_tab is not None
        dlg.tabs.setCurrentWidget(dlg.tabs.cheats_tab)
        assert not dlg.budget_display.isVisible()

        dlg.tabs.setCurrentWidget(dlg.tabs.faction_ownfor_tab)
        assert "OWNFOR Available Budget" in dlg.budget_display.text()

        dlg.tabs.setCurrentWidget(dlg.tabs.faction_opfor_tab)
        assert "OPFOR Available Budget" in dlg.budget_display.text()

        # Inline purchase updates sibling parking pool and footer live
        dlg.tabs.setCurrentWidget(ownfor)
        assert ownfor.model.purchase_state_for(b1).can_buy is True
        assert ownfor.model.purchase_state_for(b2).can_buy is True
        # Parking at Al Dhafra is 10; 4 + 4 = 8 present, 2 free slots.
        ownfor.perform_inline_transaction(b1, is_buy=True, max_amount=10)
        assert b1.pending_deliveries == 2
        assert game.blue.budget == 60.0
        # Sibling b2 must now report no available parking
        assert ownfor.model.purchase_state_for(b2).can_buy is False
        assert "no available parking" in ownfor.model.purchase_state_for(b2).buy_tooltip
        assert "$60.00M" in dlg.budget_display.text()

        # Rapid double-click on inline [+], [-], price, or count must NOT open dialog
        ownfor.perform_inline_transaction(b1, is_buy=False, max_amount=1)
        pending_before = b1.pending_deliveries
        dlg.resize(1100, 500)
        dlg.show()
        QApplication.processEvents()
        child_idx = ownfor.model.index(0, 0, ownfor.model.all_group_indices()[0])
        row_rect = ownfor.tree.visualRect(child_idx)
        assert row_rect.width() > SquadronTreeDelegate.STRIP_WIDTH
        price_rect, minus_rect, count_rect, plus_rect = (
            SquadronTreeDelegate.purchase_rects(row_rect)
        )
        # Child row 0 under Al Dhafra is b2 (A-10C) due to (display_name, name) sort.
        target_sq = cast(Any, ownfor.model.squadron_at_index(child_idx))
        assert target_sq is b2
        target_sq_pending = target_sq.pending_deliveries
        assert b1.pending_deliveries == pending_before

        with patch.object(air_wing_mod, "SquadronDialog") as mock_sq_dlg:
            # Double-click on [+] buys 1 (if allowed) without opening dialog
            def _send_dbl(pt: QPointF) -> None:
                ev = QMouseEvent(
                    QEvent.Type.MouseButtonDblClick,
                    pt,
                    Qt.MouseButton.LeftButton,
                    Qt.MouseButton.LeftButton,
                    Qt.KeyboardModifier.NoModifier,
                )
                ownfor.tree.mouseDoubleClickEvent(ev)

            _send_dbl(QPointF(plus_rect.center()))
            assert target_sq.pending_deliveries == target_sq_pending + 1
            mock_sq_dlg.assert_not_called()

            # Double-click on [-] cancels/sells 1 without opening dialog
            _send_dbl(QPointF(minus_rect.center()))
            assert target_sq.pending_deliveries == target_sq_pending
            mock_sq_dlg.assert_not_called()

            # Double-click on price and count inside strip: no tx, no dialog
            _send_dbl(QPointF(price_rect.center()))
            _send_dbl(QPointF(count_rect.center()))
            assert target_sq.pending_deliveries == target_sq_pending
            mock_sq_dlg.assert_not_called()

            # Double-click on left side of squadron row DOES open SquadronDialog
            left_pt = QPointF(row_rect.left() + 20, row_rect.center().y())
            press = QMouseEvent(
                QEvent.Type.MouseButtonPress,
                left_pt,
                Qt.MouseButton.LeftButton,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
            ownfor.tree.mousePressEvent(press)
            _send_dbl(left_pt)
            mock_sq_dlg.assert_called_once()

        # OPFOR inline controls hidden until settings_changed flips enable_enemy_buy_sell
        assert opfor.model.purchase_state_for(r1).visible is False
        game.settings.enable_enemy_buy_sell = True
        GameUpdateSignal.get_instance().notifySettingsChanged()
        assert opfor.model.purchase_state_for(r1).visible is True
        opfor.perform_inline_transaction(r1, is_buy=True, max_amount=1)
        assert r1.pending_deliveries == 1
        assert game.red.budget == 57.0

        # Close disconnects signals cleanly
        dlg.close()
        game.blue.budget = 999.0
        GameUpdateSignal.get_instance().updateBudget(game)
        assert "$999.00M" not in dlg.budget_display.text()

        # Reopening same game preserves last grouping mode & expanded keys
        dlg2 = AirWingDialog(cast(Any, game_model), None)
        assert dlg2.tabs.ownfor_tab.tree.isExpanded(
            dlg2.tabs.ownfor_tab.model.all_group_indices()[0]
        )
        dlg2.close()

        # Switching to a new Game object resets state to collapsed By Location
        game2, _, _, _ = _make_world()
        game_model2 = SimpleNamespace(
            game=game2,
            ato_model=SimpleNamespace(game=game2, on_sim_update=MagicMock()),
            red_ato_model=SimpleNamespace(game=game2, on_sim_update=MagicMock()),
            blue_air_wing_model=SimpleNamespace(player=Player.BLUE),
            red_air_wing_model=SimpleNamespace(player=Player.RED),
            sim_controller=MagicMock(),
        )
        dlg3 = AirWingDialog(cast(Any, game_model2), None)
        assert dlg3.tabs.ownfor_tab.model.mode is AirWingGroupingMode.BY_LOCATION
        assert not dlg3.tabs.ownfor_tab.tree.isExpanded(
            dlg3.tabs.ownfor_tab.model.all_group_indices()[0]
        )
        # Dismissing via Escape / reject() also disconnects GameUpdateSignal cleanly
        dlg3.reject()
        game2.blue.budget = 777.0
        GameUpdateSignal.get_instance().updateBudget(game2)
        assert "$777.00M" not in dlg3.budget_display.text()

    assert "AttributeError" not in capsys.readouterr().err


def test_squadron_dialog_on_destination_changed_opfor_uses_red_ato() -> None:
    from qt_ui.windows.SquadronDialog import SquadronDialog

    game, _, _, r1 = _make_world(enable_enemy_buy_sell=True)
    ato_model = SimpleNamespace(game=game, replace_from_game=MagicMock())
    r1_mock = MagicMock(wraps=r1)
    r1_mock.location = r1.location
    r1_mock.player = r1.player
    fake_self = SimpleNamespace(
        ato_model=ato_model,
        squadron=r1_mock,
        transfer_destination=SimpleNamespace(itemData=lambda _idx: r1.location),
        sim_controller=SimpleNamespace(current_time_in_sim=None),
        squadron_changed=MagicMock(),
    )
    SquadronDialog.on_destination_changed(cast(Any, fake_self), 0)
    ato_model.replace_from_game.assert_called_once_with(player=False)
    fake_self.squadron_changed.emit.assert_called_once_with(r1_mock)
