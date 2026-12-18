import { errorMessages } from "./messages";
import { ApiError } from "./api";
import { useTranslation } from "./Language";
import { useEffect, useRef, type ReactNode } from "react";
import { X, AlertCircle, ArrowLeft, ArrowRight } from "lucide-react";
import { labels, type Status } from "./api";

export function Dialog({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
}) {
  const { t } = useTranslation();
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const el = ref.current!;
    el.showModal();
    return () => el.close();
  }, []);
  return (
    <dialog ref={ref} aria-labelledby="modal-title" onCancel={close}>
      <div className="flex items-center justify-between gap-3 mb-5">
        <h2 id="modal-title">{title}</h2>
        <button className="icon" aria-label={t("Close")} onClick={close}>
          <X />
        </button>
      </div>
      {children}
    </dialog>
  );
}
export function Badge({ status }: { status: Status }) {
  const { t } = useTranslation();
  return (
    <span className={"badge " + status}>
      <i />
      {labels[status] ? t(labels[status]) : status}
    </span>
  );
}
export function Failure({
  error,
  retry,
}: {
  error: unknown;
  retry?: () => void;
}) {
  const { t, language } = useTranslation();
  if (!error) return null;
  return (
    <div className="failure" role="alert">
      <AlertCircle size={18} />
      <span>
        {language === "en"
          ? error instanceof Error
            ? error.message
            : String(error)
          : error instanceof ApiError
            ? t(
                errorMessages[error.code] ??
                  "Service unavailable. Please try again.",
              )
            : error instanceof Error &&
                error.message.startsWith("The order list changed")
              ? t("The order list changed. Refresh your orders and try again.")
              : t("Service unavailable. Please try again.")}
      </span>
      {retry && <button onClick={retry}>{t("Retry")}</button>}
    </div>
  );
}
export function Empty({ children }: { children: ReactNode }) {
  return (
    <p className="empty" role="status">
      {children}
    </p>
  );
}
export function Title({
  name,
  description,
  action,
}: {
  name: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <header className="title">
      <div>
        <h1>{name}</h1>
        <p>{description}</p>
      </div>
      {action}
    </header>
  );
}
export function Pager({
  total,
  page,
  setPage,
  size,
}: {
  total: number;
  page: number;
  setPage: (p: number) => void;
  size: number;
}) {
  const { t } = useTranslation();
  const pages = Math.max(1, Math.ceil(total / size));
  const start = Math.max(1, Math.min(page - 2, pages - 4));
  return (
    <footer className="pager">
      <span>
        {total
          ? t("Showing {first}–{last} of {total} orders", {
              first: Math.min(total, (page - 1) * size + 1),
              last: Math.min(total, page * size),
              total,
            })
          : t("0 orders")}
      </span>
      <div className="flex gap-1">
        <button
          aria-label={t("Previous page")}
          disabled={page <= 1}
          onClick={() => setPage(page - 1)}
        >
          <ArrowLeft />
        </button>
        {Array.from({ length: Math.min(5, pages) }, (_, i) => start + i).map(
          (n) => (
            <button
              key={n}
              aria-current={page === n ? "page" : undefined}
              onClick={() => setPage(n)}
            >
              {n}
            </button>
          ),
        )}
        <button
          aria-label={t("Next page")}
          disabled={page >= pages}
          onClick={() => setPage(page + 1)}
        >
          <ArrowRight />
        </button>
      </div>
    </footer>
  );
}
