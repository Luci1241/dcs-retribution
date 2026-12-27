from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast

from unittest.mock import patch

from dcs.mapping import Point
from dcs.terrain import Caucasus
from shapely.geometry import MultiPolygon, Point as ShapelyPoint, Polygon

from game.ato.flightplans.escort import Builder as EscortBuilder
from game.ato.flightplans.waypointbuilder import WaypointBuilder
from game.ato.flighttype import FlightType
from game.ato.packagewaypoints import PackageWaypoints
from game.coalition import Coalition
from game.data.doctrine import ALL_DOCTRINES
from game.flightplan.corridor import enemy_control_point_buffer
from game.flightplan.holdzonegeometry import HoldZoneGeometry
from game.flightplan.joinzonegeometry import JoinZoneGeometry
from game.flightplan.refuelzonegeometry import RefuelZoneGeometry
from game.theater import ConflictTheater, Player
from game.utils import feet, nautical_miles


def _make_stub_coalition(
    terrain: Caucasus,
    enemy_cp_points: list[Point],
    threat_poly: MultiPolygon | Polygon,
) -> tuple[Coalition, ConflictTheater]:
    cps = [
        SimpleNamespace(
            captured=Player.RED,
            position=pt,
        )
        for pt in enemy_cp_points
    ]
    theater = SimpleNamespace(
        controlpoints=cps,
        terrain=terrain,
        landmap=None,
    )
    doctrine = ALL_DOCTRINES[0]
    nav_mesh = SimpleNamespace(
        map_bounds=lambda _t: ShapelyPoint(0, 0).buffer(nautical_miles(500).meters)
    )
    coalition = SimpleNamespace(
        player=Player.BLUE,
        doctrine=doctrine,
        nav_mesh=nav_mesh,
        opponent=SimpleNamespace(threat_zone=SimpleNamespace(all=threat_poly)),
        game=SimpleNamespace(theater=theater),
    )
    return cast(Coalition, coalition), cast(ConflictTheater, theater)


def test_enemy_cp_buffer_excludes_ring_containing_home() -> None:
    terrain = Caucasus()
    near_enemy = Point(nautical_miles(10).meters, 0, terrain)
    far_enemy = Point(nautical_miles(100).meters, 0, terrain)
    home = Point(0, 0, terrain)
    coalition, _ = _make_stub_coalition(
        terrain, [near_enemy, far_enemy], MultiPolygon([])
    )

    buf = enemy_control_point_buffer(coalition, exclude_near=home)
    assert not buf.intersects(ShapelyPoint(near_enemy.x, near_enemy.y))
    assert buf.intersects(ShapelyPoint(far_enemy.x, far_enemy.y))


def test_refuel_zone_avoids_threat_and_enemy_cp_with_fallback() -> None:
    terrain = Caucasus()
    home = Point(0, 0, terrain)
    join = Point(nautical_miles(120).meters, 0, terrain)
    enemy_on_leg = Point(nautical_miles(90).meters, 0, terrain)
    threat = ShapelyPoint(enemy_on_leg.x, enemy_on_leg.y).buffer(
        nautical_miles(25).meters
    )
    coalition, _ = _make_stub_coalition(terrain, [enemy_on_leg], MultiPolygon([threat]))

    refuel = RefuelZoneGeometry(home, join, coalition).find_best_refuel_point()
    refuel_sh = ShapelyPoint(refuel.x, refuel.y)
    assert not threat.intersects(refuel_sh)

    # Giant SM-6 / SA-5 bubble covering everything must still return a valid point.
    giant_threat = ShapelyPoint(0, 0).buffer(nautical_miles(400).meters)
    giant_coalition, _ = _make_stub_coalition(
        terrain, [enemy_on_leg], MultiPolygon([giant_threat])
    )
    fallback = RefuelZoneGeometry(home, join, giant_coalition).find_best_refuel_point()
    assert fallback.distance_to_point(home) > 0


def test_hold_and_join_survive_giant_sm6_threat_bubble() -> None:
    terrain = Caucasus()
    home = Point(0, 0, terrain)
    ip = Point(nautical_miles(160).meters, 0, terrain)
    target = Point(nautical_miles(200).meters, 0, terrain)
    enemy_cp = Point(nautical_miles(80).meters, nautical_miles(10).meters, terrain)
    giant_threat = ShapelyPoint(0, 0).buffer(nautical_miles(400).meters)
    coalition, theater = _make_stub_coalition(
        terrain, [enemy_cp], MultiPolygon([giant_threat])
    )

    join = JoinZoneGeometry(target, home, ip, coalition).find_best_join_point()
    assert join is not None
    # Tier 3 keeps JOIN outside enemy CP buffer even under giant threat bubble.
    assert join.distance_to_point(enemy_cp) >= nautical_miles(19).meters

    hold = HoldZoneGeometry(
        target, home, ip, join, coalition, theater
    ).find_best_hold_point()
    assert hold is not None
    assert hold.distance_to_point(home) >= nautical_miles(5).meters


