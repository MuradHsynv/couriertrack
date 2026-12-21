import { useQuery, QueryClient } from "@tanstack/react-query";

export const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false, staleTime: 10_000 } },
});
export const labels = {
  CREATED: "Unassigned",
  ASSIGNED: "Assigned",
  PICKED_UP: "Picked up",
  IN_TRANSIT: "In transit",
  DELIVERED: "Delivered",
  FAILED: "Failed",
  CANCELLED: "Cancelled",
};
export type Status = keyof typeof labels;
export type Order = {
  id: string;
  reference: string;
  recipient_name: string;
  pickup_address: string;
  dropoff_address: string;
  courier_id: string | null;
  status: Status;
  delivery_attempts: number;
  version: number;
  created_at: string;
  updated_at: string;
};
export type Courier = {
  id: string;
  name: string;
  phone: string;
  is_active: boolean;
};
export type EventRow = {
  to_status: Status;
  created_at: string;
  note?: string;
  actor: string;
};
export type Page = {
  items: Order[];
  total: number;
  status_counts: Partial<Record<Status, number>>;
};
export type OrderProjection = Page & { allItems: Order[] };
export type Filters = {
  q: string;
  status: string;
  courier_id: string;
  start: string;
  end: string;
  sort: string;
};
export const clearFilters: Filters = {
  q: "",
  status: "",
  courier_id: "",
  start: "",
  end: "",
  sort: "newest",
};
export class ApiError extends Error {
  constructor(
    message: string,
    public code: string,
    public status: number,
  ) {
    super(message);
  }
}
export async function api<T>(
  path: string,
  method = "GET",
  data?: unknown,
): Promise<T> {
  const response = await fetch("/api/v1" + path, {
    method,
    cache: "no-store",
    headers: data !== undefined
      ? { "Content-Type": "application/json", "X-Actor": "dispatcher-ui" }
      : { "X-Actor": "dispatcher-ui" },
    body: data !== undefined ? JSON.stringify(data) : undefined,
    signal: AbortSignal.timeout(15000),
  });
  if (!response.ok) {
    const json = await response.json().catch(() => null);
    throw new ApiError(
      typeof json?.error?.message === "string" ? json.error.message : "Service unavailable. Please try again.",
      json?.error?.code ?? "UNKNOWN",
      response.status,
    );
  }
  return response.json();
}
export const refresh = () => queryClient.invalidateQueries();
export const useCouriers = (active = true) =>
  useQuery({
    queryKey: ["couriers"],
    queryFn: () => api<Courier[]>("/couriers"),
    enabled: active,
  });
export const pageSize = 10;
// The existing API has no search/count endpoint: retrieve its pages, then
// apply the workspace's filters locally. Intended for small demo datasets.
export async function loadOrders(): Promise<Order[]> {
  const result: Order[] = [];
  const ids = new Set<string>();
  const batchSize = 100;
  for (let offset = 0; offset < 10000; offset += batchSize) {
    const batch = await api<Order[]>(`/orders?limit=${batchSize}&offset=${offset}`);
    for (const order of batch) {
      if (ids.has(order.id)) {
        throw new Error("The order list changed while loading. Please retry.");
      }
      ids.add(order.id);
    }
    result.push(...batch);
    if (batch.length < batchSize) return result;
  }
  throw new Error("This preview supports fewer than 10,000 orders.");
}

export function projectOrders(orders: Order[], filters: Filters, page: number, limit = pageSize): OrderProjection {
  const term = filters.q.trim().toLocaleLowerCase();
  const bakuDay = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Baku", year: "numeric", month: "2-digit", day: "2-digit",
  });
  const matching = orders.filter((order) => {
    const date = bakuDay.format(new Date(order.created_at));
    return (!term || `${order.reference} ${order.recipient_name}`.toLocaleLowerCase().includes(term)) &&
      (!filters.courier_id || order.courier_id === filters.courier_id) &&
      (!filters.start || date >= filters.start) && (!filters.end || date <= filters.end);
  });
  const status_counts: Page["status_counts"] = {};
  for (const order of matching) status_counts[order.status] = (status_counts[order.status] ?? 0) + 1;
  const selected = matching.filter((order) => !filters.status || order.status === filters.status);
  selected.sort((a, b) => {
    const comparison = filters.sort === "recipient"
      ? a.recipient_name.localeCompare(b.recipient_name)
      : Date.parse(a.created_at) - Date.parse(b.created_at);
    return (filters.sort === "newest" ? -comparison : comparison) || a.id.localeCompare(b.id);
  });
  return { items: selected.slice((page - 1) * limit, page * limit), allItems: selected, total: selected.length, status_counts };
}
export function useOrders(filters: Filters, page: number, limit = pageSize) {
  return useQuery({
    queryKey: ["orders"],
    queryFn: loadOrders,
    select: (orders) => projectOrders(orders, filters, page, limit),
    refetchInterval: 30000,
  });
}
export const nextSteps: Record<Status, Status[]> = {
  CREATED: ["ASSIGNED", "CANCELLED"],
  ASSIGNED: ["PICKED_UP", "CREATED", "CANCELLED"],
  PICKED_UP: ["IN_TRANSIT"],
  IN_TRANSIT: ["DELIVERED", "FAILED"],
  FAILED: ["IN_TRANSIT", "CANCELLED"],
  DELIVERED: [],
  CANCELLED: [],
};
export function steps(status: Status) {
  return nextSteps[status];
}
export const dateText = (time: string) =>
  new Intl.DateTimeFormat("en-GB", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "Asia/Baku",
  }).format(new Date(time));
export function counts(data?: Page) {
  const totals = data?.status_counts;
  return totals
    ? [
        Object.values(totals).reduce((n, v) => n + v, 0),
        totals.CREATED ?? 0,
        totals.IN_TRANSIT ?? 0,
        totals.DELIVERED ?? 0,
      ]
    : ["—", "—", "—", "—"];
}
