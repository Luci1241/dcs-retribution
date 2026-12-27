import { selectSelectedFlight } from "../../api/flightsSlice";
import { useAppSelector } from "../../app/hooks";
import {
  computeFlightTotalNm,
  formatDurationMinutes,
} from "../../utils/geo";
import L from "leaflet";
import { useEffect, useRef } from "react";

export default function RouteHudBadge() {
  const flight = useAppSelector(selectSelectedFlight);
  const badgeRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = badgeRef.current;
    if (!el || !flight) {
      return;
    }
    L.DomEvent.disableClickPropagation(el);
    L.DomEvent.disableScrollPropagation(el);
  }, [flight]);

  if (!flight) {
    return null;
  }

  const totalNm = computeFlightTotalNm(flight.waypoints);
  const callsign = flight.callsign || flight.aircraft || "Selected Flight";
  const taskLabel = flight.task || "FLIGHT";
  const durationText = formatDurationMinutes(flight.duration_minutes);
  const totText = flight.tot || "—";

  return (
    <div
      ref={badgeRef}
      className={`tactical-route-hud ${flight.blue ? "is-blue" : "is-red"}`}
      onContextMenu={(e) => {
        e.preventDefault();
        e.stopPropagation();
      }}
    >
      <div className="tactical-route-hud-header">
        <span className="tactical-route-hud-callsign">{callsign}</span>
        <span className="tactical-route-hud-task">{taskLabel}</span>
      </div>
      <div className="tactical-route-hud-metrics">
        <div className="tactical-route-hud-metric">
          <span className="tactical-route-hud-label">Total</span>
          <span className="tactical-route-hud-value">
            {totalNm > 0 ? `${totalNm.toFixed(1)} nm` : "—"}
          </span>
        </div>
        <div className="tactical-route-hud-metric">
          <span className="tactical-route-hud-label">Est. Time</span>
          <span className="tactical-route-hud-value">{durationText}</span>
        </div>
        <div className="tactical-route-hud-metric">
          <span className="tactical-route-hud-label">TOT</span>
          <span className="tactical-route-hud-value">{totText}</span>
        </div>
      </div>
    </div>
  );
}
