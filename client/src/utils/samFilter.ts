import { Tgo } from "../api/liberationApi";
import { metersToNm } from "./geo";

export type SamAltitudeFilter = "all" | "high" | "medium" | "low";
export type SamTier = "high" | "medium" | "low";

export const SAM_FILTER_OPTIONS: {
  id: SamAltitudeFilter;
  label: string;
  title: string;
}[] = [
  { id: "all", label: "All", title: "Show all SAM & radar rings" },
  { id: "high", label: "High", title: "High / LORAD & EWR (>= 35 nm fallback)" },
  { id: "medium", label: "Med", title: "Medium / MERAD (10–35 nm fallback)" },
  { id: "low", label: "Low", title: "Low / SHORAD, AAA & Point Defense (< 10 nm)" },
];

export function classifySamRing(
  tgo: Tgo,
  radiusMeters: number,
  isDetection = false
): SamTier {
  const radiusNm = metersToNm(radiusMeters);
  const taskName = (tgo.task?.[0] ?? "").toLowerCase();

  // Inner point-defense rings bundled inside a LORAD/MERAD TGO classify as low
  // so players can declutter or isolate them independently.
  if (
    !isDetection &&
    radiusNm < 10 &&
    tgo.threat_ranges.some((r) => metersToNm(r) >= 10)
  ) {
    return "low";
  }

  if (taskName === "lorad" || taskName === "earlywarningradar") {
    return "high";
  }
  if (taskName === "merad") {
    return "medium";
  }
  if (
    taskName === "shorad" ||
    taskName === "aaa" ||
    taskName === "pointdefense"
  ) {
    return "low";
  }

  // Naval / GroundForce / unknown task fallback by effective range in nm.
  const hasPositiveThreat = tgo.threat_ranges.some((r) => r > 0);
  const refNm =
    isDetection && hasPositiveThreat
      ? metersToNm(Math.max(...tgo.threat_ranges))
      : radiusNm;

  if (refNm >= 35) {
    return "high";
  }
  if (refNm >= 10) {
    return "medium";
  }
  return "low";
}

export function matchesSamFilter(
  tgo: Tgo,
  radiusMeters: number,
  filter: SamAltitudeFilter,
  isDetection = false
): boolean {
  if (!Number.isFinite(radiusMeters) || radiusMeters <= 0) {
    return false;
  }
  if (filter === "all") {
    return true;
  }
  return classifySamRing(tgo, radiusMeters, isDetection) === filter;
}

export function summarizeLiveUnits(units: string[] | null | undefined): string | null {
  if (!units || units.length === 0) {
    return null;
  }
  const counts = new Map<string, number>();
  for (const raw of units) {
    if (!raw || raw.includes("[DEAD]")) {
      continue;
    }
    const cleaned = raw.replace(/^\d+\s*\|\s*/, "").trim();
    if (!cleaned) {
      continue;
    }
    counts.set(cleaned, (counts.get(cleaned) ?? 0) + 1);
  }
  if (counts.size === 0) {
    return null;
  }
  const entries = Array.from(counts.entries());
  const top = entries.slice(0, 3).map(([name, count]) => `${count}× ${name}`);
  const remaining = entries.length - 3;
  return remaining > 0 ? `${top.join(", ")} (+${remaining} more)` : top.join(", ");
}

export function formatSamRingSummary(
  tgo: Tgo,
  radiusMeters: number,
  isDetection = false
): { header: string; unitsSummary: string | null } {
  const radiusNm = metersToNm(radiusMeters).toFixed(1);
  const taskLabel = tgo.task?.[0] || tgo.category || "Air Defense";
  const header = isDetection
    ? `${tgo.name} — ${taskLabel} Detection (${radiusNm} nm)`
    : `${tgo.name} — ${taskLabel} (${radiusNm} nm)`;
  return {
    header,
    unitsSummary: summarizeLiveUnits(tgo.units),
  };
}
