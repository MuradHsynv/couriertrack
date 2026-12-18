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
  max_attempts: number;
  max_active_orders: number;
};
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
    headers:
      method === "GET"
        ? {}
        : { "Content-Type": "application/json", "X-CT-Request": "1" },
    body: data ? JSON.stringify(data) : undefined,
    signal: AbortSignal.timeout(15000),
  });
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith("/auth/")) {
      void queryClient.invalidateQueries({ queryKey: ["session"] });
    }
    const json = await response.json().catch(() => null);
    const detail = json?.error?.details?.errors?.[0];
    throw new ApiError(
      detail
        ? detail.loc.slice(1).join(" ") + ": " + detail.msg
        : (json?.error?.message ?? "Service unavailable. Please try again."),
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
export function orderQuery(filters: Filters, page: number, limit = pageSize) {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String((page - 1) * limit),
  });
  for (const [key, value] of Object.entries(filters))
    if (value) params.set(key, value);
  return "/operations/orders?" + params;
}
export function useOrders(filters: Filters, page: number, limit = pageSize) {
  const path = orderQuery(filters, page, limit);
  return useQuery({
    queryKey: ["orders", path],
    queryFn: () => api<Page>(path),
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
export function steps(status: Status, attempts: number, max: number) {
  return nextSteps[status].filter(
    (step) =>
      !(status === "FAILED" && step === "IN_TRANSIT" && attempts >= max),
  );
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
