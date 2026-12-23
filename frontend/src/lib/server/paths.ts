import path from "node:path";

/**
 * Filesystem locations used by the server routes. The app runs from `frontend/`,
 * so defaults resolve against the repository root one level up. Set the
 * environment variables (preferably to absolute paths) to run it elsewhere.
 */
const repoRoot = path.resolve(process.cwd(), "..");

/** Generated city data and `places.json`; shared with the `building-years` CLI. */
export const DATA_DIR = path.resolve(process.env.BUILDING_YEARS_DATA_DIR || path.join(repoRoot, "data", "generated"));

/** Rendered MP4/GIF animations. */
export const EXPORT_DIR = path.resolve(process.env.BUILDING_YEARS_EXPORT_DIR || path.join(repoRoot, "exports"));

/** Resolves `fileName` inside `root`, rejecting paths that escape it. */
export function resolveInside(root: string, fileName: string) {
  const absolutePath = path.resolve(root, fileName);
  if (!absolutePath.startsWith(`${root}${path.sep}`)) throw new Error(`Path escapes ${root}: ${fileName}`);
  return absolutePath;
}
