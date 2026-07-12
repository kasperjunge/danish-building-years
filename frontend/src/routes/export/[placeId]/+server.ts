import { error, json } from "@sveltejs/kit";
import path from "node:path";
import { generateAnimation } from "$lib/server/animation-export";

export async function POST({ params }) {
  try {
    const repoRoot = path.resolve(process.cwd(), "..");
    const result = await generateAnimation(repoRoot, params.placeId);
    return json({
      ...result,
      mp4Url: `/export/${result.placeId}/${result.mp4File}`,
      gifUrl: `/export/${result.placeId}/${result.gifFile}`
    });
  } catch (cause) {
    const message = cause instanceof Error ? cause.message : "Animation generation failed";
    throw error(message === "Unknown city" ? 404 : 500, message);
  }
}
