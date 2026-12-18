import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  MAX_SAVED_PARCELS,
  readSavedParcels,
  removeSavedParcel,
  saveParcel,
  SAVED_PARCELS_KEY,
  trackingRoute,
} from "./saved-parcels";
import "./saved-parcels.css";
import { useTranslation } from "./Language";

const browserStorage = () => window.localStorage;

export default function SavedParcels({ reference }: { reference?: string }) {
  const { t } = useTranslation();
  const [saved, setSaved] = useState(() => readSavedParcels(browserStorage));
  const [message, setMessage] = useState("");
  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if (event.key === SAVED_PARCELS_KEY || event.key === null) {
        setSaved(readSavedParcels(browserStorage));
      }
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  return (
    <section className="panel saved-parcels" aria-labelledby="saved-parcels-title">
      <h2 id="saved-parcels-title">{t("Saved parcels")}</h2>
      <p className="muted">{t("References are saved only in this browser. Anyone using this shared browser can access them. A tracking reference allows access to its tracking information.")}</p>
      <p className="muted">{t("Save up to {count} parcel references. No names, addresses, notes or tracking history are saved.", { count: MAX_SAVED_PARCELS })}</p>
      {reference && (
        <button onClick={() => {
          const outcome = saveParcel(browserStorage, reference);
          setSaved(readSavedParcels(browserStorage));
          setMessage({
            saved: "Parcel saved in this browser.",
            duplicate: "This parcel is already saved.",
            full: "Saved parcels are full. Remove one before saving another.",
            invalid: "This tracking reference cannot be saved.",
            unavailable: "Browser storage is unavailable or unreadable. No changes were saved.",
          }[outcome]);
        }}>{t("Save this parcel")}</button>
      )}
      {!saved.ok ? (
        <p role="alert">{t("Saved parcels are unavailable because browser storage cannot be read.")}</p>
      ) : saved.references.length === 0 ? (
        <p className="muted">{t("No saved parcels yet.")}</p>
      ) : (
        <ul className="saved-parcels__list">
          {saved.references.map((savedReference) => (
            <li key={savedReference}>
              <Link to={trackingRoute(savedReference)}>{savedReference}</Link>
              <button aria-label={t("Remove {reference} from saved parcels", { reference: savedReference })} onClick={() => {
                const removed = removeSavedParcel(browserStorage, savedReference);
                setSaved(readSavedParcels(browserStorage));
                setMessage(removed ? "Parcel removed from this browser." : "Browser storage is unavailable or unreadable. No changes were saved.");
              }}>{t("Remove")}</button>
            </li>
          ))}
        </ul>
      )}
      <p role="status">{message && t(message)}</p>
    </section>
  );
}