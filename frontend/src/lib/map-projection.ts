export type ProjectedBounds = [west: number, south: number, east: number, north: number];

type Viewport = {
  x?: number;
  y?: number;
  width: number;
  height: number;
  padding?: number;
};

const MAX_MERCATOR_LATITUDE = 85.05112878;

export function toWebMercator([longitude, latitude]: number[]): [number, number] {
  const clampedLatitude = Math.max(-MAX_MERCATOR_LATITUDE, Math.min(MAX_MERCATOR_LATITUDE, latitude));
  const longitudeRadians = (longitude * Math.PI) / 180;
  const latitudeRadians = (clampedLatitude * Math.PI) / 180;
  return [longitudeRadians, Math.log(Math.tan(Math.PI / 4 + latitudeRadians / 2))];
}

export function projectedBounds(coordinates: number[][], paddingRatio = 0.055): ProjectedBounds {
  if (coordinates.length === 0) return [0, 0, 1, 1];

  let west = Infinity;
  let east = -Infinity;
  let south = Infinity;
  let north = -Infinity;

  for (const coordinate of coordinates) {
    const [x, y] = toWebMercator(coordinate);
    west = Math.min(west, x);
    east = Math.max(east, x);
    south = Math.min(south, y);
    north = Math.max(north, y);
  }

  const xPadding = Math.max((east - west) * paddingRatio, 0.00001);
  const yPadding = Math.max((north - south) * paddingRatio, 0.00001);
  return [west - xPadding, south - yPadding, east + xPadding, north + yPadding];
}

export function projectToViewport(coordinate: number[], bounds: ProjectedBounds, viewport: Viewport) {
  const [x, y] = toWebMercator(coordinate);
  const originX = viewport.x ?? 0;
  const originY = viewport.y ?? 0;
  const padding = viewport.padding ?? 0;
  const availableWidth = Math.max(1, viewport.width - padding * 2);
  const availableHeight = Math.max(1, viewport.height - padding * 2);
  const projectedWidth = Math.max(Number.EPSILON, bounds[2] - bounds[0]);
  const projectedHeight = Math.max(Number.EPSILON, bounds[3] - bounds[1]);
  const scale = Math.min(availableWidth / projectedWidth, availableHeight / projectedHeight);
  const fittedWidth = projectedWidth * scale;
  const fittedHeight = projectedHeight * scale;
  const offsetX = originX + padding + (availableWidth - fittedWidth) / 2;
  const offsetY = originY + padding + (availableHeight - fittedHeight) / 2;

  return {
    x: offsetX + (x - bounds[0]) * scale,
    y: offsetY + fittedHeight - (y - bounds[1]) * scale
  };
}
