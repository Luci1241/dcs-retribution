import { SamAltitudeFilter } from "./samFilter";

export type BasemapId = "ImageryClarity" | "ImageryFirefly" | "Topographic";

export interface LayerVisibility {
  controlPoints: boolean;
  aircraft: boolean;
  activeCombat: boolean;
  tgoAirDefenses: boolean;
  tgoLorad: boolean;
  tgoMerad: boolean;
  tgoShorad: boolean;
  tgoAaa: boolean;
  tgoFactories: boolean;
  tgoShips: boolean;
  tgoOther: boolean;
  supplyRoutes: boolean;
  frontLines: boolean;
  enemySamThreat: boolean;
  enemySamDetection: boolean;
  enemyIads: boolean;
  alliedSamThreat: boolean;
  alliedSamDetection: boolean;
  alliedIads: boolean;
  highlightEmitters: boolean;
  selectedFlightPlan: boolean;
  allBlueFlightPlans: boolean;
  allRedFlightPlans: boolean;
}

export type LayerKey = keyof LayerVisibility;

export const BASEMAP_OPTIONS: { id: BasemapId; label: string }[] = [
  { id: "ImageryClarity", label: "Imagery Clarity" },
  { id: "ImageryFirefly", label: "Imagery Firefly" },
  { id: "Topographic", label: "Topographic" },
];

export const DEFAULT_LAYER_VISIBILITY: LayerVisibility = {
  controlPoints: true,
  aircraft: true,
  activeCombat: true,
  tgoAirDefenses: true,
  tgoLorad: false,
  tgoMerad: false,
  tgoShorad: false,
  tgoAaa: false,
  tgoFactories: true,
  tgoShips: true,
  tgoOther: true,
  supplyRoutes: true,
  frontLines: true,
  enemySamThreat: true,
  enemySamDetection: false,
  enemyIads: false,
  alliedSamThreat: false,
  alliedSamDetection: false,
  alliedIads: false,
  highlightEmitters: true,
  selectedFlightPlan: false,
  allBlueFlightPlans: true,
  allRedFlightPlans: false,
};

export type LayerPresetId = "strike" | "sead_iads" | "clean_briefing";

export interface LayerPreset {
  id: LayerPresetId;
  label: string;
  description: string;
  layers: LayerVisibility;
  samFilter: SamAltitudeFilter;
}

export const LAYER_PRESETS: LayerPreset[] = [
  {
    id: "strike",
    label: "Strike",
    description: "Blue routes, targets, frontlines, and enemy SAM threat rings",
    samFilter: "all",
    layers: {
      controlPoints: true,
      aircraft: true,
      activeCombat: true,
      tgoAirDefenses: true,
      tgoLorad: false,
      tgoMerad: false,
      tgoShorad: false,
      tgoAaa: false,
      tgoFactories: true,
      tgoShips: true,
      tgoOther: true,
      supplyRoutes: false,
      frontLines: true,
      enemySamThreat: true,
      enemySamDetection: false,
      enemyIads: false,
      alliedSamThreat: false,
      alliedSamDetection: false,
      alliedIads: false,
      highlightEmitters: true,
      selectedFlightPlan: false,
      allBlueFlightPlans: true,
      allRedFlightPlans: false,
    },
  },
  {
    id: "sead_iads",
    label: "SEAD/IADS",
    description: "SAM threat/detection rings, IADS webs, and emitter/C2 sites",
    samFilter: "all",
    layers: {
      controlPoints: true,
      aircraft: true,
      activeCombat: true,
      tgoAirDefenses: true,
      tgoLorad: false,
      tgoMerad: false,
      tgoShorad: false,
      tgoAaa: false,
      tgoFactories: false,
      tgoShips: true,
      tgoOther: true,
      supplyRoutes: false,
      frontLines: false,
      enemySamThreat: true,
      enemySamDetection: true,
      enemyIads: true,
      alliedSamThreat: true,
      alliedSamDetection: false,
      alliedIads: true,
      highlightEmitters: true,
      selectedFlightPlan: false,
      allBlueFlightPlans: true,
      allRedFlightPlans: false,
    },
  },
  {
    id: "clean_briefing",
    label: "Clean Briefing",
    description: "Selected flight route, bases, and frontlines only",
    samFilter: "all",
    layers: {
      controlPoints: true,
      aircraft: false,
      activeCombat: false,
      tgoAirDefenses: false,
      tgoLorad: false,
      tgoMerad: false,
      tgoShorad: false,
      tgoAaa: false,
      tgoFactories: false,
      tgoShips: false,
      tgoOther: false,
      supplyRoutes: false,
      frontLines: true,
      enemySamThreat: false,
      enemySamDetection: false,
      enemyIads: false,
      alliedSamThreat: false,
      alliedSamDetection: false,
      alliedIads: false,
      highlightEmitters: true,
      selectedFlightPlan: true,
      allBlueFlightPlans: false,
      allRedFlightPlans: false,
    },
  },
];

export interface LayerGroupItem {
  key: LayerKey;
  label: string;
}

export interface LayerGroupDef {
  id: string;
  label: string;
  defaultOpen: boolean;
  items: LayerGroupItem[];
}

export const LAYER_GROUPS: LayerGroupDef[] = [
  {
    id: "air_routes",
    label: "Air & Routes",
    defaultOpen: true,
    items: [
      { key: "selectedFlightPlan", label: "Selected flight plan" },
      { key: "allBlueFlightPlans", label: "All blue flight plans" },
      { key: "allRedFlightPlans", label: "All red flight plans" },
      { key: "aircraft", label: "Aircraft" },
      { key: "activeCombat", label: "Active combat" },
    ],
  },
  {
    id: "air_defenses_iads",
    label: "Air Defenses & IADS",
    defaultOpen: true,
    items: [
      { key: "enemySamThreat", label: "Enemy SAM threat range" },
      { key: "enemySamDetection", label: "Enemy SAM detection range" },
      { key: "enemyIads", label: "Enemy IADS Network" },
      { key: "alliedSamThreat", label: "Allied SAM threat range" },
      { key: "alliedSamDetection", label: "Allied SAM detection range" },
      { key: "alliedIads", label: "Allied IADS Network" },
      { key: "highlightEmitters", label: "Highlight radar emitter on hover" },
      { key: "tgoAirDefenses", label: "Air defenses" },
      { key: "tgoLorad", label: "LORAD" },
      { key: "tgoMerad", label: "MERAD" },
      { key: "tgoShorad", label: "SHORAD" },
      { key: "tgoAaa", label: "AAA" },
    ],
  },
  {
    id: "ground_frontlines",
    label: "Ground & Frontlines",
    defaultOpen: true,
    items: [
      { key: "controlPoints", label: "Control points" },
      { key: "frontLines", label: "Front lines" },
      { key: "supplyRoutes", label: "Supply routes" },
      { key: "tgoFactories", label: "Factories" },
      { key: "tgoShips", label: "Ships" },
      { key: "tgoOther", label: "Other ground objects" },
    ],
  },
];

export function detectActivePreset(
  layers: LayerVisibility,
  samFilter: SamAltitudeFilter
): LayerPresetId | null {
  for (const preset of LAYER_PRESETS) {
    if (preset.samFilter !== samFilter) {
      continue;
    }
    const keys = Object.keys(preset.layers) as LayerKey[];
    if (keys.every((k) => layers[k] === preset.layers[k])) {
      return preset.id;
    }
  }
  return null;
}
