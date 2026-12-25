import backend from "../../api/backend";
import { NavMesh } from "../../api/liberationApi";
import { selectNavMeshes, setNavMesh } from "../../api/navMeshSlice";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import {
  DEBUG_CANVAS_PANE,
  useDebugCanvasRenderer,
} from "../liberationmap/DebugCanvasPane";
import { useEffect } from "react";
import { LayerGroup, Polygon } from "react-leaflet";

interface NavMeshLayerProps {
  blue: boolean;
}

export default function NavMeshLayer(props: NavMeshLayerProps) {
  const dispatch = useAppDispatch();
  const renderer = useDebugCanvasRenderer();
  const meshes = useAppSelector(selectNavMeshes);
  const hasGame = useAppSelector(
    (state) => Object.keys(state.controlPoints.controlPoints).length > 0
  );
  const loaded = props.blue ? meshes.blueLoaded : meshes.redLoaded;
  const mesh = props.blue ? meshes.blue : meshes.red;

  useEffect(() => {
    if (!hasGame || loaded || mesh.length > 0) {
      return;
    }
    backend
      .get("/navmesh/", {
        params: { for_player: props.blue ? "Blue" : "Red" },
      })
      .then((res) => {
        if (res.data) {
          dispatch(
            setNavMesh({
              blue: props.blue,
              polys: (res.data as NavMesh).polys,
            })
          );
        }
      })
      .catch(() => {});
  }, [dispatch, hasGame, loaded, mesh.length, props.blue]);

  return (
    <LayerGroup>
      {mesh.map((zone, idx) => {
        return (
          <Polygon
            key={idx}
            positions={zone.poly}
            color="#000000"
            weight={1}
            fill
            fillColor={zone.threatened ? "#ff0000" : "#00ff00"}
            fillOpacity={0.1}
            noClip
            interactive={false}
            pane={DEBUG_CANVAS_PANE}
            renderer={renderer}
          />
        );
      })}
    </LayerGroup>
  );
}
