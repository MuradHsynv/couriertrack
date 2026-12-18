import { dateText } from "./locale";
import { useTranslation } from "./Language";
import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  ArrowLeft,
  ArrowRight,
  Check,
  Mail,
  MailCheck,
  MailWarning,
} from "lucide-react";
import { api, queryClient, type Status, type Page } from "./api";
import { Details } from "./Details";
import { Badge, Empty, Failure, Title } from "./ui";
import "./inbox.css";

type Notice = {
  event_id: number;
  order_id: string;
  status: Status;
  at: string;
  state: "queued" | "sending" | "sent" | "dead";
  read: boolean;
};
const actions = {
  CREATED: "Order created",
  ASSIGNED: "Courier assigned",
  PICKED_UP: "Parcel collected",
  IN_TRANSIT: "Delivery started",
  DELIVERED: "Parcel delivered",
  FAILED: "Delivery attempt failed",
  CANCELLED: "Order cancelled",
} as const;
const mailState = {
  queued: "Email queued",
  sending: "Sending email",
  sent: "Email accepted",
  dead: "Email failed",
} as const;

export default function Inbox() {
  const { t, language } = useTranslation();
  const [unread, setUnread] = useState(false);
  const [offset, setOffset] = useState(0);
  const [selected, setSelected] = useState<string>();
  const [notice, setNotice] = useState("");
  const inbox = useQuery({
    queryKey: ["notifications", unread, offset],
    queryFn: () =>
      api<Notice[]>("/notifications?unread=" + unread + "&offset=" + offset),
    refetchInterval: offset === 0 ? 20000 : false,
  });
  const limits = useQuery({
    queryKey: ["order-limits"],
    queryFn: () => api<Page>("/operations/orders?limit=1"),
    enabled: !!selected,
  });
  const mark = useMutation({
    mutationFn: (id: number) => api("/notifications/" + id + "/read", "POST"),
    onSuccess: async () => {
      if (unread && offset > 0 && inbox.data?.length === 1)
        setOffset(offset - 25);
      await queryClient.invalidateQueries({ queryKey: ["notifications"] });
    },
  });
  return (
    <>
      <Title
        name={t("Notifications")}
        description={t(
          "Delivery updates for your team. Read status is personal.",
        )}
      />
      {notice && (
        <p className="success" role="status">
          {notice}
        </p>
      )}
      <section className="panel inbox">
        <div
          className="switchInbox"
          role="group"
          aria-label={t("Show updates")}
        >
          {[false, true].map((value) => (
            <button
              key={String(value)}
              aria-pressed={value === unread}
              onClick={() => {
                setUnread(value);
                setOffset(0);
              }}
            >
              {value ? t("Unread") : t("All updates")}
            </button>
          ))}
        </div>
        <Failure error={inbox.error} retry={() => void inbox.refetch()} />
        <Failure error={mark.error} />
        {inbox.isPending && (
          <p role="status" className="skeleton">
            {t("Loading updates…")}
          </p>
        )}
        {inbox.data?.length === 0 && (
          <Empty>
            {offset
              ? t("No older updates.")
              : unread
                ? t("You're all caught up.")
                : t("New order activity will appear here.")}
          </Empty>
        )}
        <ul>
          {inbox.data?.map((item) => {
            const Icon =
              item.state === "dead"
                ? MailWarning
                : item.read
                  ? MailCheck
                  : Mail;
            return (
              <li key={item.event_id} data-read={item.read}>
                <span className="mailIcon" aria-hidden="true">
                  <Icon size={20} />
                </span>
                <div className="message">
                  <strong>{t(actions[item.status])}</strong>
                  <div className="muted">
                    {t("Update #")}
                    {item.event_id} ·{" "}
                    <time dateTime={item.at}>
                      {dateText(item.at, language)}
                    </time>
                  </div>
                </div>
                <Badge status={item.status} />
                <span
                  className={item.state === "dead" ? "mailFailed" : "muted"}
                >
                  {t(mailState[item.state])}
                </span>
                <div className="noticeActions">
                  <button
                    className="link"
                    onClick={() => setSelected(item.order_id)}
                  >
                    {t("View order")}
                  </button>
                  {item.read ? (
                    <span className="muted">
                      <Check size={16} /> {t("Read")}
                    </span>
                  ) : (
                    <button
                      disabled={mark.isPending}
                      onClick={() => mark.mutate(item.event_id)}
                    >
                      {t("Mark read")}
                    </button>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
        {(offset > 0 || inbox.data?.length === 25) && (
          <footer className="pager">
            <button
              disabled={!offset || inbox.isPending}
              onClick={() => setOffset(offset - 25)}
            >
              <ArrowLeft /> {t("Newer")}
            </button>
            <span>
              {t("Page")} {offset / 25 + 1}
            </span>
            <button
              disabled={inbox.data?.length !== 25}
              onClick={() => setOffset(offset + 25)}
            >
              {t("Older")} <ArrowRight />
            </button>
          </footer>
        )}
      </section>
      {selected && limits.isPending && (
        <p role="status">{t("Opening order…")}</p>
      )}
      {selected && (
        <Failure error={limits.error} retry={() => void limits.refetch()} />
      )}
      {selected && limits.data && (
        <Details
          id={selected}
          max={limits.data.max_attempts}
          notify={setNotice}
          close={() => setSelected(undefined)}
        />
      )}
    </>
  );
}
