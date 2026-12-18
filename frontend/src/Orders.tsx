import { useTranslation } from "./Language";
import { useState, useEffect } from "react";
import {
  Plus,
  Search,
  Rows3,
  Check,
  ChevronRight,
  SlidersHorizontal,
} from "lucide-react";
import * as Menu from "@radix-ui/react-dropdown-menu";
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

export default function Orders() {
  const { t } = useTranslation();
  const [density, setDensity] = useState(
    () => localStorage.getItem("orderDensity") ?? "Compact",
  );
  const [filters, setFilters] = useState(clearFilters);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [more, setMore] = useState(false);
  const [modal, setModal] = useState("");
  const [notice, setNotice] = useState("");
  const change = (values: Partial<Filters>) => {
    setPage(1);
    setNotice("");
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
        name={t("Orders")}
        description=""
        action={
          <div className="orderActions">
            <ExportManifest
              filters={filters}
              total={data?.total ?? 0}
              disabled={
                result.isFetching ||
                result.isError ||
                filters.q !== search.trim()
              }
            />
            <button className="primary" onClick={() => setModal("create")}>
              <Plus />
              {t("New order")}
            </button>
          </div>
        }
      />
      <div
        className="statusTabs"
        role="group"
        aria-label={t("Filter by status")}
      >
        {[
          ["", t("All")],
          ...Object.entries(labels).map(([id, key]) => [id, t(key)]),
        ].map(([status, text]) => (
          <button
            key={status}
            onClick={() => change({ status })}
            aria-pressed={filters.status === status}
          >
            {text}{" "}
            <span>
              (
              {status
                ? (data?.status_counts[status as keyof typeof labels] ?? 0)
                : totals[0]}
              )
            </span>
          </button>
        ))}
      </div>
      {notice && (
        <p role="status" className="success">
          {notice}
        </p>
      )}
      <section className={"panel orderGrid " + density}>
        <div className="filters">
          <label className="search">
            <Search />
            <input
              type="search"
              aria-label={t("Search reference or recipient")}
              placeholder={t("Code or recipient")}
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
          <Menu.Root>
            <Menu.Trigger
              className="icon density"
              aria-label={t("Row density")}
            >
              <Rows3 />
            </Menu.Trigger>
            <Menu.Content className="densityMenu" align="end" sideOffset={6}>
              <Menu.RadioGroup
                value={density}
                onValueChange={(v) => {
                  localStorage.setItem("orderDensity", v);
                  setDensity(v);
                }}
              >
                {(["Compact", "Comfortable"] as const).map((d) => (
                  <Menu.RadioItem key={d} value={d}>
                    {t(d)}
                    <Menu.ItemIndicator>
                      <Check size={15} />
                    </Menu.ItemIndicator>
                  </Menu.RadioItem>
                ))}
              </Menu.RadioGroup>
            </Menu.Content>
          </Menu.Root>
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
                {filters.q ||
                filters.status ||
                filters.courier_id ||
                filters.start ||
                filters.end ||
                page > 1 ? (
                  <>
                    {t("No matching orders.")}{" "}
                    <button onClick={reset}>{t("Clear filters")}</button>
                  </>
                ) : (
                  <>
                    {t("No orders yet.")}{" "}
                    <button className="link" onClick={() => setModal("create")}>
                      {t("Create your first order")}
                    </button>
                  </>
                )}
              </Empty>
            ) : (
              <table>
                <thead>
                  <tr>
                    {[
                      t("Reference"),
                      t("Recipient"),
                      t("Destination"),
                      t("Courier"),
                      t("Status"),
                      "",
                    ].map((h) => (
                      <th key={h}>{h}</th>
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
                      <td data-label={t("Destination")}>
                        {item.dropoff_address}
                      </td>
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
          done={(text) => {
            reset();
            setNotice(text);
            close();
          }}
        />
      ) : (
        modal && (
          <Details
            id={modal}
            max={data?.max_attempts ?? 3}
            close={close}
            notify={setNotice}
          />
        )
      )}
    </>
  );
}
