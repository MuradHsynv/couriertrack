import { dateText } from "./locale";
import { useTranslation, LanguagePicker } from "./Language";
import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { ChevronsRight, Navigation } from "lucide-react";
import { api, refresh, steps, type Order, type Status } from "./api";
import { Logout, type Profile } from "./Session";
import { Badge, Dialog, Empty, Failure } from "./ui";
import "./courier.css";
import Sharing from "./Sharing";

const actions = {
  PICKED_UP: "Confirm pickup",
  IN_TRANSIT: "Start delivery",
  DELIVERED: "Mark delivered",
  FAILED: "Record failed attempt",
} as const;
type Action = keyof typeof actions;
const permitted = (key: Status): key is Action => Object.hasOwn(actions, key);
type Deliveries = { items: Order[]; max_attempts: number };

export default function CourierMobile({ user }: { user: Profile }) {
  const { t, language } = useTranslation();
  const [completed, setCompleted] = useState(false);
  const [page, setPage] = useState(0);
  const [notice, setNotice] = useState("");
  const [selection, setSelection] = useState<{ item: Order; action: Action }>();
  const query = useQuery({
    queryKey: ["deliveries", user.id, completed, page],
    queryFn: () =>
      api<Deliveries>(
        "/my-deliveries?completed=" +
          completed +
          "&limit=11&offset=" +
          page * 10,
      ),
    refetchInterval: 20000,
  });
  const update = useMutation({
    mutationFn: ({
      item,
      action,
      note,
    }: {
      item: Order;
      action: Action;
      note: string;
    }) =>
      api<Order>("/my-deliveries/" + item.id + "/status", "POST", {
        expected_version: item.version,
        to_status: action,
        note: note.trim() || null,
      }),
    onSuccess: async (item) => {
      setSelection(undefined);
      setNotice(
        item.reference +
          (item.status === "DELIVERED"
            ? " " + t("delivered.")
            : " " + t("updated.")),
      );
      await refresh();
    },
  });
  const items = query.data?.items;
  return (
    <div className="app driver">
      <div className="publicNav">
        <div className="brand">
          <ChevronsRight />
          CourierTrack
        </div>
        <LanguagePicker />
        <Logout user={user} />
      </div>
      <div className="driverContent">
        <h1>{t("My deliveries")}</h1>
        <p className="muted">
          {t("Signed in as")} {user.login}
        </p>
        <Sharing />
        <div className="toggleView">
          {[
            language === "en" ? "Active" : t("Active deliveries"),
            t("Completed"),
          ].map((tab, index) => (
            <button
              key={tab}
              aria-pressed={completed === !!index}
              onClick={() => {
                setCompleted(!!index);
                setPage(0);
                setNotice("");
              }}
            >
              {tab}
            </button>
          ))}
        </div>
        {notice && (
          <p role="status" className="success">
            {notice}
          </p>
        )}
        <Failure error={query.error} retry={() => void query.refetch()} />
        {query.isPending && <Empty>{t("Checking your assignments…")}</Empty>}
        {items?.length === 0 && (
          <Empty>
            {completed
              ? t("No completed deliveries on this page.")
              : t("No active assignments on this page.")}
          </Empty>
        )}
        {items?.slice(0, 10).map((item) => {
          const pickup = item.status === "ASSIGNED";
          const address = pickup ? item.pickup_address : item.dropoff_address;
          const allowed = steps(
            item.status,
            item.delivery_attempts,
            query.data!.max_attempts,
          ).filter(permitted);
          return (
            <section key={item.id} className="panel stopCard">
              <div className="flex justify-between gap-3 items-center">
                <h2>{item.reference}</h2>
                <Badge status={item.status} />
              </div>
              <h3>{item.recipient_name}</h3>
              <dl>
                <div>
                  <dt>{t("Pickup")}</dt>
                  <dd>{item.pickup_address}</dd>
                </div>
                <div>
                  <dt>{t("Destination")}</dt>
                  <dd>{item.dropoff_address}</dd>
                </div>
              </dl>
              {completed ? (
                <p className="muted">
                  {t("Delivered")} {dateText(item.updated_at, language)}{" "}
                  {t("· Baku")}
                </p>
              ) : (
                <>
                  <a
                    className="directions"
                    target="_blank"
                    rel="noreferrer"
                    href={
                      "https://www.google.com/maps/dir/?api=1&destination=" +
                      encodeURIComponent(address)
                    }
                  >
                    <Navigation size={17} />
                    {pickup
                      ? t("Navigate to pickup")
                      : t("Navigate to destination")}
                  </a>
                  {item.status === "FAILED" && (
                    <p className="muted">
                      {t("Failed attempts")} {item.delivery_attempts} /{" "}
                      {query.data?.max_attempts}.{" "}
                      {allowed.length
                        ? ""
                        : t("Contact dispatch for next steps.")}
                    </p>
                  )}
                  <div className="driverActions">
                    {allowed.map((action) => (
                      <button
                        key={action}
                        disabled={update.isPending}
                        className={action === "FAILED" ? "danger" : "primary"}
                        onClick={() => {
                          update.reset();
                          setSelection({ item, action });
                        }}
                      >
                        {action === "IN_TRANSIT" && item.status === "FAILED"
                          ? t("Retry delivery")
                          : t(actions[action])}
                      </button>
                    ))}
                  </div>
                </>
              )}
            </section>
          );
        })}
        <div className="flex justify-between gap-2 mt-5">
          <button disabled={!page} onClick={() => setPage((n) => n - 1)}>
            {t("Previous")}
          </button>
          <button onClick={() => void query.refetch()}>{t("Refresh")}</button>
          <button
            disabled={!items || items.length < 11}
            onClick={() => setPage((n) => n + 1)}
          >
            {t("Next")}
          </button>
        </div>
      </div>
      {selection && (
        <Dialog
          title={t(actions[selection.action])}
          close={() => setSelection(undefined)}
        >
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const note = String(
                new FormData(e.currentTarget).get("note") ?? "",
              );
              update.mutate({ ...selection, note });
            }}
          >
            <p>
              {selection.item.reference} · {selection.item.recipient_name}
            </p>
            <label>
              {selection.action === "FAILED"
                ? t("Failure reason")
                : t("Delivery note (optional)")}
              <input
                name="note"
                required={selection.action === "FAILED"}
                maxLength={500}
              />
            </label>
            <Failure error={update.error} />
            {update.error ? (
              <button
                type="button"
                onClick={() => {
                  setSelection(undefined);
                  void query.refetch();
                }}
              >
                {t("Refresh assignments")}
              </button>
            ) : (
              <button className="primary" disabled={update.isPending}>
                {t("Confirm")}
              </button>
            )}
          </form>
        </Dialog>
      )}
    </div>
  );
}
