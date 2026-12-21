import { useState } from "react";
import { Download } from "lucide-react";
import type { OrderProjection } from "./api";
import { csvCell, manifest, maxOrders } from "./manifest";
import { Dialog, Failure } from "./ui";
import { useTranslation } from "./Language";
import { dateText } from "./locale";

export function localizeManifestHeader(csv: string, includePrivate: boolean, t: (key: string) => string): string {
  const columns = ["Tracking reference", "Status", "Failed attempts", "Created (UTC)", "Last updated (UTC)"];
  if (includePrivate) columns.push("Recipient", "Pickup", "Destination");
  // Only replace the header; the renderer protects all order data.
  return "\uFEFF" + columns.map((column) => csvCell(t(column))).join(",") + csv.slice(csv.indexOf("\r\n"));
}

export function ExportManifest({
  data,
  disabled,
  updatedAt,
}: {
  data?: OrderProjection;
  disabled: boolean;
  updatedAt: number;
}) {
  const { t, language } = useTranslation();
  const [open, setOpen] = useState(false);
  const [includePrivate, setIncludePrivate] = useState(false);
  const [error, setError] = useState<unknown>();
  const total = data?.total ?? 0;
  const close = () => {
    setOpen(false);
    setIncludePrivate(false);
    setError(undefined);
  };
  const download = () => {
    if (disabled || !data) return;
    setError(undefined);
    try {
      const csv = localizeManifestHeader(manifest(data, includePrivate), includePrivate, t);
      const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
      try {
        const link = document.createElement("a");
        link.href = url;
        link.download = `couriertrack-orders-${new Date().toISOString().slice(0, 10)}.csv`;
        link.click();
      } finally {
        // Allow the browser to start the download before releasing the Blob.
        setTimeout(() => URL.revokeObjectURL(url), 30_000);
      }
      close();
    } catch (err) {
      setError(err);
    }
  };
  return (
    <>
      <button onClick={() => setOpen(true)} disabled={disabled || total === 0}>
        <Download /> {t("Export CSV")}
      </button>
      {open && (
        <Dialog title={t("Export orders")} close={close}>
          <div className="manifest-dialog">
            <p>{t("{total} matching orders across all pages, in the selected sort order.", { total: total.toLocaleString(language === "en" ? "en-US" : language) })}</p>
            <p className="muted">
              {t("Uses the cached list last loaded at {time}.", { time: updatedAt ? dateText(new Date(updatedAt).toISOString(), language) : t("an unknown time") })}{" "}
              {t("The list may be stale; multiple API pages are not an atomic snapshot, so concurrent changes may cause missing or inconsistent orders. Exports are not audited.")}
            </p>
            {total > maxOrders && <p role="alert">{t("Narrow the filters to 2,000 orders or fewer before exporting.")}</p>}
            {disabled && <p role="status">{t("Export is unavailable while orders are loading, refreshing, or have an error, or while search is updating.")}</p>}
            <label className="manifest-private">
              <input type="checkbox" checked={includePrivate} onChange={(event) => setIncludePrivate(event.target.checked)} />
              {t("Include recipient names and pickup and delivery addresses")}
            </label>
            <p className="muted">
              {t(includePrivate
                ? "Warning: this file contains private names and addresses. Share only with authorized people."
                : "Names and addresses are excluded. Tracking references are sensitive; keep this file private.")}
            </p>
            <Failure error={error} />
            <div className="manifest-actions">
              <button onClick={close}>{t("Cancel")}</button>
              <button className="primary" disabled={disabled || total < 1 || total > maxOrders} onClick={download}>
                <Download /> {t("Download CSV")}
              </button>
            </div>
          </div>
        </Dialog>
      )}
    </>
  );
}
