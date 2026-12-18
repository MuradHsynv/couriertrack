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

const tiles = [
  ["Total orders", "", Package],
  ["Unassigned", "CREATED", UserRound],
  ["In transit", "IN_TRANSIT", Truck],
  ["Delivered", "DELIVERED", CircleCheck],
] as const;
export default function Orders() {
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
        name="Orders"
        description="Manage assignments and delivery progress."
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
              New order
            </button>
          </div>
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
              {text}
              <b>{totals[i]}</b>
            </span>
          </button>
        ))}
      </div>
      {notice && (
        <p role="status" className="success">
          {notice}
        </p>
      )}
      <section className="panel">
        <div className="filters">
          <label className="search">
            <Search />
            <input
              type="search"
              aria-label="Search reference or recipient"
              placeholder="Search reference or recipient"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </label>
          <select
            aria-label="Status"
            value={filters.status}
            onChange={(e) => change({ status: e.target.value })}
          >
            <option value="">All statuses</option>
            {Object.entries(labels).map(([s, text]) => (
              <option key={s} value={s}>
                {text}
              </option>
            ))}
          </select>
          <select
            aria-label="Courier"
            value={filters.courier_id}
            onChange={(e) => change({ courier_id: e.target.value })}
          >
            <option value="">All couriers</option>
            {couriers.data?.map((c) => (
              <option value={c.id} key={c.id}>
                {c.name}
              </option>
            ))}
          </select>
          <button
            className="icon"
            aria-label="Date and sorting options"
            aria-expanded={more}
            onClick={() => setMore(!more)}
          >
            <SlidersHorizontal />
          </button>
        </div>
        {more && (
          <div className="filters advanced">
            <label>
              Created from
              <input
                type="date"
                value={filters.start}
                onChange={(e) => change({ start: e.target.value })}
              />
            </label>
            <label>
              Through
              <input
                type="date"
                value={filters.end}
                onChange={(e) => change({ end: e.target.value })}
              />
            </label>
            <label>
              Sort by
              <select
                value={filters.sort}
                onChange={(e) => change({ sort: e.target.value })}
              >
                <option value="newest">Newest first</option>
                <option value="oldest">Oldest first</option>
                <option value="recipient">Recipient</option>
              </select>
            </label>
            <button onClick={reset}>Reset filters</button>
          </div>
        )}
        <Failure error={couriers.error} retry={() => void couriers.refetch()} />
        <Failure error={result.error} retry={() => void result.refetch()} />
        {result.isPending && (
          <div role="status" className="skeleton">
            Loading orders…
          </div>
        )}
        {data && (
          <>
            {data.items.length === 0 ? (
              <Empty>
                No matching orders.{" "}
                <button onClick={reset}>Clear filters</button>
              </Empty>
            ) : (
              <table>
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
                      <td data-label="Recipient">{item.recipient_name}</td>
                      <td data-label="Destination">{item.dropoff_address}</td>
                      <td data-label="Courier">
                        {item.courier_id
                          ? (names.get(item.courier_id) ?? "Unavailable")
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
