import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Copy, RefreshCw } from "lucide-react";
import { api, labels, type Status } from "./api";
import { dateText } from "./locale";
import { useTranslation } from "./Language";
import { Badge, Failure, Title } from "./ui";
import SavedParcels from "./SavedParcels";
import { normalizeReference, trackingUrl } from "./saved-parcels";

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
  const { t, language } = useTranslation();
  const [params, setParams] = useSearchParams();
  const rawReference = params.get("ref")?.trim() ?? "";
  const reference = normalizeReference(rawReference);
  const [copyState, setCopyState] = useState<{ reference: string; message: string; manualUrl?: string }>();
  const result = useQuery({
    queryKey: ["parcel", reference],
    queryFn: () => api<PublicParcel>("/track/" + encodeURIComponent(reference!)),
    enabled: !!reference,
    staleTime: 0,
    gcTime: 0,
  });
  const item = reference && result.isSuccess && !result.error &&
    normalizeReference(result.data.reference) === reference ? result.data : undefined;
  const copyMessage = copyState?.reference === reference ? copyState : undefined;
  return (
    <section className="tracking">
      <Title
        name="Track parcel"
        description="Enter the tracking reference provided by the sender."
      />
      <form
        key={rawReference}
        className="inlineForm"
        onSubmit={(e) => {
          e.preventDefault();
          const value = String(new FormData(e.currentTarget).get("code"))
            .trim()
            .toUpperCase();
          setCopyState(undefined);
          if (value === reference) void result.refetch();
          else setParams({ ref: value });
        }}
      >
        <input
          aria-label={t("Tracking reference")}
          name="code"
          placeholder="CT-XXXXXX"
          defaultValue={rawReference}
          maxLength={9}
          pattern="[Cc][Tt]-[A-Za-z0-9]{6}"
          required
        />
        <button className="primary" disabled={result.isFetching}>
          {t(result.isFetching ? "Looking up…" : "Track parcel")}
        </button>
      </form>
      {rawReference && !reference && <p role="alert">{t("Enter a valid reference in the format CT-XXXXXX.")}</p>}
      {reference && <Failure error={result.error} retry={() => void result.refetch()} />}
      {item && reference && (
        <article className="panel">
          <div className="flex items-center justify-between gap-3 flex-wrap">
            <h2>{item.reference}</h2>
            <Badge status={item.status} />
          </div>
          <p className="my-4">{t(descriptions[item.status])}</p>
          <ol className="timeline">
            {item.events.map((e, i) => (
              <li key={i}>
                <strong>
                  {t(e.to_status === "CREATED"
                    ? "Order registered"
                    : labels[e.to_status])}
                </strong>
                <p>{dateText(e.at, language)} · {t("Baku")}</p>
              </li>
            ))}
          </ol>
          <div className="flex gap-2 flex-wrap">
            <button
              onClick={async () => {
                const url = trackingUrl(reference, window.location.href);
                try {
                  await navigator.clipboard.writeText(url);
                  setCopyState({ reference, message: "Tracking link copied." });
                } catch {
                  setCopyState({ reference, message: "Clipboard unavailable. Select and copy the tracking link below.", manualUrl: url });
                }
              }}
            >
              <Copy />
              {t("Copy link")}
            </button>
            <button
              disabled={result.isFetching}
              onClick={() => void result.refetch()}
            >
              <RefreshCw />
              {t("Refresh")}
            </button>
          </div>
          <p role="status">{copyMessage && t(copyMessage.message)}</p>
          {copyMessage?.manualUrl && (
            <label className="tracking-copy-fallback">
              {t("Tracking link")}
              <input readOnly value={copyMessage.manualUrl} onFocus={(event) => event.currentTarget.select()} />
            </label>
          )}
        </article>
      )}
      <SavedParcels reference={item ? reference ?? undefined : undefined} />
    </section>
  );
}
