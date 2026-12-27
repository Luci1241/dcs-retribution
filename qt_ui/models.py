"""Qt data models for game objects."""

from __future__ import annotations

import datetime
from typing import Any, Callable, Iterator, Optional, TypeVar

from PySide6.QtCore import (
    QAbstractListModel,
    QModelIndex,
    Qt,
    Signal,
    Slot,
)
from PySide6.QtGui import QIcon

from game.ato.airtaaskingorder import AirTaskingOrder
from game.ato.flight import Flight
from game.ato.flighttype import FlightType
from game.ato.package import Package
from game.dcs.beacons import Beacons
from game.game import Game
from game.radio.RadioFrequencyContainer import RadioFrequencyContainer
from game.radio.radios import RadioFrequency
from game.radio.tacan import TacanChannel
from game.server import EventStream
from game.sim.gameupdateevents import GameUpdateEvents
from game.squadrons.squadron import Pilot, Squadron
from game.theater import NavalControlPoint, Player
from game.theater.missiontarget import MissionTarget
from game.transfers import PendingTransfers, TransferOrder
from qt_ui.simcontroller import SimController
from qt_ui.uiconstants import AIRCRAFT_ICONS


class DeletableChildModelManager:
    """Manages lifetimes for child models.

    Qt's data models don't have a good way of modeling related data aside from
    lists, tables, or trees of similar objects. We could build one monolithic
    GameModel that tracks all of the data in the game and use the parent/child
    relationships of that model to index down into the ATO, packages, flights,
    etc, but doing so is error prone because it requires us to manually manage
    that relationship tree and keep our own mappings from row/column into
    specific members.

    However, creating child models outside of the tree means that removing an
    item from the parent will not signal the child's deletion to any views, so
    we must track this explicitly.

    Any model which has child data types should use this class to track the
    deletion of child models. All child model types must define a signal named
    `deleted`. This signal will be emitted when the child model is being
    deleted. Any views displaying such data should subscribe to those events and
    update their display accordingly.
    """

    #: The type of data owned by models created by this class.
    DataType = TypeVar("DataType")

    #: The type of model managed by this class.
    ModelType = TypeVar("ModelType")

    ModelDict = dict[DataType, ModelType]

    def __init__(
        self,
        create_model: Callable[[DataType, GameModel], ModelType],
        game_model: GameModel,
    ) -> None:
        self.create_model = create_model
        self.game_model = game_model
        self.models: DeletableChildModelManager.ModelDict = {}

    def acquire(self, data: DataType) -> ModelType:
        """Returns a model for the given child data.

        If a model has already been created for the given data, it will be
        returned. The data type must be hashable.
        """
        if data in self.models:
            return self.models[data]
        model = self.create_model(data, self.game_model)
        self.models[data] = model
        return model

    def release(self, data: DataType) -> None:
        """Releases the model matching the given data, if one exists.

        If the given data has had a model created for it, that model will be
        deleted and its `deleted` signal will be emitted.
        """
        if data in self.models:
            model = self.models[data]
            del self.models[data]
            cleanup = getattr(model, "cleanup", None)
            if cleanup is not None:
                cleanup()
            model.deleted.emit()

    def clear(self) -> None:
        """Deletes all managed models."""
        for data in list(self.models.keys()):
            self.release(data)


class NullListModel(QAbstractListModel):
    """Generic empty list model."""

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        return None


class PackageModel(QAbstractListModel):
    """The model for an ATO package."""

    FlightRole = Qt.ItemDataRole.UserRole

    #: Emitted when this package is being deleted from the ATO.
    deleted = Signal()

    tot_changed = Signal()

    def __init__(self, package: Package, game_model: GameModel) -> None:
        super().__init__()
        self.package = package
        self.game_model = game_model
        self.game_model.sim_controller.sim_update.connect(self.on_sim_update)

    def cleanup(self) -> None:
        try:
            self.game_model.sim_controller.sim_update.disconnect(self.on_sim_update)
        except (RuntimeError, TypeError):
            pass

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self.package.flights)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        flight = self.flight_at_index(index)
        if role == Qt.ItemDataRole.DisplayRole:
            return self.text_for_flight(flight)
        if role == Qt.ItemDataRole.DecorationRole:
            return self.icon_for_flight(flight)
        elif role == PackageModel.FlightRole:
            return flight
        return None

    @staticmethod
    def text_for_flight(flight: Flight) -> str:
        """Returns the text that should be displayed for the flight."""
        origin = flight.departure.name
        startup = flight.flight_plan.startup_time()
        return f"{flight} from {origin} at {startup}"

    @staticmethod
    def icon_for_flight(flight: Flight) -> Optional[QIcon]:
        """Returns the icon that should be displayed for the flight."""
        """Replace slashes with underscores because slashes are not allowed in filenames"""
        name = flight.unit_type.dcs_id.replace("/", "_")
        if name in AIRCRAFT_ICONS:
            return QIcon(AIRCRAFT_ICONS[name])
        return None

    def add_flight(self, flight: Flight) -> None:
        """Adds the given flight to the package."""
        with self.game_model.sim_controller.paused_sim():
            self.beginInsertRows(QModelIndex(), self.rowCount(), self.rowCount())
            self.package.add_flight(flight)
            # update_tot is not called here because the new flight does not have a
            # flight plan yet. Will be called manually by the caller.
            self.endInsertRows()

    def cancel_or_abort_flight_at_index(self, index: QModelIndex) -> None:
        """Removes the flight at the given index from the package."""
        self.cancel_or_abort_flight(self.flight_at_index(index))

    def cancel_or_abort_flight(self, flight: Flight) -> None:
        error: Optional[str] = None
        cancelled_squadron: Optional[Squadron] = None
        with self.game_model.sim_controller.paused_sim():
            if flight.state.cancelable:
                if (
                    flight.flight_type is FlightType.FERRY
                    and flight.squadron.destination is not None
                ):
                    has_other_ferry = any(
                        other is not flight
                        and other.squadron == flight.squadron
                        and other.flight_type is FlightType.FERRY
                        for pkg in flight.squadron.coalition.ato.packages
                        for other in pkg.flights
                    )
                    if not has_other_ferry:
                        error = flight.squadron.can_cancel_relocation()
                        if error is None:
                            cancelled_squadron = flight.squadron
                if error is None:
                    self.delete_flight(flight)
                    events = GameUpdateEvents().delete_flight(flight)
                    if (
                        cancelled_squadron is not None
                        and cancelled_squadron.destination is not None
                        and not cancelled_squadron.has_ferry_flights()
                    ):
                        cancelled_squadron.cancel_relocation()
                        ato_model_for = getattr(self.game_model, "ato_model_for", None)
                        if callable(ato_model_for):
                            ato_model_for(
                                cancelled_squadron.player
                            )._finalize_cancelled_relocations(
                                [cancelled_squadron], events
                            )
                    if self.game_model.game is not None:
                        self.game_model.game.compute_unculled_zones(events)
                    EventStream.put_nowait(events)
            else:
                flight.abort()
                EventStream.put_nowait(GameUpdateEvents().update_flight(flight))
        if cancelled_squadron is not None and error is None:
            sq_tm = getattr(self.game_model, "squadron_transfer_model", None)
            if sq_tm is not None:
                sq_tm.refresh()
        if error is not None:
            ato_model_for = getattr(self.game_model, "ato_model_for", None)
            if callable(ato_model_for):
                ato_model_for(flight.squadron.player).relocation_cancel_failed.emit(
                    error
                )

    def delete_flight(self, flight: Flight) -> None:
        """Removes the given flight from the package."""
        with self.game_model.sim_controller.paused_sim():
            index = self.package.flights.index(flight)
            self.beginRemoveRows(QModelIndex(), index, index)
            self.package.remove_flight(flight)
            self.endRemoveRows()
            self.update_tot()
            self.game_model.release_freq(flight.frequency)
            self.game_model.release_tacan(flight.tacan)

    def flight_at_index(self, index: QModelIndex) -> Flight:
        """Returns the flight located at the given index."""
        return self.package.flights[index.row()]

    def set_tot(self, tot: datetime.datetime) -> None:
        with self.game_model.sim_controller.paused_sim():
            self.package.time_over_target = tot
            self.update_tot()

    def set_asap(self, asap: bool) -> None:
        with self.game_model.sim_controller.paused_sim():
            self.package.auto_asap = asap
            self.update_tot()

    @Slot()
    def update_tot(self) -> None:
        with self.game_model.sim_controller.paused_sim():
            if self.package.auto_asap:
                self.package.set_tot_asap(
                    self.game_model.sim_controller.current_time_in_sim
                )
            self.tot_changed.emit()
            # For some reason this is needed to make the UI update quickly.
            self.layoutChanged.emit()

    @property
    def mission_target(self) -> MissionTarget:
        """Returns the mission target of the package."""
        package = self.package
        target = package.target
        return target

    @property
    def description(self) -> str:
        """Returns the description of the package."""
        return self.package.package_description

    @property
    def flights(self) -> Iterator[Flight]:
        """Iterates over the flights in the package."""
        for flight in self.package.flights:
            yield flight

    def on_sim_update(self, _events: GameUpdateEvents) -> None:
        count = self.rowCount()
        if count > 0:
            self.dataChanged.emit(self.index(0), self.index(count - 1))


