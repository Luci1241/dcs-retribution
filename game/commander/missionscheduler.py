from __future__ import annotations

import logging
import random
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Iterable, Iterator, Optional, TYPE_CHECKING

from game.ato.flighttype import FlightType
from game.ato.traveltime import TotEstimator
from game.theater import MissionTarget, NavalControlPoint

if TYPE_CHECKING:
    from game.coalition import Coalition
    from game.ato import Flight, Package


class MissionScheduler:
    def __init__(self, coalition: Coalition, desired_mission_length: timedelta) -> None:
        self.coalition = coalition
        self.desired_mission_length = desired_mission_length

    def schedule_missions(
        self, now: datetime, preserved_packages: Optional[set[Package]] = None
    ) -> None:
        """Identifies and plans mission for the turn."""

        def start_time_generator(
            count: int, earliest: int, latest: int, margin: int
        ) -> Iterator[timedelta]:
            if count <= 0:
                return
            if latest <= earliest:
                for _ in range(count):
                    yield timedelta(seconds=max(0, earliest))
                return
            interval = max(1, (latest - earliest) // count)
            for idx in range(count):
                time = earliest + idx * interval
                error = random.randint(-margin, margin)
                yield timedelta(seconds=max(0, time + error))

        dca_types = {
            FlightType.BARCAP,
            FlightType.TARCAP,
        }

        preserved = preserved_packages or set()
        preserved_list = [p for p in self.coalition.ato.packages if p in preserved]
        new_packages = [p for p in self.coalition.ato.packages if p not in preserved]

        previous_cap_end_time: dict[MissionTarget, datetime] = defaultdict(now.replace)
        non_dca_packages = [
            p
            for p in new_packages
            if p.primary_task not in dca_types
            and p.primary_task is not FlightType.RECOVERY
            and p.primary_task is not FlightType.AEWC
            and not p.auto_asap
        ]

        previous_aewc_end_time: dict[MissionTarget, datetime] = defaultdict(now.replace)

        max_simultaneous_recovery_tankers = 2  # TODO: make configurable
        carrier_etas: dict[MissionTarget, list[datetime]] = defaultdict(list)
        max_carrier_simultaneous_barcaps = 2  # TODO: make configurable
        carrier_barcaps: dict[MissionTarget, int] = defaultdict(int)

        # Seed timing state from preserved packages without mutating their TOT.
        from game.ato.flightplans.rtb import Builder as RtbBuilder
        from game.ato.flightstate.completed import Completed
        from game.ato.package import Package as PackageCls

        preserved_recovery_tots: dict[MissionTarget, list[datetime]] = defaultdict(list)

        for package in preserved_list:
            active_flights = [
                f
                for f in package.flights
                if f.alive
                and not isinstance(f.state, Completed)
                and not isinstance(f._flight_plan_builder, RtbBuilder)
            ]
            if not active_flights:
                continue
            active_task = PackageCls.primary_task_for(active_flights)
            if active_task in dca_types:
                departure_time = self._get_departure_time(package, active_flights)
                if departure_time is not None:
                    is_naval_cp = isinstance(package.target, NavalControlPoint)
                    count = carrier_barcaps[package.target]
                    if is_naval_cp and count < max_carrier_simultaneous_barcaps - 1:
                        carrier_barcaps[package.target] += 1
                    else:
                        if departure_time > previous_cap_end_time[package.target]:
                            previous_cap_end_time[package.target] = departure_time
                        if is_naval_cp:
                            carrier_barcaps[package.target] = 0
            elif active_task is FlightType.AEWC:
                departure_time = self._get_departure_time(package, active_flights)
                if (
                    departure_time is not None
                    and departure_time > previous_aewc_end_time[package.target]
                ):
                    previous_aewc_end_time[package.target] = departure_time
            if active_task is FlightType.RECOVERY:
                preserved_recovery_tots[package.target].append(package.time_over_target)
            else:
                for f in active_flights:
                    if f.arrival.is_fleet and not f.is_helo:
                        carrier_etas[f.arrival].append(
                            f.flight_plan.landing_time - timedelta(minutes=10)
                        )

        start_time = start_time_generator(
            count=len(non_dca_packages),
            earliest=5 * 60,
            latest=int(self.desired_mission_length.total_seconds()),
            margin=5 * 60,
        )
        for package in new_packages:
            if package.primary_task is FlightType.RECOVERY:
                continue
            tot = TotEstimator(package).earliest_tot(now)
            if package.primary_task in dca_types:
                previous_end_time = previous_cap_end_time[package.target]
                if tot > previous_end_time:
                    # Can't get there exactly on time, so get there ASAP. This
                    # will typically only happen for the first CAP at each
                    # target.
                    package.time_over_target = tot
                else:
                    package.time_over_target = previous_end_time

                departure_time = self._get_departure_time(package)
                if departure_time is None:
                    continue
                is_naval_cp = isinstance(package.target, NavalControlPoint)
                count = carrier_barcaps[package.target]
                if count >= max_carrier_simultaneous_barcaps - 1 and is_naval_cp:
                    previous_cap_end_time[package.target] = departure_time
                    carrier_barcaps[package.target] = 0
                elif is_naval_cp:
                    carrier_barcaps[package.target] += 1
                elif not is_naval_cp:
                    previous_cap_end_time[package.target] = departure_time
            elif package.auto_asap:
                package.set_tot_asap(now)
            elif package.primary_task is FlightType.AEWC:
                last = previous_aewc_end_time[package.target]
                package.time_over_target = tot if tot > last else last
                departure_time = self._get_departure_time(package)
                if departure_time is None:
                    continue
                previous_aewc_end_time[package.target] = departure_time
            else:
                # But other packages should be spread out a bit. Note that take
                # times are delayed, but all aircraft will become active at
                # mission start. This makes it more worthwhile to attack enemy
                # airfields to hit grounded aircraft, since they're more likely
                # to be present. Runway and air started aircraft will be
                # delayed until their takeoff time by AirConflictGenerator.
                package.time_over_target = next(start_time) + tot
            for f in package.flights:
                if f.arrival.is_fleet and not f.is_helo:
                    carrier_etas[f.arrival].append(
                        f.flight_plan.landing_time - timedelta(minutes=10)
                    )

        # division by 2 is meant to provide some leeway to avoid filtering out too many ETAs
        duration = self.coalition.game.settings.desired_tanker_on_station_time / 2

        for cp in carrier_etas:
            filtered: list[datetime] = []
            for eta in sorted(carrier_etas[cp]):
                count = len([t for t in filtered if eta < t + duration])
                if count < max_simultaneous_recovery_tankers:
                    filtered.append(eta)
            reserved = preserved_recovery_tots.get(cp, [])
            for pres_tot in reserved:
                matches = [
                    t for t in filtered if timedelta() <= (t - pres_tot) < duration
                ]
                if matches:
                    closest = min(matches, key=lambda t: t - pres_tot)
                    filtered.remove(closest)
            if reserved:
                filtered.sort(
                    key=lambda t: (
                        (
                            1
                            if any(timedelta() <= (t - p) < duration for p in reserved)
                            else 0
                        ),
                        t,
                    )
                )
            carrier_etas[cp] = filtered
        for package in [
            p for p in new_packages if p.primary_task is FlightType.RECOVERY
        ]:
            if carrier_etas[package.target]:
                package.time_over_target = carrier_etas[package.target].pop(0)
            else:
                package.set_tot_asap(now)

    @staticmethod
    def _get_departure_time(
        package: Package, flights: Optional[Iterable[Flight]] = None
    ) -> datetime | None:
        departure_time = (
            package.mission_departure_time
            if flights is None
            else package.mission_departure_time_for(flights)
        )
        # Should be impossible for CAP/AEWC
        if departure_time is None:
            logging.error(f"Could not determine mission end time for {package}")
        return departure_time
