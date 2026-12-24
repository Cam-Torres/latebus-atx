import type { FeatureCollection, Point } from "geojson";
import {
  type GeoJSONSource,
  LngLatBounds,
  Map as MapLibreMap,
  type MapLayerMouseEvent,
  NavigationControl,
  Popup,
  setWorkerUrl,
} from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url";
import { useEffect, useRef } from "react";
import { type Bus, describeDelay } from "./data";

// The library draws the map in a background worker, and needs to know where that file is
setWorkerUrl(workerUrl);

const AUSTIN: [number, number] = [-97.7431, 30.2872];
const CITY_ZOOM = 10.6;
const MAP_STYLE = "https://tiles.openfreemap.org/styles/positron";

function toGeoJson(buses: Bus[]): FeatureCollection<Point> {
  return {
    type: "FeatureCollection",
    features: buses.map((bus) => ({
      type: "Feature",
      geometry: { type: "Point", coordinates: [bus.lon, bus.lat] },
      properties: { ...bus, label: `+${Math.round(bus.delay_seconds / 60)}` },
    })),
  };
}

function popupContent(bus: Bus) {
  // textContent, not HTML, so odd characters in the feed can never run as code
  const box = document.createElement("div");
  box.className = "bus-popup";
  box.dataset.status = bus.status;
  for (const [tag, text] of [
    ["strong", `${bus.route} ${bus.route_name}`],
    ["span", describeDelay(bus.delay_seconds)],
    ["span", `Next stop: ${bus.next_stop}`],
  ]) {
    const line = document.createElement(tag);
    line.textContent = text;
    box.append(line);
  }
  return box;
}

export default function BusMap({ buses, selected }: { buses: Bus[]; selected: string | null }) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<MapLibreMap | null>(null);
  const popup = useRef<Popup | null>(null);
  const shown = useRef(selected);
  const latest = useRef(buses);
  latest.current = buses;

  useEffect(() => {
    const instance = new MapLibreMap({
      container: container.current!,
      style: MAP_STYLE,
      center: AUSTIN,
      zoom: CITY_ZOOM,
      attributionControl: { compact: true },
    });
    instance.addControl(new NavigationControl({ showCompass: false }), "top-right");

    instance.on("load", () => {
      instance.addSource("buses", { type: "geojson", data: toGeoJson(latest.current) });
      instance.addLayer({
        id: "bus-dots",
        type: "circle",
        source: "buses",
        filter: ["!=", ["get", "status"], "late"],
        paint: {
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 9, 3.5, 14, 8],
          "circle-color": ["match", ["get", "status"], "ahead", "#2f6fc4", "#23854a"],
          "circle-stroke-color": "#ffffff",
          "circle-stroke-width": 1.5,
        },
      });
      instance.addLayer({
        id: "late-dots",
        type: "circle",
        source: "buses",
        filter: ["==", ["get", "status"], "late"],
        layout: { "circle-sort-key": ["get", "delay_seconds"] },
        paint: {
          "circle-radius": 14,
          "circle-color": "#c2320e",
          "circle-stroke-color": "#ffffff",
          "circle-stroke-width": 2,
        },
      });
      instance.addLayer({
        id: "late-labels",
        type: "symbol",
        source: "buses",
        filter: ["==", ["get", "status"], "late"],
        layout: {
          "text-field": ["get", "label"],
          "text-font": ["Noto Sans Bold"],
          "text-size": 12,
          "text-allow-overlap": true,
        },
        paint: { "text-color": "#ffffff" },
      });

      const openPopup = (event: MapLayerMouseEvent) => {
        const bus = event.features?.[0]?.properties as Bus | undefined;
        if (!bus) return;
        popup.current?.remove();
        popup.current = new Popup({ offset: 16, maxWidth: "17rem" })
          .setLngLat([bus.lon, bus.lat])
          .setDOMContent(popupContent(bus))
          .addTo(instance);
      };
      for (const layer of ["bus-dots", "late-dots"]) {
        instance.on("click", layer, openPopup);
        instance.on("mouseenter", layer, () => (instance.getCanvas().style.cursor = "pointer"));
        instance.on("mouseleave", layer, () => (instance.getCanvas().style.cursor = ""));
      }
    });

    map.current = instance;
    return () => instance.remove();
  }, []);

  useEffect(() => {
    map.current?.getSource<GeoJSONSource>("buses")?.setData(toGeoJson(buses));
  }, [buses]);

  // Zoom to the chosen route, but only when the choice changes, not on every update.
  // The map library skips the animation for people who asked for less motion.
  useEffect(() => {
    if (!map.current || shown.current === selected) return;
    shown.current = selected;
    popup.current?.remove();
    if (!selected) {
      map.current.easeTo({ center: AUSTIN, zoom: CITY_ZOOM, duration: 700 });
    } else if (latest.current.length > 0) {
      const bounds = new LngLatBounds();
      for (const bus of latest.current) bounds.extend([bus.lon, bus.lat]);
      map.current.fitBounds(bounds, { padding: 64, maxZoom: 13, duration: 700 });
    }
  }, [selected]);

  return <div ref={container} className="map" role="region" aria-label="Map of Austin buses" />;
}
