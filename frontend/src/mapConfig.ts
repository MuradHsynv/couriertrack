export type Kind = "pickup" | "dropoff";
export type Stop = {
  latitude: number;
  longitude: number;
  kind: Kind;
  revision: number;
};
export type Stops = Record<string, Stop[]>;
export const center = (raw: string | undefined): [number, number] => {
  const parts = raw?.split(",").map((n) => (n.trim() ? Number(n) : NaN));
  return parts?.length === 2 &&
    Math.abs(parts[0]) <= 85 &&
    Math.abs(parts[1]) <= 180
    ? [parts[0], parts[1]]
    : [40.385, 49.852];
};
export function tiles(host: string, url: string, credit: string) {
  if (
    url &&
    credit.trim() &&
    url.startsWith("https://") &&
    ["{x}", "{y}", "{z}"].every((tag) => url.includes(tag))
  ) {
    return { url, credit };
  }
  if (!url && ["127.0.0.1", "localhost", "[::1]"].includes(host))
    return {
      url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
      credit: "",
    };
  return null;
}
