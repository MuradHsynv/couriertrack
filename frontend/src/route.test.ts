import { describe, expect, it } from "vitest";
import { distance, MAX_ROUTE_STOPS, optimize } from "./route";

describe("straight-line route", () => {
  const origin = { lat: 0, lng: 0, id: "origin" };
  const east = { lat: 0, lng: 1, id: "east" };
  const furtherEast = { lat: 0, lng: 2, id: "further" };

  it("calculates symmetric great-circle distances", () => {
    expect(distance(origin, origin)).toBe(0);
    expect(distance(origin, east)).toBeCloseTo(111.195, 2);
    expect(distance(east, origin)).toBeCloseTo(distance(origin, east), 10);
    expect(distance(origin, { lat: 0, lng: 180 })).toBeCloseTo(Math.PI * 6371, 5);
  });

  it("handles empty and single routes", () => {
    expect(optimize([])).toEqual({ km: 0, stops: [] });
    expect(optimize([origin])).toEqual({ km: 0, stops: [origin] });
  });

  it("optimizes an open path without changing its first stop or input", () => {
    const input = [origin, furtherEast, east];
    const route = optimize(input);
    expect(route.stops.map((stop) => stop.id)).toEqual(["origin", "east", "further"]);
    expect(route.km).toBeCloseTo(distance(origin, furtherEast), 8);
    expect(input).toEqual([origin, furtherEast, east]);
    expect(optimize([furtherEast, origin, east]).stops.map((stop) => stop.id))
      .toEqual(["further", "east", "origin"]);
    expect(optimize([origin, east]).km).toBeCloseTo(distance(origin, east), 10);
  });

  it("retains distinct stops at duplicate locations", () => {
    const duplicate = { ...origin, id: "duplicate" };
    const route = optimize([origin, east, duplicate]);
    expect(route.stops.map((stop) => stop.id)).toEqual(["origin", "duplicate", "east"]);
    expect(route.km).toBeCloseTo(distance(origin, east), 10);
  });

  it("accepts ten stops and rejects more", () => {
    const stops = Array.from({ length: MAX_ROUTE_STOPS }, (_, index) => ({ lat: 0, lng: index, id: index }));
    const route = optimize(stops);
    expect(route.stops.map((stop) => stop.id)).toEqual(stops.map((stop) => stop.id));
    expect(route.km).toBeCloseTo(distance(stops[0], stops[9]), 8);
    expect(() => optimize([...stops, origin])).toThrow(RangeError);
  });
});