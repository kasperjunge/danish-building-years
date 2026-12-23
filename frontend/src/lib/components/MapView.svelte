<script lang="ts">
  import { colorFor } from "$lib/eras";
  import { formatNumber } from "$lib/format";
  import { projectToViewport, type ProjectedBounds } from "$lib/map-projection";
  import { isDemolished, type BbrFeature, type BuildingFeature, type ContextFeature } from "$lib/types";

  export type MapStatus =
    | { kind: "setup" }
    | { kind: "loading"; placeName: string }
    | { kind: "error"; placeName: string; message: string }
    | null;

  let {
    placeName,
    bounds,
    context,
    footprints,
    points,
    selectedId,
    onselect,
    status,
    maxYear,
    datedCount,
    unknownCount,
    showUnknown,
    inactiveCount
  }: {
    placeName: string;
    bounds: ProjectedBounds;
    context: ContextFeature[];
    footprints: BuildingFeature[];
    points: BbrFeature[];
    selectedId: string | null;
    onselect: (feature: BbrFeature) => void;
    status: MapStatus;
    maxYear: number;
    datedCount: number;
    unknownCount: number;
    showUnknown: boolean;
    inactiveCount: number;
  } = $props();

  const width = 1280;
  const height = 820;
  const padding = 44;

  function project(coordinate: number[]) {
    return projectToViewport(coordinate, bounds, { width, height, padding });
  }

  function toSvgPoints(coordinates: number[][]) {
    return coordinates
      .map((coordinate) => {
        const { x, y } = project(coordinate);
        return `${x.toFixed(2)},${y.toFixed(2)}`;
      })
      .join(" ");
  }
</script>

<section class="map-panel" aria-label={`${placeName} map`}>
  <div class="map-topline">
    <div>
      <strong>{formatNumber(datedCount)}</strong>
      <span>dated BBR points through {maxYear}</span>
    </div>
    <div>
      <strong>{formatNumber(unknownCount)}</strong>
      <span>{showUnknown ? "unknown years shown" : "unknown years hidden"}</span>
    </div>
    <div>
      <strong>{formatNumber(inactiveCount)}</strong>
      <span>inactive records</span>
    </div>
  </div>

  <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`${placeName} BBR building year map`}>
    <defs>
      <pattern id="water-lines" width="34" height="34" patternUnits="userSpaceOnUse" patternTransform="rotate(-18)">
        <line x1="0" y1="17" x2="34" y2="17" stroke="#b9d6d6" stroke-width="1" opacity="0.45" />
      </pattern>
    </defs>

    <rect x="0" y="0" {width} {height} fill="#f3efe5" />
    <rect x="0" y="0" {width} {height} fill="url(#water-lines)" opacity="0.28" />

    {#each context as feature}
      <polyline
        points={toSvgPoints(feature.geometry.coordinates)}
        class:coastline={feature.properties.kind === "coastline"}
        class:road={feature.properties.kind === "road"}
      />
    {/each}

    {#each footprints as feature}
      <polygon points={toSvgPoints(feature.geometry.coordinates[0])} />
    {/each}

    {#each points as feature}
      {@const point = project(feature.geometry.coordinates)}
      <circle
        class="bbr-point"
        class:selected={feature.properties.id === selectedId}
        class:inactive={isDemolished(feature)}
        cx={point.x}
        cy={point.y}
        r={feature.properties.year === null ? 2.6 : 3.4}
        fill={colorFor(feature.properties.year)}
        aria-hidden="true"
        onclick={() => onselect(feature)}
      >
        <title>{feature.properties.address}</title>
      </circle>
    {/each}
  </svg>

  {#if status?.kind === "setup"}
    <div class="map-state setup" role="status">
      <strong>No city data generated yet</strong>
      <span>Run uv --project pipeline run building-years download-bbr, then uv --project pipeline run building-years add-city --name "Roskilde" --postal "4000 Roskilde" --bbox "55.613,12.03,55.675,12.145".</span>
    </div>
  {:else if status?.kind === "loading"}
    <div class="map-state" role="status">
      <strong>Loading {status.placeName}</strong>
      <span>Fetching city data…</span>
    </div>
  {:else if status?.kind === "error"}
    <div class="map-state error" role="alert">
      <strong>Could not load {status.placeName}</strong>
      <span>{status.message}</span>
    </div>
  {/if}
</section>

<style>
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

  .map-topline div {
    display: grid;
    gap: 2px;
  }

  .map-topline strong {
    font-size: 22px;
    line-height: 1;
  }

  .map-topline span {
    color: #746958;
    font-size: 13px;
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

  @media (max-width: 1080px) {
    .map-panel {
      align-self: start;
      aspect-ratio: 1280 / 820;
    }
  }

  @media (max-width: 640px) {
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
  }
</style>
