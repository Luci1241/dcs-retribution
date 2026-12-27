import { ControlPoint } from "../../api/_liberationApi";
import backend from "../../api/backend";
import L, { LeafletMouseEvent } from "leaflet";

function openInfoDialog(controlPoint: ControlPoint) {
  backend.post(`/qt/info/control-point/${controlPoint.id}`);
}

function openNewPackageDialog(controlPoint: ControlPoint) {
  backend.post(`/qt/create-package/control-point/${controlPoint.id}`);
}

export const makeLocationMarkerEventHandlers = (
  controlPoint: ControlPoint,
  onContextMenu?: (e: LeafletMouseEvent) => void
) => {
  return {
    click: () => {
      openInfoDialog(controlPoint);
    },

    contextmenu: (e: LeafletMouseEvent) => {
      if (onContextMenu) {
        e.originalEvent.preventDefault();
        e.originalEvent.stopPropagation();
        L.DomEvent.stop(e);
        onContextMenu(e);
        return;
      }
      openNewPackageDialog(controlPoint);
    },
  };
};
