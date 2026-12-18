export type Point = { lat: number; lng: number };

export const MAX_ROUTE_STOPS = 10;

/** Great-circle distance in kilometres, not a road distance. */
export function distance(a: Point, b: Point): number {
  const radians = Math.PI / 180;
  const h = Math.sin((b.lat - a.lat) * radians / 2) ** 2 +
    Math.cos(a.lat * radians) * Math.cos(b.lat * radians) *
    Math.sin((b.lng - a.lng) * radians / 2) ** 2;
  return 12742 * Math.asin(Math.min(1, Math.sqrt(h)));
}

/** Shortest open path with the first stop fixed (Held–Karp). */
export function optimize<T extends Point>(stops: readonly T[]): { km: number; stops: T[] } {
  if (stops.length > MAX_ROUTE_STOPS) throw new RangeError("Choose at most 10 stops");
  if (stops.length < 2) return { km: 0, stops: [...stops] };

  const memo = new Map<number, { km: number; indices: number[] }>();
  function visit(at: number, remaining: number): { km: number; indices: number[] } {
    const key = remaining * 16 + at;
    const cached = memo.get(key);
    if (cached) return cached;
    let best = { km: remaining ? Infinity : 0, indices: [at] };
    for (let next = 1; next < stops.length; next++) {
      if (!(remaining & (1 << next))) continue;
      const tail = visit(next, remaining ^ (1 << next));
      const km = distance(stops[at], stops[next]) + tail.km;
      if (km < best.km) best = { km, indices: [at, ...tail.indices] };
    }
    memo.set(key, best);
    return best;
  }
  const result = visit(0, (1 << stops.length) - 2);
  return { km: result.km, stops: result.indices.map((index) => stops[index]) };
}