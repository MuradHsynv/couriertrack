import { describe, expect, it } from "vitest";
import {
  MAX_SAVED_PARCELS,
  normalizeReference,
  readSavedParcels,
  removeSavedParcel,
  saveParcel,
  SAVED_PARCELS_KEY,
  trackingRoute,
  trackingUrl,
} from "./saved-parcels";

function memoryStorage(initial: string | null = null) {
  let value = initial;
  return {
    getItem: (key: string) => key === SAVED_PARCELS_KEY ? value : null,
    setItem: (key: string, next: string) => { if (key === SAVED_PARCELS_KEY) value = next; },
  };
}

describe("public tracking links", () => {
  it("normalizes references but rejects invalid or personal input", () => {
    expect(normalizeReference(" ct-abc123 ")).toBe("CT-ABC123");
    for (const value of ["", "CT-ABC12", "CT-ABC1234", "CT-A B123", "Jane Doe", "CT-ABC/23", "CT-ABC123?token=x"]) {
      expect(normalizeReference(value)).toBeNull();
    }
  });
  it("uses the hash router and excludes unrelated search, hash and credentials", () => {
    expect(trackingRoute("ct-abc123")).toBe("/track?ref=CT-ABC123");
    expect(trackingUrl("CT-ABC123", "https://user:pass@example.com/preview/index.html?private=1#/orders?name=Alice"))
      .toBe("https://example.com/preview/index.html#/track?ref=CT-ABC123");
    expect(trackingUrl("CT-ABC123", "https://example.com//other.example/path?secret=1"))
      .toBe("https://example.com//other.example/path#/track?ref=CT-ABC123");
    expect(() => trackingRoute("CT-A/B123")).toThrow();
  });
});

describe("saved parcel storage", () => {
  it("saves only references explicitly and prevents duplicates", () => {
    const storage = memoryStorage();
    const access = () => storage;
    expect(readSavedParcels(access)).toEqual({ ok: true, references: [] });
    expect(saveParcel(access, " CT-ABC123 ")).toBe("saved");
    expect(saveParcel(access, "ct-abc123")).toBe("duplicate");
    expect(saveParcel(access, "Alice Smith")).toBe("invalid");
    expect(storage.getItem(SAVED_PARCELS_KEY)).toBe('["CT-ABC123"]');
  });
  it("limits to ten and permits saving again after removal", () => {
    const storage = memoryStorage();
    const access = () => storage;
    for (let i = 0; i < MAX_SAVED_PARCELS; i++) {
      expect(saveParcel(access, `CT-${String(i).padStart(6, "0")}`)).toBe("saved");
    }
    expect(saveParcel(access, "CT-ABC123")).toBe("full");
    expect(removeSavedParcel(access, "CT-000000")).toBe(true);
    expect(saveParcel(access, "CT-ABC123")).toBe("saved");
    const result = readSavedParcels(access);
    expect(result.ok && result.references).toHaveLength(MAX_SAVED_PARCELS);
  });
  it("filters malformed entries, duplicates, personal data and oversized lists", () => {
    const values: unknown[] = [null, {}, "Alice", "ct-abc123", "CT-ABC123", ...Array.from({ length: 15 }, (_, i) => `CT-${String(i).padStart(6, "0")}`)];
    const storage = memoryStorage(JSON.stringify(values));
    const result = readSavedParcels(() => storage);
    expect(result.ok).toBe(true);
    if (result.ok) {
      expect(result.references).toHaveLength(10);
      expect(result.references[0]).toBe("CT-ABC123");
      expect(result.references).not.toContain("Alice");
    }
  });
  it("does not overwrite unreadable storage and handles blocked access and writes", () => {
    const corrupt = memoryStorage("not-json");
    expect(readSavedParcels(() => corrupt)).toEqual({ ok: false });
    expect(saveParcel(() => corrupt, "CT-ABC123")).toBe("unavailable");
    expect(removeSavedParcel(() => corrupt, "CT-ABC123")).toBe(false);
    expect(corrupt.getItem(SAVED_PARCELS_KEY)).toBe("not-json");
    const blocked = () => { throw new Error("blocked"); };
    expect(readSavedParcels(blocked)).toEqual({ ok: false });
    expect(saveParcel(blocked, "CT-ABC123")).toBe("unavailable");
    const readOnly = () => ({ getItem: () => '["CT-ABC123"]', setItem: () => { throw new Error("quota"); } });
    expect(saveParcel(readOnly, "CT-DEF456")).toBe("unavailable");
    expect(removeSavedParcel(readOnly, "CT-ABC123")).toBe(false);
  });
});