def test_path_aligned_join_does_not_collapse_onto_flank_ip() -> None:
    terrain = Caucasus()
    home = Point(0, 0, terrain)
    target = Point(0, nautical_miles(250).meters, terrain)
    # Flank IP 45 nm west of target: wedge along target -> IP points west and misses ring.
    flank_ip = Point(-nautical_miles(45).meters, nautical_miles(250).meters, terrain)
    coalition, _ = _make_stub_coalition(terrain, [], MultiPolygon([]))

    join = JoinZoneGeometry(target, home, flank_ip, coalition).find_best_join_point()
    # JOIN must sit well ahead of IP (and closer to target than home).
    assert (
        join.distance_to_point(target)
        > flank_ip.distance_to_point(target) + nautical_miles(20).meters
    )
    assert join.distance_to_point(target) < home.distance_to_point(target)


def test_transit_cruise_altitude_option_a_rules() -> None:
    modern = next(d for d in ALL_DOCTRINES if d.name == "modern")
    coldwar = next(d for d in ALL_DOCTRINES if d.name == "coldwar")
    ww2 = next(d for d in ALL_DOCTRINES if d.name == "ww2")

    def make_builder(
        doctrine: Any,
        *,
        is_helo: bool = False,
        cruise_ft: float = 20000,
        patrol_ft: float = 24000,
        combat_ft: float = 20000,
        offset_ft: float = 0,
    ) -> WaypointBuilder:
        unit_type = SimpleNamespace(
            preferred_cruise_altitude=feet(cruise_ft),
            preferred_patrol_altitude=feet(patrol_ft),
            preferred_combat_altitude=feet(combat_ft),
        )
        coalition = SimpleNamespace(
            doctrine=doctrine,
            opponent=SimpleNamespace(threat_zone=None),
            nav_mesh=None,
            bullseye=None,
            game=SimpleNamespace(settings=SimpleNamespace(heli_combat_alt_agl=150)),
        )
        flight = SimpleNamespace(
            coalition=coalition,
            is_helo=is_helo,
            unit_type=unit_type,
            plane_altitude_offset=offset_ft,
        )
        return WaypointBuilder(cast(Any, flight))

    hornet = make_builder(modern, patrol_ft=24000)
    assert hornet.get_transit_cruise_altitude(nautical_miles(60)) == feet(20000)
    assert hornet.get_transit_cruise_altitude(nautical_miles(200)) == feet(28000)

    eagle_ex = make_builder(modern, patrol_ft=32000, offset_ft=1000)
    assert eagle_ex.get_transit_cruise_altitude(nautical_miles(200)) == feet(33000)

    a10 = make_builder(modern, cruise_ft=15000, patrol_ft=11000, combat_ft=10000)
    assert a10.get_transit_cruise_altitude(nautical_miles(200)) == feet(15000)

    helo = make_builder(modern, is_helo=True, patrol_ft=10000)
    assert helo.get_transit_cruise_altitude(nautical_miles(200)) == feet(150)

    assert make_builder(coldwar, patrol_ft=32000).get_transit_cruise_altitude(
        nautical_miles(200)
    ) == feet(25000)
    assert make_builder(ww2, patrol_ft=32000).get_transit_cruise_altitude(
        nautical_miles(200)
    ) == feet(10000)


def test_path_aligned_join_never_backtracks_behind_home() -> None:
    terrain = Caucasus()
    home = Point(0, 0, terrain)
    target = Point(nautical_miles(45).meters, 0, terrain)
    ip = Point(nautical_miles(15).meters, 0, terrain)
    coalition, _ = _make_stub_coalition(terrain, [], MultiPolygon([]))
    coalition_any = cast(Any, coalition)
    # Simulate a navmesh path curving behind home so distances > 50 nm exist on path.
    coalition_any.nav_mesh.shortest_path = lambda _a, _b: [
        home,
        Point(-nautical_miles(30).meters, 0, terrain),
        ip,
    ]
    geom = JoinZoneGeometry(target, home, ip, coalition)
    assert geom._path_aligned_join_point() is None


