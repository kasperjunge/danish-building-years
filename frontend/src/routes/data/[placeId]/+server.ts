import { error, json } from "@sveltejs/kit";
import { readFile } from "node:fs/promises";
import path from "node:path";

type Place = {
  id: string;
  files: {
    buildings: string;
    context: string;
    bbrPoints: string;
  };
};

const dataRoot = path.resolve(process.cwd(), "../data");

async function readJsonFile(fileName: string) {
  const absolutePath = path.resolve(dataRoot, fileName);
  if (!absolutePath.startsWith(`${dataRoot}${path.sep}`)) {
    throw error(400, "Invalid data file");
  }

  return JSON.parse(await readFile(absolutePath, "utf8"));
}

export async function GET({ params }) {
  const places = (await readJsonFile("places.json")) as Place[];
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
