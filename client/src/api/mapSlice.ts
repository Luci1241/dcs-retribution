import { RootState } from "../app/store";
import { HoveredIadsConnection } from "../utils/iads";
import { SamAltitudeFilter } from "../utils/samFilter";
import { gameLoaded, gameUnloaded } from "./actions";
import { PayloadAction, createSlice } from "@reduxjs/toolkit";
import { LatLngLiteral } from "leaflet";

// Where a hover originated: the emitter's icon, or one of its range rings. The
// highlight is symmetric (hovering either lights up the other), but hovering a
// ring also marks its emitter with a blob so you can find it; hovering the
// emitter does not blob the icon you're already pointing at.
export type EmitterHoverSource = "emitter" | "ring";

export type MapContextMenuTarget =
  | {
      kind: "tgo";
      id: string;
      name: string;
      subtitle?: string;
      position: LatLngLiteral;
      canCancelTravel?: boolean;
    }
  | {
      kind: "control-point";
      id: string;
      name: string;
      subtitle?: string;
      position: LatLngLiteral;
      canCancelTravel?: boolean;
    }
  | {
      kind: "flight";
      id: string;
      name: string;
      subtitle?: string;
      position: LatLngLiteral;
    };

export interface MapContextMenuState {
  screenX: number;
  screenY: number;
  target: MapContextMenuTarget;
}

interface MapState {
  center: LatLngLiteral;
  // Id of the TGO whose air-defense ring (or icon) is currently hovered, so its
  // icon can be raised above overlapping ones while highlighted.
  hoveredEmitterId: string | null;
  // What was hovered to set hoveredEmitterId (icon vs. ring).
  hoveredEmitterSource: EmitterHoverSource | null;
  // Whether the hover highlight (ring <-> emitter) is enabled. Toggled from
  // the map's layer control.
  highlightEmitters: boolean;
  // Altitude-class / threat-tier filter for SAM threat & detection rings.
  samAltitudeFilter: SamAltitudeFilter;
  // Currently hovered IADS connection (for connected-node highlighting).
  hoveredIadsConnection: HoveredIadsConnection | null;
  // Active right-click context menu on a map entity, if any.
  contextMenu: MapContextMenuState | null;
}

const initialState: MapState = {
  center: { lat: 0, lng: 0 },
  hoveredEmitterId: null,
  hoveredEmitterSource: null,
  highlightEmitters: true,
  samAltitudeFilter: "all",
  hoveredIadsConnection: null,
  contextMenu: null,
};

const mapSlice = createSlice({
  name: "map",
  initialState: initialState,
  reducers: {
    setHoveredEmitter(
      state,
      action: PayloadAction<
        { id: string; source: EmitterHoverSource } | null
      >
    ) {
      state.hoveredEmitterId = action.payload?.id ?? null;
      state.hoveredEmitterSource = action.payload?.source ?? null;
    },
    setHighlightEmitters(state, action: PayloadAction<boolean>) {
      state.highlightEmitters = action.payload;
    },
    setSamAltitudeFilter(state, action: PayloadAction<SamAltitudeFilter>) {
      state.samAltitudeFilter = action.payload;
    },
    setHoveredIadsConnection(
      state,
      action: PayloadAction<HoveredIadsConnection | null>
    ) {
      state.hoveredIadsConnection = action.payload;
    },
    openContextMenu(state, action: PayloadAction<MapContextMenuState>) {
      state.contextMenu = action.payload;
    },
    closeContextMenu(state) {
      state.contextMenu = null;
    },
  },
  extraReducers: (builder) => {
    builder.addCase(gameLoaded, (state, action) => {
      if (action.payload.map_center != null) {
        state.center = action.payload.map_center;
      }
    });
    builder.addCase(gameUnloaded, (state) => {
      state.center = { lat: 0, lng: 0 };
      state.hoveredEmitterId = null;
      state.hoveredEmitterSource = null;
      state.hoveredIadsConnection = null;
      state.contextMenu = null;
      state.samAltitudeFilter = "all";
    });
  },
});

export const {
  setHoveredEmitter,
  setHighlightEmitters,
  setSamAltitudeFilter,
  setHoveredIadsConnection,
  openContextMenu,
  closeContextMenu,
} = mapSlice.actions;

export const selectMapCenter = (state: RootState) => state.map.center;
export const selectHoveredEmitter = (state: RootState) =>
  state.map.hoveredEmitterId;
export const selectHoveredEmitterSource = (state: RootState) =>
  state.map.hoveredEmitterSource;
export const selectHighlightEmitters = (state: RootState) =>
  state.map.highlightEmitters;
export const selectSamAltitudeFilter = (state: RootState) =>
  state.map.samAltitudeFilter;
export const selectHoveredIadsConnection = (state: RootState) =>
  state.map.hoveredIadsConnection;
export const selectContextMenu = (state: RootState) => state.map.contextMenu;

export default mapSlice.reducer;
