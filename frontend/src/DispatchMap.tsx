import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { clearFilters, useOrders } from "./api";
import { Empty, Failure, Title } from "./ui";
import "./map.css";

type PinKind = "pickup" | "dropoff";
type Point = { lat: number; lng: number };

// A frontend-only adaptation of Ayaz's dispatch map. Coordinates are kept
// in memory because the existing backend does not expose a stops API.
export default function DispatchMap() {
  const orders = useOrders(clearFilters, 1, 10000);
  const [enabled, setEnabled] = useState(false);
  const [selected, setSelected] = useState("");
  const [kind, setKind] = useState<PinKind>("pickup");
  const [pins, setPins] = useState<Record<string, Partial<Record<PinKind, Point>>>>({});
  const [tileError, setTileError] = useState(false);
  const host = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);
  const selectedOrder = orders.data?.items.find((order) => order.id === selected);

  useEffect(() => {
    if (!enabled || !host.current) return;
    const map = L.map(host.current).setView([40.4093, 49.8671], 12);
    mapRef.current = map;
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      referrerPolicy: "origin",
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).on("tileerror", () => setTileError(true)).addTo(map);
    const observer = new ResizeObserver(() => map.invalidateSize());
    observer.observe(host.current);
    return () => { observer.disconnect(); map.remove(); mapRef.current = null; };
  }, [enabled]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !selectedOrder) return;
    const click = (event: L.LeafletMouseEvent) => {
      const point = { lat: event.latlng.lat, lng: event.latlng.lng };
      setPins((previous) => ({
        ...previous,
        [selectedOrder.id]: { ...previous[selectedOrder.id], [kind]: point },
      }));
    };
    map.on("click", click);
    return () => { map.off("click", click); };
  }, [enabled, selectedOrder, kind]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const layer = L.layerGroup().addTo(map);
    for (const [type, point] of Object.entries(pins[selected] ?? {})) {
      if (!point) continue;
      L.circleMarker([point.lat, point.lng], {
        radius: 10, color: "#fff", weight: 3,
        fillColor: type === "pickup" ? "#1446ef" : "#e45c34", fillOpacity: 1,
      }).bindTooltip(type === "pickup" ? "Pickup" : "Destination").addTo(layer);
    }
    return () => { layer.remove(); };
  }, [enabled, pins, selected]);

  return (
    <>
      <Title name="Dispatch map" description="Explore pickup and delivery points around Baku." />
      <p className="map-notice" role="note">
        Preview only: pins disappear when you leave this screen or refresh. They are not saved to orders or shared with couriers.
      </p>
      <Failure error={orders.error} retry={() => void orders.refetch()} />
      {orders.isPending && <Empty>Loading orders…</Empty>}
      <div className="preview-map-layout">
        <section className="panel preview-map-controls">
          <label>
            Select an order
            <select aria-label="Select an order" value={selected} onChange={(event) => setSelected(event.target.value)}>
              <option value="">Choose an order</option>
              {orders.data?.items.map((order) => <option key={order.id} value={order.id}>{order.reference} · {order.recipient_name}</option>)}
            </select>
          </label>
          {selectedOrder && <>
            <div className="preview-map-buttons">
              <button type="button" aria-pressed={kind === "pickup"} onClick={() => setKind("pickup")}>Pickup</button>
              <button type="button" aria-pressed={kind === "dropoff"} onClick={() => setKind("dropoff")}>Destination</button>
            </div>
            <p><strong>{kind === "pickup" ? "Pickup" : "Destination"}</strong><br />{kind === "pickup" ? selectedOrder.pickup_address : selectedOrder.dropoff_address}</p>
            <p className="muted">{pins[selected]?.[kind] ? `${pins[selected]?.[kind]?.lat.toFixed(5)}, ${pins[selected]?.[kind]?.lng.toFixed(5)}` : "No temporary pin placed."}</p>
            <p className="muted">Click the map to place or move this temporary pin.</p>
          </>}
        </section>
        <section className="panel preview-map-panel">
          {!enabled ? <div className="preview-map-placeholder">
            <strong>Map preview</strong>
            <p>Loading map tiles contacts OpenStreetMap and shares your IP address and viewed map area.</p>
            <button type="button" className="primary" onClick={() => setEnabled(true)}>Load map</button>
          </div> : <div ref={host} className="preview-map-canvas" aria-label="Interactive map of Baku" />}
          {tileError && <p role="status">Map tiles could not be loaded. Check your internet connection.</p>}
        </section>
      </div>
    </>
  );
}
