import { translate, type Language } from "./locale";
import type { Message } from "./messages";
import {
  api,
  labels,
  orderQuery,
  type Filters,
  type Order,
  type Page,
} from "./api";

export const maxOrders = 2000;

export function csvCell(input: string) {
  // Treat text resembling a spreadsheet formula as literal content, even after whitespace.
  const text = /^[\s\uFEFF]*[=+@\-＝＋＠－]|^[\t\r\n]/u.test(input)
    ? "'" + input
    : input;
  return '"' + text.replaceAll('"', '""') + '"';
}

export function manifest(
  rows: Order[],
  addresses: boolean,
  language: Language = "en",
) {
  const columns: Message[] = [
    "Tracking reference",
    "Status",
    "Failed attempts",
    "Created (UTC)",
    "Last updated (UTC)",
  ];
  if (addresses) columns.push("Recipient", "Pickup", "Destination");
  const body = rows.map((o) => {
    const values = [
      o.reference,
      translate(language, labels[o.status]),
      String(o.delivery_attempts),
      new Date(o.created_at).toISOString(),
      new Date(o.updated_at).toISOString(),
    ];
    if (addresses)
      values.push(o.recipient_name, o.pickup_address, o.dropoff_address);
    return values;
  });
  return (
    "\uFEFF" +
    [columns.map((key) => translate(language, key)), ...body]
      .map((row) => row.map(csvCell).join(","))
      .join("\r\n") +
    "\r\n"
  );
}

export async function collectOrders(
  filters: Filters,
  total: number,
  signal: AbortSignal,
  fetchPage = (path: string) => api<Page>(path),
) {
  if (total < 1 || total > maxOrders)
    throw Error("Narrow the filters to 1–2,000 orders.");
  const rows: Order[] = [];
  const ids = new Set<string>();
  for (let page = 1; rows.length < total; page++) {
    signal.throwIfAborted();
    const data = await fetchPage(orderQuery(filters, page, 100));
    signal.throwIfAborted();
    for (const item of data.items) ids.add(item.id);
    if (
      data.total !== total ||
      data.items.length !== Math.min(100, total - rows.length) ||
      ids.size !== rows.length + data.items.length
    ) {
      throw Error("The order list changed. Refresh your orders and try again.");
    }
    rows.push(...data.items);
  }
  return rows;
}