class AtoModel(QAbstractListModel):
    """The model for an AirTaskingOrder."""

    PackageRole = Qt.ItemDataRole.UserRole

    client_slots_changed = Signal()
    packages_changed = Signal()
    relocation_cancel_failed = Signal(str)

    def __init__(self, game_model: GameModel, ato: AirTaskingOrder) -> None:
        super().__init__()
        self.game_model = game_model
        self.ato = ato
        self.package_models = DeletableChildModelManager(
            self._create_package_model, game_model
        )
        self.game_model.sim_controller.sim_update.connect(self.on_sim_update)

    @property
    def game(self) -> Optional[Game]:
        return self.game_model.game

    @property
    def player(self) -> Player:
        return (
            Player.RED
            if self is getattr(self.game_model, "red_ato_model", None)
            else Player.BLUE
        )

    def _finalize_cancelled_relocations(
        self, squadrons: list[Squadron], events: GameUpdateEvents
    ) -> None:
        for sq in squadrons:
            for pkg in list(self.ato.packages):
                pkg_touched = False
                for fl in pkg.flights:
                    if fl.squadron == sq and fl.state.cancelable:
                        events.update_flight(fl)
                        pkg_touched = True
                if pkg_touched and pkg in self.package_models.models:
                    pkg_model = self.package_models.models[pkg]
                    pkg_model.tot_changed.emit()
                    pkg_model.layoutChanged.emit()

    @staticmethod
    def _joint_cancel_errors(squadrons: list[Squadron]) -> list[str]:
        """Validate that all ``squadrons`` can cancel relocation together.

        Temporarily clears each accepted squadron's ``destination`` so
        ``ControlPoint.allocated_aircraft()`` accounts for cumulative parking
        demand when multiple squadrons share the same origin base, then
        restores all destinations unconditionally.
        """
        saved: list[tuple[Squadron, Any]] = [(sq, sq.destination) for sq in squadrons]
        errors: list[str] = []
        try:
            for sq in squadrons:
                if sq.destination is None:
                    continue
                if (reason := sq.can_cancel_relocation()) is not None:
                    errors.append(reason)
                else:
                    sq.destination = None
        finally:
            for sq, dest in saved:
                sq.destination = dest
        return errors

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self.ato.packages)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        package = self.ato.packages[index.row()]
        if role == Qt.ItemDataRole.DisplayRole:
            return f"{package.package_description} {package.target.name}"
        elif role == AtoModel.PackageRole:
            return package
        return None

    def _create_package_model(
        self, package: Package, game_model: GameModel
    ) -> PackageModel:
        model = PackageModel(package, game_model)
        model.tot_changed.connect(
            lambda pkg=package: self.notify_package_tot_changed(pkg)
        )
        return model

    def notify_package_tot_changed(self, package: Package) -> None:
        try:
            row = self.ato.packages.index(package)
        except ValueError:
            return
        idx = self.index(row, 0)
        self.dataChanged.emit(idx, idx)

    def add_package(self, package: Package) -> None:
        """Adds a package to the ATO."""
        with self.game_model.sim_controller.paused_sim():
            self.beginInsertRows(QModelIndex(), self.rowCount(), self.rowCount())
            self.ato.add_package(package)
            # We do not need to send events for new flights in the package here. Events
            # were already sent when the flights were added to the in-progress package.
            self.endInsertRows()
            # noinspection PyUnresolvedReferences
            self.client_slots_changed.emit()
            self.on_packages_changed()

    def cancel_or_abort_package_at_index(self, index: QModelIndex) -> None:
        """Removes the package at the given index from the ATO."""
        self.cancel_or_abort_package(self.package_at_index(index))

    def _squadrons_losing_last_ferry_in(self, package: Package) -> list[Squadron]:
        affected: list[Squadron] = []
        seen: set[Squadron] = set()
        for flight in package.flights:
            sq = flight.squadron
            if (
                flight.flight_type is FlightType.FERRY
                and flight.state.cancelable
                and sq.destination is not None
                and sq not in seen
            ):
                seen.add(sq)
                has_other = any(
                    other.squadron == sq
                    and other.flight_type is FlightType.FERRY
                    and (other_pkg is not package or not other.state.cancelable)
                    for other_pkg in self.ato.packages
                    for other in other_pkg.flights
                )
                if not has_other:
                    affected.append(sq)
        return affected

    def cancel_or_abort_package(self, package: Package) -> None:
        errors: list[str] = []
        cancelled_squadrons: list[Squadron] = []
        with self.game_model.sim_controller.paused_sim():
            affected_squadrons = self._squadrons_losing_last_ferry_in(package)
            is_pure_ferry = bool(package.flights) and all(
                f.flight_type is FlightType.FERRY and f.state.cancelable
                for f in package.flights
            )
            if is_pure_ferry:
                errors = self._joint_cancel_errors(affected_squadrons)
            if not errors:
                with EventStream.event_context() as events:
                    if is_pure_ferry:
                        events.delete_flights_in_package(package)
                        self._delete_package(package)
                        for sq in affected_squadrons:
                            if (
                                sq.destination is not None
                                and not sq.has_ferry_flights()
                            ):
                                sq.cancel_relocation()
                                cancelled_squadrons.append(sq)
                    else:
                        # Mixed package: validate cumulatively across losing
                        # squadrons so shared-origin parking contention never
                        # deletes a FERRY flight we cannot cancel.
                        blocked_squadrons: set[Squadron] = set()
                        saved_mixed: list[tuple[Squadron, Any]] = []
                        try:
                            for sq in affected_squadrons:
                                if sq.destination is None:
                                    continue
                                if (reason := sq.can_cancel_relocation()) is not None:
                                    blocked_squadrons.add(sq)
                                    errors.append(reason)
                                else:
                                    saved_mixed.append((sq, sq.destination))
                                    sq.destination = None
                        finally:
                            for sq, dest in saved_mixed:
                                sq.destination = dest
                        kept_any = False
                        package_model = self.find_matching_package_model(package)
                        for flight in list(package.flights):
                            if flight.state.cancelable:
                                if (
                                    flight.flight_type is FlightType.FERRY
                                    and flight.squadron in blocked_squadrons
                                ):
                                    kept_any = True
                                    continue
                                if package_model is not None:
                                    package_model.delete_flight(flight)
                                else:
                                    package.remove_flight(flight)
                                events.delete_flight(flight)
                            else:
                                kept_any = True
                                flight.abort()
                                events.update_flight(flight)
                        if not kept_any and not package.flights:
                            self._delete_package(package)

                        for sq in affected_squadrons:
                            if (
                                sq not in blocked_squadrons
                                and sq.destination is not None
                                and not sq.has_ferry_flights()
                            ):
                                if (reason := sq.can_cancel_relocation()) is not None:
                                    errors.append(reason)
                                else:
                                    sq.cancel_relocation()
                                    cancelled_squadrons.append(sq)

                    if cancelled_squadrons:
                        self._finalize_cancelled_relocations(
                            cancelled_squadrons, events
                        )
        if cancelled_squadrons:
            sq_tm = getattr(self.game_model, "squadron_transfer_model", None)
            if sq_tm is not None:
                sq_tm.refresh()
        if errors:
            self.relocation_cancel_failed.emit("\n".join(errors))

    def _delete_package(self, package: Package) -> None:
        """Removes the given package from the ATO."""
        self.package_models.release(package)
        index = self.ato.packages.index(package)
        self.beginRemoveRows(QModelIndex(), index, index)
        self.ato.remove_package(package)
        self.endRemoveRows()
        # noinspection PyUnresolvedReferences
        self.client_slots_changed.emit()
        self.on_packages_changed()
        self.release_comms_for_package(package)

    def on_packages_changed(self) -> None:
        if self.game is not None:
            with EventStream.event_context() as events:
                self.game.compute_unculled_zones(events)

    def package_at_index(self, index: QModelIndex) -> Package:
        """Returns the package at the given index."""
        return self.ato.packages[index.row()]

    def replace_from_game(self, player: bool) -> None:
        """Updates the ATO object to match the updated game object.

        If the game is None (as is the case when no game has been loaded), an
        empty ATO will be used.
        """
        self.beginResetModel()
        self.package_models.clear()
        if self.game is not None:
            if player:
                self.ato = self.game.blue.ato
            else:
                self.ato = self.game.red.ato
        else:
            self.ato = AirTaskingOrder()
        self.endResetModel()
        # noinspection PyUnresolvedReferences
        self.client_slots_changed.emit()

    def get_package_model(self, index: QModelIndex) -> PackageModel:
        """Returns a model for the package at the given index."""
        return self.package_models.acquire(self.package_at_index(index))

    def find_matching_package_model(self, package: Package) -> Optional[PackageModel]:
        for model in self.packages:
            if model.package == package:
                return model
        return None

    @property
    def packages(self) -> Iterator[PackageModel]:
        """Iterates over all the packages in the ATO."""
        for package in self.ato.packages:
            yield self.package_models.acquire(package)

    def _delete_package_rows(self, package: Package, events: GameUpdateEvents) -> None:
        events.delete_flights_in_package(package)
        self.package_models.release(package)
        index = self.ato.packages.index(package)
        self.beginRemoveRows(QModelIndex(), index, index)
        self.ato.remove_package(package)
        self.endRemoveRows()
        self.release_comms_for_package(package)

    def cancel_or_abort_packages(
        self,
        packages: list[Package],
        *,
        cancel_pending_relocations: bool = False,
    ) -> None:
        if not packages and not cancel_pending_relocations:
            return
        removed_any = False
        errors: list[str] = []
        cancelled_squadrons: list[Squadron] = []
        with self.game_model.sim_controller.paused_sim():
            with EventStream.event_context() as events:
                pure_ferry_packages: list[Package] = []
                other_packages: list[Package] = []
                selected_set = set(packages)
                for package in list(packages):
                    if package not in self.ato.packages:
                        continue
                    if package.flights and all(
                        f.flight_type is FlightType.FERRY and f.state.cancelable
                        for f in package.flights
                    ):
                        pure_ferry_packages.append(package)
                    else:
                        other_packages.append(package)

                def _has_remaining_ferry(sq: Squadron) -> bool:
                    return any(
                        other.squadron == sq
                        and other.flight_type is FlightType.FERRY
                        and (
                            other_pkg not in selected_set or not other.state.cancelable
                        )
                        for other_pkg in self.ato.packages
                        for other in other_pkg.flights
                    )

                pure_ferry_sq_set: set[Squadron] = {
                    f.squadron for pkg in pure_ferry_packages for f in pkg.flights
                }

                # Pass 1: validate mixed-package losing squadrons cumulatively
                # and restore destinations BEFORE any Qt signals fire.
                mixed_ferry_squadrons: set[Squadron] = set()
                mixed_blocked_squadrons: set[Squadron] = set()
                reserved_mixed: list[tuple[Squadron, Any]] = []
                try:
                    for package in other_packages:
                        if package not in self.ato.packages:
                            continue
                        for flight in package.flights:
                            if (
                                flight.state.cancelable
                                and flight.flight_type is FlightType.FERRY
                                and flight.squadron.destination is not None
                            ):
                                sq = flight.squadron
                                if _has_remaining_ferry(sq):
                                    continue
                                if sq in pure_ferry_sq_set:
                                    # Defer until the pure-FERRY phase so we
                                    # never partially delete a squadron's ferry
                                    # flights when its pure-FERRY package blocks.
                                    mixed_blocked_squadrons.add(sq)
                                    continue
                                if (
                                    sq in mixed_blocked_squadrons
                                    or sq in mixed_ferry_squadrons
                                ):
                                    continue
                                if not _has_remaining_ferry(sq):
                                    if (
                                        reason := sq.can_cancel_relocation()
                                    ) is not None:
                                        mixed_blocked_squadrons.add(sq)
                                        if reason not in errors:
                                            errors.append(reason)
                                        continue
                                    reserved_mixed.append((sq, sq.destination))
                                    sq.destination = None
                                mixed_ferry_squadrons.add(sq)
                finally:
                    for sq, dest in reserved_mixed:
                        sq.destination = dest

                # Pass 2: mutate mixed packages with all sq.destination intact.
                deferred_mixed_ferry: dict[Squadron, list[tuple[Package, Flight]]] = {}
                for package in other_packages:
                    if package not in self.ato.packages:
                        continue
                    package_model = self.find_matching_package_model(package)
                    kept_any = False
                    for flight in list(package.flights):
                        if flight.state.cancelable:
                            if (
                                flight.flight_type is FlightType.FERRY
                                and flight.squadron in mixed_blocked_squadrons
                            ):
                                if flight.squadron in pure_ferry_sq_set:
                                    deferred_mixed_ferry.setdefault(
                                        flight.squadron, []
                                    ).append((package, flight))
                                kept_any = True
                                continue
                            if package_model is not None:
                                package_model.delete_flight(flight)
                            else:
                                package.remove_flight(flight)
                            events.delete_flight(flight)
                            removed_any = True
                        else:
                            kept_any = True
                            flight.abort()
                            events.update_flight(flight)
                    if not kept_any and not package.flights:
                        self._delete_package_rows(package, events)
                        removed_any = True

                pure_pkg_squadrons: dict[Package, list[Squadron]] = {}
                for pkg in list(pure_ferry_packages):
                    if pkg not in self.ato.packages:
                        continue
                    losing_sqs: list[Squadron] = []
                    seen_in_pkg: set[Squadron] = set()
                    for f in pkg.flights:
                        sq = f.squadron
                        if (
                            sq.destination is not None
                            and sq not in seen_in_pkg
                            and not _has_remaining_ferry(sq)
                        ):
                            seen_in_pkg.add(sq)
                            losing_sqs.append(sq)
                    if not losing_sqs:
                        # No squadron loses its last ferry flight; delete immediately.
                        self._delete_package_rows(pkg, events)
                        removed_any = True
                    else:
                        pure_pkg_squadrons[pkg] = losing_sqs

                candidates: list[Squadron] = []
                seen_candidates: set[Squadron] = set()

                def _add_candidate(sq: Squadron) -> None:
                    if sq not in seen_candidates:
                        seen_candidates.add(sq)
                        candidates.append(sq)

                for sq in mixed_ferry_squadrons:
                    if sq.destination is not None and not sq.has_ferry_flights():
                        _add_candidate(sq)

                if cancel_pending_relocations and self.game is not None:
                    coalition = self.game.coalition_for(self.player)
                    for sq in coalition.air_wing.iter_squadrons():
                        if (
                            sq.destination is not None
                            and not sq.has_non_cancelable_flights()
                            and not _has_remaining_ferry(sq)
                        ):
                            _add_candidate(sq)

                # Fixed-point loop: handle ONE pure-FERRY package (or eligible
                # orphan squadron) at a time and cancel immediately so shared
                # origin parking reflects true cumulative demand.
                made_progress = True
                while made_progress and (candidates or pure_pkg_squadrons):
                    made_progress = False
                    for sq in list(candidates):
                        if sq.destination is None:
                            candidates.remove(sq)
                            continue
                        if (
                            not sq.has_ferry_flights()
                            and sq.can_cancel_relocation() is None
                        ):
                            sq.cancel_relocation()
                            cancelled_squadrons.append(sq)
                            candidates.remove(sq)
                            made_progress = True
                    for pkg in list(pure_pkg_squadrons.keys()):
                        if pkg not in self.ato.packages:
                            del pure_pkg_squadrons[pkg]
                            continue
                        sqs = [
                            s
                            for s in pure_pkg_squadrons[pkg]
                            if s.destination is not None
                        ]
                        if not self._joint_cancel_errors(sqs):
                            self._delete_package_rows(pkg, events)
                            removed_any = True
                            del pure_pkg_squadrons[pkg]
                            for sq in sqs:
                                if sq.destination is None:
                                    continue
                                still_in_pure = any(
                                    sq in rem_sqs
                                    for rem_sqs in pure_pkg_squadrons.values()
                                )
                                if not still_in_pure:
                                    for m_pkg, m_fl in deferred_mixed_ferry.pop(sq, []):
                                        if m_pkg in self.ato.packages and (
                                            m_fl in m_pkg.flights
                                        ):
                                            m_pm = self.find_matching_package_model(
                                                m_pkg
                                            )
                                            if m_pm is not None:
                                                m_pm.delete_flight(m_fl)
                                            else:
                                                m_pkg.remove_flight(m_fl)
                                            events.delete_flight(m_fl)
                                            removed_any = True
                                            if not m_pkg.flights:
                                                self._delete_package_rows(m_pkg, events)
                                    if not sq.has_ferry_flights():
                                        sq.cancel_relocation()
                                        cancelled_squadrons.append(sq)
                            made_progress = True
                            break  # re-evaluate remaining packages with updated parking

                for sq in candidates:
                    if sq.destination is not None:
                        if (
                            reason := sq.can_cancel_relocation()
                        ) is not None and reason not in errors:
                            errors.append(reason)
                for pkg, sqs in pure_pkg_squadrons.items():
                    for reason in self._joint_cancel_errors(sqs):
                        if reason not in errors:
                            errors.append(reason)

                if cancelled_squadrons:
                    self._finalize_cancelled_relocations(cancelled_squadrons, events)
                if (removed_any or cancelled_squadrons) and self.game is not None:
                    self.game.compute_unculled_zones(events)
        if cancelled_squadrons:
            sq_tm = getattr(self.game_model, "squadron_transfer_model", None)
            if sq_tm is not None:
                sq_tm.refresh()
        if removed_any:
            # noinspection PyUnresolvedReferences
            self.client_slots_changed.emit()
        if errors:
            self.relocation_cancel_failed.emit("\n".join(errors))

    def on_sim_update(self, _events: GameUpdateEvents) -> None:
        count = self.rowCount()
        if count > 0:
            self.dataChanged.emit(self.index(0), self.index(count - 1))

    def release_comms_for_package(self, package: Package):
        self.game_model.release_freq(package.frequency)
        for f in package.flights:
            self.game_model.release_freq(f.frequency)
            self.game_model.release_tacan(f.tacan)


