import { error } from "@sveltejs/kit";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { safePlaceId } from "$lib/server/animation-export";

export async function GET({ params }) {
  const expectedFiles = [`${params.placeId}-building-years.mp4`, `${params.placeId}-building-years.gif`];
  if (!safePlaceId(params.placeId) || !expectedFiles.includes(params.file)) throw error(400, "Invalid export file");

  const filePath = path.resolve(process.cwd(), "..", "exports", params.placeId, params.file);
  try {
    const body = await readFile(filePath);
    const type = params.file.endsWith(".mp4") ? "video/mp4" : "image/gif";
    return new Response(body, {
      headers: {
        "content-type": type,
        "content-disposition": `attachment; filename="${params.file}"`,
        "cache-control": "no-store"
      }
    });
  } catch {
    throw error(404, "Export not found");
  }
}
