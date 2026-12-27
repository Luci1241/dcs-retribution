import { IadsConnection as IadsConnectionModel, Tgo } from "../../api/liberationApi";
import { setHoveredIadsConnection } from "../../api/mapSlice";
import { useAppDispatch } from "../../app/hooks";
import { describeIadsConnection } from "../../utils/iads";
import { Polyline as LPolyline } from "leaflet";
import { memo, useEffect, useMemo, useRef } from "react";
import { Polyline, Tooltip } from "react-leaflet";

const HIGHLIGHT_COLOR = "#ffff00";

interface IadsConnectionProps {
  iads_connection: IadsConnectionModel;
  tgosById: Record<string, Tgo | undefined>;
  isHighlighted: boolean;
}

function IadsConnection(props: IadsConnectionProps) {
  const dispatch = useAppDispatch();
  const conn = props.iads_connection;
  const baseColor = conn.is_power ? "#FFD580" : "#87CEEB";
  const baseOpacity = conn.active ? 0.9 : 0.45;
  const dashArray = conn.active ? undefined : "10 8";
  const visibleRef = useRef<LPolyline | null>(null);

  useEffect(() => {
    if (props.isHighlighted) {
      visibleRef.current?.bringToFront();
    }
  }, [props.isHighlighted]);

  const info = useMemo(
    () => describeIadsConnection(conn, props.tgosById),
    [conn, props.tgosById]
  );

  const hoverHandlers = useMemo(
    () => ({
      mouseover: () =>
        dispatch(
          setHoveredIadsConnection({
            id: conn.id,
            node: conn.node,
            connected: conn.connected,
          })
        ),
      mouseout: () => dispatch(setHoveredIadsConnection(null)),
    }),
    [conn.connected, conn.id, conn.node, dispatch]
  );

  return (
    <>
      <Polyline
        positions={conn.points}
        pathOptions={{
          color: props.isHighlighted ? HIGHLIGHT_COLOR : baseColor,
          weight: props.isHighlighted ? 3 : 1.5,
          opacity: props.isHighlighted ? 1.0 : baseOpacity,
          dashArray,
        }}
        interactive={false}
        ref={(ref) => {
          visibleRef.current = ref;
        }}
      />
      <Polyline
        positions={conn.points}
        pathOptions={{
          color: baseColor,
          opacity: 0,
          weight: 12,
        }}
        className="air-defense-ring-hit"
        eventHandlers={hoverHandlers}
      >
        <Tooltip
          sticky
          direction="top"
          offset={[0, -8]}
          className="tactical-tooltip iads-link-tooltip"
          interactive={false}
        >
          <div className="tactical-tooltip-title">{info.linkType}</div>
          <div className="tactical-tooltip-detail">{info.endpoints}</div>
          <div
            className={`tactical-tooltip-status ${
              conn.active ? "is-active" : "is-inactive"
            }`}
          >
            {info.status}
          </div>
        </Tooltip>
      </Polyline>
    </>
  );
}

export default memo(IadsConnection);
