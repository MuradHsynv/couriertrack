import { labels, type OrderProjection } from "./api";

export const maxOrders = 2000;

/** Quote every cell and neutralize spreadsheet formulas without changing other text. */
export function csvCell(input: string): string {
  // Compatibility normalization catches full-width and other Unicode variants.
  // Ignore Unicode separators, controls and invisible format characters before a formula.
  const normalized = input.normalize("NFKC");
  const dangerous = /^[\p{White_Space}\p{Cc}\p{Cf}]*[=+@-]/u.test(normalized) ||
    /^[\p{White_Space}\p{Cc}\p{Cf}]*[\t\r\n]/u.test(normalized);
  const text = dangerous ? "'" + input : input;
  return '"' + text.replaceAll('"', '""') + '"';
}

/** Render the complete local projection, never just the visible table page. */
export function manifest(
  projection: Pick<OrderProjection, "allItems" | "total">,
  includePrivate = false,
): string {
  const { allItems, total } = projection;
  if (!Number.isInteger(total) || total < 1 || total > maxOrders) {
    throw new Error("Narrow the filters to between 1 and 2,000 orders.");
  }
  if (allItems.length !== total || new Set(allItems.map((row) => row.id)).size !== total) {
    throw new Error("The order count is inconsistent. Refresh your orders and try again.");
  }
  const columns = ["Tracking reference", "Status", "Failed attempts", "Created (UTC)", "Last updated (UTC)"];
  if (includePrivate === true) columns.push("Recipient", "Pickup", "Destination");
  const body = allItems.map((order) => {
    const values = [
      order.reference,
      labels[order.status] ?? order.status,
      String(order.delivery_attempts),
      new Date(order.created_at).toISOString(),
      new Date(order.updated_at).toISOString(),
    ];
    if (includePrivate === true) {
      values.push(order.recipient_name, order.pickup_address, order.dropoff_address);
    }
    return values;
  });
  return "\uFEFF" + [columns, ...body].map((row) => row.map(csvCell).join(",")).join("\r\n") + "\r\n";
}
