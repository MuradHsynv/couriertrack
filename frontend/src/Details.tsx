import { dateText } from "./locale";
import { useTranslation } from "./Language";
import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery, useMutation } from "@tanstack/react-query";
import {
  api,
  ApiError,
  labels,
  refresh,
  steps,
  useCouriers,
  type Order,
  type Status,
  type EventRow,
} from "./api";
import { Dialog, Badge, Failure, Empty } from "./ui";

const action = {
  CREATED: "Unassign courier",
  ASSIGNED: "Assign courier",
  PICKED_UP: "Confirm pickup",
  IN_TRANSIT: "Start delivery",
  DELIVERED: "Mark delivered",
  FAILED: "Record failed attempt",
  CANCELLED: "Cancel order",
} as const;
export function Details({
  id,
  max,
  close,
  notify,
}: {
  id: string;
  max: number;
  close: () => void;
  notify: (value: string) => void;
}) {
  const { t, language } = useTranslation();
  const path = "/orders/" + id;
  const order = useQuery({
    queryKey: ["order", id],
    queryFn: () => api<Order>(path),
    staleTime: 0,
  });
  const history = useQuery({
    queryKey: ["history", id],
    queryFn: () => api<EventRow[]>(path + "/history"),
    staleTime: 0,
  });
  const couriers = useCouriers();
  const [courier, setCourier] = useState("");
  const [note, setNote] = useState("");
  const [confirm, setConfirm] = useState<Status>();
  const update = useMutation({
    mutationFn: async ({
      target,
      version,
    }: {
      target: Status;
      version: number;
    }) => {
      const payload = { expected_version: version, note: note.trim() || null };
      return target === "ASSIGNED"
        ? api<Order>(path + "/assign", "POST", {
            ...payload,
            courier_id: courier,
          })
        : api<Order>(path + "/status", "POST", {
            ...payload,
            to_status: target,
          });
    },
    onSuccess: async (data) => {
      setNote("");
      setConfirm(undefined);
      setCourier("");
      await refresh();
      notify(data.reference + " · " + t(labels[data.status]));
    },
    onError: () => setConfirm(undefined),
  });
  const item = order.data;
  const conflict =
    update.error instanceof ApiError &&
    update.error.code === "VERSION_CONFLICT";
  const choices = item ? steps(item.status, item.delivery_attempts, max) : [];
  return (
    <Dialog title={item?.reference ?? t("Order details")} close={close}>
      <Failure error={order.error} retry={() => void order.refetch()} />
      {order.isPending && <Empty>{t("Loading order…")}</Empty>}
      {item && (
        <>
          <div className="flex items-center justify-between flex-wrap gap-2 mb-4">
            <Badge status={item.status} />
            <span className="muted">
              {t("Failed attempts")} {item.delivery_attempts} / {max}
            </span>
          </div>
          <dl>
            {[
              [t("Recipient"), item.recipient_name],
              [t("Pickup"), item.pickup_address],
              [t("Destination"), item.dropoff_address],
              [
                t("Courier"),
                couriers.data?.find((c) => c.id === item.courier_id)?.name ??
                  (item.courier_id ? t("Loading…") : t("Unassigned")),
              ],
            ].map(([key, value]) => (
              <div key={key}>
                <dt>{key}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
          <Link
            className="parcelLink"
            to={"/tracking?ref=" + encodeURIComponent(item.reference)}
          >
            {t("Track this parcel →")}
          </Link>
          <Failure
            error={couriers.error}
            retry={() => void couriers.refetch()}
          />
          {choices.length > 0 && (
            <section className="flow">
              {item.status === "CREATED" && (
                <label>
                  {t("Assign to")}
                  <select
                    value={courier}
                    onChange={(e) => setCourier(e.target.value)}
                  >
                    <option value="">{t("Choose active courier")}</option>
                    {couriers.data
                      ?.filter((c) => c.is_active)
                      .map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.name} · {c.phone}
                        </option>
                      ))}
                  </select>
                </label>
              )}
              <label>
                {t("Internal note (optional)")}
                <input
                  maxLength={500}
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                />
              </label>
              <Failure error={update.error} />
              {conflict ? (
                <button
                  onClick={async () => {
                    await refresh();
                    update.reset();
                  }}
                >
                  {t("Refresh order")}
                </button>
              ) : confirm ? (
                <div className="flex gap-2 flex-wrap">
                  <button
                    className="danger"
                    disabled={update.isPending}
                    onClick={() =>
                      update.mutate({ target: confirm, version: item.version })
                    }
                  >
                    {t("Confirm ·")} {t(action[confirm])}
                  </button>
                  <button onClick={() => setConfirm(undefined)}>
                    {t("Go back")}
                  </button>
                </div>
              ) : (
                <div className="flex gap-2 flex-wrap">
                  {choices.map((target, i) => (
                    <button
                      key={target}
                      className={
                        target === "CANCELLED"
                          ? "danger"
                          : i === 0
                            ? "primary"
                            : ""
                      }
                      disabled={
                        update.isPending ||
                        order.isFetching ||
                        (target === "ASSIGNED" && !courier)
                      }
                      onClick={() =>
                        [
                          "CANCELLED",
                          "FAILED",
                          "DELIVERED",
                          "CREATED",
                        ].includes(target)
                          ? setConfirm(target)
                          : update.mutate({ target, version: item.version })
                      }
                    >
                      {target === "IN_TRANSIT" && item.status === "FAILED"
                        ? t("Retry delivery")
                        : t(action[target])}
                    </button>
                  ))}
                </div>
              )}
            </section>
          )}
          <h3>{t("Delivery history")}</h3>
          <Failure error={history.error} retry={() => void history.refetch()} />
          {history.isPending && <Empty>{t("Loading history…")}</Empty>}
          <ol className="timeline">
            {history.data?.map((event, i) => (
              <li key={i}>
                <strong>
                  {event.to_status === "CREATED" && i === 0
                    ? t("Order created")
                    : t(labels[event.to_status])}
                </strong>
                <p>
                  {dateText(event.created_at, language)} · {event.actor}
                </p>
                {event.note && <span>{event.note}</span>}
              </li>
            ))}
          </ol>
        </>
      )}
    </Dialog>
  );
}
