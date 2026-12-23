import { readPlaces } from "$lib/server/places";

export async function load() {
  const places = await readPlaces();
  return {
    places: places.map(({ id, name, bbrLocality, postal }) => ({ id, name, bbrLocality, postal }))
  };
}
