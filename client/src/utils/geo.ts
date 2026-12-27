import { Waypoint } from "../api/liberationApi";
import { LatLngLiteral } from "leaflet";

export const NM_TO_METERS = 1852;

const EARTH_RADIUS_M = 6371000.0;
const DEG_TO_RAD = Math.PI / 180;
const RAD_TO_DEG = 180 / Math.PI;

// WGS-84 ellipsoid constants (matching game/coords.py)
const WGS84_A = 6378137.0;
const WGS84_F = 1.0 / 298.257223563;
const WGS84_E2 = WGS84_F * (2.0 - WGS84_F);
const WGS84_EP2 = WGS84_E2 / (1.0 - WGS84_E2);
const UTM_K0 = 0.9996;

const LAT_BANDS = "CDEFGHJKLMNPQRSTUVWX";
const COL_SETS = ["ABCDEFGH", "JKLMNPQR", "STUVWXYZ"];
const ROW_ODD = "ABCDEFGHJKLMNPQRSTUV";
const ROW_EVEN = "FGHJKLMNPQRSTUVABCDE";

export function metersToNm(meters: number): number {
  return meters / NM_TO_METERS;
}

export function legDistanceNmAndBearing(
  from: LatLngLiteral,
  to: LatLngLiteral
): { distanceNm: number; bearingDeg: number | null } {
  const p1 = from.lat * DEG_TO_RAD;
  const p2 = to.lat * DEG_TO_RAD;
  const dp = (to.lat - from.lat) * DEG_TO_RAD;
  const dl = (to.lng - from.lng) * DEG_TO_RAD;

  const sinDp = Math.sin(dp / 2);
  const sinDl = Math.sin(dl / 2);
  const a = sinDp * sinDp + Math.cos(p1) * Math.cos(p2) * sinDl * sinDl;
  const distM = 2 * EARTH_RADIUS_M * Math.asin(Math.min(1, Math.sqrt(a)));
  const distanceNm = distM / NM_TO_METERS;

  if (distanceNm < 0.01) {
    return { distanceNm: 0, bearingDeg: null };
  }

  const y = Math.sin(dl) * Math.cos(p2);
  const x =
    Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl);
  const rawDeg = Math.atan2(y, x) * RAD_TO_DEG;
  const bearingDeg = ((Math.round(rawDeg) % 360) + 360) % 360;
  return { distanceNm, bearingDeg };
}

export function formatBearing(bearingDeg: number | null | undefined): string {
  if (bearingDeg == null || Number.isNaN(bearingDeg)) {
    return "—";
  }
  const normalized = ((Math.round(bearingDeg) % 360) + 360) % 360;
  return `${normalized.toString().padStart(3, "0")}°`;
}

export function formatLegLabel(
  distanceNm: number,
  bearingDeg: number | null | undefined
): string {
  if (bearingDeg == null || Number.isNaN(bearingDeg)) {
    return `${distanceNm.toFixed(1)} nm`;
  }
  return `${distanceNm.toFixed(1)} nm / ${formatBearing(bearingDeg)}`;
}

export function midpointLatLng(
  a: LatLngLiteral,
  b: LatLngLiteral
): LatLngLiteral {
  return {
    lat: (a.lat + b.lat) / 2,
    lng: (a.lng + b.lng) / 2,
  };
}

export function computeFlightTotalNm(
  waypoints: Waypoint[] | null | undefined
): number {
  if (!waypoints || waypoints.length < 2) {
    return 0;
  }
  let total = 0;
  let prev: Waypoint | null = null;
  for (const wp of waypoints) {
    if (!wp.include_in_path) {
      continue;
    }
    if (prev != null) {
      if (wp.leg_distance_nm != null && wp.leg_distance_nm >= 0.01) {
        total += wp.leg_distance_nm;
      } else {
        const { distanceNm } = legDistanceNmAndBearing(
          prev.position,
          wp.position
        );
        if (distanceNm >= 0.01) {
          total += distanceNm;
        }
      }
    }
    prev = wp;
  }
  return total;
}

export function formatDurationMinutes(
  minutes: number | null | undefined
): string {
  if (minutes == null || Number.isNaN(minutes) || minutes < 0) {
    return "—";
  }
  const rounded = Math.round(minutes);
  const h = Math.floor(rounded / 60);
  const m = rounded % 60;
  if (h <= 0) {
    return `${m}m`;
  }
  return `${h}h ${m.toString().padStart(2, "0")}m`;
}

function splitDdm(
  value: number,
  posHemi: string,
  negHemi: string,
  degWidth: number
): string {
  const hemi = value >= 0 ? posHemi : negHemi;
  const absVal = Math.abs(value);
  let deg = Math.floor(absVal);
  let minutes = (absVal - deg) * 60.0;
  if (Number(minutes.toFixed(3)) >= 60.0) {
    deg += 1;
    minutes = 0.0;
  }
  const degStr = deg.toString().padStart(degWidth, "0");
  const minStr = minutes.toFixed(3).padStart(6, "0");
  return `${hemi} ${degStr}° ${minStr}'`;
}

export function formatLatLonDdm(lat: number, lon: number): string {
  if (Number.isNaN(lat) || Number.isNaN(lon)) {
    return "N/A";
  }
  return `${splitDdm(lat, "N", "S", 2)}  ${splitDdm(lon, "E", "W", 3)}`;
}