def test_refine_ingress_and_split_skip_outside_navmesh_and_cap_astar() -> None:
    terrain = Caucasus()
    origin = Point(0, 0, terrain)
    target = Point(nautical_miles(100).meters, 0, terrain)
    baseline_ip = Point(nautical_miles(70).meters, 0, terrain)
    coalition, _ = _make_stub_coalition(terrain, [], MultiPolygon([]))
    coalition_any = cast(Any, coalition)
    coalition_any.opponent.threat_zone.air_defenses = MultiPolygon([])

    astar_calls = 0

    def fake_shortest_path(a: Point, b: Point) -> list[Point]:
        nonlocal astar_calls
        astar_calls += 1
        return [a, b]

    # Only points with x <= 75 nm are inside the navmesh.
    coalition_any.nav_mesh.localize = lambda pt: (
        object() if pt.x <= nautical_miles(75).meters else None
    )
    coalition_any.nav_mesh.shortest_path = fake_shortest_path

    ip = PackageWaypoints._refine_ingress_point(
        origin, target, baseline_ip, coalition, MultiPolygon([])
    )
    assert ip.x <= nautical_miles(75).meters
    assert astar_calls <= 4

    split = PackageWaypoints._find_split_point(
        origin, target, baseline_ip, coalition, MultiPolygon([])
    )
    assert split.x <= nautical_miles(75).meters


def test_escort_uses_transit_altitude_for_long_range_strike() -> None:
    terrain = Caucasus()
    home = Point(0, 0, terrain)
    target = Point(nautical_miles(150).meters, 0, terrain)
    modern = next(d for d in ALL_DOCTRINES if d.name == "modern")
    recorded_alts: list[Any] = []

    class _FakeBuilder:
        def __init__(self, flight: Any) -> None:
            self.flight = flight

        @property
        def get_cruise_altitude(self) -> Any:
            return feet(20000)

        def get_transit_cruise_altitude(self, dist: Any) -> Any:
            return feet(30000) if dist > nautical_miles(80) else feet(20000)

        def escort(self, ingress: Any, _tgt: Any) -> tuple[Any, Any]:
            return (
                SimpleNamespace(position=ingress, only_for_player=False),
                SimpleNamespace(position=target, only_for_player=False),
            )

        def hold(self, pos: Any, alt: Any = None) -> Any:
            recorded_alts.append(("hold", alt))
            return SimpleNamespace(position=pos)

        def join(self, pos: Any, alt: Any = None) -> Any:
            recorded_alts.append(("join", alt))
            return SimpleNamespace(position=pos)

        def split(self, pos: Any, alt: Any = None) -> Any:
            recorded_alts.append(("split", alt))
            return SimpleNamespace(position=pos)

        def escort_hold(self, pos: Any) -> Any:
            return SimpleNamespace(position=pos)

        def nav_path(self, _a: Any, _b: Any, alt: Any = None) -> list[Any]:
            recorded_alts.append(("nav_path", alt))
            return []

        def takeoff(self, _cp: Any) -> Any:
            return SimpleNamespace(position=home)

        def land(self, _cp: Any) -> Any:
            return SimpleNamespace(position=home)

        def divert(self, _cp: Any) -> Any:
            return None

        def bullseye(self) -> Any:
            return SimpleNamespace(position=target)

    strike_primary = SimpleNamespace(flight_type=FlightType.STRIKE)
    package = SimpleNamespace(
        waypoints=SimpleNamespace(
            join=Point(nautical_miles(40).meters, 0, terrain),
            ingress=Point(nautical_miles(120).meters, 0, terrain),
            initial=Point(nautical_miles(140).meters, 0, terrain),
            split=Point(nautical_miles(60).meters, 0, terrain),
            refuel=Point(nautical_miles(30).meters, 0, terrain),
        ),
        target=SimpleNamespace(position=target),
        primary_flight=strike_primary,
    )
    flight = SimpleNamespace(
        is_helo=False,
        departure=SimpleNamespace(position=home),
        arrival=SimpleNamespace(position=home),
        divert=None,
        package=package,
        coalition=SimpleNamespace(
            doctrine=modern,
            air_wing=SimpleNamespace(can_auto_plan=lambda _t: False),
        ),
    )
    builder = object.__new__(EscortBuilder)
    builder.flight = cast(Any, flight)
    builder_any = cast(Any, builder)
    builder_any._hold_point = lambda: Point(nautical_miles(15).meters, 0, terrain)
    builder_any._get_split = lambda: package.waypoints.split

    with patch("game.ato.flightplans.escort.WaypointBuilder", _FakeBuilder):
        builder.layout()

    assert recorded_alts == [
        ("hold", feet(30000)),
        ("join", feet(30000)),
        ("split", feet(30000)),
        ("nav_path", feet(30000)),
        ("nav_path", feet(30000)),
    ]


