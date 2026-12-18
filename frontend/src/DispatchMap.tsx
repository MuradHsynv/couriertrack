import { useEffect, useMemo, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { clearFilters, useOrders } from "./api";
import type { Order } from "./api";
import { MAX_ROUTE_STOPS, optimize } from "./route";
import type { Point } from "./route";
import { Empty, Failure, Title } from "./ui";
import { useTranslation } from "./Language";
import "./map.css";

type PinKind = "pickup" | "dropoff";
type Stop = Point & { order: Order; kind: PinKind };

function nextStopKind(order: Order): PinKind | null {
  switch (order.status) {
    case "CREATED":
    case "ASSIGNED": return "pickup";
    case "PICKED_UP":
    case "IN_TRANSIT":
    case "FAILED": return "dropoff";
    default: return null;
  }
}

// A frontend-only adaptation of Ayaz's dispatch map. Coordinates are kept
// in memory because the existing backend does not expose a stops API.
export default function DispatchMap() {
  const { t } = useTranslation();
  const orders = useOrders(clearFilters, 1, 10000);
  const [enabled, setEnabled] = useState(false);
  const [selected, setSelected] = useState("");
    const [kind, setKind] = useState<PinKind>("pickup");
    const [pins, setPins] = useState<Record<string, Partial<Record<PinKind, Point>>>>({});
    const [routeIds, setRouteIds] = useState<string[]>([]);
    const [firstId, setFirstId] = useState("");
    const [tileError, setTileError] = useState(false);
    const host = useRef<HTMLDivElement>(null);
    const mapRef = useRef<L.Map | null>(null);
    const tileRef = useRef<L.TileLayer | null>(null);
    const selectedOrder = orders.data?.items.find((order) => order.id === selected);
    const activeOrders = useMemo(() => (orders.data?.items ?? []).filter((order) => nextStopKind(order)), [orders.data]);
    const chosenOrders = useMemo(() => routeIds.flatMap((id) => {
      const order = activeOrders.find((item) => item.id === id);
      return order ? [order] : [];
    }), [activeOrders, routeIds]);
    const first = chosenOrders.some((order) => order.id === firstId) ? firstId : chosenOrders[0]?.id ?? "";
    const missingOrders = chosenOrders.filter((order) => !pins[order.id]?.[nextStopKind(order)!]);
    const route = useMemo(() => {
      if (chosenOrders.length < 2 || chosenOrders.length > MAX_ROUTE_STOPS) return null;
      const ordered = [...chosenOrders].sort((a, b) => Number(b.id === first) - Number(a.id === first));
      const stops: Stop[] = [];
      for (const order of ordered) {
        const stopKind = nextStopKind(order)!;
        const point = pins[order.id]?.[stopKind];
        if (!point) return null;
        stops.push({ ...point, order, kind: stopKind });
      }
      return optimize(stops);
    }, [chosenOrders, first, pins]);

    // Forget orders that have disappeared or reached a terminal status on refresh.
    useEffect(() => {
      if (!orders.data) return;
      const activeIds = new Set(activeOrders.map((order) => order.id));
      setRouteIds((previous) => {
        const next = previous.filter((id) => activeIds.has(id));
        return next.length === previous.length ? previous : next;
      });
    }, [activeOrders, orders.data]);

    useEffect(() => {
      if (!enabled || !host.current) return;
      const map = L.map(host.current).setView([40.4093, 49.8671], 12);
      mapRef.current = map;
      const tiles = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        referrerPolicy: "origin",
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      });
      tileRef.current = tiles;
      const onTileError = () => { if (mapRef.current === map) setTileError(true); };
      tiles.on("tileerror", onTileError).addTo(map);
      const observer = new ResizeObserver(() => {
        if (mapRef.current === map) map.invalidateSize({ animate: false });
      });
      observer.observe(host.current);
      return () => {
        mapRef.current = null;
        tileRef.current = null;
        observer.disconnect();
        tiles.off("tileerror", onTileError);
        map.stop();
        map.remove();
      };
    }, [enabled]);

    useEffect(() => {
      const tiles = tileRef.current;
      const attribution = mapRef.current?.attributionControl;
      if (tiles && attribution) {
        attribution.removeAttribution(tiles.options.attribution ?? "");
        tiles.options.attribution = `&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> ${t("contributors")}`;
        attribution.addAttribution(tiles.options.attribution);
      }
      const container = mapRef.current?.zoomControl?.getContainer();
      for (const [selector, label] of [[".leaflet-control-zoom-in", t("Zoom in")], [".leaflet-control-zoom-out", t("Zoom out")]]) {
        const element = container?.querySelector(selector);
        element?.setAttribute("title", label);
        element?.setAttribute("aria-label", label);
      }
    }, [enabled, t]);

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

    // Keep the existing editing markers separate from the planner overlay.
    useEffect(() => {
      const map = mapRef.current;
      if (!map) return;
      const layer = L.layerGroup().addTo(map);
      for (const [type, point] of Object.entries(pins[selected] ?? {})) {
        if (!point || chosenOrders.some((order) => order.id === selected && nextStopKind(order) === type)) continue;
        L.circleMarker([point.lat, point.lng], {
          radius: 10, color: "#fff", weight: 3,
          fillColor: type === "pickup" ? "#1446ef" : "#e45c34", fillOpacity: 1,
        }).bindTooltip(t(type === "pickup" ? "Pickup" : "Destination")).addTo(layer);
      }
      return () => { layer.remove(); };
    }, [enabled, pins, selected, chosenOrders, t]);

    useEffect(() => {
      const map = mapRef.current;
      if (!map) return;
      const layer = L.layerGroup().addTo(map);
      if (route) {
        L.polyline(route.stops.map((stop) => [stop.lat, stop.lng]), {
          color: "#1446ef", weight: 4, dashArray: "8 8", interactive: false,
        }).addTo(layer);
      }
      for (const order of chosenOrders) {
        const stopKind = nextStopKind(order)!;
        const point = pins[order.id]?.[stopKind];
        if (!point) continue;
        const number = route?.stops.findIndex((stop) => stop.order.id === order.id);
        // Leaflet treats string tooltips as HTML; use textContent for order references.
        const label = document.createElement("span");
        label.textContent = `${number !== undefined && number >= 0 ? `${number + 1}. ` : ""}${order.reference} · ${t(stopKind === "pickup" ? "Pickup" : "Destination")}`;
        L.circleMarker([point.lat, point.lng], {
          radius: 10, color: "#fff", weight: 3,
          fillColor: stopKind === "pickup" ? "#1446ef" : "#e45c34", fillOpacity: 1,
        }).bindTooltip(label).addTo(layer);
      }
      return () => { layer.remove(); };
    }, [enabled, chosenOrders, pins, route, t]);

    useEffect(() => {
      const map = mapRef.current;
      if (!map || !route) return;
      map.fitBounds(L.latLngBounds(route.stops.map((stop) => [stop.lat, stop.lng])), {
        padding: [32, 32], maxZoom: 16, animate: false,
      });
    }, [enabled, route]);

    function toggleRouteOrder(id: string) {
      setRouteIds((previous) => {
        if (previous.includes(id)) return previous.filter((item) => item !== id);
        return previous.length < MAX_ROUTE_STOPS ? [...previous, id] : previous;
      });
    }

    function removePin() {
      setPins((previous) => {
        const orderPins = { ...previous[selected] };
        delete orderPins[kind];
        return { ...previous, [selected]: orderPins };
      });
    }

    return (
      <>
        <Title name="Dispatch map" description="Explore pickup and delivery points around Baku." />
        <p className="map-notice" role="note">
          {t("Preview only: pins disappear when you leave this screen or refresh. They are not saved to orders or shared with couriers.")}
        </p>
        <Failure error={orders.error} retry={() => void orders.refetch()} />
        {orders.isPending && <Empty>{t("Loading orders…")}</Empty>}
        <div className="preview-map-layout">
          <section className="panel preview-map-controls">
            <label>
              {t("Select an order")}
              <select aria-label={t("Select an order")} value={selected} onChange={(event) => setSelected(event.target.value)}>
                <option value="">{t("Choose an order")}</option>
                {orders.data?.items.map((order) => <option key={order.id} value={order.id}>{order.reference} · {order.recipient_name}</option>)}
              </select>
            </label>
            {selectedOrder && <>
              <div className="preview-map-buttons">
                <button type="button" aria-pressed={kind === "pickup"} onClick={() => setKind("pickup")}>{t("Pickup")}</button>
                <button type="button" aria-pressed={kind === "dropoff"} onClick={() => setKind("dropoff")}>{t("Destination")}</button>
              </div>
              <p><strong>{t(kind === "pickup" ? "Pickup" : "Destination")}</strong><br />{kind === "pickup" ? selectedOrder.pickup_address : selectedOrder.dropoff_address}</p>
              <p className="muted">{pins[selected]?.[kind] ? `${pins[selected]?.[kind]?.lat.toFixed(5)}, ${pins[selected]?.[kind]?.lng.toFixed(5)}` : t("No temporary pin placed.")}</p>
              {pins[selected]?.[kind] && <button type="button" onClick={removePin}>{t("Remove temporary pin")}</button>}
              <p className="muted">{t("Click the map to place or move this temporary pin.")}</p>
            </>}
            <section className="route-planner" aria-labelledby="route-heading">
              <h2 id="route-heading">{t("Route planner")}</h2>
              <p className="muted">{t("Choose 2–10 active orders. Each order contributes its next pickup or destination.")}</p>
              <p className="muted">{t("Straight-line estimate only, not road navigation; roads and traffic are not considered.")}</p>
              <p>{t("{count} / {max} selected", { count: chosenOrders.length, max: MAX_ROUTE_STOPS })}</p>
              {activeOrders.length === 0 && <p className="muted">{t("No active orders available.")}</p>}
              <div className="route-order-list">
                {activeOrders.map((order) => {
                  const stopKind = nextStopKind(order)!;
                  const checked = chosenOrders.some((item) => item.id === order.id);
                  return <div className="route-order" key={order.id}>
                    <label className="route-order-label">
                      <input type="checkbox" checked={checked} disabled={!checked && chosenOrders.length >= MAX_ROUTE_STOPS} onChange={() => toggleRouteOrder(order.id)} />
                      <span>{order.reference} · {t(stopKind === "pickup" ? "Pickup" : "Destination")}</span>
                    </label>
                    {checked && !pins[order.id]?.[stopKind] && <div className="route-missing">
                      <span>{t("Missing temporary pin")}</span>
                      <button type="button" onClick={() => { setSelected(order.id); setKind(stopKind); }}>{t("Place pin")}</button>
                    </div>}
                  </div>;
                })}
              </div>
              {chosenOrders.length > 0 && <label>
                {t("First stop")}
                <select value={first} onChange={(event) => setFirstId(event.target.value)}>
                  {chosenOrders.map((order) => <option key={order.id} value={order.id}>{order.reference} · {t(nextStopKind(order) === "pickup" ? "Pickup" : "Destination")}</option>)}
                </select>
              </label>}
              {missingOrders.length > 0 && <p role="status">{t("Place all missing next-stop pins to calculate the route.")}</p>}
              {route && <div className="route-result" aria-live="polite">
                <strong>{t("Straight-line distance: {distance} km", { distance: route.km.toFixed(1) })}</strong>
                <ol>{route.stops.map((stop) => <li key={stop.order.id}>{stop.order.reference} · {t(stop.kind === "pickup" ? "Pickup" : "Destination")}</li>)}</ol>
              </div>}
            </section>
          </section>
          <section className="panel preview-map-panel">
            {!enabled ? <div className="preview-map-placeholder">
              <strong>{t("Map preview")}</strong>
              <p>{t("Loading map tiles contacts OpenStreetMap and shares your IP address and viewed map area.")}</p>
              <button type="button" className="primary" onClick={() => setEnabled(true)}>{t("Load map")}</button>
            </div> : <div ref={host} className="preview-map-canvas" aria-label={t("Interactive map of Baku")} />}
            {tileError && <p role="status">{t("Map tiles could not be loaded. Check your internet connection.")}</p>}
          </section>
        </div>
      </>
    );
}
