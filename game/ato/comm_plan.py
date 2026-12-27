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


def _format_airfield_line(label: str, cp: Optional[ControlPoint], game: Game) -> str:
    if cp is None:
        return f"  {label:<10} None"
    parts = [cp.name]
    atc = None
    tacan = None
    tacan_cs = None
    ils = None
    icls = None

    try:
        airport = getattr(cp, "airport", None)
        if airport is not None:
            from game.runways import RunwayData

            runway = next(RunwayData.for_pydcs_airport(game.theater, airport), None)
            if runway is not None:
                atc = runway.atc
                tacan = runway.tacan
                tacan_cs = runway.tacan_callsign
                ils = runway.ils
                icls = runway.icls
    except Exception:
        pass

    if atc is None:
        atc = getattr(cp, "frequency", None)
    if tacan is None:
        tacan = getattr(cp, "tacan", None)
        tacan_cs = getattr(cp, "tcn_name", None)
    if icls is None:
        icls = getattr(cp, "icls_channel", None)

    if atc is not None:
        parts.append(f"ATC {atc}")
    if tacan is not None:
        cs_suffix = f" ({tacan_cs})" if tacan_cs else ""
        parts.append(f"TCN {tacan}{cs_suffix}")
    if ils is not None:
        parts.append(f"ILS {ils}")
    if icls is not None:
        parts.append(f"ICLS {icls}")
    if len(parts) == 1 and getattr(cp, "is_fleet", False):
        parts.append("ATC/TCN/ICLS AUTO")
    return f"  {label:<10} " + " | ".join(parts)


def build_comm_plan_preview(flight: Flight, game: Game) -> str:
    """Build a read-only plain-text comm plan summary for a flight."""
    lines: list[str] = []

    cs = _fmt_callsign(flight)
    effective_presets = (
        flight.effective_radio_presets()
        if hasattr(flight, "effective_radio_presets")
        else {}
    )
    intra_freq = flight.frequency
    if intra_freq is None and (intra_list := effective_presets.get("intra_flight")):
        intra_freq = intra_list[0]
    intra = _fmt_freq(intra_freq)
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
    lines.append(_format_airfield_line("Departure:", flight.departure, game))
    if flight.arrival is not None and flight.arrival != flight.departure:
        lines.append(_format_airfield_line("Arrival:", flight.arrival, game))
    if flight.divert is not None:
        lines.append(_format_airfield_line("Divert:", flight.divert, game))

    coalition = flight.coalition
    awacs_flights: list[Flight] = []
    tanker_flights: list[Flight] = []
    for p in coalition.ato.packages:
        for f in p.flights:
            if f.flight_type is FlightType.AEWC:
                awacs_flights.append(f)
            elif f.flight_type in {FlightType.REFUELING, FlightType.RECOVERY}:
                tanker_flights.append(f)

    lines.append("AWACS:")
    if awacs_flights:
        for f in awacs_flights:
            lines.append(f"  {_fmt_callsign(f)} | Freq: {_fmt_freq(f.frequency)}")
    else:
        lines.append("  None tasked")

    lines.append("Tankers:")
    if tanker_flights:
        from game.ato.refueling import is_tanker_compatible, tanker_refuel_system

        tanker_flights.sort(
            key=lambda f: (
                0 if is_tanker_compatible(flight.unit_type, f.unit_type) else 1,
                1 if f.flight_type is FlightType.RECOVERY else 0,
            )
        )
        for f in tanker_flights:
            tcn = getattr(f, "tacan", None)
            tcn_txt = f" | TCN {tcn}" if tcn is not None else ""
            sys = tanker_refuel_system(f.unit_type)
            sys_tag = f" [{sys.value}]" if sys is not None else ""
            role_tag = " [Recovery]" if f.flight_type is FlightType.RECOVERY else ""
            compat_tag = (
                ""
                if is_tanker_compatible(flight.unit_type, f.unit_type)
                else " [Incompatible]"
            )
            lines.append(
                f"  {_fmt_callsign(f)} ({f.unit_type.display_name}){sys_tag}{role_tag}{compat_tag} | "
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
        from game.missiongenerator.flotgenerator import (
            JTACS_PER_FRONTLINE_OPTION,
            is_moose_autolase_enabled,
            jtacs_per_frontline,
        )

        plugins = getattr(game.settings, "plugins", {})
        fc3 = bool(plugins.get("ctld.fc3LaserCode"))
        moose_autolase_enabled = is_moose_autolase_enabled(plugins)
        n_requested = (
            1
            if (fc3 or not moose_autolase_enabled)
            else jtacs_per_frontline(plugins.get(JTACS_PER_FRONTLINE_OPTION))
        )
        freq_label = "UHF/VHF AUTO" if moose_autolase_enabled else "AUTO"
        for fl in conflicts:
            if fc3:
                fc3_code = getattr(
                    getattr(game, "laser_code_registry", None), "fc3_code", "1113"
                )
                code_txt = str(fc3_code)
            else:
                primary = getattr(fl, "laser_code", None)
                extras = list(getattr(fl, "extra_laser_codes", []))
                all_codes = [c for c in [primary, *extras] if c is not None][
                    :n_requested
                ]
                if all_codes:
                    code_txt = ", ".join(str(c) for c in all_codes)
                    remaining = n_requested - len(all_codes)
                    if remaining > 0:
                        code_txt += f" (+{remaining} AUTO)"
                else:
                    code_txt = "N/A"
            fl_label = getattr(
                fl, "name", f"Frontline {fl.blue_cp.name}/{fl.red_cp.name}"
            )
            lines.append(f"  {fl_label} | Laser: {code_txt} | Freq: {freq_label}")
    else:
        lines.append("  None")

    if effective_presets:
        from game.radio.channels import CommonRadioChannelAllocator
        from game.radio.presets import (
            aircraft_has_radio_panel,
            format_preset_channel_label,
            resolve_preset_radio_id,
        )

        if aircraft_has_radio_panel(flight.unit_type):
            allocator = getattr(flight.unit_type, "channel_allocator", None)
            intra_idx = (
                allocator.intra_flight_radio_index
                if isinstance(allocator, CommonRadioChannelAllocator)
                else None
            )
            inter_idx = (
                allocator.inter_flight_radio_index
                if isinstance(allocator, CommonRadioChannelAllocator)
                else None
            )
            preset_lines: list[str] = []
            for radio_key, freqs in effective_presets.items():
                if not freqs:
                    continue
                radio_id = resolve_preset_radio_id(
                    radio_key,
                    freqs,
                    flight.unit_type,
                    intra_radio_index=intra_idx,
                    inter_radio_index=inter_idx,
                )
                if radio_id is None:
                    continue
                for ch_idx, freq in enumerate(freqs, start=1):
                    label = format_preset_channel_label(
                        flight.unit_type, radio_id, ch_idx
                    )
                    preset_lines.append(f"  {label:<12} {freq}")
            if preset_lines:
                lines.append("Custom Radio Presets:")
                lines.extend(preset_lines)

    return "\n".join(lines)
