import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Copy, RefreshCw } from "lucide-react";
import { api, ApiError, dateText, labels, type Status } from "./api";
import { Badge, Failure, Title } from "./ui";

type PublicParcel = {
  reference: string;
  status: Status;
  events: { to_status: Status; at: string }[];
};
const descriptions: Record<Status, string> = {
  CREATED: "The sender has registered your parcel.",
  ASSIGNED: "A courier has been assigned to collect your parcel.",
  PICKED_UP: "The courier has collected your parcel.",
  IN_TRANSIT: "Your parcel is on its way.",
  DELIVERED: "Your parcel has been delivered.",
  FAILED:
    "The delivery attempt was unsuccessful. Contact the sender for next steps.",
  CANCELLED: "This shipment has been cancelled.",
};

export default function Tracking() {
  const [params, setParams] = useSearchParams();
  const reference = params.get("ref")?.trim() ?? "";
  const [message, setMessage] = useState("");
  const result = useQuery({
    queryKey: ["parcel", reference],
    queryFn: () => api<PublicParcel>("/track/" + encodeURIComponent(reference)),
    enabled: !!reference,
    staleTime: 0,
    gcTime: 0,
  });
  const item = result.data;
  return (
    <section className="tracking">
      <Title
        name="Track parcel"
        description="Enter the tracking reference provided by the sender."
      />
      <form
        key={reference}
        className="inlineForm"
        onSubmit={(e) => {
          e.preventDefault();
          const value = String(new FormData(e.currentTarget).get("code"))
            .trim()
            .toUpperCase();
          setMessage("");
          if (value === reference) void result.refetch();
          else setParams({ ref: value });
        }}
      >
        <input
          aria-label="Tracking reference"
          name="code"
          placeholder="CT-XXXXXX"
          defaultValue={reference}
          maxLength={64}
          pattern="[A-Za-z0-9\-]+"
          required
        />
        <button className="primary" disabled={result.isFetching}>
          {result.isFetching ? "Looking up…" : "Track parcel"}
        </button>
      </form>
      {result.error instanceof ApiError && result.error.status === 429 ? (
        <p className="failure" role="alert">
          Too many tracking requests. Wait a few seconds and try again.
        </p>
      ) : (
        <Failure error={result.error} retry={() => void result.refetch()} />
      )}
      {item && !result.error && (
        <article className="panel">
          <div className="flex items-center justify-between gap-3 flex-wrap">
            <h2>{item.reference}</h2>
            <Badge status={item.status} />
          </div>
          <p className="my-4">{descriptions[item.status]}</p>
          <ol className="timeline">
            {item.events.map((e, i) => (
              <li key={i}>
                <strong>
                  {e.to_status === "CREATED"
                    ? "Order registered"
                    : labels[e.to_status]}
                </strong>
                <p>{dateText(e.at)} · Baku</p>
              </li>
            ))}
          </ol>
          <div className="flex gap-2 flex-wrap">
            <button
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(location.href);
                  setMessage("Tracking link copied.");
                } catch {
                  setMessage("Copy the link from your address bar.");
                }
              }}
            >
              <Copy />
              Copy link
            </button>
            <button
              disabled={result.isFetching}
              onClick={() => void result.refetch()}
            >
              <RefreshCw />
              Refresh
            </button>
          </div>
          <p role="status">{message}</p>
        </article>
      )}
    </section>
  );
}
