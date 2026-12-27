import { ControlPoint } from "../../api/_liberationApi";
import { openContextMenu } from "../../api/mapSlice";
import { useAppDispatch } from "../../app/hooks";
import { makeLocationMarkerEventHandlers } from "./EventHandlers";
import { iconForControlPoint } from "./Icons";
import LocationTooltipText from "./LocationTooltipText";
import { memo } from "react";
import { Marker, Tooltip } from "react-leaflet";

interface StaticControlPointProps {
  controlPoint: ControlPoint;
}

export const StaticControlPoint = memo((props: StaticControlPointProps) => {
  const dispatch = useAppDispatch();
  const cp = props.controlPoint;
  return (
    <Marker
      position={cp.position}
      icon={iconForControlPoint(cp)}
      // We might draw other markers on top of the CP. The tooltips from the
      // other markers are helpful so we want to keep them, but make sure the CP
      // is always the clickable thing.
      zIndexOffset={1000}
      eventHandlers={makeLocationMarkerEventHandlers(cp, (e) =>
        dispatch(
          openContextMenu({
            screenX: e.containerPoint.x,
            screenY: e.containerPoint.y,
            target: {
              kind: "control-point",
              id: cp.id,
              name: cp.name,
              subtitle: cp.blue ? "Allied Base" : "Enemy Base",
              position: cp.position,
              canCancelTravel: false,
            },
          })
        )
      )}
    >
      <Tooltip>
        <LocationTooltipText name={cp.name} />
      </Tooltip>
    </Marker>
  );
});
