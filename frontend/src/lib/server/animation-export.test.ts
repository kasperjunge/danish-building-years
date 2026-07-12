import { describe, expect, it } from "vitest";
import { buildAnimationTimeline, isExportDuration, safePlaceId } from "./animation-export";

describe("buildAnimationTimeline", () => {
  const constructionYears = [1200, 1667, 1750, 1850, ...Array.from({ length: 80 }, (_, index) => 1920 + (index % 61)), 2026];

  it("holds on the first and final years", () => {
    const timeline = buildAnimationTimeline(180, constructionYears, 1200, 2026);
    expect(timeline[0]).toBe(1200);
    expect(timeline[6]).toBe(1200);
    expect(timeline[179]).toBe(2026);
    expect(timeline[169]).toBe(2026);
  });

  it("progresses monotonically", () => {
    const timeline = buildAnimationTimeline(180, constructionYears, 1200, 2026);
    expect(timeline.every((year, index) => index === 0 || year >= timeline[index - 1])).toBe(true);
  });

  it("spends more frames in dense construction periods than quiet centuries", () => {
    const timeline = buildAnimationTimeline(180, constructionYears, 1200, 2026);
    const denseFrames = timeline.filter((year) => year >= 1920 && year <= 1980).length;
    const quietFrames = timeline.filter((year) => year > 1300 && year < 1800).length;
    expect(denseFrames).toBeGreaterThan(quietFrames * 3);
  });

  it("retains chronological movement when there are no building events", () => {
    const timeline = buildAnimationTimeline(20, [], 1800, 2000);
    expect(new Set(timeline).size).toBeGreaterThan(5);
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

describe("isExportDuration", () => {
  it("accepts only supported duration presets", () => {
    expect(isExportDuration(12)).toBe(true);
    expect(isExportDuration(20)).toBe(true);
    expect(isExportDuration(30)).toBe(true);
    expect(isExportDuration(15)).toBe(false);
    expect(isExportDuration(0)).toBe(false);
  });
});
