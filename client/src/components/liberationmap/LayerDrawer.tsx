import {
  selectSamAltitudeFilter,
  setSamAltitudeFilter,
} from "../../api/mapSlice";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import {
  BASEMAP_OPTIONS,
  BasemapId,
  LAYER_GROUPS,
  LAYER_PRESETS,
  LayerKey,
  LayerPreset,
  LayerVisibility,
  detectActivePreset,
} from "../../utils/layerPresets";
import { SAM_FILTER_OPTIONS } from "../../utils/samFilter";
import L from "leaflet";
import { useEffect, useRef, useState } from "react";

interface LayerDrawerProps {
  basemap: BasemapId;
  onChangeBasemap: (basemap: BasemapId) => void;
  layers: LayerVisibility;
  onToggleLayer: (key: LayerKey) => void;
  onApplyPreset: (preset: LayerPreset) => void;
}

export default function LayerDrawer({
  basemap,
  onChangeBasemap,
  layers,
  onToggleLayer,
  onApplyPreset,
}: LayerDrawerProps) {
  const dispatch = useAppDispatch();
  const samFilter = useAppSelector(selectSamAltitudeFilter);
  const [open, setOpen] = useState(false);
  const [expandedGroups, setExpandedGroups] = useState<Record<string, boolean>>(
    () => {
      const initial: Record<string, boolean> = { basemap: false };
      for (const group of LAYER_GROUPS) {
        initial[group.id] = group.defaultOpen;
      }
      return initial;
    }
  );
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) {
      return;
    }
    L.DomEvent.disableClickPropagation(el);
    L.DomEvent.disableScrollPropagation(el);
  }, []);

  const activePreset = detectActivePreset(layers, samFilter);

  const toggleGroup = (id: string) => {
    setExpandedGroups((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  return (
    <div
      ref={containerRef}
      className={`tactical-layer-drawer${open ? " is-open" : ""}`}
      onContextMenu={(e) => {
        e.preventDefault();
        e.stopPropagation();
      }}
    >
      <button
        type="button"
        className="tactical-layer-drawer-toggle"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
        aria-label="Toggle map layers drawer"
      >
        <span>Layers</span>
        <span className="tactical-layer-drawer-chevron" aria-hidden="true">
          {open ? "▾" : "▸"}
        </span>
      </button>

      {open && (
        <div className="tactical-layer-drawer-body">
          <div className="tactical-layer-presets">
            {LAYER_PRESETS.map((preset) => (
              <button
                key={preset.id}
                type="button"
                title={preset.description}
                className={`tactical-preset-btn${
                  activePreset === preset.id ? " is-active" : ""
                }`}
                onClick={() => {
                  onApplyPreset(preset);
                  dispatch(setSamAltitudeFilter(preset.samFilter));
                }}
              >
                {preset.label}
              </button>
            ))}
          </div>

          <div className="tactical-layer-groups">
            {LAYER_GROUPS.map((group) => {
              const isExpanded = expandedGroups[group.id] ?? true;
              return (
                <div key={group.id} className="tactical-layer-group">
                  <button
                    type="button"
                    className="tactical-layer-group-header"
                    onClick={() => toggleGroup(group.id)}
                    aria-expanded={isExpanded}
                  >
                    <span>{group.label}</span>
                    <span aria-hidden="true">{isExpanded ? "▾" : "▸"}</span>
                  </button>
                  {isExpanded && (
                    <div className="tactical-layer-group-items">
                      {group.id === "air_defenses_iads" && (
                        <div className="tactical-sam-filter">
                          <span className="tactical-sam-filter-label">
                            SAM Ring Tier
                          </span>
                          <div className="tactical-sam-filter-buttons">
                            {SAM_FILTER_OPTIONS.map((opt) => (
                              <button
                                key={opt.id}
                                type="button"
                                title={opt.title}
                                className={`tactical-sam-filter-btn${
                                  samFilter === opt.id ? " is-active" : ""
                                }`}
                                onClick={() =>
                                  dispatch(setSamAltitudeFilter(opt.id))
                                }
                              >
                                {opt.label}
                              </button>
                            ))}
                          </div>
                        </div>
                      )}
                      {group.items.map((item) => (
                        <label
                          key={item.key}
                          className="tactical-layer-checkbox"
                        >
                          <input
                            type="checkbox"
                            checked={layers[item.key]}
                            onChange={() => onToggleLayer(item.key)}
                          />
                          <span>{item.label}</span>
                        </label>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}

            <div className="tactical-layer-group">
              <button
                type="button"
                className="tactical-layer-group-header"
                onClick={() => toggleGroup("basemap")}
                aria-expanded={Boolean(expandedGroups.basemap)}
              >
                <span>Map / Basemap</span>
                <span aria-hidden="true">
                  {expandedGroups.basemap ? "▾" : "▸"}
                </span>
              </button>
              {expandedGroups.basemap && (
                <div className="tactical-layer-group-items">
                  {BASEMAP_OPTIONS.map((opt) => (
                    <label key={opt.id} className="tactical-layer-checkbox">
                      <input
                        type="radio"
                        name="tactical-basemap"
                        checked={basemap === opt.id}
                        onChange={() => onChangeBasemap(opt.id)}
                      />
                      <span>{opt.label}</span>
                    </label>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
