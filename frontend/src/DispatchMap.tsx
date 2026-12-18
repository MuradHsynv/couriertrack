import { useTranslation } from "./Language";
import { useState, useEffect, useRef, useMemo } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { MapPin, Search, Scan } from "lucide-react";
import {
  api,
  clearFilters,
  labels,
  refresh,
  useCouriers,
  useOrders,
  type Order,
} from "./api";
import { Details } from "./Details";
import { Badge, Failure, Pager, Title, Empty } from "./ui";
import { center, tiles, type Kind, type Stops, type Stop } from "./mapConfig";
import "./map.css";
import LiveLocations from "./LiveLocations";
import RoutePlan from "./RoutePlan";

const start = center(import.meta.env.VITE_MAP_CENTER);
const provider = tiles(
  location.hostname,
  import.meta.env.VITE_TILE_URL || "",
  import.meta.env.VITE_TILE_CREDIT || "",
);
const coords = (p: Stop): L.LatLngTuple => [p.latitude, p.longitude];
type Draft = { key: string; lat: string; lng: string; version: number };
const pinIcon = (kind: Kind, selected: boolean, preview = false) =>
  L.divIcon({
    className:
      "pin " +
      kind +
      (selected ? " selected" : "") +
      (preview ? " preview" : ""),
    html: "<span></span>",
    iconSize: [28, 36],
    iconAnchor: [14, 36],
  });
const labelsForStop = { pickup: "Pickup", dropoff: "Destination" } as const;
function fit(map: L.Map, pins: Stop[]) {
  if (!pins.length) map.setView(start, 12);
  else
    map.fitBounds(L.latLngBounds(pins.map(coords)), {
      padding: [40, 40],
      maxZoom: 16,
      animate: false,
    });
}

