import { useTranslation } from "./Language";
import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { LocateFixed } from "lucide-react";
import { api, ApiError } from "./api";
import { Failure } from "./ui";

export type PositionUpdate = {
  id: string;
  courier_id: string;
  latitude: number | null;
  longitude: number | null;
  sampled_at: string | null;
  accuracy: number | null;
};
const key = ["shift"];
export default function Sharing() {
  const { t, language } = useTranslation();
  const client = useQueryClient();
  const shift = useQuery({
    queryKey: key,
    queryFn: () => api<PositionUpdate | null>("/shifts/me"),
    gcTime: 0,
  });
  const [enabled, setEnabled] = useState(false);
  const [message, setMessage] = useState("");
  const id = shift.data?.id;
  const start = useMutation({
    mutationFn: () => api<PositionUpdate>("/shifts", "POST"),
    onSuccess: (s) => {
      client.setQueryData(key, s);
      setMessage("");
    },
  });
  const stop = useMutation({
    mutationFn: (sid: string) => api("/shifts/" + sid, "DELETE"),
    onSuccess: () => {
      client.setQueryData(key, null);
      setMessage(t("Shift ended. Location removed."));
    },
  });
  useEffect(() => {
    if (!id || !enabled) return;
    let active = true,
      timer: number | undefined;
    const schedule = () => {
      if (active) timer = window.setTimeout(report, 20000);
    };
    const report = () => {
      if (!active) return;
      if (document.hidden) {
        setMessage(t("Sharing paused while the page is hidden."));
        schedule();
        return;
      }
      if (!navigator.geolocation) {
        setMessage(
          t(
            "Location is unavailable. Use HTTPS and check browser permissions.",
          ),
        );
        setEnabled(false);
        return;
      }
      navigator.geolocation.getCurrentPosition(
        async (pos) => {
          if (!active || document.hidden) {
            schedule();
            return;
          }
          try {
            const sample = await api<PositionUpdate>(
              "/shifts/" + id + "/location",
              "PUT",
              {
                latitude: pos.coords.latitude,
                longitude: pos.coords.longitude,
                accuracy: pos.coords.accuracy,
                sampled_at: new Date(pos.timestamp).toISOString(),
              },
            );
            if (active) {
              setMessage(
                t("Location shared ·") +
                  " " +
                  new Date(sample.sampled_at!).toLocaleTimeString(language) +
                  " · ±" +
                  Math.round(sample.accuracy ?? 0) +
                  " m",
              );
              schedule();
            }
          } catch (err) {
            if (!active) return;
            if (
              err instanceof ApiError &&
              [401, 403, 404].includes(err.status)
            ) {
              setEnabled(false);
              void shift.refetch();
              setMessage(t("Sharing stopped. Check your session."));
              return;
            }
            setMessage(t("Update failed. Retrying in 20 seconds."));
            schedule();
          }
        },
        (err) => {
          if (!active) return;
          if (err.code === 1) {
            setEnabled(false);
            setMessage(
              t(
                "Permission denied. Enable location in browser settings to share.",
              ),
            );
          } else {
            setMessage(t("GPS unavailable. Retrying in 20 seconds."));
            schedule();
          }
        },
        { enableHighAccuracy: true, timeout: 12000, maximumAge: 5000 },
      );
    };
    report();
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [enabled, id, t, language]);
  return (
    <section className="panel stopCard">
      <div className="flex gap-2 items-center">
        <LocateFixed size={19} />
        <strong>{id ? t("On shift") : t("Off shift")}</strong>
      </div>
      <p className="muted my-3 text-sm">
        {id
          ? t(
              "Share your latest GPS position with dispatch while this page is visible. End the shift to delete it.",
            )
          : t("Starting a shift does not activate GPS. Sharing is optional.")}
      </p>
      <Failure
        error={shift.error ?? start.error ?? stop.error}
        retry={() => {
          stop.reset();
          start.reset();
          void shift.refetch();
        }}
      />
      {message && (
        <p className="text-sm mb-3" role="status">
          {message}
        </p>
      )}
      {!id ? (
        <button
          disabled={start.isPending || shift.isPending || !!shift.error}
          onClick={() => start.mutate()}
        >
          {t("Start shift")}
        </button>
      ) : (
        <div className="flex gap-2 flex-wrap">
          {!enabled && (
            <button
              className="primary"
              disabled={stop.isPending}
              onClick={() => {
                setMessage(t("Requesting GPS…"));
                setEnabled(true);
              }}
            >
              {t("Share location")}
            </button>
          )}
          <button
            disabled={stop.isPending}
            onClick={() => {
              setEnabled(false);
              setMessage(t("Sharing stopped on this device. Ending shift…"));
              stop.mutate(id);
            }}
          >
            {t("End shift")}
          </button>
        </div>
      )}
    </section>
  );
}
