import { useState, useEffect, useMemo, type RefObject } from "react";
import L from "leaflet";
import type { Order } from "./api";
import type { Kind, Stops } from "./mapConfig";
import { optimize } from "./route";
export default function RoutePlan({
  rows,
  points,
  map,
  focus,
  reload,
}: {
  rows: Order[];
  points: Stops;
  map: RefObject<L.Map | null>;
  focus: (o: Order, k: Kind) => void;
  reload: number;
}) {
  const [open, setOpen] = useState(false);
  const [start, setStart] = useState("");
  const [skip, setSkip] = useState<string[]>([]);
  const active = rows.filter(
    (o) => !["DELIVERED", "CANCELLED"].includes(o.status),
  );
  const pins = useMemo(
    () =>
      rows.flatMap((o) => {
        if (["DELIVERED", "CANCELLED"].includes(o.status)) return [];
        const kind: Kind = ["ASSIGNED", "CREATED"].includes(o.status)
          ? "pickup"
          : "dropoff";
        const pin = points[o.id]?.find((p) => p.kind === kind);
        return pin ? [{ ...pin, order: o }] : [];
      }),
    [rows, points],
  );
  const plan = useMemo(() => {
    const selected = pins.filter((p) => !skip.includes(p.order.id));
    selected.sort(
      (a, b) => Number(b.order.id === start) - Number(a.order.id === start),
    );
    return selected.length <= 10 ? optimize(selected) : null;
  }, [pins, skip, start]);
  useEffect(() => {
    if (!map.current || !open || !plan || plan.stops.length < 2) return;
    const line = L.polyline(
      plan.stops.map((p) => [p.latitude, p.longitude] as L.LatLngTuple),
      { color: "#ce3d10", dashArray: "6 6", weight: 3, interactive: false },
    ).addTo(map.current);
    map.current.fitBounds(line.getBounds(), { padding: [40, 40], maxZoom: 16 });
    return () => {
      line.remove();
    };
  }, [map, open, plan, reload]);
  return (
    <details
      className="mb-4 border-y border-[var(--border)] py-3"
      onToggle={(e) => setOpen(e.currentTarget.open)}
    >
      <summary className="cursor-pointer font-semibold">
        Plan stop sequence · {pins.length} pinned
      </summary>
      <p className="muted my-3 text-sm">
        Next pickup or drop-off for each open order on this page.{" "}
        {active.length - pins.length} missing pins. Filter by courier for a
        single run.
      </p>
      {pins.length > 0 && (
        <>
          <div className="flex flex-wrap gap-2 my-2">
            {pins.map((p) => (
              <button
                key={p.order.id}
                aria-pressed={!skip.includes(p.order.id)}
                className={
                  skip.includes(p.order.id) ? "line-through muted" : ""
                }
                onClick={() =>
                  setSkip(
                    skip.includes(p.order.id)
                      ? skip.filter((i) => i !== p.order.id)
                      : [...skip, p.order.id],
                  )
                }
              >
                {p.order.reference}
              </button>
            ))}
          </div>
          {plan && plan.stops.length > 1 ? (
            <>
              <label>
                First stop
                <select
                  value={plan.stops[0].order.id}
                  onChange={(e) => setStart(e.target.value)}
                >
                  {plan.stops.map((p) => (
                    <option key={p.order.id} value={p.order.id}>
                      {p.order.reference}
                    </option>
                  ))}
                </select>
              </label>
              <p className="mt-3">
                <b>{plan.km.toFixed(1)} km</b> · shortest straight-line
                sequence, excludes roads and traffic.
              </p>
              <ol>
                {plan.stops.map((p, i) => (
                  <li key={p.order.id}>
                    <button
                      className="link text-left"
                      onClick={() => focus(p.order, p.kind)}
                    >
                      {i + 1}. {p.order.reference} ·{" "}
                      {p.kind === "pickup"
                        ? p.order.pickup_address
                        : p.order.dropoff_address}
                    </button>
                  </li>
                ))}
              </ol>
            </>
          ) : (
            <p>Select 2–10 stops to optimize.</p>
          )}
        </>
      )}
    </details>
  );
}
