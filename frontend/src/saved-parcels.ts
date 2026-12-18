export const SAVED_PARCELS_KEY = "couriertrack.saved-parcels.v1";
export const MAX_SAVED_PARCELS = 10;

type ParcelStorage = Pick<Storage, "getItem" | "setItem">;
type StorageAccess = () => ParcelStorage;
type ReadResult = { ok: true; references: string[] } | { ok: false };
export type SaveResult = "saved" | "duplicate" | "full" | "invalid" | "unavailable";

// Current public references are generated as CT- followed by six characters.
// Permit all ASCII letters/digits for existing references, not arbitrary text.
export function normalizeReference(value: string): string | null {
  const reference = value.trim().toUpperCase();
  return /^CT-[A-Z0-9]{6}$/.test(reference) ? reference : null;
}

export function trackingRoute(reference: string): string {
  const valid = normalizeReference(reference);
  if (!valid) throw new Error("Invalid tracking reference");
  return `/track?ref=${encodeURIComponent(valid)}`;
}

export function trackingUrl(reference: string, pageUrl: string): string {
  const base = new URL(pageUrl);
  base.username = "";
  base.password = "";
  base.search = "";
  base.hash = trackingRoute(reference);
  return base.href;
}

export function readSavedParcels(storage: StorageAccess): ReadResult {
  try {
    const raw = storage().getItem(SAVED_PARCELS_KEY);
    if (raw === null) return { ok: true, references: [] };
    const data: unknown = JSON.parse(raw);
    if (!Array.isArray(data)) return { ok: false };
    const references = Array.from(new Set(data.flatMap((value: unknown) => {
      if (typeof value !== "string") return [];
      const reference = normalizeReference(value);
      return reference ? [reference] : [];
    }))).slice(0, MAX_SAVED_PARCELS);
    return { ok: true, references };
  } catch {
    return { ok: false };
  }
}

export function saveParcel(storage: StorageAccess, value: string): SaveResult {
  const reference = normalizeReference(value);
  if (!reference) return "invalid";
  const result = readSavedParcels(storage);
  if (!result.ok) return "unavailable";
  if (result.references.includes(reference)) return "duplicate";
  if (result.references.length >= MAX_SAVED_PARCELS) return "full";
  try {
    storage().setItem(SAVED_PARCELS_KEY, JSON.stringify([...result.references, reference]));
    return "saved";
  } catch {
    return "unavailable";
  }
}

export function removeSavedParcel(storage: StorageAccess, value: string): boolean {
  const reference = normalizeReference(value);
  const result = readSavedParcels(storage);
  if (!reference || !result.ok) return false;
  try {
    storage().setItem(SAVED_PARCELS_KEY, JSON.stringify(result.references.filter((item) => item !== reference)));
    return true;
  } catch {
    return false;
  }
}