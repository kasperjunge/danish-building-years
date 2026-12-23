import { readPlaces } from "$lib/server/places";
import type { PlaceSummary } from "$lib/types";

export async function load(): Promise<{ places: PlaceSummary[] }> {
  const places = await readPlaces();
  return {
    places: places.map(({ id, name, bbrLocality, postal }) => ({ id, name, bbrLocality, postal }))
  };
}
