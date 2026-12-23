import { mkdtemp, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { resolveInside } from "./paths";
import { readDataFile, readPlaces } from "./places";

describe("data directory access", () => {
  it("treats a missing registry as no places", async () => {
    const dir = await mkdtemp(path.join(tmpdir(), "places-"));
    expect(await readPlaces(dir)).toEqual([]);
  });

  it("reads the registry and data files", async () => {
    const dir = await mkdtemp(path.join(tmpdir(), "places-"));
    await writeFile(path.join(dir, "places.json"), JSON.stringify([{ id: "a" }]));
    await writeFile(path.join(dir, "a.geojson"), JSON.stringify({ features: [] }));
    expect(await readPlaces(dir)).toEqual([{ id: "a" }]);
    expect(await readDataFile(path.join("a.geojson"), dir)).toEqual({ features: [] });
  });

  it("rejects paths that escape the data directory", async () => {
    expect(() => resolveInside("/srv/data", "../secret.json")).toThrow();
    expect(() => resolveInside("/srv/data", "/etc/passwd")).toThrow();
    expect(resolveInside("/srv/data", "a/b.json")).toBe("/srv/data/a/b.json");
    await expect(readDataFile("../x.json", "/srv/data")).rejects.toThrow();
  });
});
