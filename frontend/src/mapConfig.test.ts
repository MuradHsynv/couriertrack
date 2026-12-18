import { expect, it } from "vitest";
import { center, tiles } from "./mapConfig";
it("only defaults to community street tiles for local interactive development", () => {
  expect(tiles("localhost", "", "")?.url).toContain("tile.openstreetmap.org");
  expect(tiles("public.example", "", "")).toBeNull();
  expect(
    tiles("public.example", "http://example.com/{z}/{x}/{y}", "credit"),
  ).toBeNull();
  expect(
    tiles("public.example", "https://example.com/{z}/{x}/{y}", ""),
  ).toBeNull();
  expect(
    tiles("public.example", "https://example.com/{z}/{x}/{y}", "Provider")
      ?.credit,
  ).toBe("Provider");
});
it("validates the initial viewport", () => {
  expect(center("51.2,-2.2")).toEqual([51.2, -2.2]);
  expect(center("no,1234")).toEqual(center(undefined));
});