def test_weapon_standoff_and_effective_ingress_doctrine() -> None:
    from game.data.weapons import WeaponType
    from game.flightplan.standoff import (
        effective_ingress_doctrine,
        package_standoff_distance,
        weapon_standoff_range,
    )

    def fake_w(name: str, clsid: str, wtype: WeaponType = WeaponType.UNKNOWN) -> Any:
        return SimpleNamespace(
            name=name, clsid=clsid, weapon_group=SimpleNamespace(type=wtype)
        )

    siaw = fake_w("AGM-88J HARM", "{POBIT_F16V_SIAW}", WeaponType.ARM)
    agm88e = fake_w("AGM-88E HARM", "{POBIT_F16V_AGM88E}", WeaponType.ARM)
    agm88c = fake_w("AGM-88C HARM", "{AGM88C}", WeaponType.ARM)
    shrike = fake_w("AGM-45B Shrike ARM", "{AGM45B}", WeaponType.ARM)
    sidearm = fake_w("AGM-122A Sidearm", "{AGM122A}", WeaponType.ARM)
    kh25 = fake_w("Kh-25MPU", "{KH25MPU}", WeaponType.ARM)
    herc_ammo = fake_w(
        "Ammo AGM-88C*10 [7920lb]", "Herc_Ammo_AGM_88C_missiles", WeaponType.ARM
    )
    sdb2 = fake_w("BRU-61/A with 4 x GBU-53/B SDB II", "{F16V_BRU61_4*GBU53}")
    jassm = fake_w("AGM-158B", "{POBIT_F16V_AGM158}")
    jdam = fake_w("GBU-31(V)1/B - JDAM", "{GBU31}")

    assert weapon_standoff_range(siaw) == nautical_miles(75)
    assert weapon_standoff_range(agm88e) == nautical_miles(60)
    assert weapon_standoff_range(agm88c) == nautical_miles(45)
    assert weapon_standoff_range(shrike) == nautical_miles(20)
    assert weapon_standoff_range(sidearm) == nautical_miles(10)
    assert weapon_standoff_range(kh25) == nautical_miles(20)
    assert weapon_standoff_range(herc_ammo) is None
    assert weapon_standoff_range(sdb2) == nautical_miles(35)
    # Cruise missiles (>100 nm real range) are intentionally capped at 65 nm.
    assert weapon_standoff_range(jassm) == nautical_miles(65)
    assert weapon_standoff_range(jdam) is None

    terrain = Caucasus()
    origin = Point(0, 0, terrain)
    far_target = Point(nautical_miles(200).meters, 0, terrain)
    near_target = Point(nautical_miles(50).meters, 0, terrain)
    modern = next(d for d in ALL_DOCTRINES if d.name == "modern")

    def _flight_with_pylons(
        flight_type: FlightType, pylons: dict[int, Any], *, is_helo: bool = False
    ) -> Any:
        member = SimpleNamespace(loadout=SimpleNamespace(pylons=pylons))
        return SimpleNamespace(
            flight_type=flight_type,
            is_helo=is_helo,
            iter_members=lambda: iter([member]),
        )

    dead_siaw = _flight_with_pylons(FlightType.DEAD, {4: siaw, 3: sdb2})
    cap_escort = _flight_with_pylons(
        FlightType.BARCAP, {1: fake_w("AIM-120C", "{AIM120C}")}
    )
    strike_jdam = _flight_with_pylons(FlightType.STRIKE, {3: jdam})

    solo_pkg = cast(
        Any,
        SimpleNamespace(
            flights=[dead_siaw, cap_escort],
            target=SimpleNamespace(
                position=far_target,
                strike_targets=[SimpleNamespace(threat_range=nautical_miles(25))],
            ),
        ),
    )
    assert package_standoff_distance(solo_pkg) == nautical_miles(75)
    eff = effective_ingress_doctrine(solo_pkg, origin, modern)
    assert eff.max_ingress_distance == nautical_miles(75)
    assert eff.min_ingress_distance >= nautical_miles(35)

    # Short hop (<= 60 nm) keeps standard doctrine unchanged.
    short_pkg = cast(
        Any,
        SimpleNamespace(
            flights=[dead_siaw],
            target=SimpleNamespace(position=near_target, strike_targets=[]),
        ),
    )
    assert effective_ingress_doctrine(short_pkg, origin, modern) is modern

    # Mixed standoff + short-range JDAM package keeps standard doctrine.
    mixed_pkg = cast(
        Any,
        SimpleNamespace(
            flights=[dead_siaw, strike_jdam],
            target=SimpleNamespace(position=far_target, strike_targets=[]),
        ),
    )
    assert package_standoff_distance(mixed_pkg) is None
    assert effective_ingress_doctrine(mixed_pkg, origin, modern) is modern


