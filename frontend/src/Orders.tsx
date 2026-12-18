import { useState, useEffect } from "react";
import {
  Plus,
  Search,
  Package,
  UserRound,
  Truck,
  CircleCheck,
  ChevronRight,
  SlidersHorizontal,
} from "lucide-react";
import {
  clearFilters,
  counts,
  labels,
  pageSize,
  useCouriers,
  useOrders,
  type Filters,
} from "./api";
import { Badge, Empty, Failure, Pager, Title } from "./ui";
import { NewOrder } from "./Create";
import { Details } from "./Details";
import { ExportManifest } from "./ExportManifest";
import { useTranslation } from "./Language";
import type { TranslationValues } from "./locale";
import "./orders-enhancements.css";

type Density = "comfortable" | "compact";
const densityKey = "couriertrack-orders-density";
function initialDensity(): Density {
  try {
    return localStorage.getItem(densityKey) === "compact" ? "compact" : "comfortable";
  } catch {
    return "comfortable";
  }
}

const tiles = [
  ["Total orders", "", Package],
  ["Unassigned", "CREATED", UserRound],
  ["In transit", "IN_TRANSIT", Truck],
  ["Delivered", "DELIVERED", CircleCheck],
] as const;
export default function Orders() {
  const { t } = useTranslation();
  const [filters, setFilters] = useState(clearFilters);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [more, setMore] = useState(false);
  const [modal, setModal] = useState("");
  const [notice, setNotice] = useState<{ key: string; values: TranslationValues }>();
  const [density, setDensity] = useState<Density>(initialDensity);
  const changeDensity = (value: Density) => {
    setDensity(value);
    try {
      localStorage.setItem(densityKey, value);
    } catch {
      // The preference still applies for this session when storage is blocked.
    }
  };
  const change = (values: Partial<Filters>) => {
    setPage(1);
    setNotice(undefined);
    setFilters((old) => ({ ...old, ...values }));
  };
  useEffect(() => {
    if (search.trim() === filters.q) return;
    const timer = setTimeout(() => change({ q: search.trim() }), 300);
    return () => clearTimeout(timer);
  }, [search, filters.q]);
  const result = useOrders(filters, page);
  const couriers = useCouriers();
  const data = result.data;
  const names = new Map(couriers.data?.map((c) => [c.id, c.name]));
  const totals = counts(data);
  const reset = () => {
    setSearch("");
    change(clearFilters);
  };
  const close = () => setModal("");
  return (
    <>
      <Title
        name="Orders"
        description="Manage assignments and delivery progress."
        action={
          <button className="primary" onClick={() => setModal("create")}>
            <Plus />
            {t("New order")}
          </button>
        }
      />
      <div className="metrics">
        {tiles.map(([text, status, Icon], i) => (
          <button
            key={text}
            onClick={() => change({ status })}
            aria-pressed={filters.status === status}
          >
            <Icon />
            <span>
              {t(text)}
              <b>{totals[i]}</b>
            </span>
          </button>
        ))}
      </div>
      {notice && (
        <p role="status" className="success">
          {notice.key === "{reference} · {status}"
            ? t(notice.key, { ...notice.values, status: t(labels[notice.values.status as keyof typeof labels] ?? String(notice.values.status)) })
            : t(notice.key, notice.values)}
        </p>
      )}
      <section className="panel">
        <div className="filters">
          <label className="search">
            <Search />
            <input
              type="search"
              aria-label={t("Search reference or recipient")}
              placeholder={t("Search reference or recipient")}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </label>
          <select
            aria-label={t("Status")}
            value={filters.status}
            onChange={(e) => change({ status: e.target.value })}
          >
            <option value="">{t("All statuses")}</option>
            {Object.entries(labels).map(([s, text]) => (
              <option key={s} value={s}>
                {t(text)}
              </option>
            ))}
          </select>
          <select
            aria-label={t("Courier")}
            value={filters.courier_id}
            onChange={(e) => change({ courier_id: e.target.value })}
          >
            <option value="">{t("All couriers")}</option>
            {couriers.data?.map((c) => (
              <option value={c.id} key={c.id}>
                {c.name}
              </option>
            ))}
          </select>
          <button
            className="icon"
            aria-label={t("Date and sorting options")}
            aria-expanded={more}
            onClick={() => setMore(!more)}
          >
            <SlidersHorizontal />
          </button>
        </div>
        {more && (
          <div className="filters advanced">
            <label>
              {t("Created from")}
              <input
                type="date"
                value={filters.start}
                onChange={(e) => change({ start: e.target.value })}
              />
            </label>
            <label>
              {t("Through")}
              <input
                type="date"
                value={filters.end}
                onChange={(e) => change({ end: e.target.value })}
              />
            </label>
            <label>
              {t("Sort by")}
              <select
                value={filters.sort}
                onChange={(e) => change({ sort: e.target.value })}
              >
                <option value="newest">{t("Newest first")}</option>
                <option value="oldest">{t("Oldest first")}</option>
                <option value="recipient">{t("Recipient")}</option>
              </select>
            </label>
            <button onClick={reset}>{t("Reset filters")}</button>
          </div>
        )}
        <div className="orders-enhancements">
          <label>
            {t("Table density")}
            <select value={density} onChange={(event) => changeDensity(event.target.value as Density)}>
              <option value="comfortable">{t("Comfortable")}</option>
              <option value="compact">{t("Compact")}</option>
            </select>
          </label>
          <ExportManifest
            data={data}
            updatedAt={result.dataUpdatedAt}
            disabled={!data || result.isFetching || result.isError || search.trim() !== filters.q}
          />
        </div>
        <Failure error={couriers.error} retry={() => void couriers.refetch()} />
        <Failure error={result.error} retry={() => void result.refetch()} />
        {result.isPending && (
          <div role="status" className="skeleton">
            {t("Loading orders…")}
          </div>
        )}
        {data && (
          <>
            {data.items.length === 0 ? (
              <Empty>
                {t("No matching orders.")}{" "}
                <button onClick={reset}>{t("Clear filters")}</button>
              </Empty>
            ) : (
              <table className={`orders-table orders-table--${density}`}>
                <thead>
                  <tr>
                    {[
                      "Reference",
                      "Recipient",
                      "Destination",
                      "Courier",
                      "Status",
                      "",
                    ].map((h) => (
                      <th key={h}>{t(h)}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((item) => (
                    <tr key={item.id} onClick={() => setModal(item.id)}>
                      <td>
                        <button className="link">{item.reference}</button>
                      </td>
                      <td data-label={t("Recipient")}>{item.recipient_name}</td>
                      <td data-label={t("Destination")}>{item.dropoff_address}</td>
                      <td data-label={t("Courier")}>
                        {item.courier_id
                          ? (names.get(item.courier_id) ?? t("Unavailable"))
                          : "—"}
                      </td>
                      <td>
                        <Badge status={item.status} />
                      </td>
                      <td>
                        <ChevronRight size={17} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
            <Pager
              page={page}
              setPage={setPage}
              total={data.total}
              size={pageSize}
            />
          </>
        )}
      </section>
      {modal === "create" ? (
        <NewOrder
          close={close}
          done={(key, values) => {
            reset();
            setNotice({ key, values });
            close();
          }}
        />
      ) : (
        modal && (
          <Details
            id={modal}
            close={close}
            notify={(key, values) => setNotice({ key, values })}
          />
        )
      )}
    </>
  );
}
