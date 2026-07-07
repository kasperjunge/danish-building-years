import places from "../../../data/places.json?raw";

export function load() {
  return {
    places: JSON.parse(places)
  };
}