def test_sead_search_point_stays_outside_threat_when_arm_outranges_sam() -> None:
    from game.data.weapons import WeaponType

    terrain = Caucasus()
    target_pos = Point(nautical_miles(100).meters, 0, terrain)
    ingress_pos = Point(nautical_miles(25).meters, 0, terrain)
    siaw = SimpleNamespace(
        name="AGM-88J HARM",
        clsid="{POBIT_F16V_SIAW}",
        weapon_group=SimpleNamespace(type=WeaponType.ARM),
    )
    member = SimpleNamespace(loadout=SimpleNamespace(pylons={4: siaw}))
    flight = SimpleNamespace(
        flight_type=FlightType.SEAD,
        package=SimpleNamespace(waypoints=SimpleNamespace(ingress=ingress_pos)),
        coalition=SimpleNamespace(
            doctrine=ALL_DOCTRINES[0],
            opponent=SimpleNamespace(threat_zone=None),
            nav_mesh=None,
            bullseye=None,
            game=SimpleNamespace(
                settings=SimpleNamespace(sead_threat_buffer_min_distance=10)
            ),
        ),
        is_helo=False,
        iter_members=lambda: iter([member]),
        any_member_has_weapon_of_type=lambda t: t is WeaponType.ARM,
    )
    builder = WaypointBuilder(cast(Any, flight))
    tgt = cast(
        Any,
        SimpleNamespace(
            position=target_pos,
            strike_targets=[SimpleNamespace(threat_range=nautical_miles(22))],
        ),
    )
    pt = builder._sead_search_point(tgt)
    dist_nm = pt.distance_to_point(target_pos) / nautical_miles(1).meters
    assert dist_nm >= 22 * 1.15 - 0.1
    assert dist_nm <= 75 * 0.95 + 0.1


def test_flight_setstate_and_clone_handle_ingress_standoff() -> None:
    from game.ato.flight import Flight

    fake_squadron = SimpleNamespace(
        name="VF-1",
        settings=SimpleNamespace(),
        untasked_aircraft=4,
        can_provide_pilots=lambda _n: True,
        available_pilots=[],
    )
    fake_departure = SimpleNamespace(
        name="Base",
        captured=True,
        can_operate=lambda _u: True,
        required_aircraft_start_type=None,
    )
    fake_coalition = SimpleNamespace(player=True)
    flight = object.__new__(Flight)
    state = {
        "squadron": fake_squadron,
        "roster": SimpleNamespace(members=[]),
    }
    flight.__setstate__(state)
    assert flight.ingress_standoff is None

    cloned_kwargs: dict[str, Any] = {}

    def _capture_flight(*args: Any, **kwargs: Any) -> Any:
        cloned_kwargs.update(kwargs)
        return SimpleNamespace(
            roster=SimpleNamespace(members=[]),
            flight_plan=SimpleNamespace(layout=None, tot_offset=None),
            _flight_plan_builder=SimpleNamespace(_flight_plan=None),
            return_pilots_and_aircraft=lambda: None,
            **kwargs,
        )

    src = cast(
        Any,
        SimpleNamespace(
            package=None,
            squadron=fake_squadron,
            coalition=fake_coalition,
            departure=fake_departure,
            unit_type=SimpleNamespace(display_name="F-16C"),
            cargo=None,
            custom_name=None,
            count=1,
            flight_type=FlightType.DEAD,
            start_type=None,
            divert=None,
            fuel=3000.0,
            use_same_loadout_for_all_members=True,
            use_same_livery_for_all_members=True,
            props={},
            roster=SimpleNamespace(
                members=[], iter_pilots=lambda: iter([]), player_count=0
            ),
            flight_plan=SimpleNamespace(layout=None, tot_offset=None),
            _flight_plan_builder=SimpleNamespace(_flight_plan=None),
            ingress_standoff=nautical_miles(90),
        ),
    )
    with patch("game.ato.flight.Flight", side_effect=_capture_flight):
        Flight.clone_flight(src)
    assert cloned_kwargs["ingress_standoff"] == nautical_miles(90)

    cloned_kwargs.clear()
    legacy_src = cast(
        Any,
        SimpleNamespace(
            package=None,
            squadron=fake_squadron,
            coalition=fake_coalition,
            departure=fake_departure,
            unit_type=SimpleNamespace(display_name="F-16C"),
            cargo=None,
            custom_name=None,
            count=1,
            flight_type=FlightType.DEAD,
            start_type=None,
            divert=None,
            fuel=3000.0,
            use_same_loadout_for_all_members=True,
            use_same_livery_for_all_members=True,
            props={},
            roster=SimpleNamespace(
                members=[], iter_pilots=lambda: iter([]), player_count=0
            ),
            flight_plan=SimpleNamespace(layout=None, tot_offset=None),
            _flight_plan_builder=SimpleNamespace(_flight_plan=None),
        ),
    )
    with patch("game.ato.flight.Flight", side_effect=_capture_flight):
        Flight.clone_flight(legacy_src)
    assert cloned_kwargs["ingress_standoff"] is None


