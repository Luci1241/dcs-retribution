import L from "leaflet";
import { createContext, useContext, useMemo } from "react";
import { useMap } from "react-leaflet";

export const DEBUG_CANVAS_PANE = "debugCanvasPane";

const DebugCanvasContext = createContext<L.Canvas | undefined>(undefined);

export function useDebugCanvasRenderer(): L.Canvas | undefined {
  return useContext(DebugCanvasContext);
}

/**
 * Provides a shared Canvas renderer on a dedicated non-interactive pane below
 * Leaflet's overlayPane (z-index 400) so heavy debug polygons never occlude
 * interactive SVG overlays (SAM hover hit-rings, flight plans, waypoints).
 */
export function DebugCanvasProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  const map = useMap();
  const renderer = useMemo(() => {
    let pane = map.getPane(DEBUG_CANVAS_PANE);
    if (!pane) {
      pane = map.createPane(DEBUG_CANVAS_PANE);
      pane.style.zIndex = "350";
      pane.style.pointerEvents = "none";
    }
    return L.canvas({ pane: DEBUG_CANVAS_PANE });
  }, [map]);

  return (
    <DebugCanvasContext.Provider value={renderer}>
      {children}
    </DebugCanvasContext.Provider>
  );
}