export default function DispatchMap() {
  const { t } = useTranslation();
  const [filters, setFilters] = useState(clearFilters);
  const [page, setPage] = useState(1);
  const [term, setTerm] = useState("");
  const [chosen, setChosen] = useState("");
  const [kind, setKind] = useState<Kind>("pickup");
  const [notice, setNotice] = useState("");
  const [detail, setDetail] = useState("");
  const [draft, setDraft] = useState<Draft>();
  const [tileError, setTileError] = useState(false);
  const [reload, setReload] = useState(0);
  const canvas = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const couriers = useCouriers();
  const orders = useOrders(filters, page, 40);
  const rows = orders.data?.items;
  const selected = rows?.find((r) => r.id === chosen) ?? rows?.[0];
  const key = selected?.id + "/" + kind;
  const params = new URLSearchParams();
  rows?.forEach((row) => params.append("order_id", row.id));
  const path = "/operations/stops?" + params;
  const points = useQuery({
    queryKey: ["stops", path],
    queryFn: () => api<Stops>(path),
    enabled: !!rows?.length,
    refetchInterval: 30000,
  });
  const pins = useMemo(
    () => Object.values(points.data ?? {}).flat(),
    [points.data],
  );
  const current = selected
    ? points.data?.[selected.id]?.find((p) => p.kind === kind)
    : undefined;
  const editable =
    !!selected &&
    !!points.data &&
    !points.error &&
    !["CANCELLED", "DELIVERED"].includes(selected.status);
  const values =
    draft?.key === key
      ? draft
      : {
          key,
          lat: current?.latitude.toString() ?? "",
          lng: current?.longitude.toString() ?? "",
          version: current?.revision ?? 0,
        };
  const save = useMutation({
    mutationFn: ({
      id,
      type,
      values,
    }: {
      id: string;
      type: Kind;
      values: Draft;
    }) =>
      api<Stop>("/orders/" + id + "/stops/" + type, "PUT", {
        latitude: Number(values.lat),
        longitude: Number(values.lng),
        expected_revision: values.version,
      }),
    onSuccess: async (_, args) => {
      await refresh();
      setDraft(undefined);
      setNotice(t(labelsForStop[args.type]) + " " + t("saved."));
    },
  });
  function reset() {
    setDraft(undefined);
    setNotice("");
    save.reset();
  }
  function choose(id: string, k: Kind) {
    reset();
    setChosen(id);
    setKind(k);
  }
  function filter(query: Partial<typeof filters>) {
    setPage(1);
    choose("", "pickup");
    setFilters((old) => ({ ...old, ...query }));
  }
  useEffect(() => {
    if (term.trim() === filters.q) return;
    const timer = setTimeout(() => {
      setPage(1);
      setDraft(undefined);
      setNotice("");
      setChosen("");
      setFilters((old) => ({ ...old, q: term.trim() }));
    }, 300);
    return () => clearTimeout(timer);
  }, [term, filters.q]);
  useEffect(() => {
    const host = canvas.current!;
    const instance = L.map(host, {
      zoomControl: false,
      worldCopyJump: true,
      attributionControl: true,
    }).setView(start, 12);
    map.current = instance;
    if (provider) {
      const credit = document.createElement("span");
      credit.textContent = provider.credit;
      L.tileLayer(provider.url, {
        maxZoom: 19,
        referrerPolicy: "origin",
        attribution:
          credit.innerHTML ||
          '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      })
        .on("tileerror", () => setTileError(true))
        .addTo(instance);
    }
    L.control.scale({ imperial: false }).addTo(instance);
    const observer = new ResizeObserver(() => instance.invalidateSize());
    observer.observe(host);
    return () => {
      observer.disconnect();
      instance.remove();
      map.current = null;
    };
  }, [reload]);
  useEffect(() => {
    const instance = map.current;
    if (!instance) return;
    const zoom = L.control
      .zoom({ zoomInTitle: t("Zoom in"), zoomOutTitle: t("Zoom out") })
      .addTo(instance);
    return () => {
      zoom.remove();
    };
  }, [reload, t]);
  const firstFit = useRef("");
  useEffect(() => {
    if (map.current && points.data && firstFit.current !== path + reload) {
      fit(map.current, pins);
      firstFit.current = path + reload;
    }
  }, [pins, points.data, path, reload]);
  useEffect(() => {
    const instance = map.current!;
    const layer = L.layerGroup().addTo(instance);
    for (const [id, stops] of Object.entries(points.data ?? {})) {
      const item = rows?.find((o) => o.id === id);
      if (!item) continue;
      for (const pin of stops) {
        const active = id === selected?.id && kind === pin.kind;
        const title = item.reference + " · " + t(labelsForStop[pin.kind]);
        L.marker(coords(pin), {
          icon: pinIcon(pin.kind, active),
          title,
          alt: title,
          zIndexOffset: active ? 500 : 0,
        })
          .on("click", () => choose(id, pin.kind))
          .addTo(layer);
      }
    }
    return () => {
      layer.remove();
    };
  }, [points.data, rows, selected?.id, kind, reload, t]);
  useEffect(() => {
    const instance = map.current!;
    if (!editable || save.isPending) return;
    const click = (e: L.LeafletMouseEvent) => {
      const point = e.latlng.wrap();
      setNotice("");
      setDraft((old) => ({
        key,
        lat: point.lat.toFixed(6),
        lng: point.lng.toFixed(6),
        version: old?.key === key ? old.version : (current?.revision ?? 0),
      }));
    };
    instance.on("click", click);
    return () => {
      instance.off("click", click);
    };
  }, [key, editable, current, save.isPending, reload]);
  useEffect(() => {
    if (
      !draft ||
      draft.key !== key ||
      !draft.lat ||
      !draft.lng ||
      Math.abs(+draft.lat) > 90 ||
      Math.abs(+draft.lng) > 180
    )
      return;
    const preview = L.marker([+draft.lat, +draft.lng], {
      icon: pinIcon(kind, true, true),
      alt: t("Unsaved location"),
      interactive: false,
      zIndexOffset: 900,
    }).addTo(map.current!);
    return () => {
      preview.remove();
    };
  }, [draft, kind, key, reload, t]);
  function focus(row: Order, k: Kind) {
    choose(row.id, k);
    const stop = points.data?.[row.id]?.find((s) => s.kind === k);
    if (stop) map.current?.panTo(coords(stop));
  }
  const error = orders.error ?? points.error ?? couriers.error;
  return (
    <>
      <Title
        name={t("Dispatch map")}
        description={t("Verify pickup and delivery locations before dispatch.")}
        action={
          <button onClick={() => fit(map.current!, pins)}>
            <Scan />
            {t("Fit pins")}
          </button>
        }
      />
      <div className="filters mapFilters">
        <label className="search">
          <Search />
          <input
            type="search"
            aria-label={t("Search reference or recipient")}
            placeholder={t("Code or recipient")}
            value={term}
            onChange={(e) => setTerm(e.target.value)}
          />
        </label>
        <select
          aria-label={t("Status")}
          value={filters.status}
          onChange={(e) => filter({ status: e.target.value })}
        >
          <option value="">{t("All statuses")}</option>
          {Object.entries(labels).map(([key, text]) => (
            <option key={key} value={key}>
              {t(text)}
            </option>
          ))}
        </select>
        <select
          aria-label={t("Courier")}
          value={filters.courier_id}
          onChange={(e) => filter({ courier_id: e.target.value })}
        >
          <option value="">{t("All couriers")}</option>
          {couriers.data?.map((c) => (
            <option value={c.id} key={c.id}>
              {c.name}
            </option>
          ))}
        </select>
      </div>
      {points.data && rows && !error && (
        <RoutePlan
          map={map}
          rows={rows}
          points={points.data}
          reload={reload}
          focus={focus}
        />
      )}
      <Failure error={error} retry={() => void refresh()} />
      {(!provider || tileError) && (
        <div role="status" className="failure">
          {provider
            ? t("Map tiles unavailable. Enter coordinates manually.")
            : t(
                "Set an HTTPS map provider and attribution to see streets. Manual entry remains available.",
              )}
          {provider && (
            <button
              onClick={() => {
                setTileError(false);
                setReload((n) => n + 1);
              }}
            >
              {t("Reload tiles")}
            </button>
          )}
        </div>
      )}
      <LiveLocations
        map={map}
        couriers={couriers.data ?? []}
        filter={filters.courier_id}
        reload={reload}
      />
      <div className="dispatch">
        <div
          className="mapCanvas"
          ref={canvas}
          aria-label={t("Delivery locations")}
        />
        <section className="panel editPin">
          {orders.isPending ? (
            <Empty>{t("Loading orders…")}</Empty>
          ) : !selected ? (
            <Empty>{t("No matching orders.")}</Empty>
          ) : (
            <>
              <label>
                {t("Selected order")}
                <select
                  value={selected.id}
                  disabled={save.isPending}
                  onChange={(e) => {
                    const row = rows?.find((r) => r.id === e.target.value);
                    if (row) focus(row, kind);
                  }}
                >
                  {rows?.map((row) => (
                    <option key={row.id} value={row.id}>
                      {row.reference} · {row.recipient_name} (
                      {points.data?.[row.id]?.length ?? 0}/2)
                    </option>
                  ))}
                </select>
              </label>
              <div>
                <Badge status={selected.status} />
              </div>
              <div className="segments">
                {(["pickup", "dropoff"] as const).map((k) => (
                  <button
                    key={k}
                    disabled={save.isPending}
                    aria-pressed={kind === k}
                    onClick={() => focus(selected, k)}
                  >
                    <MapPin />
                    {t(labelsForStop[k])}
                  </button>
                ))}
              </div>
              <div>
                <span className="muted">{t("Street address")}</span>
                <p>
                  {kind === "pickup"
                    ? selected.pickup_address
                    : selected.dropoff_address}
                </p>
              </div>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  if (editable)
                    save.mutate({ id: selected.id, type: kind, values });
                }}
              >
                <div className="segments">
                  {(["lat", "lng"] as const).map((field) => (
                    <label key={field}>
                      {field === "lat" ? t("Latitude") : t("Longitude")}
                      <input
                        type="number"
                        required
                        step="any"
                        min={field === "lat" ? -90 : -180}
                        max={field === "lat" ? 90 : 180}
                        disabled={!editable || save.isPending}
                        value={values[field]}
                        onChange={(e) => {
                          setNotice("");
                          setDraft({ ...values, [field]: e.target.value });
                        }}
                      />
                    </label>
                  ))}
                </div>
                <p className="muted">
                  {points.isLoading
                    ? t("Loading pins…")
                    : editable
                      ? t(
                          "Click the map or enter coordinates. Save to confirm.",
                        )
                      : t("This location is read-only.")}
                </p>
                <Failure
                  error={save.error}
                  retry={() => {
                    reset();
                    void points.refetch();
                  }}
                />
                {notice && (
                  <p className="success" role="status">
                    {notice}
                  </p>
                )}
                <div className="segments">
                  <button
                    className="primary"
                    disabled={!editable || save.isPending || draft?.key !== key}
                  >
                    {t("Save pin")}
                  </button>
                  <button type="button" onClick={() => setDetail(selected.id)}>
                    {t("Open order")}
                  </button>
                </div>
              </form>
            </>
          )}
        </section>
      </div>
      <div className="legend">
        <i />
        {t("Pickup")}
        <i />
        {t("Destination")}
        <span>
          {pins.length} {t("saved pins on this page")}
        </span>
      </div>
      {orders.data && (
        <Pager
          total={orders.data.total}
          page={page}
          setPage={(p) => {
            choose("", "pickup");
            setPage(p);
          }}
          size={40}
        />
      )}
      {detail && (
        <Details
          id={detail}
          close={() => setDetail("")}
          max={orders.data?.max_attempts ?? 3}
          notify={setNotice}
        />
      )}
    </>
  );
}