def test_explicit_ingress_standoff_override_and_ip_solver_clamp() -> None:
    from game.data.weapons import WeaponType
    from game.flightplan.ipsolver import IpSolver
    from game.flightplan.standoff import (
        effective_ingress_doctrine,
        loadout_standoff_range,
        package_standoff_setting,
    )
    from game.utils import dcs_to_shapely_point

    def fake_w(name: str, clsid: str, wtype: WeaponType = WeaponType.UNKNOWN) -> Any:
        return SimpleNamespace(
            name=name, clsid=clsid, weapon_group=SimpleNamespace(type=wtype)
        )

    siaw = fake_w("AGM-88J HARM", "{POBIT_F16V_SIAW}", WeaponType.ARM)
    jassm = fake_w("AGM-158B", "{POBIT_F16V_AGM158}")
    sdb2 = fake_w("BRU-61/A with 4 x GBU-53/B SDB II", "{F16V_BRU61_4*GBU53}")
    jdam = fake_w("GBU-31(V)1/B - JDAM", "{GBU31}")

    assert loadout_standoff_range(
        cast(Any, SimpleNamespace(pylons={4: siaw})), FlightType.DEAD
    ) == nautical_miles(75)
    assert loadout_standoff_range(
        cast(Any, SimpleNamespace(pylons={4: jassm})), FlightType.STRIKE
    ) == nautical_miles(65)
    assert loadout_standoff_range(
        cast(Any, SimpleNamespace(pylons={4: sdb2})), FlightType.STRIKE
    ) == nautical_miles(35)
    assert (
        loadout_standoff_range(
            cast(Any, SimpleNamespace(pylons={4: jdam})), FlightType.STRIKE
        )
        is None
    )
    assert (
        loadout_standoff_range(
            cast(Any, SimpleNamespace(pylons={4: siaw})), FlightType.BARCAP
        )
        is None
    )
    assert (
        loadout_standoff_range(
            cast(Any, SimpleNamespace(pylons={4: siaw})),
            FlightType.STRIKE,
            is_helo=True,
        )
        is None
    )

    terrain = Caucasus()
    origin = Point(0, 0, terrain)
    far_target = Point(nautical_miles(180).meters, 0, terrain)
    mid_target = Point(nautical_miles(80).meters, 0, terrain)
    short_target = Point(nautical_miles(20).meters, 0, terrain)
    modern = next(d for d in ALL_DOCTRINES if d.name == "modern")

    def _flight(
        flight_type: FlightType,
        pylons: dict[int, Any],
        override: Any = None,
        *,
        is_helo: bool = False,
    ) -> Any:
        member = SimpleNamespace(loadout=SimpleNamespace(pylons=pylons))
        return SimpleNamespace(
            flight_type=flight_type,
            is_helo=is_helo,
            ingress_standoff=override,
            iter_members=lambda: iter([member]),
        )

    overriding_dead = _flight(FlightType.DEAD, {4: siaw}, nautical_miles(100))
    overriding_strike = _flight(FlightType.STRIKE, {3: jdam}, nautical_miles(80))
    plain_strike = _flight(FlightType.STRIKE, {3: jdam}, None)

    # Explicit override applies even when mixed with a short-range strike flight.
    mixed_override_pkg = cast(
        Any,
        SimpleNamespace(
            flights=[overriding_dead, plain_strike],
            target=SimpleNamespace(position=far_target, strike_targets=[]),
        ),
    )
    assert package_standoff_setting(mixed_override_pkg) == (nautical_miles(100), True)
    eff_far = effective_ingress_doctrine(mixed_override_pkg, origin, modern)
    assert round(eff_far.max_ingress_distance.nautical_miles) == 100
    assert round(eff_far.min_ingress_distance.nautical_miles) == 85

    # Multiple explicit overrides pick the tightest one.
    multi_override_pkg = cast(
        Any,
        SimpleNamespace(
            flights=[overriding_dead, overriding_strike],
            target=SimpleNamespace(position=far_target, strike_targets=[]),
        ),
    )
    assert package_standoff_setting(multi_override_pkg) == (nautical_miles(80), True)

    # Explicit 120 nm on an 80 nm leg clamps to 60 nm and succeeds in real IpSolver.
    huge_override_pkg = cast(
        Any,
        SimpleNamespace(
            flights=[_flight(FlightType.DEAD, {4: siaw}, nautical_miles(120))],
            target=SimpleNamespace(position=mid_target, strike_targets=[]),
        ),
    )
    eff_clamped = effective_ingress_doctrine(huge_override_pkg, origin, modern)
    assert round(eff_clamped.max_ingress_distance.nautical_miles) == 60
    assert round(eff_clamped.min_ingress_distance.nautical_miles) == 51
    ip_pt = IpSolver(
        dcs_to_shapely_point(origin),
        dcs_to_shapely_point(mid_target),
        eff_clamped,
        MultiPolygon([]),
    ).solve()
    ip_dist_nm = (
        ShapelyPoint(ip_pt.x, ip_pt.y).distance(dcs_to_shapely_point(mid_target))
        / nautical_miles(1).meters
    )
    assert 50.9 <= ip_dist_nm <= 60.1

    # Explicit 25 nm on a 180 nm leg allows dialing below doctrine max.
    tight_override_pkg = cast(
        Any,
        SimpleNamespace(
            flights=[_flight(FlightType.STRIKE, {3: jdam}, nautical_miles(25))],
            target=SimpleNamespace(position=far_target, strike_targets=[]),
        ),
    )
    eff_tight = effective_ingress_doctrine(tight_override_pkg, origin, modern)
    assert round(eff_tight.max_ingress_distance.nautical_miles) == 25
    assert round(eff_tight.min_ingress_distance.nautical_miles) == 20

    # Legs shorter than 25 nm fall back safely to doctrine.
    tiny_leg_pkg = cast(
        Any,
        SimpleNamespace(
            flights=[_flight(FlightType.DEAD, {4: siaw}, nautical_miles(90))],
            target=SimpleNamespace(position=short_target, strike_targets=[]),
        ),
    )
    assert effective_ingress_doctrine(tiny_leg_pkg, origin, modern) is modern

    # Dead/aborted/completed flights are ignored by package_standoff_setting.
    from game.ato.flightstate.completed import Completed

    dead_flight = _flight(FlightType.DEAD, {4: siaw}, nautical_miles(100))
    dead_flight.alive = False
    aborted_flight = _flight(FlightType.DEAD, {4: siaw}, nautical_miles(100))
    aborted_flight.state = SimpleNamespace(has_aborted=True)
    completed_flight = _flight(FlightType.DEAD, {4: siaw}, nautical_miles(100))
    completed_flight.state = object.__new__(Completed)
    inactive_pkg = cast(
        Any,
        SimpleNamespace(
            flights=[dead_flight, aborted_flight, completed_flight, plain_strike],
            target=SimpleNamespace(position=far_target, strike_targets=[]),
        ),
    )
    assert package_standoff_setting(inactive_pkg) == (None, False)


