import { error } from "@sveltejs/kit";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { safePlaceId } from "$lib/server/animation-export";
import { EXPORT_DIR } from "$lib/server/paths";

export async function GET({ params }) {
  if (!safePlaceId(params.placeId)) throw error(400, "Invalid export file");
  const expectedFile = new RegExp(`^${params.placeId}-building-years-(12|20|30)s\\.(mp4|gif)$`);
  if (!expectedFile.test(params.file)) throw error(400, "Invalid export file");

  const filePath = path.join(EXPORT_DIR, params.placeId, params.file);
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
