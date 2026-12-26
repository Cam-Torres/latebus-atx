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
const LATE_MARKER = "late-marker:"; // followed by the text to draw, like "+12"
const MAP_STYLE = "https://tiles.openfreemap.org/styles/positron";

function minutesLabel(bus: Bus) {
  return `+${Math.round(bus.delay_seconds / 60)}`;
}

function toGeoJson(buses: Bus[]): FeatureCollection<Point> {
  return {
    type: "FeatureCollection",
    features: buses.map((bus) => ({
      type: "Feature",
      geometry: { type: "Point", coordinates: [bus.lon, bus.lat] },
      properties: { ...bus, label: minutesLabel(bus) },
    })),
  };
}

function fillPopup(box: HTMLElement, bus: Bus) {
  // textContent, not HTML, so odd characters in the feed can never run as code
  box.className = "bus-popup";
  box.dataset.status = bus.status;
  const lines = [
    ["strong", `${bus.route} ${bus.route_name}`],
    ["span", describeDelay(bus.delay_seconds)],
    ["span", `Next stop: ${bus.next_stop}`],
  ].map(([tag, text]) => {
    const line = document.createElement(tag);
    line.textContent = text;
    return line;
  });
  box.replaceChildren(...lines);
}

/** A late bus's red circle with its minutes inside, drawn at twice the size to stay sharp. */
function lateMarker(label: string) {
  const size = 64;
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = size;
  const pen = canvas.getContext("2d")!;
  pen.arc(size / 2, size / 2, 30, 0, 2 * Math.PI);
  pen.fillStyle = "#c2320e";
  pen.fill();
  pen.lineWidth = 4;
  pen.strokeStyle = "#ffffff";
  pen.stroke();
  pen.fillStyle = "#ffffff";
  pen.font = "700 24px system-ui, sans-serif";
  pen.textAlign = "center";
  pen.textBaseline = "middle";
  pen.fillText(label, size / 2, size / 2 + 1, 50);
  return pen.getImageData(0, 0, size, size);
}

/** The map can only show pictures it already has, so draw any new numbers before the buses. */
function addLateMarkers(map: MapLibreMap, buses: Bus[]) {
  for (const bus of buses) {
    const id = LATE_MARKER + minutesLabel(bus);
    if (bus.status !== "late" || map.hasImage(id)) continue;
    map.addImage(id, lateMarker(minutesLabel(bus)), { pixelRatio: 2 });
  }
}

export default function BusMap({ buses, selected }: { buses: Bus[]; selected: string | null }) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<MapLibreMap | null>(null);
  const popup = useRef<{ busId: string; box: HTMLElement; window: Popup } | null>(null);
  const shown = useRef<string | null>(null);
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
      addLateMarkers(instance, latest.current);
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
      // Every late bus gets a plain red circle. The numbered circles go on top, and the map
      // leaves out any that would touch another, keeping the latest bus. So numbers never mix.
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
        id: "late-numbers",
        type: "symbol",
        source: "buses",
        filter: ["==", ["get", "status"], "late"],
        layout: {
          "symbol-sort-key": ["-", ["get", "delay_seconds"]], // the lowest is placed first
          "icon-image": ["concat", LATE_MARKER, ["get", "label"]],
          "icon-padding": 0,
        },
      });

      const openPopup = (event: MapLayerMouseEvent) => {
        // Where buses overlap, the latest one is on top, so that's the one being clicked
        const [bus] = (event.features ?? [])
          .map((feature) => feature.properties as Bus)
          .sort((a, b) => b.delay_seconds - a.delay_seconds);
        if (!bus) return;
        popup.current?.window.remove();
        const box = document.createElement("div");
        fillPopup(box, bus);
        const window = new Popup({ offset: 16, maxWidth: "17rem" })
          .setLngLat([bus.lon, bus.lat])
          .setDOMContent(box)
          .addTo(instance);
        popup.current = { busId: bus.id, box, window };
        window.on("close", () => (popup.current = null));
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
    const source = map.current?.getSource<GeoJSONSource>("buses");
    if (map.current && source) {
      addLateMarkers(map.current, buses);
      source.setData(toGeoJson(buses));
    }
    // Keep an open popup up to date, and close it when its bus leaves the map
    const open = popup.current;
    if (!open) return;
    const bus = buses.find((bus) => bus.id === open.busId);
    if (!bus) return void open.window.remove();
    open.window.setLngLat([bus.lon, bus.lat]);
    fillPopup(open.box, bus);
  }, [buses]);

  // Zoom to the chosen route, but only when the choice changes, not on every update.
  // A link to a route opens before its buses have loaded, so wait for them.
  // The map library skips the animation for people who asked for less motion.
  useEffect(() => {
    if (!map.current || shown.current === selected || (selected && buses.length === 0)) return;
    shown.current = selected;
    popup.current?.window.remove();
    if (!selected) {
      map.current.easeTo({ center: AUSTIN, zoom: CITY_ZOOM, duration: 700 });
    } else {
      const bounds = new LngLatBounds();
      for (const bus of buses) bounds.extend([bus.lon, bus.lat]);
      map.current.fitBounds(bounds, { padding: 64, maxZoom: 13, duration: 700 });
    }
  }, [selected, buses]);

  return <div ref={container} className="map" role="region" aria-label="Map of Austin buses" />;
}
