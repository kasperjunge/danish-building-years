import { describe, expect, it } from "vitest";
import { animationYear, safePlaceId } from "./animation-export";

describe("animationYear", () => {
  it("holds on the first and final years", () => {
    expect(animationYear(0, 180, 1200, 2026)).toBe(1200);
    expect(animationYear(179, 180, 1200, 2026)).toBe(2026);
  });

  it("progresses monotonically", () => {
    const years = Array.from({ length: 180 }, (_, frame) => animationYear(frame, 180, 1200, 2026));
    expect(years.every((year, index) => index === 0 || year >= years[index - 1])).toBe(true);
  });
});

describe("safePlaceId", () => {
  it("accepts generated city slugs", () => {
    expect(safePlaceId("helsingor")).toBe(true);
    expect(safePlaceId("city-2")).toBe(true);
  });

  it("rejects paths", () => {
    expect(safePlaceId("../helsingor")).toBe(false);
    expect(safePlaceId("city/file")).toBe(false);
  });
});
