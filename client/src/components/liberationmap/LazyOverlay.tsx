import { ReactNode, useState } from "react";
import { LayerGroup, LayersControl, useMapEvents } from "react-leaflet";

interface LazyOverlayProps {
  name: string;
  checked?: boolean;
  children: ReactNode;
}

/**
 * Wraps LayersControl.Overlay so unchecked overlays do not mount their child
 * subtrees (avoiding eager SVG DOM creation, Redux subscriptions, and debug
 * network fetches) until the user enables the overlay.
 */
export function LazyOverlay({ name, checked, children }: LazyOverlayProps) {
  const [active, setActive] = useState<boolean>(Boolean(checked));
  useMapEvents({
    overlayadd: (e) => {
      if (e.name === name) {
        setActive(true);
      }
    },
    overlayremove: (e) => {
      if (e.name === name) {
        setActive(false);
      }
    },
  });

  return (
    <LayersControl.Overlay name={name} checked={checked}>
      <LayerGroup>{active ? children : null}</LayerGroup>
    </LayersControl.Overlay>
  );
}
