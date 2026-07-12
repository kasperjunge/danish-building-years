<script lang="ts">
  import { onMount, tick } from "svelte";
  import { projectedBounds, projectToViewport } from "$lib/map-projection";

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
  const currentYear = new Date().getFullYear();
  const numberFormatter = new Intl.NumberFormat("en-US");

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
  let maxYear = $state(currentYear);
  let showUnknown = $state(false);
  let showInactive = $state(false);
  let exportOpen = $state(false);
  let exportDuration = $state<12 | 20 | 30>(12);
  let exportStatus = $state<"idle" | "generating" | "done" | "error">("idle");
  let exportError = $state<string | null>(null);
  let exportResult = $state<{ mp4Url: string; gifUrl: string; startYear: number; endYear: number; durationSeconds: number } | null>(null);
  let exportTriggerButton = $state<HTMLButtonElement>();
  let exportActionButton = $state<HTMLButtonElement>();

  const selectedBbr = $derived(selectedBbrId ? (bbrPoints.find((feature) => feature.properties.id === selectedBbrId) ?? null) : null);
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
  const inactiveCount = $derived(bbrPoints.length - activeBbrPoints.length);
  const activeUnknownCount = $derived(activeBbrPoints.length - activeWithYears.length);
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

  function calculateBounds(features: Array<BuildingFeature | BbrFeature | ContextFeature>) {
    const coordinates = features.flatMap((feature) => {
      if (feature.geometry.type === "Point") return [feature.geometry.coordinates];
      if (feature.geometry.type === "Polygon") return feature.geometry.coordinates[0];
      return feature.geometry.coordinates;
    });
    return projectedBounds(coordinates);
  }

  function project(coordinate: number[]) {
    return projectToViewport(coordinate, mapBounds, { width, height, padding });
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

  function formatNumber(value: number) {
    return numberFormatter.format(value);
  }

  function humanize(value: string | null) {
    if (!value) return "Unknown";
    const words = value.replace(/([a-z])([A-Z])/g, "$1 $2").replace(/[_-]+/g, " ").toLowerCase();
    return words.charAt(0).toUpperCase() + words.slice(1);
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

  async function openExport() {
    exportOpen = true;
    exportStatus = "idle";
    exportError = null;
    exportResult = null;
    await tick();
    exportActionButton?.focus();
  }

  async function closeExport() {
    exportOpen = false;
    await tick();
    exportTriggerButton?.focus();
  }

  function handleExportKeydown(event: KeyboardEvent) {
    if (exportOpen && event.key === "Escape") void closeExport();
  }

  async function generateExport() {
    if (!selectedPlace) return;
    exportStatus = "generating";
    exportError = null;
    exportResult = null;

    try {
      const response = await fetch(`/export/${selectedPlace.id}`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ durationSeconds: exportDuration })
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.message ?? "Animation generation failed");
      exportResult = result;
      exportStatus = "done";
    } catch (error) {
      exportError = error instanceof Error ? error.message : "Animation generation failed";
      exportStatus = "error";
    }
  }
</script>