class TransferModel(QAbstractListModel):
    """The model for a ground unit transfer."""

    TransferRole = Qt.ItemDataRole.UserRole
    inventory_changed = Signal()
    #: Emitted with a human-readable reason when a submit or cancel was
    #: rejected because the UI is not authorized to mutate the transfer.
    authorization_failed = Signal(str)

    def __init__(self, game_model: GameModel) -> None:
        super().__init__()
        self.game_model = game_model
        #: Snapshot of whether RED rows are currently visible to the model.
        #: ``_all_transfers`` reads this rather than re-checking the live setting
        #: on every call so that row contents never change silently; visibility
        #: changes are applied atomically inside ``sync_game_and_visibility``.
        self._red_visible: bool = self._compute_red_visible()
        sim_controller = getattr(self.game_model, "sim_controller", None)
        if sim_controller is not None:
            sim_controller.sim_update.connect(self.on_sim_update)

    def _compute_red_visible(self) -> bool:
        """Whether RED rows are visible given the current game state."""
        game = self.game_model.game
        if game is None:
            return False
        return bool(getattr(game.settings, "enable_enemy_buy_sell", False))

    @staticmethod
    def owner_of(transfer: TransferOrder) -> Player:
        return transfer.player

    @property
    def transfers(self) -> PendingTransfers:
        return self.game_model.game.coalition_for(player=Player.BLUE).transfers

    def _transfers_for(self, player: Player) -> PendingTransfers:
        return self.game_model.game.coalition_for(player=player).transfers

    def _is_transfer_authorized(self, transfer: TransferOrder) -> bool:
        """Whether the UI is allowed to mutate this transfer's ownership.

        Uses the same RED-visibility snapshot as ``_all_transfers`` and the
        insert path so that a mutation can never be authorized against rows
        the model does not show (or inserted while hidden). The snapshot is
        refreshed by ``sync_game_and_visibility``, which the settings dialog
        calls after a successful settings application.
        """
        return transfer.player.is_blue or (transfer.player.is_red and self._red_visible)

    def _emit_authorization_failure(self, transfer: TransferOrder, action: str) -> None:
        """Announces a rejected submit/cancel so views can show the reason."""
        if transfer.player.is_neutral:
            reason = "neutral bases cannot be managed."
        else:
            reason = "enemy inventory management is disabled."
        self.authorization_failed.emit(
            f"Cannot {action} the transfer from {transfer.origin.name} to "
            f"{transfer.destination.name}: {reason}"
        )

    def _all_transfers(self) -> list[TransferOrder]:
        if self.game_model.game is None:
            return []
        transfers = list(self._transfers_for(Player.BLUE).pending_transfers)
        if self._red_visible:
            transfers.extend(self._transfers_for(Player.RED).pending_transfers)
        return transfers

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self._all_transfers())

    def sync_game_and_visibility(self) -> None:
        """Re-snapshot RED-visibility, resetting the model if it changed.

        Called from ``GameModel.set`` after game replacement, and from the
        settings dialog after a successful settings application. When the
        visibility snapshot changes, the snapshot is updated strictly inside
        ``beginResetModel``/``endResetModel`` so views are notified and row
        contents never change silently.
        """
        new_red_visible = self._compute_red_visible()
        self.beginResetModel()
        self._red_visible = new_red_visible
        self.endResetModel()

    @staticmethod
    def _is_transfer_relevant_update(events: GameUpdateEvents) -> bool:
        """Whether a simulation update batch may have changed pending transfers.

        A plain simulation tick does not touch transfers, so it must not reset
        the model or trigger ground inventory refreshes. Supply-route updates
        cover transfer creation, cancellation and route changes; motorpool
        updates cover inventory changes from transfers completing; simulation
        completion is the final transfer-processing update before the turn
        reloads the model via ``GameModel.set``.
        """
        return bool(
            events.updated_supply_routes
            or events.updated_tgos
            or events.simulation_complete
        )

    def on_sim_update(self, events: GameUpdateEvents) -> None:
        """Refresh pending transfers replaced during turn processing."""
        if not self._is_transfer_relevant_update(events):
            return
        self.beginResetModel()
        self.endResetModel()
        self.inventory_changed.emit()

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        transfer = self.transfer_at_index(index)
        if role == Qt.ItemDataRole.DisplayRole:
            return self.text_for_transfer(transfer)
        if role == Qt.ItemDataRole.DecorationRole:
            return self.icon_for_transfer(transfer)
        elif role == TransferModel.TransferRole:
            return transfer
        return None

    @staticmethod
    def text_for_transfer(transfer: TransferOrder) -> str:
        """Returns the text that should be displayed for the transfer."""
        return str(transfer)

    @staticmethod
    def icon_for_transfer(_transfer: TransferOrder) -> Optional[QIcon]:
        """Returns the icon that should be displayed for the transfer."""
        return None

    def new_transfer(self, transfer: TransferOrder, now: datetime) -> None:
        """Updates the game with the new unit transfer."""
        if not self._is_transfer_authorized(transfer):
            self._emit_authorization_failure(transfer, "create")
            return
        if transfer.player.is_blue:
            insert_row = len(self._transfers_for(Player.BLUE).pending_transfers)
        else:
            insert_row = self.rowCount()
        self.beginInsertRows(QModelIndex(), insert_row, insert_row)
        events = GameUpdateEvents()
        self._transfers_for(self.owner_of(transfer)).new_transfer(transfer, now, events)
        self.endInsertRows()
        # The Qt model supplies its own event batch, so it owns the mid-turn
        # motorpool refresh that PendingTransfers performs only on its
        # standalone path. Without it the published payload carries stale
        # motorpool buckets. Both ends refresh: the destination's inbound
        # units change even though its reserve does not. The replan is
        # targeted by Game.refresh_motorpools, which only rebuilds the
        # opposing ATO when it actually targets one of these motorpools.
        replanned = self.game_model.game.refresh_motorpools(
            transfer.origin,
            transfer.destination,
            events=events,
            replan_opposing_coalition=True,
        )
        if replanned:
            # The replan cleared and rebuilt red.ato.packages in place, which
            # AtoModel reads live without a change notification.
            self.game_model.red_ato_model.replace_from_game(player=False)
        EventStream.put_nowait(events)
        self.inventory_changed.emit()

    def cancel_transfer_at_index(self, index: QModelIndex) -> None:
        """Cancels the planned unit transfer at the given index."""
        self.cancel_transfer(self.transfer_at_index(index))

    def cancel_transfer(self, transfer: TransferOrder) -> None:
        """Cancels the planned unit transfer at the given index."""
        if not self._is_transfer_authorized(transfer):
            self._emit_authorization_failure(transfer, "cancel")
            return
        transfers = self._transfers_for(self.owner_of(transfer))
        visible_transfers = self._all_transfers()
        if transfer not in visible_transfers:
            self._emit_authorization_failure(transfer, "cancel")
            return
        index = visible_transfers.index(transfer)
        self.beginRemoveRows(QModelIndex(), index, index)
        events = GameUpdateEvents()
        transfers.cancel_transfer(transfer, events)
        self.endRemoveRows()
        # Same ownership of the mid-turn refresh as new_transfer: the Qt model
        # publishes its own batch, so it refreshes motorpools before publishing.
        replanned = self.game_model.game.refresh_motorpools(
            transfer.origin,
            transfer.destination,
            events=events,
            replan_opposing_coalition=True,
        )
        if replanned:
            # The replan cleared and rebuilt red.ato.packages in place, which
            # AtoModel reads live without a change notification.
            self.game_model.red_ato_model.replace_from_game(player=False)
        EventStream.put_nowait(events)
        self.inventory_changed.emit()

    def transfer_at_index(self, index: QModelIndex) -> TransferOrder:
        """Returns the transfer located at the given index."""
        return self._all_transfers()[index.row()]


