import { selectIadsNetwork } from "../../api/iadsNetworkSlice";
import {
  selectHighlightEmitters,
  selectHoveredEmitter,
  selectHoveredIadsConnection,
} from "../../api/mapSlice";
import { selectTgos } from "../../api/tgosSlice";
import { useAppSelector } from "../../app/hooks";
import { getConnectedIadsNodeIds } from "../../utils/iads";
import IadsConnection from "../iadsnetwork/IadsNetwork";
import { useMemo } from "react";
import { CircleMarker, LayerGroup } from "react-leaflet";

interface IadsNetworkLayerProps {
  blue: boolean;
}

export const IadsNetworkLayer = (props: IadsNetworkLayerProps) => {
  const allConnections = useAppSelector(selectIadsNetwork).connections;
  const tgosById = useAppSelector(selectTgos).tgos;
  const highlightEnabled = useAppSelector(selectHighlightEmitters);
  const hoveredEmitterId = useAppSelector(selectHoveredEmitter);
  const hoveredIadsConnection = useAppSelector(selectHoveredIadsConnection);

  const iadsConnectionsForSide = useMemo(
    () =>
      Object.values(allConnections).filter(
        (connection) => connection.blue === props.blue
      ),
    [allConnections, props.blue]
  );

  const { connectionIds, nodeIds } = useMemo(() => {
    if (!highlightEnabled) {
      return {
        connectionIds: new Set<string>(),
        nodeIds: new Set<string>(),
      };
    }
    return getConnectedIadsNodeIds(
      hoveredEmitterId,
      hoveredIadsConnection,
      iadsConnectionsForSide
    );
  }, [
    highlightEnabled,
    hoveredEmitterId,
    hoveredIadsConnection,
    iadsConnectionsForSide,
  ]);

  const highlightedNodes = useMemo(() => {
    if (!highlightEnabled || nodeIds.size === 0) {
      return [];
    }
    return Array.from(nodeIds)
      .map((id) => tgosById[id])
      .filter((tgo): tgo is NonNullable<typeof tgo> => tgo != null);
  }, [highlightEnabled, nodeIds, tgosById]);

  return (
    <LayerGroup>
      {iadsConnectionsForSide.map((connection) => {
        return (
          <IadsConnection
            key={connection.id}
            iads_connection={connection}
            tgosById={tgosById}
            isHighlighted={connectionIds.has(connection.id)}
          />
        );
      })}
      {highlightedNodes.map((tgo) => (
        <CircleMarker
          key={`iads-node-${tgo.id}`}
          center={tgo.position}
          radius={18}
          pathOptions={{
            color: "#38bdf8",
            fill: false,
            weight: 3,
          }}
          interactive={false}
          pane="tooltipPane"
        />
      ))}
    </LayerGroup>
  );
};

export default IadsNetworkLayer;
