import {
  Tgo as TgoModel,
  useOpenTgoInfoDialogMutation,
} from "../../api/liberationApi";
import {
  openContextMenu,
  selectHighlightEmitters,
  selectHoveredEmitter,
  selectHoveredIadsConnection,
  setHoveredEmitter,
} from "../../api/mapSlice";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import MobileTgo from "./MobileTgo";
import { TgoTooltip, iconForTgo } from "./shared";
import L from "leaflet";
import { memo } from "react";
import { Marker } from "react-leaflet";

interface TgoProps {
  tgo: TgoModel;
}

function StaticTgo(props: TgoProps) {
  const [openInfoDialog] = useOpenTgoInfoDialogMutation();
  const dispatch = useAppDispatch();
  // Raised above other icons while this emitter (or its ring / IADS link) is hovered.
  const raised = useAppSelector((state) => {
    if (!selectHighlightEmitters(state)) {
      return false;
    }
    const conn = selectHoveredIadsConnection(state);
    return (
      selectHoveredEmitter(state) === props.tgo.id ||
      conn?.node === props.tgo.id ||
      conn?.connected === props.tgo.id
    );
  });
  return (
    <Marker
      position={props.tgo.position}
      icon={iconForTgo(props.tgo)}
      zIndexOffset={raised ? 10000 : 0}
      eventHandlers={{
        click: () => {
          openInfoDialog({ tgoId: props.tgo.id });
        },
        contextmenu: (e) => {
          e.originalEvent.preventDefault();
          e.originalEvent.stopPropagation();
          L.DomEvent.stop(e);
          dispatch(
            openContextMenu({
              screenX: e.containerPoint.x,
              screenY: e.containerPoint.y,
              target: {
                kind: "tgo",
                id: props.tgo.id,
                name: props.tgo.name,
                subtitle: props.tgo.task?.[0] || props.tgo.category,
                position: props.tgo.position,
                canCancelTravel: false,
              },
            })
          );
        },
        // Hovering the emitter highlights its ring (and vice versa).
        mouseover: () =>
          dispatch(setHoveredEmitter({ id: props.tgo.id, source: "emitter" })),
        mouseout: () => dispatch(setHoveredEmitter(null)),
      }}
    >
      <TgoTooltip tgo={props.tgo} />
    </Marker>
  );
}

function Tgo(props: TgoProps) {
  if (props.tgo.mobile) {
    return <MobileTgo tgo={props.tgo} />;
  }
  return <StaticTgo tgo={props.tgo} />;
}

export default memo(Tgo);
