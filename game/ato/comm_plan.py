from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from game.ato.flighttype import FlightType

if TYPE_CHECKING:
    from game import Game
    from game.ato.flight import Flight
    from game.theater import ControlPoint


def _fmt_freq(freq: object) -> str:
    return "AUTO" if freq is None else str(freq)


def _fmt_callsign(flight: Flight) -> str:
    if flight.callsign is not None:
        return f"{flight.callsign.name} {flight.callsign.nr}"
    if flight.custom_name:
        return flight.custom_name
    return flight.unit_type.display_name


def _format_airfield_line(label: str, cp: Optional[ControlPoint]) -> str:
    if cp is None:
        return f"  {label:<10} None"
    parts = [cp.name]
    try:
        atc = getattr(cp, "atc", None)
        if atc is not None:
            parts.append(f"ATC {atc}")
    except Exception:
        pass
    try:
        tacan = getattr(cp, "tacan", None)
        if tacan is not None:
            parts.append(f"TCN {tacan}")
    except Exception:
        pass
    try:
        icls = getattr(cp, "icls_channel", None)
        if icls is not None:
            parts.append(f"ICLS {icls}")
    except Exception:
        pass
    return f"  {label:<10} " + " | ".join(parts)


def build_comm_plan_preview(flight: Flight, game: Game) -> str:
    """Build a read-only plain-text comm plan summary for a flight."""
    lines: list[str] = []

    cs = _fmt_callsign(flight)
    intra = _fmt_freq(flight.frequency)
    tacan = getattr(flight, "tacan", None)
    flight_line = f"  Flight     {cs} | Intra-Flight: {intra}"
    if tacan is not None:
        tcn_name = f" ({flight.tcn_name})" if getattr(flight, "tcn_name", None) else ""
        flight_line += f" | TCN {tacan}{tcn_name}"
    lines.append(flight_line)

    pkg = flight.package
    pkg_name = f" ({pkg.custom_name})" if pkg.custom_name else ""
    lines.append(
        f"  Package    {pkg.package_description}{pkg_name} | Freq: {_fmt_freq(pkg.frequency)}"
    )

    lines.append("Airfields:")
    lines.append(_format_airfield_line("Departure:", flight.departure))
    if flight.arrival is not None and flight.arrival != flight.departure:
        lines.append(_format_airfield_line("Arrival:", flight.arrival))
    if flight.divert is not None:
        lines.append(_format_airfield_line("Divert:", flight.divert))

    coalition = flight.coalition
    awacs_flights: list[Flight] = []
    tanker_flights: list[Flight] = []
    for p in coalition.ato.packages:
        for f in p.flights:
            if f.flight_type is FlightType.AEWC:
                awacs_flights.append(f)
            elif f.flight_type is FlightType.REFUELING:
                tanker_flights.append(f)

    lines.append("AWACS:")
    if awacs_flights:
        for f in awacs_flights:
            lines.append(f"  {_fmt_callsign(f)} | Freq: {_fmt_freq(f.frequency)}")
    else:
        lines.append("  None tasked")

    lines.append("Tankers:")
    if tanker_flights:
        for f in tanker_flights:
            tcn = getattr(f, "tacan", None)
            tcn_txt = f" | TCN {tcn}" if tcn is not None else ""
            lines.append(
                f"  {_fmt_callsign(f)} ({f.unit_type.display_name}) | "
                f"Freq: {_fmt_freq(f.frequency)}{tcn_txt}"
            )
    else:
        lines.append("  None tasked")

    lines.append("JTAC:")
    try:
        conflicts = list(game.theater.conflicts())
    except Exception:
        conflicts = []
    if coalition.faction.has_jtac and conflicts:
        for fl in conflicts:
            code = getattr(fl, "laser_code", None)
            code_txt = str(code) if code is not None else "N/A"
            lines.append(f"  {fl.name} | Laser: {code_txt} | Freq: AUTO")
    else:
        lines.append("  None")

    return "\n".join(lines)
