import { describe, expect, it } from "vitest";
import { projectedBounds, projectToViewport, toWebMercator } from "./map-projection";

describe("map projection", () => {
  it("uses Web Mercator latitude scaling", () => {
    const [x1, y1] = toWebMercator([12.6, 56]);
    const [x2] = toWebMercator([12.61, 56]);
    const [, y2] = toWebMercator([12.6, 56.01]);

    expect((y2 - y1) / (x2 - x1)).toBeCloseTo(1 / Math.cos((56 * Math.PI) / 180), 2);
  });

  it("fits with one uniform scale and centers unused space", () => {
    const bounds = projectedBounds([[12, 56], [12.2, 56.1]], 0);
    const a = projectToViewport([12, 56], bounds, { width: 1000, height: 600 });
    const b = projectToViewport([12.2, 56.1], bounds, { width: 1000, height: 600 });
    const projectedA = toWebMercator([12, 56]);
    const projectedB = toWebMercator([12.2, 56.1]);

    const xScale = (b.x - a.x) / (projectedB[0] - projectedA[0]);
    const yScale = (a.y - b.y) / (projectedB[1] - projectedA[1]);
    expect(xScale).toBeCloseTo(yScale, 8);
    expect(a.x).toBeGreaterThanOrEqual(0);
    expect(b.x).toBeLessThanOrEqual(1000);
    expect(b.y).toBeGreaterThanOrEqual(0);
    expect(a.y).toBeLessThanOrEqual(600);
  });
});
