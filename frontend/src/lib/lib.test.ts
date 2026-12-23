import { describe, expect, it } from "vitest";
import { colorFor, eraLabel, UNKNOWN_COLOR } from "./eras";
import { sampleEvenly } from "./features";
import { humanize } from "./format";
import { buildActivityBins, busiestBin, percentage, topBins } from "./stats";
import type { BbrFeature } from "./types";

const bbr = (year: number | null) => ({ properties: { year } }) as BbrFeature;

describe("eras", () => {
  it("maps years to era colours and labels", () => {
    expect(colorFor(null)).toBe(UNKNOWN_COLOR);
    expect(colorFor(1499)).toBe("#541b34");
    expect(colorFor(1500)).toBe("#8f2540");
    expect(colorFor(2020)).toBe("#277c88");
    expect(eraLabel(1925)).toBe("Harbour industry");
    expect(eraLabel(null)).toBe("Unknown year");
  });
});

describe("stats", () => {
  it("bins years by decade and keeps empty decades", () => {
    const bins = buildActivityBins([bbr(1901), bbr(1905), bbr(1932), bbr(null), bbr(900)]);
    expect(bins).toEqual([
      { decade: 1900, count: 2 },
      { decade: 1910, count: 0 },
      { decade: 1920, count: 0 },
      { decade: 1930, count: 1 },
      { decade: 1940, count: 0 }
    ]);
    expect(busiestBin(bins)).toEqual({ decade: 1900, count: 2 });
    expect(topBins(bins, 5).map((bin) => bin.decade)).toEqual([1900, 1930]);
  });

  it("computes percentages safely", () => {
    expect(percentage(1, 3)).toBe(33.3);
    expect(percentage(1, 0)).toBe(0);
  });
});

describe("helpers", () => {
  it("samples evenly", () => {
    expect(sampleEvenly([1, 2, 3], 5)).toEqual([1, 2, 3]);
    expect(sampleEvenly([0, 1, 2, 3, 4, 5], 3)).toEqual([0, 2, 4]);
  });

  it("humanizes BBR codes", () => {
    expect(humanize("residentialBuilding")).toBe("Residential building");
    expect(humanize(null)).toBe("Unknown");
  });
});
