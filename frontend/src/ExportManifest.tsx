import { orderCount } from "./locale";
import { useTranslation } from "./Language";
import { useEffect, useRef, useState } from "react";
import { Download } from "lucide-react";
import type { Filters } from "./api";
import { collectOrders, manifest, maxOrders } from "./manifest";
import { Dialog, Failure } from "./ui";

export function ExportManifest({
  filters,
  total,
  disabled,
}: {
  filters: Filters;
  total: number;
  disabled: boolean;
}) {
  const { t, language } = useTranslation();
  const [open, setOpen] = useState(false);
  const [addresses, setAddresses] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<unknown>();
  const current = useRef<AbortController | null>(null);
  useEffect(() => () => current.current?.abort(), []);
  const close = () => {
    current.current?.abort();
    setOpen(false);
    setPending(false);
    setAddresses(false);
    setError(undefined);
  };
  async function download() {
    const controller = new AbortController();
    current.current = controller;
    setPending(true);
    setError(undefined);
    try {
      const rows = await collectOrders(filters, total, controller.signal);
      if (controller.signal.aborted) return;
      const url = URL.createObjectURL(
        new Blob([manifest(rows, addresses, language)], {
          type: "text/csv;charset=utf-8",
        }),
      );
      const link = document.createElement("a");
      link.href = url;
      link.download =
        "couriertrack-orders-" + new Date().toISOString().slice(0, 10) + ".csv";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
      close();
    } catch (err) {
      if (!controller.signal.aborted) {
        setPending(false);
        setError(err);
      }
    }
  }
  return (
    <>
      <button onClick={() => setOpen(true)} disabled={disabled || total === 0}>
        <Download />
        {t("Export")}
      </button>
      {open && (
        <Dialog title={t("Export orders")} close={close}>
          <div className="grid gap-4 text-left">
            <p>
              <strong>{orderCount(total, language)}</strong>{" "}
              {t("across all pages matching your filters.")}
            </p>
            {total > maxOrders ? (
              <p role="alert">
                {t("Narrow the filters to 2,000 orders or fewer.")}
              </p>
            ) : (
              <>
                <label>
                  {t("CSV contents")}
                  <select
                    value={addresses ? "addresses" : "summary"}
                    onChange={(e) =>
                      setAddresses(e.target.value === "addresses")
                    }
                    disabled={pending}
                  >
                    <option value="summary">
                      {t("Tracking references and status")}
                    </option>
                    <option value="addresses">
                      {t("Include recipients and addresses")}
                    </option>
                  </select>
                </label>
                <p className="muted">
                  {addresses
                    ? t(
                        "This file includes private delivery details. Share it only with authorized staff.",
                      )
                    : t(
                        "Includes tracking references, failed attempts and UTC timestamps. Keep the file private.",
                      )}
                </p>
                <Failure error={error} />
                <div className="flex flex-wrap gap-2 justify-end">
                  <button onClick={close}>{t("Cancel")}</button>
                  <button
                    className="primary"
                    disabled={pending || disabled || !total}
                    onClick={() => void download()}
                  >
                    <Download />
                    {pending ? t("Preparing…") : t("Download CSV")}
                  </button>
                </div>
              </>
            )}
          </div>
        </Dialog>
      )}
    </>
  );
}