function utmZone(lat: number, lon: number): number {
  const lonNorm = (((lon + 180.0) % 360.0) + 360.0) % 360.0 - 180.0;
  let zone = Math.floor((lonNorm + 180.0) / 6.0) + 1;
  zone = Math.max(1, Math.min(60, zone));
  // Norway exception
  if (lat >= 56.0 && lat < 64.0 && lonNorm >= 3.0 && lonNorm < 12.0) {
    return 32;
  }
  // Svalbard exceptions
  if (lat >= 72.0 && lat < 84.0) {
    if (lonNorm >= 0.0 && lonNorm < 9.0) return 31;
    if (lonNorm >= 9.0 && lonNorm < 21.0) return 33;
    if (lonNorm >= 21.0 && lonNorm < 33.0) return 35;
    if (lonNorm >= 33.0 && lonNorm < 42.0) return 37;
  }
  return zone;
}

function latBand(lat: number): string {
  let idx = Math.floor((lat + 80.0) / 8.0);
  idx = Math.max(0, Math.min(LAT_BANDS.length - 1, idx));
  return LAT_BANDS[idx];
}

export function latLonToMgrs(
  lat: number,
  lon: number,
  precision = 5
): string {
  if (Number.isNaN(lat) || Number.isNaN(lon)) {
    return "N/A";
  }
  if (lat < -80.0 || lat > 84.0) {
    return "N/A (Polar)";
  }

  const prec = Math.max(1, Math.min(5, Math.floor(precision)));
  const lonNorm = (((lon + 180.0) % 360.0) + 360.0) % 360.0 - 180.0;
  const zone = utmZone(lat, lonNorm);
  const band = latBand(lat);

  const latRad = lat * DEG_TO_RAD;
  const lonRad = lonNorm * DEG_TO_RAD;
  const lon0Rad = ((zone - 1) * 6 - 180 + 3) * DEG_TO_RAD;

  const sinLat = Math.sin(latRad);
  const cosLat = Math.cos(latRad);
  const tanLat = Math.tan(latRad);

  const n = WGS84_A / Math.sqrt(1.0 - WGS84_E2 * sinLat * sinLat);
  const t = tanLat * tanLat;
  const c = WGS84_EP2 * cosLat * cosLat;
  const aVal = cosLat * (lonRad - lon0Rad);

  const e2 = WGS84_E2;
  const e4 = e2 * e2;
  const e6 = e4 * e2;
  const m =
    WGS84_A *
    ((1.0 - e2 / 4.0 - (3.0 * e4) / 64.0 - (5.0 * e6) / 256.0) * latRad -
      ((3.0 * e2) / 8.0 + (3.0 * e4) / 32.0 + (45.0 * e6) / 1024.0) *
        Math.sin(2.0 * latRad) +
      ((15.0 * e4) / 256.0 + (45.0 * e6) / 1024.0) * Math.sin(4.0 * latRad) -
      ((35.0 * e6) / 3072.0) * Math.sin(6.0 * latRad));

  const easting =
    UTM_K0 *
      n *
      (aVal +
        ((1.0 - t + c) * Math.pow(aVal, 3)) / 6.0 +
        ((5.0 - 18.0 * t + t * t + 72.0 * c - 58.0 * WGS84_EP2) *
          Math.pow(aVal, 5)) /
          120.0) +
    500000.0;

  let northing =
    UTM_K0 *
    (m +
      n *
        tanLat *
        ((aVal * aVal) / 2.0 +
          ((5.0 - t + 9.0 * c + 4.0 * c * c) * Math.pow(aVal, 4)) / 24.0 +
          ((61.0 - 58.0 * t + t * t + 600.0 * c - 330.0 * WGS84_EP2) *
            Math.pow(aVal, 6)) /
            720.0));
  if (lat < 0.0) {
    northing += 10000000.0;
  }

  const setIdx = (zone - 1) % 3;
  const colNum = Math.max(0, Math.min(7, Math.floor(easting / 100000.0) - 1));
  const colLetter = COL_SETS[setIdx][colNum];

  const rowLetters = zone % 2 === 1 ? ROW_ODD : ROW_EVEN;
  const rowNum = Math.floor(northing / 100000.0) % 20;
  const rowLetter = rowLetters[rowNum];

  const scale = Math.pow(10, 5 - prec);
  const eRem = Math.floor((easting % 100000.0) / scale)
    .toString()
    .padStart(prec, "0");
  const nRem = Math.floor((northing % 100000.0) / scale)
    .toString()
    .padStart(prec, "0");

  return `${zone.toString().padStart(2, "0")}${band} ${colLetter}${rowLetter} ${eRem} ${nRem}`;
}

export async function copyTextToClipboard(text: string): Promise<boolean> {
  try {
    if (
      typeof navigator !== "undefined" &&
      navigator.clipboard &&
      typeof navigator.clipboard.writeText === "function"
    ) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch {
    // Fall through to execCommand fallback (e.g. file:// in QWebEngineView).
  }

  try {
    if (typeof document === "undefined") {
      return false;
    }
    const textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.setAttribute("readonly", "");
    textarea.style.position = "fixed";
    textarea.style.left = "-9999px";
    textarea.style.top = "-9999px";
    document.body.appendChild(textarea);
    textarea.focus();
    textarea.select();
    const ok = document.execCommand("copy");
    document.body.removeChild(textarea);
    return ok;
  } catch {
    return false;
  }
}

export function pointToSegmentDistancePx(
  p: { x: number; y: number },
  a: { x: number; y: number },
  b: { x: number; y: number }
): number {
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const lenSq = dx * dx + dy * dy;
  if (lenSq === 0) {
    return Math.hypot(p.x - a.x, p.y - a.y);
  }
  const t = Math.max(0, Math.min(1, ((p.x - a.x) * dx + (p.y - a.y) * dy) / lenSq));
  const projX = a.x + t * dx;
  const projY = a.y + t * dy;
  return Math.hypot(p.x - projX, p.y - projY);
}
