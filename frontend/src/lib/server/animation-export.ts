import { mkdir, readFile, rename, rm } from "node:fs/promises";
import { spawn } from "node:child_process";
import path from "node:path";
import sharp from "sharp";
import { projectedBounds, projectToViewport, type ProjectedBounds } from "$lib/map-projection";

export const EXPORT_WIDTH = 1080;
export const EXPORT_HEIGHT = 1350;
export const EXPORT_FPS = 12;
export const EXPORT_DURATIONS = [12, 20, 30] as const;
export type ExportDuration = (typeof EXPORT_DURATIONS)[number];

type PointFeature = {
  geometry: { coordinates: number[] };
  properties: { id: string; year: number | null; conditionOfConstruction: string | null };
};

type ContextFeature = {
  geometry: { coordinates: number[][] };
  properties: { kind: "road" | "coastline" };
};

type Place = {
  id: string;
  name: string;
  files: { bbrPoints: string; context: string };
};

type FeatureCollection<T> = { features: T[] };

export type ExportResult = {
  placeId: string;
  mp4File: string;
  gifFile: string;
  startYear: number;
  endYear: number;
  durationSeconds: ExportDuration;
};

const eraColors = [
  [1500, "#541b34"],
  [1850, "#8f2540"],
  [1900, "#c4512d"],
  [1930, "#e38b35"],
  [1960, "#d3b64b"],
  [1990, "#5f9f78"],
  [Infinity, "#277c88"]
] as const;

export function buildAnimationTimeline(
  totalFrames: number,
  buildingYears: number[],
  startYear: number,
  endYear: number,
  densityWeight = 0.8
) {
  if (totalFrames <= 0) return [];
  if (startYear >= endYear) return Array.from({ length: totalFrames }, () => startYear);

  const validYears = buildingYears.filter((year) => year >= startYear && year <= endYear);
  const countsByYear = new Map<number, number>();
  for (const year of validYears) countsByYear.set(year, (countsByYear.get(year) ?? 0) + 1);

  const clampedDensityWeight = validYears.length > 0 ? Math.max(0, Math.min(1, densityWeight)) : 0;
  const totalBuildings = Math.max(validYears.length, 1);
  const yearRange = endYear - startYear;
  const scoredYears: Array<{ year: number; score: number }> = [];
  let cumulativeBuildings = 0;

  for (let year = startYear; year <= endYear; year += 1) {
    cumulativeBuildings += countsByYear.get(year) ?? 0;
    const buildingProgress = cumulativeBuildings / totalBuildings;
    const chronologicalProgress = (year - startYear) / yearRange;
    scoredYears.push({
      year,
      score: clampedDensityWeight * buildingProgress + (1 - clampedDensityWeight) * chronologicalProgress
    });
  }

  return Array.from({ length: totalFrames }, (_, frame) => {
    const progress = totalFrames <= 1 ? 1 : frame / (totalFrames - 1);
    if (progress <= 0.05) return startYear;
    if (progress >= 0.92) return endYear;

    const activeProgress = (progress - 0.05) / 0.87;
    let low = 0;
    let high = scoredYears.length - 1;
    while (low < high) {
      const middle = Math.floor((low + high) / 2);
      if (scoredYears[middle].score < activeProgress) low = middle + 1;
      else high = middle;
    }
    return scoredYears[low].year;
  });
}

export function safePlaceId(placeId: string) {
  return /^[a-z0-9-]+$/.test(placeId);
}

export function isExportDuration(value: number): value is ExportDuration {
  return EXPORT_DURATIONS.includes(value as ExportDuration);
}

