import { error, json } from "@sveltejs/kit";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { DATA_ROOT, readPlaces } from "$lib/server/places";

async function readJsonFile(fileName: string) {
  const absolutePath = path.resolve(DATA_ROOT, fileName);
  if (!absolutePath.startsWith(`${DATA_ROOT}${path.sep}`)) {
    throw error(400, "Invalid data file");
  }

  return JSON.parse(await readFile(absolutePath, "utf8"));
}

export async function GET({ params }) {
  const places = await readPlaces();
  const place = places.find((candidate) => candidate.id === params.placeId);

  if (!place) {
    throw error(404, "Unknown place");
  }

  return json({
    buildings: await readJsonFile(place.files.buildings),
    bbrPoints: await readJsonFile(place.files.bbrPoints),
    context: await readJsonFile(place.files.context)
  });
}