def test_sead_search_point_respects_explicit_ingress_standoff() -> None:
    from game.data.weapons import WeaponType

    terrain = Caucasus()
    target_pos = Point(nautical_miles(150).meters, 0, terrain)
    ingress_pos = Point(nautical_miles(50).meters, 0, terrain)
    siaw = SimpleNamespace(
        name="AGM-88J HARM",
        clsid="{POBIT_F16V_SIAW}",
        weapon_group=SimpleNamespace(type=WeaponType.ARM),
    )
    member = SimpleNamespace(loadout=SimpleNamespace(pylons={4: siaw}))
    flight = SimpleNamespace(
        flight_type=FlightType.SEAD,
        ingress_standoff=nautical_miles(100),
        package=SimpleNamespace(waypoints=SimpleNamespace(ingress=ingress_pos)),
        coalition=SimpleNamespace(
            doctrine=ALL_DOCTRINES[0],
            opponent=SimpleNamespace(threat_zone=None),
            nav_mesh=None,
            bullseye=None,
            game=SimpleNamespace(
                settings=SimpleNamespace(sead_threat_buffer_min_distance=10)
            ),
        ),
        is_helo=False,
        iter_members=lambda: iter([member]),
        any_member_has_weapon_of_type=lambda t: t is WeaponType.ARM,
    )
    builder = WaypointBuilder(cast(Any, flight))
    tgt = cast(
        Any,
        SimpleNamespace(
            position=target_pos,
            strike_targets=[SimpleNamespace(threat_range=nautical_miles(22))],
        ),
    )
    pt = builder._sead_search_point(tgt)
    dist_nm = pt.distance_to_point(target_pos) / nautical_miles(1).meters
    assert abs(dist_nm - 90.0) < 0.2