export async function generateAnimation(repoRoot: string, placeId: string, durationSeconds: ExportDuration = 12): Promise<ExportResult> {
  if (!safePlaceId(placeId)) throw new Error("Invalid city id");
  if (!isExportDuration(durationSeconds)) throw new Error("Invalid animation duration");

  const dataRoot = path.join(repoRoot, "data");
  const places = JSON.parse(await readFile(path.join(dataRoot, "places.json"), "utf8")) as Place[];
  const place = places.find((candidate) => candidate.id === placeId);
  if (!place) throw new Error("Unknown city");

  const pointsData = JSON.parse(await readFile(path.join(dataRoot, place.files.bbrPoints), "utf8")) as FeatureCollection<PointFeature>;
  const contextData = JSON.parse(await readFile(path.join(dataRoot, place.files.context), "utf8")) as FeatureCollection<ContextFeature>;
  const points = pointsData.features.filter(
    (feature) => feature.properties.year !== null && feature.properties.year >= 1200 && feature.properties.conditionOfConstruction !== "demolished"
  );
  if (points.length === 0) throw new Error("This city has no dated BBR points to animate");

  const years = points.map((feature) => feature.properties.year as number);
  const startYear = Math.min(...years);
  const endYear = Math.max(...years);
  const sampledPoints = sample(points, 7000);
  const sampledContext = sample(contextData.features, 1600);
  const bounds = calculateBounds(points);
  const totalFrames = durationSeconds * EXPORT_FPS;
  const frameYears = buildAnimationTimeline(totalFrames, years, startYear, endYear);
  const exportRoot = path.join(repoRoot, "exports", place.id);
  const tempRoot = path.join(exportRoot, `.frames-${Date.now()}`);
  const fileStem = `${place.id}-building-years-${durationSeconds}s`;
  const mp4Temp = path.join(exportRoot, `${fileStem}.tmp.mp4`);
  const gifTemp = path.join(exportRoot, `${fileStem}.tmp.gif`);
  const mp4Path = path.join(exportRoot, `${fileStem}.mp4`);
  const gifPath = path.join(exportRoot, `${fileStem}.gif`);

  await mkdir(tempRoot, { recursive: true });
  try {
    for (let batchStart = 0; batchStart < totalFrames; batchStart += 6) {
      const frames = Array.from({ length: Math.min(6, totalFrames - batchStart) }, (_, offset) => batchStart + offset);
      await Promise.all(frames.map(async (frame) => {
        const year = frameYears[frame];
        const svg = renderFrame(place.name, year, startYear, endYear, sampledPoints, years, sampledContext, bounds);
        await sharp(Buffer.from(svg)).png().toFile(path.join(tempRoot, `frame-${String(frame).padStart(4, "0")}.png`));
      }));
    }

    const input = path.join(tempRoot, "frame-%04d.png");
    await runFfmpeg(["-y", "-framerate", String(EXPORT_FPS), "-i", input, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4Temp]);
    await runFfmpeg(["-y", "-framerate", String(EXPORT_FPS), "-i", input, "-vf", "fps=12,scale=720:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer", "-loop", "0", gifTemp]);
    await rename(mp4Temp, mp4Path);
    await rename(gifTemp, gifPath);
  } finally {
    await rm(tempRoot, { recursive: true, force: true });
    await rm(mp4Temp, { force: true });
    await rm(gifTemp, { force: true });
  }

  return {
    placeId: place.id,
    mp4File: `${fileStem}.mp4`,
    gifFile: `${fileStem}.gif`,
    startYear,
    endYear,
    durationSeconds
  };
}

function sample<T>(items: T[], limit: number) {
  if (items.length <= limit) return items;
  const step = items.length / limit;
  return Array.from({ length: limit }, (_, index) => items[Math.floor(index * step)]);
}

function calculateBounds(points: PointFeature[]) {
  return projectedBounds(points.map((feature) => feature.geometry.coordinates), 0.055);
}

