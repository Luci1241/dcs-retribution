import { RootState } from "../app/store";
import { gameLoaded, gameUnloaded } from "./actions";
import { NavMesh, NavMeshPoly } from "./liberationApi";
import { createSlice, PayloadAction } from "@reduxjs/toolkit";

interface NavMeshState {
  blue: NavMeshPoly[];
  red: NavMeshPoly[];
  blueLoaded?: boolean;
  redLoaded?: boolean;
}

const initialState: NavMeshState = {
  blue: [],
  red: [],
  blueLoaded: false,
  redLoaded: false,
};

export interface INavMeshUpdate {
  blue: boolean;
  mesh: NavMesh;
}

const navMeshSlice = createSlice({
  name: "navmesh",
  initialState: initialState,
  reducers: {
    setNavMesh: (
      state,
      action: PayloadAction<{ blue: boolean; polys: NavMeshPoly[] }>
    ) => {
      if (action.payload.blue) {
        state.blue = action.payload.polys;
        state.blueLoaded = true;
      } else {
        state.red = action.payload.polys;
        state.redLoaded = true;
      }
    },
    updated: (state, action: PayloadAction<INavMeshUpdate[]>) => {
      for (const [blue, navmesh] of Object.entries(action.payload)) {
        const data = {blue: (blue === "true"), mesh: navmesh} as unknown as INavMeshUpdate
        const polys = data.mesh.polys;
        if (data.blue) {
          state.blue = polys;
          state.blueLoaded = polys.length > 0;
        } else {
          state.red = polys;
          state.redLoaded = polys.length > 0;
        }
      }
    },
  },
  extraReducers: (builder) => {
    builder.addCase(gameLoaded, (state, action) => {
      state.blue = action.payload.navmeshes.blue.polys;
      state.red = action.payload.navmeshes.red.polys;
      state.blueLoaded = state.blue.length > 0;
      state.redLoaded = state.red.length > 0;
    });
    builder.addCase(gameUnloaded, (state) => {
      state.blue = [];
      state.red = [];
      state.blueLoaded = false;
      state.redLoaded = false;
    });
  },
});

export const { updated: navMeshUpdated, setNavMesh } = navMeshSlice.actions;

export const selectNavMeshes = (state: RootState) => state.navmeshes;

export default navMeshSlice.reducer;
