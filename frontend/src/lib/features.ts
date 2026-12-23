import { projectedBounds, type ProjectedBounds } from "$lib/map-projection";
import type { MapFeature } from "$lib/types";

/** Picks at most `maxCount` items spread evenly across the input. */
export function sampleEvenly<T>(items: T[], maxCount: number): T[] {
  if (items.length <= maxCount) return items;
  const step = items.length / maxCount;
  return Array.from({ length: maxCount }, (_, index) => items[Math.floor(index * step)]);
}

export function featureCoordinates(feature: MapFeature): number[][] {
  if (feature.geometry.type === "Point") return [feature.geometry.coordinates];
  if (feature.geometry.type === "Polygon") return feature.geometry.coordinates[0];
  return feature.geometry.coordinates;
}

export function featureBounds(features: MapFeature[]): ProjectedBounds {
  return projectedBounds(features.flatMap(featureCoordinates));
}
