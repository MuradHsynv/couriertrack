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
        <button className="icon" aria-label="Close" onClick={close}>
          <X />
        </button>
      </div>
      {children}
    </dialog>
  );
}
export function Badge({ status }: { status: Status }) {
  return (
    <span className={"badge " + status}>
      <i />
      {labels[status] ?? status}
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
  if (!error) return null;
  return (
    <div className="failure" role="alert">
      <AlertCircle size={18} />
      <span>{error instanceof Error ? error.message : String(error)}</span>
      {retry && <button onClick={retry}>Retry</button>}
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
  const pages = Math.max(1, Math.ceil(total / size));
  const start = Math.max(1, Math.min(page - 2, pages - 4));
  return (
    <footer className="pager">
      <span>
        {total
          ? "Showing " +
            Math.min(total, (page - 1) * size + 1) +
            "–" +
            Math.min(total, page * size) +
            " of " +
            total +
            " orders"
          : "0 orders"}
      </span>
      <div className="flex gap-1">
        <button
          aria-label="Previous page"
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
          aria-label="Next page"
          disabled={page >= pages}
          onClick={() => setPage(page + 1)}
        >
          <ArrowRight />
        </button>
      </div>
    </footer>
  );
}