class SquadronTransferModel(QAbstractListModel):
    """The model for pending squadron relocations."""

    SquadronRole = Qt.ItemDataRole.UserRole
    transfers_changed = Signal()
    authorization_failed = Signal(str)
    cancel_failed = Signal(str)

    def __init__(self, game_model: GameModel) -> None:
        super().__init__()
        self.game_model = game_model
        self._red_visible: bool = self._compute_red_visible()
        sim_controller = getattr(self.game_model, "sim_controller", None)
        if sim_controller is not None:
            sim_controller.sim_update.connect(self.on_sim_update)

    def _compute_red_visible(self) -> bool:
        game = self.game_model.game
        if game is None:
            return False
        return bool(getattr(game.settings, "enable_enemy_buy_sell", False))

    def is_squadron_authorized(self, squadron: Squadron) -> bool:
        return squadron.player.is_blue or (squadron.player.is_red and self._red_visible)

    def _all_relocations(self) -> list[Squadron]:
        game = self.game_model.game
        if game is None or not hasattr(game, "air_wing_for"):
            return []
        relocations = [
            sq
            for sq in game.air_wing_for(Player.BLUE).iter_squadrons()
            if sq.destination is not None
        ]
        if self._red_visible:
            relocations.extend(
                sq
                for sq in game.air_wing_for(Player.RED).iter_squadrons()
                if sq.destination is not None
            )
        return relocations

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self._all_relocations())

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        squadron = self.squadron_at_index(index)
        if role == Qt.ItemDataRole.DisplayRole:
            return str(squadron)
        if role == Qt.ItemDataRole.DecorationRole:
            return AirWingModel.icon_for_squadron(squadron)
        if role == SquadronTransferModel.SquadronRole:
            return squadron
        return None

    def squadron_at_index(self, index: QModelIndex) -> Squadron:
        return self._all_relocations()[index.row()]

    def refresh(self) -> None:
        self.beginResetModel()
        self.endResetModel()
        self.transfers_changed.emit()

    def sync_game_and_visibility(self) -> None:
        new_red_visible = self._compute_red_visible()
        self.beginResetModel()
        self._red_visible = new_red_visible
        self.endResetModel()
        self.transfers_changed.emit()

    def on_sim_update(self, events: GameUpdateEvents) -> None:
        if events.simulation_complete or events.updated_control_points:
            self.refresh()

    def cancel_transfer_at_index(self, index: QModelIndex) -> bool:
        if not index.isValid():
            return False
        return self.cancel_transfer(self.squadron_at_index(index))

    def cancel_transfer(self, squadron: Squadron) -> bool:
        if not self.is_squadron_authorized(squadron):
            reason = (
                "neutral bases cannot be managed."
                if squadron.player.is_neutral
                else "enemy inventory management is disabled."
            )
            self.authorization_failed.emit(
                f"Cannot cancel the transfer for {squadron}: {reason}"
            )
            return False

        game = self.game_model.game
        sim_controller = getattr(self.game_model, "sim_controller", None)
        from contextlib import nullcontext

        pause_ctx = (
            sim_controller.paused_sim()
            if (
                sim_controller is not None
                and getattr(sim_controller, "game_loop", None) is not None
            )
            else nullcontext()
        )
        cancel_error: Optional[str] = None
        cancelled = False
        before_untasked = getattr(squadron, "untasked_aircraft", None)
        with pause_ctx:
            if squadron in self._all_relocations() and squadron.destination is not None:
                cancel_error = squadron.can_cancel_relocation()
                if cancel_error is None:
                    ferry_flights = [
                        flight
                        for pkg in list(squadron.coalition.ato.packages)
                        for flight in list(pkg.flights)
                        if flight.squadron == squadron
                        and flight.flight_type is FlightType.FERRY
                    ]
                    pure_ferry_packages = [
                        pkg
                        for pkg in list(squadron.coalition.ato.packages)
                        if pkg.flights
                        and all(
                            flight.squadron == squadron
                            and flight.flight_type is FlightType.FERRY
                            for flight in pkg.flights
                        )
                    ]
                    with EventStream.event_context() as events:
                        squadron.cancel_relocation()
                        for flight in ferry_flights:
                            events.delete_flight(flight)
                            if squadron.player.is_blue:
                                self.game_model.release_freq(flight.frequency)
                                self.game_model.release_tacan(flight.tacan)
                        if squadron.player.is_blue:
                            for pkg in pure_ferry_packages:
                                self.game_model.release_freq(pkg.frequency)
                        for pkg in squadron.coalition.ato.packages:
                            for flight in pkg.flights:
                                if (
                                    flight.squadron == squadron
                                    and flight.state.cancelable
                                ):
                                    events.update_flight(flight)
                        if game is not None:
                            game.compute_unculled_zones(events)
                    cancelled = True

        if cancel_error is not None:
            self.cancel_failed.emit(cancel_error)
            return False
        if not cancelled:
            return False
        self.game_model.ato_model_for(squadron.player).replace_from_game(
            player=squadron.player.is_blue
        )
        after_untasked = getattr(squadron, "untasked_aircraft", None)
        if (
            isinstance(before_untasked, int)
            and isinstance(after_untasked, int)
            and after_untasked > before_untasked
            and hasattr(self.game_model, "set_packages_rebuild_dirty")
        ):
            self.game_model.set_packages_rebuild_dirty(True, player=squadron.player)
        self.refresh()
        return True


