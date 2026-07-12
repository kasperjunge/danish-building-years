import { error, json } from "@sveltejs/kit";
import path from "node:path";
import { generateAnimation, isExportDuration } from "$lib/server/animation-export";

export async function POST({ params, request }) {
  try {
    const body = await request.json().catch(() => ({}));
    const durationSeconds = Number(body.durationSeconds ?? 12);
    if (!isExportDuration(durationSeconds)) throw new Error("Invalid animation duration");
    const repoRoot = path.resolve(process.cwd(), "..");
    const result = await generateAnimation(repoRoot, params.placeId, durationSeconds);
    return json({
      ...result,
      mp4Url: `/export/${result.placeId}/${result.mp4File}`,
      gifUrl: `/export/${result.placeId}/${result.gifFile}`
    });
  } catch (cause) {
    const message = cause instanceof Error ? cause.message : "Animation generation failed";
    const status = message === "Unknown city" ? 404 : message === "Invalid animation duration" ? 400 : 500;
    throw error(status, message);
  }
}
