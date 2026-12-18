import { useEffect, useRef, type ReactNode } from "react";
import { X, AlertCircle, ArrowLeft, ArrowRight } from "lucide-react";
import { ApiError, labels, type Status } from "./api";
import { useTranslation } from "./Language";
import { translateError } from "./locale";

const localErrors = new Set([
  "The order list changed while loading. Please retry.",
  "This preview supports fewer than 10,000 orders.",
  "Narrow the filters to between 1 and 2,000 orders.",
  "The order count is inconsistent. Refresh your orders and try again.",
]);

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
      {t(labels[status] ?? status)}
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
  const { language, t } = useTranslation();
  if (!error) return null;
  const message = error instanceof ApiError ? translateError(language, error.code)
    : error instanceof Error && localErrors.has(error.message) ? t(error.message)
    : t("Service unavailable. Please try again.");
  return (
    <div className="failure" role="alert">
      <AlertCircle size={18} />
      <span>{message}</span>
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
  const { t } = useTranslation();
  return (
    <header className="title">
      <div>
        <h1>{t(name)}</h1>
        <p>{t(description)}</p>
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
          ? t("Showing {first}–{last} of {total} orders", { first: Math.min(total, (page - 1) * size + 1), last: Math.min(total, page * size), total })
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
