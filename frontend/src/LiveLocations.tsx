import { useTranslation } from "./Language";
import { useEffect, useState, type RefObject } from "react";
import { useQuery } from "@tanstack/react-query";
import L from "leaflet";
import { api, queryClient, type Courier } from "./api";
import { Failure } from "./ui";
import type { PositionUpdate } from "./Sharing";
import type { Profile } from "./Session";

export default function LiveLocations({
  map,
  couriers,
  filter,
  reload,
}: {
  map: RefObject<L.Map | null>;
  couriers: Courier[];
  filter: string;
  reload: number;
}) {
  const { t, language } = useTranslation();
  const profile = queryClient.getQueryData<Profile | null>(["session"]);
  const feed = useQuery({
    queryKey: ["positions", profile?.id],
    queryFn: () => api<PositionUpdate[]>("/operations/locations"),
    enabled: !!profile,
    refetchInterval: 10000,
    staleTime: 0,
    gcTime: 0,
  });
  const [follow, setFollow] = useState("");
  const visible = (feed.error ? [] : (feed.data ?? [])).filter(
    (s) => !filter || s.courier_id === filter,
  );
  const name = (id: string) =>
    couriers.find((c) => c.id === id)?.name ?? t("Courier");
  const status = (s: PositionUpdate) =>
    !s.sampled_at
      ? t("No GPS")
      : (Date.now() - Date.parse(s.sampled_at) > 90000
          ? t("Stale")
          : t("Live")) +
        " · " +
        new Date(s.sampled_at).toLocaleTimeString(language);
  useEffect(() => {
    const instance = map.current;
    if (!instance || !profile) return;
    const layer = L.layerGroup().addTo(instance);
    for (const s of visible) {
      if (s.latitude === null || s.longitude === null) continue;
      const pos: L.LatLngTuple = [s.latitude, s.longitude];
      const stale =
        s.sampled_at !== null && Date.now() - Date.parse(s.sampled_at) > 90000;
      const tip = document.createElement("span");
      tip.textContent = name(s.courier_id) + " · " + status(s);
      L.circleMarker(pos, {
        radius: 10,
        color: "#ffffff",
        weight: 3,
        fillColor: stale ? "#64748b" : "#047857",
        fillOpacity: 1,
        bubblingMouseEvents: false,
      })
        .bindTooltip(tip)
        .addTo(layer);
      if (follow === s.id) instance.panTo(pos);
    }
    return () => {
      layer.remove();
    };
  }, [
    map,
    reload,
    profile,
    feed.dataUpdatedAt,
    feed.error,
    follow,
    filter,
    couriers,
    t,
    language,
  ]);
  if (!profile) return null;
  return (
    <section className="live">
      <strong>
        {t("On shift ·")} {visible.length}
      </strong>
      <Failure error={feed.error} retry={() => void feed.refetch()} />
      {visible.map((s) => (
        <button
          key={s.id}
          aria-pressed={follow === s.id}
          disabled={s.latitude === null}
          onClick={() => setFollow(follow === s.id ? "" : s.id)}
        >
          {name(s.courier_id)} · {status(s)}{" "}
          {follow === s.id ? t("· Following") : ""}
        </button>
      ))}
    </section>
  );
}