class AirWingModel(QAbstractListModel):
    """The model for an air wing."""

    SquadronRole = Qt.ItemDataRole.UserRole

    def __init__(self, game_model: GameModel, player: Player) -> None:
        super().__init__()
        self.game_model = game_model
        self.player = player

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return self.game_model.game.air_wing_for(self.player).size

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        squadron = self.squadron_at_index(index)
        if role == Qt.ItemDataRole.DisplayRole:
            return self.text_for_squadron(squadron)
        if role == Qt.ItemDataRole.DecorationRole:
            return self.icon_for_squadron(squadron)
        elif role == AirWingModel.SquadronRole:
            return squadron
        return None

    @staticmethod
    def text_for_squadron(squadron: Squadron) -> str:
        """Returns the text that should be displayed for the squadron."""
        return str(squadron)

    @staticmethod
    def icon_for_squadron(squadron: Squadron) -> Optional[QIcon]:
        """Returns the icon that should be displayed for the squadron."""
        """Replace slashes with underscores because slashes are not allowed in filenames"""
        name = squadron.aircraft.dcs_id.replace("/", "_")
        if name in AIRCRAFT_ICONS:
            return QIcon(AIRCRAFT_ICONS[name])
        return None

    def squadron_at_index(self, index: QModelIndex) -> Squadron:
        """Returns the squadron located at the given index."""
        return self.game_model.game.air_wing_for(self.player).squadron_at_index(
            index.row()
        )


