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
import { api, dateText, queryClient, type Status, type Page } from "./api";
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
};
const mailState = {
  queued: "Email queued",
  sending: "Sending email",
  sent: "Email accepted",
  dead: "Email failed",
};

export default function Inbox() {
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
        name="Notifications"
        description="Delivery updates for your team. Read status is personal."
      />
      {notice && (
        <p className="success" role="status">
          {notice}
        </p>
      )}
      <section className="panel inbox">
        <div className="switchInbox" role="group" aria-label="Show updates">
          {[false, true].map((value) => (
            <button
              key={String(value)}
              aria-pressed={value === unread}
              onClick={() => {
                setUnread(value);
                setOffset(0);
              }}
            >
              {value ? "Unread" : "All updates"}
            </button>
          ))}
        </div>
        <Failure error={inbox.error} retry={() => void inbox.refetch()} />
        <Failure error={mark.error} />
        {inbox.isPending && (
          <p role="status" className="skeleton">
            Loading updates…
          </p>
        )}
        {inbox.data?.length === 0 && (
          <Empty>
            {offset
              ? "No older updates."
              : unread
                ? "You're all caught up."
                : "New order activity will appear here."}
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
                  <strong>{actions[item.status]}</strong>
                  <div className="muted">
                    Update #{item.event_id} ·{" "}
                    <time dateTime={item.at}>{dateText(item.at)}</time>
                  </div>
                </div>
                <Badge status={item.status} />
                <span
                  className={item.state === "dead" ? "mailFailed" : "muted"}
                >
                  {mailState[item.state]}
                </span>
                <div className="noticeActions">
                  <button
                    className="link"
                    onClick={() => setSelected(item.order_id)}
                  >
                    View order
                  </button>
                  {item.read ? (
                    <span className="muted">
                      <Check size={16} /> Read
                    </span>
                  ) : (
                    <button
                      disabled={mark.isPending}
                      onClick={() => mark.mutate(item.event_id)}
                    >
                      Mark read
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
              <ArrowLeft /> Newer
            </button>
            <span>Page {offset / 25 + 1}</span>
            <button
              disabled={inbox.data?.length !== 25}
              onClick={() => setOffset(offset + 25)}
            >
              Older <ArrowRight />
            </button>
          </footer>
        )}
      </section>
      {selected && limits.isPending && <p role="status">Opening order…</p>}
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