<svelte:window onkeydown={handleExportKeydown} />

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
        <strong>{formatNumber(bbrPoints.length)}</strong>
        <span>BBR records</span>
      </div>
      <div>
        <strong>{formatNumber(bbrWithYears.length)}</strong>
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
        <input type="range" min={oldestYear} max={currentYear} bind:value={maxYear} disabled={!selectedDataset} />
      </label>

      <label class="toggle">
        <input type="checkbox" bind:checked={showUnknown} />
        <span>Unknown</span>
      </label>

      <label class="toggle">
        <input type="checkbox" bind:checked={showInactive} />
        <span>Inactive</span>
      </label>

      <button bind:this={exportTriggerButton} class="export-trigger" type="button" disabled={!selectedDataset} onclick={openExport}>Export animation</button>
    </section>
  </header>

  <section class="layout">
    <section class="map-panel" aria-label={`${selectedPlaceName} map`}>
      <div class="map-topline">
        <div>
          <strong>{formatNumber(visibleWithYears.length)}</strong>
          <span>dated BBR points through {maxYear}</span>
        </div>
        <div>
          <strong>{formatNumber(activeUnknownCount)}</strong>
          <span>{showUnknown ? "unknown years shown" : "unknown years hidden"}</span>
        </div>
        <div>
          <strong>{formatNumber(inactiveCount)}</strong>
          <span>inactive records</span>
        </div>
      </div>

      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`${selectedPlaceName} BBR building year map`}>
        <defs>
          <pattern id="water-lines" width="34" height="34" patternUnits="userSpaceOnUse" patternTransform="rotate(-18)">
            <line x1="0" y1="17" x2="34" y2="17" stroke="#b9d6d6" stroke-width="1" opacity="0.45" />
          </pattern>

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

        {#each renderedBbrPoints as feature}
          {@const point = pointPosition(feature)}
          <circle
            class="bbr-point"
            class:selected={feature.properties.id === selectedBbr?.properties.id}
            class:inactive={feature.properties.conditionOfConstruction === "demolished"}
            cx={point.x}
            cy={point.y}
            r={feature.properties.year === null ? 2.6 : 3.4}
            fill={colorFor(feature.properties.year)}
            aria-hidden="true"
            onclick={() => selectBbr(feature)}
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
          <h3>Construction activity</h3>
          {#if busiestDecade}
            <span>14 busiest decades · {busiestDecade.decade}s peak</span>
          {/if}
        </div>

        <div class="activity-bars" role="img" aria-label={`Busiest construction decades in ${selectedPlaceName}`}>
          {#each activityHighlights as bin}
            <div class="activity-row" title={`${bin.decade}s: ${formatNumber(bin.count)} buildings`}>
              <span>{bin.decade}s</span>
              <div class="activity-track">
                <div
                  class="activity-bar"
                  style={`width:${Math.max(4, (bin.count / maxActivityCount) * 100)}%; --c:${colorFor(bin.decade)}`}
                ></div>
              </div>
              <strong>{formatNumber(bin.count)}</strong>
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
            <dd>{humanize(selectedBbr.properties.currentUse)}</dd>
            <dt>Status</dt>
            <dd>{humanize(selectedBbr.properties.conditionOfConstruction)}</dd>
            <dt>Area</dt>
            <dd>{selectedBbr.properties.officialArea ?? "unknown"} m²</dd>
            <dt>Floors</dt>
            <dd>{selectedBbr.properties.floorsAboveGround ?? "unknown"}</dd>
            <dt>Wall</dt>
            <dd>{humanize(selectedBbr.properties.materialOfWall)}</dd>
            <dt>Roof</dt>
            <dd>{humanize(selectedBbr.properties.materialOfRoof)}</dd>
            <dt>Source</dt>
            <dd><a href={selectedBbr.properties.sourceUrl} target="_blank" rel="noreferrer">INSPIRE BBR</a></dd>
          </dl>

          <p class="note">
            Public INSPIRE BBR point extracted from the national GeoPackage. Placeholder and non-year values are treated as unknown.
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

{#if exportOpen}
  <div class="export-backdrop" role="presentation" onclick={(event) => event.currentTarget === event.target && closeExport()}>
    <div class="export-panel" role="dialog" aria-modal="true" aria-labelledby="export-title">
      <button class="export-close" type="button" aria-label="Close export panel" onclick={closeExport}>×</button>
      <span class="eyebrow">Social animation</span>
      <h2 id="export-title">Export {selectedPlaceName}</h2>
      <p>Create a portrait animation whose pace follows the city’s construction activity.</p>

      {#if exportStatus === "idle" || exportStatus === "error"}
        <fieldset class="duration-picker">
          <legend>Duration</legend>
          <div>
            {#each [12, 20, 30] as duration}
              <button
                type="button"
                class:active={exportDuration === duration}
                aria-pressed={exportDuration === duration}
                onclick={() => (exportDuration = duration as 12 | 20 | 30)}
              >
                <strong>{duration}s</strong>
                <span>{duration === 12 ? "Quick" : duration === 20 ? "Balanced" : "Story"}</span>
              </button>
            {/each}
          </div>
        </fieldset>
      {/if}

      <dl class="export-summary">
        <dt>Format</dt><dd>1080 × 1350 · portrait 4:5</dd>
        <dt>LinkedIn</dt><dd>MP4 video</dd>
        <dt>GitHub</dt><dd>Optimized animated GIF</dd>
      </dl>

      {#if exportStatus === "generating"}
        <div class="export-progress" role="status">
          <span class="spinner"></span>
          <div><strong>Rendering {exportDuration}-second animation</strong><small>Longer versions can take a few minutes.</small></div>
        </div>
      {:else if exportStatus === "error"}
        <div class="export-error" role="alert">{exportError}</div>
      {:else if exportStatus === "done" && exportResult}
        <div class="export-complete" role="status">
          <strong>Animation ready</strong>
          <span>{exportResult.durationSeconds}s · {exportResult.startYear}–{exportResult.endYear}</span>
        </div>
        <div class="export-downloads">
          <a class="primary-button" href={exportResult.mp4Url}>Download MP4</a>
          <a class="secondary-button" href={exportResult.gifUrl}>Download GIF</a>
        </div>
      {:else}
        <button bind:this={exportActionButton} class="primary-button" type="button" onclick={generateExport}>Generate animation</button>
      {/if}
    </div>
  </div>
{/if}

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
    display: grid;
    grid-template-rows: auto minmax(0, 1fr);
    height: 100vh;
    overflow: hidden;
  }

  header {
    display: grid;
    grid-template-columns: minmax(300px, 1fr) auto;
    gap: 18px 32px;
    align-items: center;
    padding: 20px 24px 16px;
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
    grid-column: 1 / -1;
    grid-template-columns: 180px minmax(280px, 1fr) auto auto auto;
    align-items: center;
    gap: 18px;
    padding-top: 14px;
    border-top: 1px solid #d2c7b9;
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

  button,
  .primary-button,
  .secondary-button {
    font: inherit;
  }

  .export-trigger,
  .primary-button,
  .secondary-button {
    display: inline-flex;
    min-height: 36px;
    align-items: center;
    justify-content: center;
    border: 1px solid #256366;
    background: #256366;
    color: #fffaf1;
    padding: 0 14px;
    font-size: 13px;
    font-weight: 850;
    text-decoration: none;
    cursor: pointer;
  }

  .export-trigger:disabled {
    cursor: not-allowed;
    opacity: 0.48;
  }

  .secondary-button {
    background: #fffaf1;
    color: #256366;
  }

  .export-backdrop {
    position: fixed;
    z-index: 20;
    inset: 0;
    display: grid;
    place-items: center;
    padding: 20px;
    background: rgba(36, 31, 26, 0.5);
  }

  .export-panel {
    position: relative;
    display: grid;
    gap: 16px;
    box-sizing: border-box;
    width: min(460px, 100%);
    padding: 28px;
    border: 1px solid #b9ad9d;
    background: #fbf5eb;
    box-shadow: 0 24px 80px rgba(36, 31, 26, 0.25);
  }

  .export-panel p {
    color: #4e463c;
    line-height: 1.5;
  }

  .export-close {
    position: absolute;
    top: 12px;
    right: 14px;
    border: 0;
    background: transparent;
    color: #4e463c;
    font-size: 28px;
    cursor: pointer;
  }

  .export-summary {
    grid-template-columns: 76px 1fr;
    padding: 14px;
    border: 1px solid #d2c7b9;
    background: #f7f0e5;
  }

  .duration-picker {
    display: grid;
    gap: 8px;
    margin: 0;
    padding: 0;
    border: 0;
  }

  .duration-picker legend {
    margin-bottom: 8px;
    color: #736655;
    font-size: 12px;
    font-weight: 850;
    text-transform: uppercase;
  }

  .duration-picker > div {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
  }

  .duration-picker button {
    display: grid;
    gap: 3px;
    min-height: 58px;
    border: 1px solid #b9ad9d;
    background: #fffaf1;
    color: #4e463c;
    cursor: pointer;
  }

  .duration-picker button.active {
    border-color: #256366;
    background: #e1ece8;
    color: #174d50;
    box-shadow: inset 0 0 0 1px #256366;
  }

  .duration-picker strong {
    font-size: 17px;
  }

  .duration-picker span {
    font-size: 11px;
    font-weight: 750;
  }

  .export-progress,
  .export-complete {
    display: flex;
    align-items: center;
    gap: 12px;
    min-height: 48px;
    padding: 12px 14px;
    background: #e7eee8;
  }

  .export-progress div,
  .export-complete {
    display: grid;
    gap: 3px;
  }

  .export-progress small,
  .export-complete span {
    color: #746958;
  }

  .spinner {
    width: 20px;
    height: 20px;
    border: 3px solid #b9d0c9;
    border-top-color: #256366;
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
  }

  .export-error {
    padding: 12px 14px;
    border: 1px solid #9b3542;
    background: #f5e4e3;
    color: #792838;
    font-size: 13px;
    font-weight: 750;
  }

  .export-downloads {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
  }

  @keyframes spin {
    to { transform: rotate(360deg); }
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
    align-self: stretch;
    background: #f3efe5;
    overflow: hidden;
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

  svg {
    display: block;
    width: 100%;
    height: 100%;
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
    display: grid;
    gap: 4px;
  }

  .section-title h3 {
    margin-bottom: 0;
  }

  .section-title span {
    color: #746958;
    font-size: 12px;
    font-weight: 800;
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
    main {
      display: block;
      height: auto;
      min-height: 100vh;
      overflow: visible;
    }

    header {
      grid-template-columns: 1fr;
    }

    .metrics {
      grid-template-columns: repeat(3, minmax(0, 1fr));
    }

    .controls {
      grid-template-columns: 180px minmax(240px, 1fr) auto auto;
    }

    .export-trigger {
      grid-column: 1 / -1;
    }

    .layout {
      grid-template-columns: 1fr;
    }

    .map-panel {
      align-self: start;
      aspect-ratio: 1280 / 820;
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
      gap: 14px;
    }

    .map-topline {
      position: relative;
      top: auto;
      left: auto;
      right: auto;
      justify-content: space-between;
      gap: 10px;
      border-width: 0 0 1px;
    }

    .map-panel {
      display: flex;
      aspect-ratio: auto;
      flex-direction: column;
      overflow: visible;
    }

    svg {
      height: auto;
      aspect-ratio: 1280 / 820;
    }

    .map-topline strong {
      font-size: 18px;
    }

    aside {
      padding: 16px;
    }
  }
</style>
