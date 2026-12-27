import {
  useClearControlPointDestinationMutation,
  useClearTgoDestinationMutation,
  useEditFlightMutation,
  useEditPackageMutation,
  useOpenControlPointInfoDialogMutation,
  useOpenNewControlPointPackageDialogMutation,
  useOpenNewTgoPackageDialogMutation,
  useOpenTgoInfoDialogMutation,
  useSelectFlightMutation,
} from "../../api/liberationApi";
import { closeContextMenu, selectContextMenu } from "../../api/mapSlice";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import {
  copyTextToClipboard,
  formatLatLonDdm,
  latLonToMgrs,
} from "../../utils/geo";
import L from "leaflet";
import { useCallback, useEffect, useRef, useState } from "react";
import { useMap } from "react-leaflet";

const MENU_ESTIMATED_WIDTH = 220;
const MENU_ESTIMATED_HEIGHT = 260;

export default function MapContextMenu() {
  const map = useMap();
  const dispatch = useAppDispatch();
  const menu = useAppSelector(selectContextMenu);
  const menuRef = useRef<HTMLDivElement | null>(null);
  const toastTimerRef = useRef<number | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  const [openTgoInfo] = useOpenTgoInfoDialogMutation();
  const [openNewTgoPackage] = useOpenNewTgoPackageDialogMutation();
  const [clearTgoDest] = useClearTgoDestinationMutation();
  const [openCpInfo] = useOpenControlPointInfoDialogMutation();
  const [openNewCpPackage] = useOpenNewControlPointPackageDialogMutation();
  const [clearCpDest] = useClearControlPointDestinationMutation();
  const [selectFlight] = useSelectFlightMutation();
  const [editFlight] = useEditFlightMutation();
  const [editPackage] = useEditPackageMutation();

  const showToast = useCallback((message: string) => {
    setToast(message);
    if (toastTimerRef.current != null) {
      window.clearTimeout(toastTimerRef.current);
    }
    toastTimerRef.current = window.setTimeout(() => {
      setToast(null);
      toastTimerRef.current = null;
    }, 1500);
  }, []);

  useEffect(() => {
    return () => {
      if (toastTimerRef.current != null) {
        window.clearTimeout(toastTimerRef.current);
      }
    };
  }, []);

  useEffect(() => {
    const el = menuRef.current;
    if (!el || !menu) {
      return;
    }
    L.DomEvent.disableClickPropagation(el);
    L.DomEvent.disableScrollPropagation(el);
  }, [menu]);

  useEffect(() => {
    if (!menu) {
      return;
    }
    const dismiss = () => dispatch(closeContextMenu());
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        dismiss();
      }
    };
    const onMouseDown = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        dismiss();
      }
    };

    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("mousedown", onMouseDown);
    map.on("click", dismiss);
    map.on("movestart", dismiss);
    map.on("zoomstart", dismiss);
    map.on("dragstart", dismiss);

    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("mousedown", onMouseDown);
      map.off("click", dismiss);
      map.off("movestart", dismiss);
      map.off("zoomstart", dismiss);
      map.off("dragstart", dismiss);
    };
  }, [dispatch, map, menu]);

  const handleCopy = useCallback(
    async (label: string, text: string) => {
      dispatch(closeContextMenu());
      const ok = await copyTextToClipboard(text);
      showToast(ok ? `Copied ${label}` : `Copy failed`);
    },
    [dispatch, showToast]
  );

  const handleCenter = useCallback(() => {
    if (!menu) {
      return;
    }
    map.setView(menu.target.position, map.getZoom(), { animate: true });
    dispatch(closeContextMenu());
  }, [dispatch, map, menu]);

  const runAction = useCallback(
    (action: () => void) => {
      dispatch(closeContextMenu());
      action();
    },
    [dispatch]
  );

  const size = map.getSize();
  const left = menu
    ? Math.max(8, Math.min(menu.screenX, size.x - MENU_ESTIMATED_WIDTH - 8))
    : 0;
  const top = menu
    ? Math.max(8, Math.min(menu.screenY, size.y - MENU_ESTIMATED_HEIGHT - 8))
    : 0;

  return (
    <>
      {menu && (
        <div
          ref={menuRef}
          className="tactical-context-menu"
          style={{ left: `${left}px`, top: `${top}px` }}
          onContextMenu={(e) => {
            e.preventDefault();
            e.stopPropagation();
          }}
        >
          <div className="tactical-context-menu-header">
            <div className="tactical-context-menu-title">{menu.target.name}</div>
            {menu.target.subtitle && (
              <div className="tactical-context-menu-subtitle">
                {menu.target.subtitle}
              </div>
            )}
          </div>

          {menu.target.kind === "tgo" && (
            <>
              <button
                type="button"
                className="tactical-context-menu-item"
                onClick={() =>
                  runAction(() => openTgoInfo({ tgoId: menu.target.id }))
                }
              >
                Open TGO Details
              </button>
              <button
                type="button"
                className="tactical-context-menu-item"
                onClick={() =>
                  runAction(() => openNewTgoPackage({ tgoId: menu.target.id }))
                }
              >
                Create Package
              </button>
              {menu.target.canCancelTravel && (
                <button
                  type="button"
                  className="tactical-context-menu-item is-danger"
                  onClick={() =>
                    runAction(() => clearTgoDest({ tgoId: menu.target.id }))
                  }
                >
                  Cancel Travel
                </button>
              )}
            </>
          )}

          {menu.target.kind === "control-point" && (
            <>
              <button
                type="button"
                className="tactical-context-menu-item"
                onClick={() =>
                  runAction(() => openCpInfo({ cpId: menu.target.id }))
                }
              >
                Open Base Details
              </button>
              <button
                type="button"
                className="tactical-context-menu-item"
                onClick={() =>
                  runAction(() => openNewCpPackage({ cpId: menu.target.id }))
                }
              >
                Create Package
              </button>
              {menu.target.canCancelTravel && (
                <button
                  type="button"
                  className="tactical-context-menu-item is-danger"
                  onClick={() =>
                    runAction(() => clearCpDest({ cpId: menu.target.id }))
                  }
                >
                  Cancel Travel
                </button>
              )}
            </>
          )}

          {menu.target.kind === "flight" && (
            <>
              <button
                type="button"
                className="tactical-context-menu-item"
                onClick={() =>
                  runAction(() => selectFlight({ flightId: menu.target.id }))
                }
              >
                Select Flight
              </button>
              <button
                type="button"
                className="tactical-context-menu-item"
                onClick={() =>
                  runAction(() => editFlight({ flightId: menu.target.id }))
                }
              >
                Edit Flight
              </button>
              <button
                type="button"
                className="tactical-context-menu-item"
                onClick={() =>
                  runAction(() => editPackage({ flightId: menu.target.id }))
                }
              >
                Edit Package
              </button>
            </>
          )}

          <div className="tactical-context-menu-separator" />
          <button
            type="button"
            className="tactical-context-menu-item"
            onClick={handleCenter}
          >
            Center Here
          </button>
          <button
            type="button"
            className="tactical-context-menu-item"
            onClick={() =>
              handleCopy(
                "DDM",
                formatLatLonDdm(
                  menu.target.position.lat,
                  menu.target.position.lng
                )
              )
            }
          >
            Copy Coords (DDM)
          </button>
          <button
            type="button"
            className="tactical-context-menu-item"
            onClick={() =>
              handleCopy(
                "MGRS",
                latLonToMgrs(menu.target.position.lat, menu.target.position.lng)
              )
            }
          >
            Copy Coords (MGRS)
          </button>
        </div>
      )}

      {toast && <div className="tactical-toast">{toast}</div>}
    </>
  );
}
