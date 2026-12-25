import { ControlPoint } from "../../api/_liberationApi";
import { Icon, Point } from "leaflet";
import ms from "milsymbol";

const cpIconCache = new Map<string, Icon>();

export const iconForControlPoint = (cp: ControlPoint): Icon => {
  const key = `${cp.sidc}:24:Dark`;
  const cached = cpIconCache.get(key);
  if (cached) {
    return cached;
  }
  const symbol = new ms.Symbol(cp.sidc, {
    size: 24,
    colorMode: "Dark",
  });
  const icon = new Icon({
    iconUrl: symbol.toDataURL(),
    iconAnchor: new Point(symbol.getAnchor().x, symbol.getAnchor().y),
  });
  cpIconCache.set(key, icon);
  return icon;
};