function renderFrame(
  cityName: string,
  year: number,
  startYear: number,
  endYear: number,
  points: PointFeature[],
  allYears: number[],
  context: ContextFeature[],
  bounds: ProjectedBounds
) {
  const map = { x: 54, y: 180, width: 972, height: 900 };
  const project = (coordinate: number[]) => projectToViewport(coordinate, bounds, map);
  const contextSvg = context.map((feature) => {
    const pathPoints = feature.geometry.coordinates.map((coordinate) => {
      const point = project(coordinate);
      return `${point.x.toFixed(1)},${point.y.toFixed(1)}`;
    }).join(" ");
    const coast = feature.properties.kind === "coastline";
    return `<polyline points="${pathPoints}" fill="none" stroke="${coast ? "#4b8f93" : "#c7bcae"}" stroke-width="${coast ? 2.2 : 1.1}" opacity="${coast ? 0.85 : 0.55}"/>`;
  }).join("");
  const visible = points.filter((feature) => (feature.properties.year as number) <= year);
  const visibleCount = allYears.filter((buildingYear) => buildingYear <= year).length;
  const pointSvg = visible.map((feature) => {
    const point = project(feature.geometry.coordinates);
    return `<circle cx="${point.x.toFixed(1)}" cy="${point.y.toFixed(1)}" r="3.8" fill="${colorFor(feature.properties.year as number)}" stroke="#241f1a" stroke-width="0.55" opacity="0.9"/>`;
  }).join("");
  const sliderProgress = endYear === startYear ? 1 : (year - startYear) / (endYear - startYear);
  const sliderX = 100 + sliderProgress * 880;
  const legend = [
    ["Before 1500", "#541b34"], ["1500–1849", "#8f2540"], ["1850–1899", "#c4512d"],
    ["1900–1929", "#e38b35"], ["1930–1959", "#d3b64b"], ["1960–1989", "#5f9f78"], ["1990+", "#277c88"]
  ].map(([label, color], index) => {
    const x = 74 + (index % 4) * 250;
    const y = 1262 + Math.floor(index / 4) * 34;
    return `<circle cx="${x}" cy="${y - 5}" r="8" fill="${color}"/><text x="${x + 16}" y="${y}" class="legend">${label}</text>`;
  }).join("");

  return `<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1350" viewBox="0 0 1080 1350">
    <style>text{font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;fill:#241f1a}.title{font-size:48px;font-weight:850}.kicker{font-size:17px;font-weight:800;letter-spacing:2px;fill:#736655}.year{font-size:34px;font-weight:900}.small{font-size:16px;font-weight:700;fill:#736655}.legend{font-size:17px;font-weight:750}</style>
    <rect width="1080" height="1350" fill="#e9e0d2"/>
    <text x="54" y="62" class="kicker">DANISH BUILDING YEARS</text>
    <text x="54" y="124" class="title">${escapeXml(cityName)}</text>
    <rect x="${map.x}" y="${map.y}" width="${map.width}" height="${map.height}" rx="8" fill="#f3efe5" stroke="#b9ad9d" stroke-width="2"/>
    <clipPath id="map-clip"><rect x="${map.x}" y="${map.y}" width="${map.width}" height="${map.height}" rx="8"/></clipPath>
    <g clip-path="url(#map-clip)">${contextSvg}${pointSvg}</g>
    <g>
      <rect x="790" y="208" width="206" height="112" rx="8" fill="#fffaf1" fill-opacity="0.94" stroke="#b9ad9d" stroke-width="2"/>
      <text x="893" y="240" text-anchor="middle" class="kicker">BUILT BY</text>
      <text x="893" y="299" text-anchor="middle" font-size="58" font-weight="900">${year}</text>
    </g>
    <text x="54" y="1138" class="year">Built by ${year}</text>
    <text x="1026" y="1138" text-anchor="end" class="small">${visibleCount.toLocaleString("en-US")} dated buildings</text>
    <line x1="100" y1="1187" x2="980" y2="1187" stroke="#b9ad9d" stroke-width="12" stroke-linecap="round"/>
    <line x1="100" y1="1187" x2="${sliderX}" y2="1187" stroke="#256366" stroke-width="12" stroke-linecap="round"/>
    <circle cx="${sliderX}" cy="1187" r="19" fill="#fffaf1" stroke="#256366" stroke-width="8"/>
    <text x="100" y="1222" class="small">${startYear}</text><text x="980" y="1222" text-anchor="end" class="small">${endYear}</text>
    ${legend}
    <text x="1026" y="1327" text-anchor="end" class="small">INSPIRE BBR · OpenStreetMap contributors</text>
  </svg>`;
}

function colorFor(year: number) {
  return eraColors.find(([upper]) => year < upper)?.[1] ?? "#277c88";
}

function escapeXml(value: string) {
  return value.replace(/[<>&'\"]/g, (character) => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;", "'": "&apos;", '"': "&quot;" })[character] as string);
}

function runFfmpeg(args: string[]) {
  return new Promise<void>((resolve, reject) => {
    const child = spawn("ffmpeg", args, { stdio: ["ignore", "ignore", "pipe"] });
    let stderr = "";
    child.stderr.on("data", (chunk) => (stderr += chunk.toString()));
    child.on("error", (error: NodeJS.ErrnoException) => {
      reject(new Error(error.code === "ENOENT" ? "FFmpeg is required to generate animations" : error.message));
    });
    child.on("close", (code) => code === 0 ? resolve() : reject(new Error(`FFmpeg failed (${code}): ${stderr.slice(-1200)}`)));
  });
}
