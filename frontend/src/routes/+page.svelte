<script lang="ts">
  import { onMount } from "svelte";

  type BuildingFeature = {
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

  type BbrFeature = {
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

  type ContextFeature = {
    type: "Feature";
    geometry: { type: "LineString"; coordinates: number[][] };
    properties: {
      id: string;
      kind: "road" | "coastline";
      highway: string | null;
      name: string | null;
    };
  };

  type FeatureCollection<T> = {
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

  type Place = {
    id: string;
    name: string;
    bbrLocality: string;
    postal: string;
  };

  type PlaceDataset = {
    buildings: FeatureCollection<BuildingFeature>;
    bbrPoints: FeatureCollection<BbrFeature>;
    context: FeatureCollection<ContextFeature>;
  };

  type ActivityBin = {
    decade: number;
    count: number;
  };

  type HeatCell = {
    id: string;
    coordinates: number[];
    count: number;
  };

  let {
    data
  }: {
    data: {
      places: Place[];
    };
  } = $props();

  const width = 1280;
  const height = 820;
  const padding = 44;

  let selectedPlaceId = $state<Place["id"]>("");
  let datasetCache = $state<Record<Place["id"], PlaceDataset>>({});
  let loadingPlaceId = $state<Place["id"] | null>(null);
  let loadError = $state<string | null>(null);
  const activePlaceId = $derived((selectedPlaceId || data.places[0]?.id) ?? "");
  const selectedPlace = $derived(data.places.find((place) => place.id === activePlaceId) ?? null);
  const selectedPlaceName = $derived(selectedPlace?.name ?? "Danish Building Years");
  const selectedDataset = $derived(selectedPlace ? (datasetCache[selectedPlace.id] ?? null) : null);
  const footprints = $derived(selectedDataset?.buildings.features ?? []);
  const bbrPoints = $derived(selectedDataset?.bbrPoints.features ?? []);
  const contextFeatures = $derived(selectedDataset?.context.features ?? []);
  const activeBbrPoints = $derived(
    bbrPoints.filter((feature) => feature.properties.conditionOfConstruction !== "demolished")
  );
  const bbrWithYears = $derived(bbrPoints.filter((feature) => feature.properties.year !== null));
  const activeWithYears = $derived(activeBbrPoints.filter((feature) => feature.properties.year !== null));
  const landmarkBuildings = $derived(
    footprints
      .filter((feature) => feature.properties.year !== null)
      .sort((a, b) => (a.properties.year ?? 0) - (b.properties.year ?? 0))
  );
  const yearValues = $derived(bbrWithYears.map((feature) => feature.properties.year as number));
  const oldestYear = $derived(yearValues.length > 0 ? Math.min(...yearValues) : 1000);
  const coverage = $derived(bbrPoints.length > 0 ? Math.round((bbrWithYears.length / bbrPoints.length) * 1000) / 10 : 0);
  const mapBounds = $derived(calculateBounds([...footprints, ...bbrPoints]));

  let selectedBbrId = $state<string | null>(null);
  let selectedLandmarkId = $state<string | null>(null);
  let maxYear = $state(2026);
  let showUnknown = $state(true);
  let showInactive = $state(false);
  let mapMode = $state<"points" | "heat">("points");
  let heatRadius = $state(44);
  let heatIntensity = $state(100);

  const selectedBbr = $derived(bbrPoints.find((feature) => feature.properties.id === selectedBbrId) ?? activeWithYears[0] ?? null);
  const selectedLandmark = $derived(
    selectedLandmarkId ? landmarkBuildings.find((feature) => feature.properties.id === selectedLandmarkId) : null
  );
  const visibleBbrPoints = $derived(
    bbrPoints.filter((feature) => {
      if (!showInactive && feature.properties.conditionOfConstruction === "demolished") return false;
      const year = feature.properties.year;
      if (year === null) return showUnknown;
      return year <= maxYear;
    })
  );
  const visibleWithYears = $derived(visibleBbrPoints.filter((feature) => feature.properties.year !== null));
  const renderedFootprints = $derived(footprints.length > 6500 ? [] : footprints);
  const renderedContext = $derived(contextFeatures.length > 3200 ? contextFeatures.filter(isMajorContextFeature).slice(0, 3200) : contextFeatures);
  const renderedBbrPoints = $derived(sampleFeatures(visibleBbrPoints, 6500));
  const heatCells = $derived(buildHeatCells(visibleBbrPoints));
  const inactiveCount = $derived(bbrPoints.length - activeBbrPoints.length);
  const activityBins = $derived(
    buildActivityBins(
      bbrPoints.filter((feature) => {
        if (!showInactive && feature.properties.conditionOfConstruction === "demolished") return false;
        return feature.properties.year !== null;
      })
    )
  );
  const maxActivityCount = $derived(Math.max(...activityBins.map((bin) => bin.count), 1));
  const busiestDecade = $derived(
    activityBins.length > 0
      ? activityBins.reduce((best, bin) => (bin.count > best.count ? bin : best), activityBins[0])
      : null
  );
  const activityHighlights = $derived(
    activityBins
      .filter((bin) => bin.count > 0)
      .sort((a, b) => b.count - a.count)
      .slice(0, 14)
      .sort((a, b) => a.decade - b.decade)
  );

  onMount(() => {
    if (activePlaceId) void loadPlaceDataset(activePlaceId);
  });

  async function loadPlaceDataset(placeId: Place["id"]) {
    if (!placeId) return;
    if (datasetCache[placeId]) return;

    loadingPlaceId = placeId;
    loadError = null;

    try {
      const response = await fetch(`/data/${placeId}`);
      if (!response.ok) throw new Error(`Failed to load ${placeId}: ${response.status}`);
      const dataset = (await response.json()) as PlaceDataset;
      datasetCache = {
        ...datasetCache,
        [placeId]: dataset
      };
    } catch (error) {
      loadError = error instanceof Error ? error.message : "Failed to load city data";
    } finally {
      if (loadingPlaceId === placeId) loadingPlaceId = null;
    }
  }

  function buildActivityBins(features: BbrFeature[]): ActivityBin[] {
    const years = features
      .map((feature) => feature.properties.year)
      .filter((year): year is number => year !== null && year >= 1200 && year <= 2030);
    if (years.length === 0) return [];

    const start = Math.floor(Math.min(...years) / 10) * 10;
    const end = Math.ceil(Math.max(...years) / 10) * 10;
    const counts = new Map<number, number>();
    for (let decade = start; decade <= end; decade += 10) counts.set(decade, 0);
    for (const year of years) {
      const decade = Math.floor(year / 10) * 10;
      counts.set(decade, (counts.get(decade) ?? 0) + 1);
    }
    return [...counts.entries()].map(([decade, count]) => ({ decade, count }));
  }

  function isMajorContextFeature(feature: ContextFeature) {
    return (
      feature.properties.kind === "coastline" ||
      ["motorway", "trunk", "primary", "secondary", "tertiary", "residential", "service"].includes(feature.properties.highway ?? "")
    );
  }

  function sampleFeatures<T>(features: T[], maxCount: number): T[] {
    if (features.length <= maxCount) return features;
    const step = features.length / maxCount;
    const sampled: T[] = [];
    for (let index = 0; index < maxCount; index += 1) {
      sampled.push(features[Math.floor(index * step)]);
    }
    return sampled;
  }

  function buildHeatCells(features: BbrFeature[]): HeatCell[] {
    if (features.length <= 5000) {
      return features.map((feature) => ({
        id: feature.properties.id,
        coordinates: feature.geometry.coordinates,
        count: 1
      }));
    }

    const grid = new Map<string, { lon: number; lat: number; count: number }>();
    const [west, south, east, north] = mapBounds;
    const columns = 86;
    const rows = 58;

    for (const feature of features) {
      const [lon, lat] = feature.geometry.coordinates;
      const col = Math.min(columns - 1, Math.max(0, Math.floor(((lon - west) / (east - west)) * columns)));
      const row = Math.min(rows - 1, Math.max(0, Math.floor(((lat - south) / (north - south)) * rows)));
      const key = `${col}:${row}`;
      const cell = grid.get(key) ?? { lon: 0, lat: 0, count: 0 };
      cell.lon += lon;
      cell.lat += lat;
      cell.count += 1;
      grid.set(key, cell);
    }

    return [...grid.entries()].map(([id, cell]) => ({
      id,
      coordinates: [cell.lon / cell.count, cell.lat / cell.count],
      count: cell.count
    }));
  }

  function calculateBounds(features: Array<BuildingFeature | BbrFeature>): [number, number, number, number] {
    if (features.length === 0) return [0, 0, 1, 1];

    let west = Infinity;
    let east = -Infinity;
    let south = Infinity;
    let north = -Infinity;

    for (const feature of features) {
      const points = feature.geometry.type === "Point" ? [feature.geometry.coordinates] : feature.geometry.coordinates[0];
      for (const [lon, lat] of points) {
        west = Math.min(west, lon);
        east = Math.max(east, lon);
        south = Math.min(south, lat);
        north = Math.max(north, lat);
      }
    }

    const lonPad = (east - west) * 0.055;
    const latPad = (north - south) * 0.055;
    return [west - lonPad, south - latPad, east + lonPad, north + latPad];
  }

  function project([lon, lat]: number[]) {
    const [west, south, east, north] = mapBounds;
    const x = padding + ((lon - west) / (east - west)) * (width - padding * 2);
    const y = padding + (1 - (lat - south) / (north - south)) * (height - padding * 2);
    return { x, y };
  }

  function polygonPoints(feature: BuildingFeature) {
    return feature.geometry.coordinates[0]
      .map((point) => {
        const { x, y } = project(point);
        return `${x.toFixed(2)},${y.toFixed(2)}`;
      })
      .join(" ");
  }

  function linePoints(feature: ContextFeature) {
    return feature.geometry.coordinates
      .map((point) => {
        const { x, y } = project(point);
        return `${x.toFixed(2)},${y.toFixed(2)}`;
      })
      .join(" ");
  }

  function pointPosition(feature: BbrFeature) {
    return project(feature.geometry.coordinates);
  }

  function heatCellOpacity(cell: HeatCell) {
    return Math.min(0.9, (0.28 + Math.sqrt(cell.count) / 8) * (heatIntensity / 100));
  }

  function heatCellRadius(cell: HeatCell) {
    return heatRadius * Math.min(1.9, 0.68 + Math.sqrt(cell.count) / 4);
  }

  function colorFor(year: number | null) {
    if (year === null) return "#d8d1c4";
    if (year < 1500) return "#541b34";
    if (year < 1850) return "#8f2540";
    if (year < 1900) return "#c4512d";
    if (year < 1930) return "#e38b35";
    if (year < 1960) return "#d3b64b";
    if (year < 1990) return "#5f9f78";
    return "#277c88";
  }

  function eraLabel(year: number | null) {
    if (year === null) return "Unknown year";
    if (year < 1500) return "Medieval";
    if (year < 1850) return "Early town";
    if (year < 1900) return "Trade town";
    if (year < 1930) return "Harbour industry";
    if (year < 1960) return "Modern civic";
    if (year < 1990) return "Late 20th century";
    return "Recent layer";
  }

  function selectBbr(feature: BbrFeature) {
    selectedBbrId = feature.properties.id;
    selectedLandmarkId = null;
  }

  function selectBbrWithKeyboard(event: KeyboardEvent, feature: BbrFeature) {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      selectBbr(feature);
    }
  }

  function selectLandmark(feature: BuildingFeature) {
    selectedLandmarkId = feature.properties.id;
    selectedBbrId = null;
  }

  function selectPlace(placeId: Place["id"]) {
    if (!placeId) return;
    selectedPlaceId = placeId;
    selectedBbrId = null;
    selectedLandmarkId = null;
    void loadPlaceDataset(placeId);
  }
</script>

<svelte:head>
  <title>Danish Building Years</title>
</svelte:head>

<main>
  <header>
    <div class="title-block">
      <span class="eyebrow">INSPIRE BBR · local city data</span>
      <h1>{selectedPlace ? `${selectedPlace.name} Building Years` : "Danish Building Years"}</h1>
    </div>

    <div class="metrics" aria-label="Data summary">
      <div>
        <strong>{bbrPoints.length}</strong>
        <span>BBR records</span>
      </div>
      <div>
        <strong>{bbrWithYears.length}</strong>
        <span>with years</span>
      </div>
      <div>
        <strong>{coverage}%</strong>
        <span>coverage</span>
      </div>
    </div>

    <section class="controls" aria-label="Map controls">
      <label>
        <span>Place</span>
        <select
          value={activePlaceId}
          disabled={data.places.length === 0}
          onchange={(event) => selectPlace((event.currentTarget as HTMLSelectElement).value as Place["id"])}
        >
          {#if data.places.length === 0}
            <option value="">No cities generated</option>
          {:else}
            {#each data.places as place}
              <option value={place.id}>{place.name}</option>
            {/each}
          {/if}
        </select>
      </label>

      <label>
        <span>Built by {maxYear}</span>
        <input type="range" min={oldestYear} max="2026" bind:value={maxYear} disabled={!selectedDataset} />
      </label>

      <label class="toggle">
        <input type="checkbox" bind:checked={showUnknown} />
        <span>Unknown</span>
      </label>

      <label class="toggle">
        <input type="checkbox" bind:checked={showInactive} />
        <span>Inactive</span>
      </label>
    </section>
  </header>

  <section class="layout">
    <section class="map-panel" aria-label={`${selectedPlaceName} map`}>
      <div class="map-topline">
        <div>
          <strong>{visibleWithYears.length}</strong>
          <span>dated BBR points through {maxYear}</span>
        </div>
        <div>
          <strong>{showUnknown ? visibleBbrPoints.length - visibleWithYears.length : 0}</strong>
          <span>unknown year</span>
        </div>
        <div>
          <strong>{inactiveCount}</strong>
          <span>inactive records</span>
        </div>
      </div>

      <div class="modebar" aria-label="Map mode">
        <div class="segments">
          <button type="button" class:active={mapMode === "points"} onclick={() => (mapMode = "points")}>Points</button>
          <button type="button" class:active={mapMode === "heat"} onclick={() => (mapMode = "heat")}>Heatmap</button>
        </div>

        {#if mapMode === "heat"}
          <label>
            <span>Radius {heatRadius}px</span>
            <input type="range" min="16" max="62" bind:value={heatRadius} />
          </label>
          <label>
            <span>Intensity {heatIntensity}%</span>
            <input type="range" min="35" max="100" bind:value={heatIntensity} />
          </label>
        {/if}
      </div>

      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`${selectedPlaceName} BBR building year map`}>
        <defs>
          <pattern id="water-lines" width="34" height="34" patternUnits="userSpaceOnUse" patternTransform="rotate(-18)">
            <line x1="0" y1="17" x2="34" y2="17" stroke="#b9d6d6" stroke-width="1" opacity="0.45" />
          </pattern>

          <filter id="heat-blur" x="-60%" y="-60%" width="220%" height="220%">
            <feGaussianBlur stdDeviation="15" />
          </filter>

          <radialGradient id="heat-kernel">
            <stop offset="0%" stop-color="#4c49a6" stop-opacity="1" />
            <stop offset="28%" stop-color="#7b4aa8" stop-opacity="0.95" />
            <stop offset="50%" stop-color="#d95a67" stop-opacity="0.82" />
            <stop offset="74%" stop-color="#f2df61" stop-opacity="0.62" />
            <stop offset="100%" stop-color="#f2df61" stop-opacity="0" />
          </radialGradient>
        </defs>

        <rect x="0" y="0" width={width} height={height} fill="#f3efe5" />
        <rect x="0" y="0" width={width} height={height} fill="url(#water-lines)" opacity="0.28" />

        {#each renderedContext as feature}
          <polyline
            points={linePoints(feature)}
            class:coastline={feature.properties.kind === "coastline"}
            class:road={feature.properties.kind === "road"}
          />
        {/each}

        {#each renderedFootprints as feature}
          <polygon points={polygonPoints(feature)} />
        {/each}

        {#if mapMode === "heat"}
          <g class="heat-layer" filter="url(#heat-blur)">
            {#each heatCells as cell}
              {@const point = project(cell.coordinates)}
              <circle
                cx={point.x}
                cy={point.y}
                r={heatCellRadius(cell)}
                fill="url(#heat-kernel)"
                opacity={heatCellOpacity(cell)}
              />
            {/each}
          </g>
        {/if}

        {#each renderedBbrPoints as feature}
          {@const point = pointPosition(feature)}
          <circle
            class="bbr-point"
            class:heat-dot={mapMode === "heat"}
            class:selected={feature.properties.id === selectedBbr?.properties.id}
            class:inactive={feature.properties.conditionOfConstruction === "demolished"}
            cx={point.x}
            cy={point.y}
            r={mapMode === "heat" ? 2.4 : feature.properties.year === null ? 2.6 : 3.4}
            fill={mapMode === "heat" ? "#5c55c9" : colorFor(feature.properties.year)}
            role="button"
            tabindex="0"
            onclick={() => selectBbr(feature)}
            onkeydown={(event) => selectBbrWithKeyboard(event, feature)}
          >
            <title>{feature.properties.address}</title>
          </circle>
        {/each}
      </svg>

      {#if data.places.length === 0}
        <div class="map-state setup" role="status">
          <strong>No city data generated yet</strong>
          <span>Run uv --project api run building-years download-bbr, then uv --project api run building-years add-city --name "Roskilde" --postal "4000 Roskilde" --bbox "55.613,12.03,55.675,12.145".</span>
        </div>
      {:else if selectedPlace && loadingPlaceId === selectedPlace.id}
        <div class="map-state" role="status">
          <strong>Loading {selectedPlace.name}</strong>
          <span>Fetching city data…</span>
        </div>
      {:else if selectedPlace && loadError}
        <div class="map-state error" role="alert">
          <strong>Could not load {selectedPlace.name}</strong>
          <span>{loadError}</span>
        </div>
      {/if}
    </section>

    <aside>
      <section class="activity" aria-label="Development activity by decade">
        <div class="section-title">
          <h3>Development Activity</h3>
          {#if busiestDecade}
            <span>{busiestDecade.decade}s peak · {busiestDecade.count} buildings</span>
          {/if}
        </div>

        <div class="activity-bars" role="img" aria-label={`Busiest construction decades in ${selectedPlaceName}`}>
          {#each activityHighlights as bin}
            <div class="activity-row" title={`${bin.decade}s: ${bin.count} buildings`}>
              <span>{bin.decade}s</span>
              <div class="activity-track">
                <div
                  class="activity-bar"
                  style={`width:${Math.max(4, (bin.count / maxActivityCount) * 100)}%; --c:${colorFor(bin.decade)}`}
                ></div>
              </div>
              <strong>{bin.count}</strong>
            </div>
          {/each}
        </div>
      </section>

      <section class="detail">
        {#if selectedBbr}
          <span class="eyebrow">{eraLabel(selectedBbr.properties.year)}</span>
          <h2>{selectedBbr.properties.address}</h2>
          <div class="year">{selectedBbr.properties.year ?? "Unknown"}</div>

          <dl>
            <dt>Use</dt>
            <dd>{selectedBbr.properties.currentUse ?? "unknown"}</dd>
            <dt>Status</dt>
            <dd>{selectedBbr.properties.conditionOfConstruction ?? "unknown"}</dd>
            <dt>Area</dt>
            <dd>{selectedBbr.properties.officialArea ?? "unknown"} m²</dd>
            <dt>Floors</dt>
            <dd>{selectedBbr.properties.floorsAboveGround ?? "unknown"}</dd>
            <dt>Wall</dt>
            <dd>{selectedBbr.properties.materialOfWall ?? "unknown"}</dd>
            <dt>Roof</dt>
            <dd>{selectedBbr.properties.materialOfRoof ?? "unknown"}</dd>
            <dt>Source</dt>
            <dd><a href={selectedBbr.properties.sourceUrl} target="_blank" rel="noreferrer">INSPIRE BBR</a></dd>
          </dl>

          <p class="note">
            Public INSPIRE BBR point extracted from the national GeoPackage. Year `1000` and non-year values are treated as unknown.
          </p>
        {:else if selectedLandmark}
          <span class="eyebrow">Landmark source</span>
          <h2>{selectedLandmark.properties.name}</h2>
          <div class="year">{selectedLandmark.properties.yearLabel ?? selectedLandmark.properties.year}</div>
          <p class="note">Manual landmark source retained as a QA/reference layer beside the BBR points.</p>
        {:else}
          <span class="eyebrow">Local-first tool</span>
          <h2>{data.places.length === 0 ? "Generate a Danish city" : "Select a building"}</h2>
          <p class="note">
            {data.places.length === 0
              ? "This open-source checkout starts without generated BBR/OSM data. Generate a city locally, then it will appear in the place selector."
              : "Click a point on the map to inspect the BBR record behind it."}
          </p>
        {/if}
      </section>

      <section class="timeline" aria-label="Landmark references">
        <h3>Landmark References</h3>
        {#each landmarkBuildings as feature}
          <button
            type="button"
            class:selected={feature.properties.id === selectedLandmark?.properties.id}
            onclick={() => selectLandmark(feature)}
          >
            <span class="dot" style={`--c:${colorFor(feature.properties.year)}`}></span>
            <span>{feature.properties.yearLabel ?? feature.properties.year}</span>
            <strong>{feature.properties.name ?? feature.properties.id}</strong>
          </button>
        {/each}
      </section>

      <section class="legend" aria-label="Era colors">
        <h3>Era Color</h3>
        <span style="--c:#541b34">Before 1500</span>
        <span style="--c:#8f2540">1500-1849</span>
        <span style="--c:#c4512d">1850-1899</span>
        <span style="--c:#e38b35">1900-1929</span>
        <span style="--c:#d3b64b">1930-1959</span>
        <span style="--c:#5f9f78">1960-1989</span>
        <span style="--c:#277c88">1990+</span>
        <span style="--c:#d8d1c4">Unknown</span>
      </section>
    </aside>
  </section>
</main>

<style>
  :global(body) {
    margin: 0;
    font-family:
      Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    color: #241f1a;
    background: #e9e0d2;
  }

  :global(a) {
    color: #256366;
  }

  main {
    min-height: 100vh;
    display: grid;
    grid-template-rows: auto 1fr;
  }

  header {
    display: grid;
    grid-template-columns: minmax(220px, 1fr) auto minmax(420px, 560px);
    gap: 22px;
    align-items: center;
    padding: 18px 22px;
    border-bottom: 1px solid #b9ad9d;
    background: #f7f0e5;
  }

  .title-block {
    display: grid;
    gap: 4px;
  }

  .eyebrow {
    color: #736655;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0;
    text-transform: uppercase;
  }

  h1,
  h2,
  h3,
  p {
    margin: 0;
  }

  h1 {
    font-size: 28px;
    line-height: 1;
  }

  .metrics {
    display: grid;
    grid-template-columns: repeat(3, 100px);
    gap: 10px;
  }

  .metrics div,
  .map-topline div {
    display: grid;
    gap: 2px;
  }

  .metrics strong,
  .map-topline strong {
    font-size: 22px;
    line-height: 1;
  }

  .metrics span,
  .map-topline span,
  label,
  dt,
  dd,
  p,
  .legend span,
  .timeline button {
    font-size: 13px;
  }

  .metrics span,
  .map-topline span,
  dt {
    color: #746958;
  }

  .controls {
    display: grid;
    grid-template-columns: 120px minmax(200px, 1fr) auto auto;
    align-items: center;
    gap: 16px;
  }

  label {
    display: grid;
    gap: 7px;
    font-weight: 700;
  }

  input[type="range"] {
    width: 100%;
    accent-color: #256366;
  }

  select {
    min-height: 31px;
    border: 1px solid #b9ad9d;
    background: #fffaf1;
    color: #241f1a;
    font: inherit;
    font-weight: 800;
    padding: 0 8px;
  }

  .toggle {
    display: flex;
    align-items: center;
    gap: 8px;
    white-space: nowrap;
  }

  .layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 360px;
    min-height: 0;
  }

  .map-panel {
    position: relative;
    min-width: 0;
    background: #f3efe5;
  }

  .map-topline {
    position: absolute;
    z-index: 1;
    top: 18px;
    left: 18px;
    display: flex;
    gap: 18px;
    padding: 11px 14px;
    border: 1px solid rgba(80, 70, 58, 0.24);
    background: rgba(250, 246, 236, 0.9);
    backdrop-filter: blur(10px);
  }

  .modebar {
    position: absolute;
    z-index: 1;
    right: 18px;
    bottom: 18px;
    display: grid;
    grid-template-columns: auto;
    gap: 10px;
    min-width: 220px;
    padding: 12px;
    border: 1px solid rgba(80, 70, 58, 0.24);
    background: rgba(250, 246, 236, 0.9);
    backdrop-filter: blur(10px);
  }

  .map-state {
    position: absolute;
    z-index: 2;
    inset: 50%;
    display: grid;
    gap: 6px;
    width: min(280px, calc(100% - 36px));
    padding: 14px 16px;
    border: 1px solid rgba(80, 70, 58, 0.24);
    background: rgba(250, 246, 236, 0.94);
    color: #241f1a;
    transform: translate(-50%, -50%);
    backdrop-filter: blur(10px);
  }

  .map-state strong {
    font-size: 15px;
  }

  .map-state span {
    color: #746958;
    font-size: 13px;
    font-weight: 700;
  }

  .map-state.error {
    border-color: #9b3542;
  }

  .segments {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 4px;
    padding: 3px;
    background: #e4dbce;
  }

  .segments button {
    min-height: 30px;
    border: 0;
    background: transparent;
    color: #4f463a;
    font-weight: 800;
    cursor: pointer;
  }

  .segments button.active {
    background: #256366;
    color: #fffaf1;
  }

  svg {
    display: block;
    width: 100%;
    height: calc(100vh - 77px);
  }

  polyline {
    fill: none;
    vector-effect: non-scaling-stroke;
    pointer-events: none;
  }

  .road {
    stroke: #c7bcae;
    stroke-width: 1.3;
    opacity: 0.58;
  }

  .coastline {
    stroke: #4b8f93;
    stroke-width: 2.2;
    opacity: 0.82;
  }

  polygon {
    fill: #e3ddd1;
    stroke: rgba(45, 38, 31, 0.32);
    stroke-width: 0.62;
    vector-effect: non-scaling-stroke;
    opacity: 0.58;
    pointer-events: none;
  }

  .heat-layer {
    mix-blend-mode: normal;
    pointer-events: none;
  }

  .bbr-point {
    stroke: rgba(36, 31, 26, 0.58);
    stroke-width: 0.8;
    vector-effect: non-scaling-stroke;
    cursor: pointer;
    opacity: 0.86;
    transition:
      opacity 120ms ease,
      r 120ms ease,
      stroke-width 120ms ease;
  }

  .bbr-point.heat-dot {
    stroke: #fffaf1;
    stroke-width: 1.4;
    opacity: 0.92;
  }

  .bbr-point.inactive {
    opacity: 0.38;
    stroke-dasharray: 2 1;
  }

  .bbr-point:hover,
  .bbr-point.selected {
    opacity: 1;
    stroke: #0f0d0a;
    stroke-width: 2.4;
  }

  aside {
    display: grid;
    align-content: start;
    gap: 22px;
    border-left: 1px solid #b9ad9d;
    background: #fbf5eb;
    padding: 20px;
    overflow: auto;
  }

  .detail {
    display: grid;
    gap: 12px;
  }

  h2 {
    font-size: 22px;
    line-height: 1.12;
  }

  .year {
    font-size: 42px;
    font-weight: 900;
    line-height: 1;
    color: #241f1a;
  }

  dl {
    display: grid;
    grid-template-columns: 62px 1fr;
    gap: 8px 12px;
    margin: 4px 0 0;
  }

  dd {
    margin: 0;
    overflow-wrap: anywhere;
  }

  .note {
    padding-top: 12px;
    border-top: 1px solid #d2c7b9;
    color: #4e463c;
    line-height: 1.45;
  }

  h3 {
    font-size: 13px;
    text-transform: uppercase;
    letter-spacing: 0;
    color: #736655;
    margin-bottom: 9px;
  }

  .activity {
    display: grid;
    gap: 10px;
    padding-bottom: 18px;
    border-bottom: 1px solid #d2c7b9;
  }

  .section-title {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 12px;
  }

  .section-title h3 {
    margin-bottom: 0;
  }

  .section-title span {
    color: #746958;
    font-size: 12px;
    font-weight: 800;
    white-space: nowrap;
  }

  .activity-bars {
    display: grid;
    gap: 6px;
    padding: 10px;
    border: 1px solid #d2c7b9;
    background: #f7f0e5;
  }

  .activity-row {
    display: grid;
    grid-template-columns: 52px minmax(0, 1fr) 32px;
    gap: 8px;
    align-items: center;
  }

  .activity-row span,
  .activity-row strong {
    color: #4e463c;
    font-size: 12px;
    font-weight: 900;
  }

  .activity-row strong {
    text-align: right;
  }

  .activity-track {
    height: 12px;
    background: #e6ddd0;
    overflow: hidden;
  }

  .activity-bar {
    height: 100%;
    background: var(--c);
    border-right: 1px solid rgba(36, 31, 26, 0.22);
  }

  .timeline {
    display: grid;
    gap: 6px;
  }

  .timeline button {
    display: grid;
    grid-template-columns: 14px 74px 1fr;
    gap: 8px;
    align-items: center;
    width: 100%;
    min-height: 34px;
    padding: 7px 8px;
    border: 1px solid transparent;
    background: transparent;
    color: #241f1a;
    text-align: left;
    cursor: pointer;
  }

  .timeline button:hover,
  .timeline button.selected {
    border-color: #cbbfad;
    background: #f2e8da;
  }

  .timeline strong {
    font-weight: 800;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .dot,
  .legend span::before {
    width: 13px;
    height: 13px;
    border: 1px solid rgba(36, 31, 26, 0.48);
    background: var(--c);
  }

  .legend {
    display: grid;
    gap: 8px;
  }

  .legend span {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .legend span::before {
    content: "";
    display: block;
  }

  @media (max-width: 1080px) {
    header {
      grid-template-columns: 1fr;
    }

    .metrics {
      grid-template-columns: repeat(3, minmax(0, 1fr));
    }

    .layout {
      grid-template-columns: 1fr;
    }

    svg {
      height: 68vh;
    }

    aside {
      border-left: 0;
      border-top: 1px solid #b9ad9d;
    }
  }

  @media (max-width: 640px) {
    header {
      padding: 14px;
    }

    h1 {
      font-size: 24px;
    }

    .controls {
      grid-template-columns: 1fr;
    }

    .map-topline {
      top: 10px;
      left: 10px;
      right: 10px;
      justify-content: space-between;
      gap: 10px;
    }

    .modebar {
      position: static;
      border-left: 0;
      border-right: 0;
      border-bottom: 1px solid #b9ad9d;
      background: #fbf5eb;
    }

    .map-topline strong {
      font-size: 18px;
    }

    aside {
      padding: 16px;
    }
  }
</style>
