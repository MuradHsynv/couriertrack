import { expect, it } from "vitest";
import { optimize, distance } from "./route";
it("keeps the start and finds the shortest open path", () => {
  const points = [0, 3, 1, 2].map((longitude) => ({ latitude: 0, longitude }));
  const route = optimize(points);
  expect(route.stops.map((p) => p.longitude)).toEqual([0, 1, 2, 3]);
  expect(route.km).toBeCloseTo(333.58, 1);
  expect(distance(points[0], points[0])).toBe(0);
  expect(optimize([]).km).toBe(0);
  expect(() => optimize(Array(11).fill(points[0]))).toThrow();
});
