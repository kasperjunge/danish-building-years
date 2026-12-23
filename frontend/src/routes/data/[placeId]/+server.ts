import { error, json } from "@sveltejs/kit";
import { readDataFile, readPlaces } from "$lib/server/places";

export async function GET({ params }) {
  const places = await readPlaces();
  const place = places.find((candidate) => candidate.id === params.placeId);
  if (!place) throw error(404, "Unknown place");

  try {
    return json({
      buildings: await readDataFile(place.files.buildings),
      bbrPoints: await readDataFile(place.files.bbrPoints),
      context: await readDataFile(place.files.context)
    });
  } catch (cause) {
    const code = (cause as NodeJS.ErrnoException).code;
    if (code === "ENOENT") throw error(404, `Generated files for ${place.name} are missing; run add-city again`);
    throw error(400, "Invalid data file");
  }
}
