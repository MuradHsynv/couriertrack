import { useTranslation } from "./Language";
import { useState } from "react";
import { Bookmark, X, Share2 } from "lucide-react";
import { Link } from "react-router-dom";
const key = "ct.savedReferences";
function readSaved(): string[] {
  try {
    const values: unknown = JSON.parse(localStorage.getItem(key) ?? "[]");
    return Array.isArray(values)
      ? values
          .filter((v) => typeof v === "string" && /^[A-Z0-9-]{1,64}$/.test(v))
          .slice(0, 10)
      : [];
  } catch {
    return [];
  }
}
export default function SavedParcels({
  code,
  url,
}: {
  code?: string;
  url: string;
}) {
  const { t } = useTranslation();
  const [saved, setSaved] = useState(readSaved);
  const [error, setError] = useState("");
  function change(ref: string) {
    const current = readSaved();
    const next = current.includes(ref)
      ? current.filter((v) => v !== ref)
      : [ref, ...current];
    if (next.length > 10) {
      setError(
        t("Remove a reference before saving another. You can keep up to ten."),
      );
      return;
    }
    try {
      if (next.length) localStorage.setItem(key, JSON.stringify(next));
      else localStorage.removeItem(key);
      setSaved(next);
      setError("");
    } catch {
      setError(t("This browser blocked local storage."));
    }
  }
  if (!code && !saved.length) return null;
  return (
    <section className="savedParcels">
      {code && (
        <div className="flex flex-wrap gap-2">
          <button
            aria-pressed={saved.includes(code)}
            onClick={() => change(code)}
          >
            <Bookmark fill={saved.includes(code) ? "currentColor" : "none"} />
            {saved.includes(code)
              ? t("Unsave parcel")
              : t("Save on this device")}
          </button>
          {typeof navigator.share === "function" && (
            <button
              onClick={async () => {
                try {
                  await navigator.share({ title: t("Track parcel"), url });
                } catch (e) {
                  if (!(e instanceof Error && e.name === "AbortError"))
                    setError(t("Sharing unavailable. Use Copy link instead."));
                }
              }}
            >
              <Share2 />
              {t("Share")}
            </button>
          )}
        </div>
      )}
      <p className="muted text-sm my-3">
        {t("Anyone using this browser can open saved references.")}
      </p>
      {error && <p role="alert">{error}</p>}
      {saved.length > 0 && (
        <>
          <h2>{t("Saved parcels")}</h2>
          {saved.map((ref) => (
            <div className="savedRow" key={ref}>
              <Link to={"/track?ref=" + encodeURIComponent(ref)}>{ref}</Link>
              <button
                aria-label={t("Remove") + " " + ref}
                onClick={() => change(ref)}
              >
                <X />
              </button>
            </div>
          ))}
        </>
      )}
    </section>
  );
}
