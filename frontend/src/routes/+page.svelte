<script lang="ts">
  import { onMount, tick } from "svelte";
  import ActivityChart from "$lib/components/ActivityChart.svelte";
  import BuildingDetail from "$lib/components/BuildingDetail.svelte";
  import EraLegend from "$lib/components/EraLegend.svelte";
  import ExportDialog from "$lib/components/ExportDialog.svelte";
  import LandmarkList from "$lib/components/LandmarkList.svelte";
  import MapControls from "$lib/components/MapControls.svelte";
  import MapView, { type MapStatus } from "$lib/components/MapView.svelte";
  import { featureBounds, sampleEvenly } from "$lib/features";
  import { formatNumber } from "$lib/format";
  import { buildActivityBins, percentage } from "$lib/stats";
  import { isDemolished, type BbrFeature, type BuildingFeature, type ContextFeature, type PlaceDataset, type PlaceSummary } from "$lib/types";

  // Rendering caps keep the SVG responsive for large cities. Metrics always use the full data.
  const MAX_RENDERED_POINTS = 6500;
  const MAX_RENDERED_FOOTPRINTS = 6500;
  const MAX_RENDERED_CONTEXT = 3200;
  const MAJOR_HIGHWAYS = ["motorway", "trunk", "primary", "secondary", "tertiary", "residential", "service"];

  let { data }: { data: { places: PlaceSummary[] } } = $props();

  const currentYear = new Date().getFullYear();

  // City selection and lazily loaded datasets.
  let selectedPlaceId = $state("");
  let datasetCache = $state<Record<string, PlaceDataset>>({});
  let loadingPlaceId = $state<string | null>(null);
  let loadError = $state<string | null>(null);
  const activePlaceId = $derived((selectedPlaceId || data.places[0]?.id) ?? "");
  const selectedPlace = $derived(data.places.find((place) => place.id === activePlaceId) ?? null);
  const selectedPlaceName = $derived(selectedPlace?.name ?? "Danish Building Years");
  const selectedDataset = $derived(selectedPlace ? (datasetCache[selectedPlace.id] ?? null) : null);

  // Filters and selection.
  let maxYear = $state(currentYear);
  let showUnknown = $state(false);
  let showInactive = $state(false);
  let selectedBbrId = $state<string | null>(null);
  let selectedLandmarkId = $state<string | null>(null);
  let exportOpen = $state(false);
  let exportButton = $state<HTMLButtonElement>();

  // Full datasets.
  const footprints = $derived(selectedDataset?.buildings.features ?? []);
  const bbrPoints = $derived(selectedDataset?.bbrPoints.features ?? []);
  const contextFeatures = $derived(selectedDataset?.context.features ?? []);
  const mapBounds = $derived(featureBounds([...footprints, ...bbrPoints]));

  // Summary metrics.
  const activeBbrPoints = $derived(bbrPoints.filter((feature) => !isDemolished(feature)));
  const bbrWithYears = $derived(bbrPoints.filter((feature) => feature.properties.year !== null));
  const coverage = $derived(percentage(bbrWithYears.length, bbrPoints.length));
  const oldestYear = $derived(bbrWithYears.length > 0 ? Math.min(...bbrWithYears.map((feature) => feature.properties.year as number)) : 1000);
  const inactiveCount = $derived(bbrPoints.length - activeBbrPoints.length);
  const activeUnknownCount = $derived(activeBbrPoints.filter((feature) => feature.properties.year === null).length);

  // Filtered layers.
  const visibleBbrPoints = $derived(
    bbrPoints.filter((feature) => {
      if (!showInactive && isDemolished(feature)) return false;
      const year = feature.properties.year;
      return year === null ? showUnknown : year <= maxYear;
    })
  );
  const visibleDatedCount = $derived(visibleBbrPoints.filter((feature) => feature.properties.year !== null).length);
  const renderedBbrPoints = $derived(sampleEvenly(visibleBbrPoints, MAX_RENDERED_POINTS));
  const renderedFootprints = $derived(footprints.length > MAX_RENDERED_FOOTPRINTS ? [] : footprints);
  const renderedContext = $derived(
    contextFeatures.length > MAX_RENDERED_CONTEXT ? contextFeatures.filter(isMajorContextFeature).slice(0, MAX_RENDERED_CONTEXT) : contextFeatures
  );
  const activityBins = $derived(
    buildActivityBins(bbrPoints.filter((feature) => (showInactive || !isDemolished(feature)) && feature.properties.year !== null))
  );

  const landmarkBuildings = $derived(
    footprints.filter((feature) => feature.properties.year !== null).sort((a, b) => (a.properties.year ?? 0) - (b.properties.year ?? 0))
  );
  const selectedBbr = $derived(selectedBbrId ? (bbrPoints.find((feature) => feature.properties.id === selectedBbrId) ?? null) : null);
  const selectedLandmark = $derived(
    selectedLandmarkId ? (landmarkBuildings.find((feature) => feature.properties.id === selectedLandmarkId) ?? null) : null
  );

  const mapStatus = $derived.by<MapStatus>(() => {
    if (data.places.length === 0) return { kind: "setup" };
    if (selectedPlace && loadingPlaceId === selectedPlace.id) return { kind: "loading", placeName: selectedPlace.name };
    if (selectedPlace && loadError) return { kind: "error", placeName: selectedPlace.name, message: loadError };
    return null;
  });

  onMount(() => {
    if (activePlaceId) void loadPlaceDataset(activePlaceId);
  });

  async function loadPlaceDataset(placeId: string) {
    if (!placeId || datasetCache[placeId]) return;

    loadingPlaceId = placeId;
    loadError = null;

    try {
      const response = await fetch(`/data/${placeId}`);
      if (!response.ok) throw new Error(`Failed to load ${placeId}: ${response.status}`);
      const dataset = (await response.json()) as PlaceDataset;
      datasetCache = { ...datasetCache, [placeId]: dataset };
    } catch (error) {
      loadError = error instanceof Error ? error.message : "Failed to load city data";
    } finally {
      if (loadingPlaceId === placeId) loadingPlaceId = null;
    }
  }

  function isMajorContextFeature(feature: ContextFeature) {
    return feature.properties.kind === "coastline" || MAJOR_HIGHWAYS.includes(feature.properties.highway ?? "");
  }

  function selectPlace(placeId: string) {
    if (!placeId) return;
    selectedPlaceId = placeId;
    selectedBbrId = null;
    selectedLandmarkId = null;
    void loadPlaceDataset(placeId);
  }

  function selectBbr(feature: BbrFeature) {
    selectedBbrId = feature.properties.id;
    selectedLandmarkId = null;
  }

  function selectLandmark(feature: BuildingFeature) {
    selectedLandmarkId = feature.properties.id;
    selectedBbrId = null;
  }

  async function closeExport() {
    exportOpen = false;
    await tick();
    exportButton?.focus();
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

    <MapControls
      places={data.places}
      {activePlaceId}
      onselectplace={selectPlace}
      minYear={oldestYear}
      maxSelectableYear={currentYear}
      bind:maxYear
      bind:showUnknown
      bind:showInactive
      disabled={!selectedDataset}
      onexport={() => (exportOpen = true)}
      bind:exportButton
    />
  </header>

  <section class="layout">
    <MapView
      placeName={selectedPlaceName}
      bounds={mapBounds}
      context={renderedContext}
      footprints={renderedFootprints}
      points={renderedBbrPoints}
      selectedId={selectedBbrId}
      onselect={selectBbr}
      status={mapStatus}
      {maxYear}
      datedCount={visibleDatedCount}
      unknownCount={activeUnknownCount}
      {showUnknown}
      {inactiveCount}
    />

    <aside>
      <ActivityChart bins={activityBins} placeName={selectedPlaceName} />
      <BuildingDetail building={selectedBbr} landmark={selectedLandmark} hasPlaces={data.places.length > 0} />
      <LandmarkList landmarks={landmarkBuildings} selectedId={selectedLandmarkId} onselect={selectLandmark} />
      <EraLegend />
    </aside>
  </section>
</main>

{#if exportOpen && selectedPlace}
  <ExportDialog placeId={selectedPlace.id} placeName={selectedPlace.name} onclose={closeExport} />
{/if}

<style>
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

  h1 {
    font-size: 28px;
    line-height: 1;
  }

  .metrics {
    display: grid;
    grid-template-columns: repeat(3, 100px);
    gap: 10px;
  }

  .metrics div {
    display: grid;
    gap: 2px;
  }

  .metrics strong {
    font-size: 22px;
    line-height: 1;
  }

  .metrics span {
    color: #746958;
    font-size: 13px;
  }

  .layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 360px;
    min-height: 0;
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

    .layout {
      grid-template-columns: 1fr;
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

    aside {
      padding: 16px;
    }
  }
</style>