def test_sead_search_point_ai_vs_player_standoff() -> None:
    from game.data.weapons import WeaponType

    terrain = Caucasus()
    target_pos = Point(nautical_miles(120).meters, 0, terrain)
    ingress_pos = Point(nautical_miles(25).meters, 0, terrain)
    harm_c = SimpleNamespace(
        name="AGM-88C HARM",
        clsid="{B06DD79A-F21E-4EB9-BD9D-AB3844618C93}",
        weapon_group=SimpleNamespace(type=WeaponType.ARM),
    )
    siaw = SimpleNamespace(
        name="AGM-88J HARM",
        clsid="{POBIT_F16V_SIAW}",
        weapon_group=SimpleNamespace(type=WeaponType.ARM),
    )

    def _make_builder(weapon: Any, client_count: int) -> WaypointBuilder:
        member = SimpleNamespace(loadout=SimpleNamespace(pylons={3: weapon}))
        flight = SimpleNamespace(
            flight_type=FlightType.SEAD,
            client_count=client_count,
            package=SimpleNamespace(waypoints=SimpleNamespace(ingress=ingress_pos)),
            coalition=SimpleNamespace(
                doctrine=ALL_DOCTRINES[0],
                opponent=SimpleNamespace(threat_zone=None),
                nav_mesh=None,
                bullseye=None,
                game=SimpleNamespace(
                    settings=SimpleNamespace(sead_threat_buffer_min_distance=5)
                ),
            ),
            is_helo=False,
            iter_members=lambda: iter([member]),
            any_member_has_weapon_of_type=lambda t: t is WeaponType.ARM,
        )
        return WaypointBuilder(cast(Any, flight))

    tor_tgt = cast(
        Any,
        SimpleNamespace(
            position=target_pos,
            strike_targets=[SimpleNamespace(threat_range=nautical_miles(6.5))],
        ),
    )
    sa10_tgt = cast(
        Any,
        SimpleNamespace(
            position=target_pos,
            strike_targets=[SimpleNamespace(threat_range=nautical_miles(40))],
        ),
    )

    # AI-only SEAD with AGM-88C vs 6.5 nm Tor holds at max(6.5*1.15, 6.5+5, 10) = 11.5 nm.
    ai_tor_pt = _make_builder(harm_c, client_count=0)._sead_search_point(tor_tgt)
    ai_tor_nm = ai_tor_pt.distance_to_point(target_pos) / nautical_miles(1).meters
    assert 11.4 <= ai_tor_nm <= 11.6

    # AI-only SEAD with AGM-88C vs 40 nm SA-10 caps at arm_standoff * 0.95 = 42.75 nm.
    ai_sa10_pt = _make_builder(harm_c, client_count=0)._sead_search_point(sa10_tgt)
    ai_sa10_nm = ai_sa10_pt.distance_to_point(target_pos) / nautical_miles(1).meters
    assert 42.6 <= ai_sa10_nm <= 42.9

    # AI-only SEAD with AGM-88C vs 44 nm SAM (where 0.95*arm < max_threat < arm)
    # must never drop inside the SAM's 44 nm lethal WEZ.
    near_max_tgt = cast(
        Any,
        SimpleNamespace(
            position=target_pos,
            strike_targets=[SimpleNamespace(threat_range=nautical_miles(44))],
        ),
    )
    ai_near_max_pt = _make_builder(harm_c, client_count=0)._sead_search_point(
        near_max_tgt
    )
    ai_near_max_nm = (
        ai_near_max_pt.distance_to_point(target_pos) / nautical_miles(1).meters
    )
    assert ai_near_max_nm >= 44.0 - 0.1

    # Player SEAD with AGM-88J vs 6.5 nm Tor preserves full 75 * 0.85 = 63.75 nm standoff.
    player_tor_pt = _make_builder(siaw, client_count=1)._sead_search_point(tor_tgt)
    player_tor_nm = (
        player_tor_pt.distance_to_point(target_pos) / nautical_miles(1).meters
    )
    assert 63.6 <= player_tor_nm <= 63.9
