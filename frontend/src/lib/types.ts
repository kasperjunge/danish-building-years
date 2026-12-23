/** Shapes of the files written by the `building-years add-city` CLI. */

export type BuildingFeature = {
  type: "Feature";
  geometry: { type: "Polygon"; coordinates: number[][][] };
  properties: {
    id: string;
    building: string;
    name: string | null;
    year: number | null;
    yearLabel?: string | null;
    source: string;
  };
};

export type BbrFeature = {
  type: "Feature";
  geometry: { type: "Point"; coordinates: number[] };
  properties: {
    id: string;
    source: string;
    sourceUrl: string;
    address: string;
    year: number | null;
    yearRaw: string | null;
    renovationYear: number | null;
    currentUse: string | null;
    buildingNature: string | null;
    conditionOfConstruction: string | null;
    officialArea: number | null;
    floorsAboveGround: number | null;
    materialOfWall: string | null;
    materialOfRoof: string | null;
    inspireLocalId: string | null;
  };
};

export type ContextFeature = {
  type: "Feature";
  geometry: { type: "LineString"; coordinates: number[][] };
  properties: {
    id: string;
    kind: "road" | "coastline";
    highway: string | null;
    name: string | null;
  };
};

export type MapFeature = BuildingFeature | BbrFeature | ContextFeature;

export type FeatureCollection<T> = {
  type: "FeatureCollection";
  generatedAt: string;
  attribution: string;
  bbox?: [number, number, number, number];
  features: T[];
  summary?: {
    rows: number;
    features: number;
    missingGeometry: number;
    rowsWithConstructionYear: number;
    rowsWithoutConstructionYear: number;
    featuresWithConstructionYear: number;
    featuresWithoutConstructionYear: number;
    minYear: number;
    maxYear: number;
  };
};

/** One entry of the `places.json` city registry. */
export type Place = {
  id: string;
  name: string;
  bbrLocality: string;
  postal: string;
  bbox?: { south: number; west: number; north: number; east: number };
  files: {
    buildings: string;
    context: string;
    bbrPoints: string;
    bbrRecords?: string;
  };
};

/** The registry fields the browser needs. */
export type PlaceSummary = Pick<Place, "id" | "name" | "bbrLocality" | "postal">;

/** Response of `GET /data/[placeId]`. */
export type PlaceDataset = {
  buildings: FeatureCollection<BuildingFeature>;
  bbrPoints: FeatureCollection<BbrFeature>;
  context: FeatureCollection<ContextFeature>;
};

export function isDemolished(feature: BbrFeature) {
  return feature.properties.conditionOfConstruction === "demolished";
}