class SquadronModel(QAbstractListModel):
    """The model for a squadron."""

    PilotRole = Qt.ItemDataRole.UserRole

    def __init__(self, squadron: Squadron, pilot_filter: str = "all") -> None:
        super().__init__()
        self.squadron = squadron
        #: Which pilots this model exposes: "all", "living", or "dead".
        self.pilot_filter = pilot_filter

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self._filtered_pilots())

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        pilot = self.pilot_at_index(index)
        if role == Qt.ItemDataRole.DisplayRole:
            return self.text_for_pilot(pilot)
        if role == Qt.ItemDataRole.DecorationRole:
            return self.icon_for_pilot(pilot)
        elif role == SquadronModel.PilotRole:
            return pilot
        return None

    @staticmethod
    def text_for_pilot(pilot: Pilot) -> str:
        """Returns the text that should be displayed for the pilot."""
        return pilot.name

    @staticmethod
    def icon_for_pilot(_pilot: Pilot) -> Optional[QIcon]:
        """Returns the icon that should be displayed for the pilot."""
        return None

    def _filtered_pilots(self) -> list[Pilot]:
        """Roster subset this model exposes, preserving roster order.

        "living" excludes dead pilots, "dead" keeps only them, "all" lists
        everyone with living pilots first (stable within each group).
        """
        roster = self.squadron.current_roster
        if self.pilot_filter == "living":
            return [p for p in roster if p.alive]
        if self.pilot_filter == "dead":
            return [p for p in roster if not p.alive]
        return sorted(roster, key=lambda p: not p.alive)

    def pilot_at_index(self, index: QModelIndex) -> Pilot:
        """Returns the pilot located at the given index."""
        return self._filtered_pilots()[index.row()]

    def toggle_ai_state(self, index: QModelIndex) -> None:
        pilot = self.pilot_at_index(index)
        self.beginResetModel()
        pilot.player = not pilot.player
        self.endResetModel()

    def toggle_leave_state(self, index: QModelIndex) -> None:
        pilot = self.pilot_at_index(index)
        self.beginResetModel()
        if pilot.on_leave:
            self.squadron.return_from_leave(pilot)
        else:
            self.squadron.send_on_leave(pilot)
        self.endResetModel()

    def is_auto_assignable(self, task: FlightType) -> bool:
        return task in self.squadron.auto_assignable_mission_types

    def set_auto_assignable(self, task: FlightType, auto_assignable: bool) -> None:
        if auto_assignable:
            self.squadron.auto_assignable_mission_types.add(task)
        else:
            self.squadron.auto_assignable_mission_types.remove(task)


