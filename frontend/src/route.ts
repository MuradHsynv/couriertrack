export type Point = { latitude: number; longitude: number };
export function distance(a: Point, b: Point) {
  const rad = Math.PI / 180;
  const h =
    Math.sin(((b.latitude - a.latitude) * rad) / 2) ** 2 +
    Math.cos(a.latitude * rad) *
      Math.cos(b.latitude * rad) *
      Math.sin(((b.longitude - a.longitude) * rad) / 2) ** 2;
  return 12742 * Math.asin(Math.min(1, Math.sqrt(h)));
}
// Held-Karp shortest open path, fixed first stop. Bound work on the browser thread.
export function optimize<T extends Point>(stops: T[]) {
  if (stops.length > 10) throw Error("Choose at most ten stops");
  if (stops.length < 2) return { km: 0, stops };
  const memo = new Map<number, { km: number; indices: number[] }>();
  function visit(
    at: number,
    remaining: number,
  ): { km: number; indices: number[] } {
    const key = remaining * 16 + at;
    const known = memo.get(key);
    if (known) return known;
    let best = { km: remaining ? Infinity : 0, indices: [at] };
    for (let i = 1; i < stops.length; i++) {
      if (!(remaining & (1 << i))) continue;
      const tail = visit(i, remaining ^ (1 << i));
      const km = distance(stops[at], stops[i]) + tail.km;
      if (km < best.km) best = { km, indices: [at, ...tail.indices] };
    }
    memo.set(key, best);
    return best;
  }
  const route = visit(0, (1 << stops.length) - 2);
  return { km: route.km, stops: route.indices.map((i) => stops[i]) };
}