class GameModel:
    """A model for the Game object.

    This isn't a real Qt data model, but simplifies management of the game and
    its ATO objects.
    """

    def __init__(self, game: Optional[Game], sim_controller: SimController) -> None:
        self.game: Optional[Game] = game
        self.sim_controller = sim_controller
        self.transfer_model = TransferModel(self)
        self.squadron_transfer_model = SquadronTransferModel(self)
        self.blue_air_wing_model = AirWingModel(self, player=Player.BLUE)
        self.red_air_wing_model = AirWingModel(self, player=Player.RED)
        if self.game is None:
            self.ato_model = AtoModel(self, AirTaskingOrder())
            self.red_ato_model = AtoModel(self, AirTaskingOrder())
        else:
            self.ato_model = AtoModel(self, self.game.blue.ato)
            self.red_ato_model = AtoModel(self, self.game.red.ato)
        self.is_ownfor = True
        self._dirty_rebuild_players: set[Player] = set()

        # For UI purposes
        self.allocated_freqs: list[RadioFrequency] = list()
        self.allocated_tacan: list[TacanChannel] = list()
        self.allocated_icls: list[int] = list()
        self.init_comms_registry()

    def ato_model_for(self, player: Player) -> AtoModel:
        if player.is_blue:
            return self.ato_model
        return self.red_ato_model

    def is_packages_rebuild_dirty(self, player: Player) -> bool:
        if player.is_neutral:
            return False
        if self.game is not None and hasattr(self.game, "is_ato_rebuild_dirty"):
            return bool(self.game.is_ato_rebuild_dirty(player))
        return player in self._dirty_rebuild_players

    def set_packages_rebuild_dirty(
        self,
        dirty: bool,
        player: Optional[Player] = None,
        *,
        force_notify: bool = False,
    ) -> None:
        if player is not None and player.is_neutral:
            return
        if self.game is not None and hasattr(self.game, "set_ato_rebuild_dirty"):
            changed = bool(self.game.set_ato_rebuild_dirty(dirty, player=player))
        else:
            targets = {Player.BLUE, Player.RED} if player is None else {player}
            before = set(self._dirty_rebuild_players)
            if dirty:
                self._dirty_rebuild_players.update(targets)
            else:
                self._dirty_rebuild_players.difference_update(targets)
            changed = self._dirty_rebuild_players != before
        if changed or force_notify:
            from qt_ui.windows.GameUpdateSignal import GameUpdateSignal

            signal = GameUpdateSignal.get_instance()
            if signal is not None and hasattr(
                signal, "notifyPackagesRebuildDirtyChanged"
            ):
                signal.notifyPackagesRebuildDirtyChanged()

    def set(self, game: Optional[Game]) -> None:
        """Updates the managed Game object.

        The argument will be None when no game has been loaded. In this state,
        much of the UI is still visible and needs to handle that behavior. To
        simplify that case, the AtoModel will model an empty ATO when no game is
        loaded.
        """
        self.game = game
        self.ato_model.replace_from_game(player=True)
        self.red_ato_model.replace_from_game(player=False)
        # The transfer model snapshots RED-visibility; re-sync after the game
        # object is replaced so its visible rows match the new game's settings.
        self.transfer_model.sync_game_and_visibility()
        self.squadron_transfer_model.sync_game_and_visibility()
        self._dirty_rebuild_players.clear()
        from qt_ui.windows.GameUpdateSignal import GameUpdateSignal

        signal = GameUpdateSignal.get_instance()
        if signal is not None and hasattr(signal, "notifyPackagesRebuildDirtyChanged"):
            signal.notifyPackagesRebuildDirtyChanged()

    def get(self) -> Game:
        if self.game is None:
            raise RuntimeError("GameModel has no Game set")
        return self.game

    def init_comms_registry(self) -> None:
        if self.game is None:
            return
        allocated_freqs = {None}
        allocated_tacan = {None}
        allocated_icls = {None}
        for p in self.ato_model.ato.packages:
            allocated_freqs.add(p.frequency)
            for f in p.flights:
                allocated_freqs.add(f.frequency)
                allocated_tacan.add(f.tacan)
        for cp in self.game.theater.control_points_for(True):
            if isinstance(cp, NavalControlPoint):
                allocated_freqs.add(cp.frequency)
                allocated_freqs.add(cp.link4)
                allocated_tacan.add(cp.tacan)
                allocated_icls.add(cp.icls_channel)
            elif isinstance(cp, RadioFrequencyContainer):
                allocated_freqs.add(cp.frequency)
        # Map DME/VOR-DME/TACAN/VORTAC beacons share TACAN's channelization, so flag
        # them as unavailable too, not just other player-assigned channels (#36).
        for beacon in Beacons.iter_theater(self.game.theater):
            if beacon.occupies_tacan_channel:
                allocated_tacan.add(beacon.tacan_channel)
        allocated_freqs.remove(None)
        allocated_tacan.remove(None)
        allocated_icls.remove(None)
        self.allocated_freqs = list(allocated_freqs)
        self.allocated_tacan = list(allocated_tacan)
        self.allocated_icls = list(allocated_icls)

    def unavailable_tacan_channels(self, exclude: object = None) -> list[TacanChannel]:
        """Channels reserved by anything other than `exclude` itself.

        Unlike allocated_tacan (a deduplicated set with no provenance), this always
        includes map beacon channels, even if `exclude`'s own current channel
        happens to share the same value (that's precisely the conflict to flag).
        """
        if self.game is None:
            return []
        channels: set[TacanChannel] = set()
        for p in self.ato_model.ato.packages:
            for f in p.flights:
                if f is not exclude and f.tacan is not None:
                    channels.add(f.tacan)
        for cp in self.game.theater.control_points_for(True):
            if cp is not exclude and isinstance(cp, NavalControlPoint):
                if cp.tacan is not None:
                    channels.add(cp.tacan)
        for beacon in Beacons.iter_theater(self.game.theater):
            if beacon.occupies_tacan_channel:
                if (channel := beacon.tacan_channel) is not None:
                    channels.add(channel)
        return list(channels)

    def release_freq(self, freq: RadioFrequency):
        if freq:
            try:
                self.allocated_freqs.remove(freq)
            except ValueError:
                pass

    def release_tacan(self, tacan: TacanChannel):
        if tacan:
            try:
                self.allocated_tacan.remove(tacan)
            except ValueError:
                pass
