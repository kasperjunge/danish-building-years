<script lang="ts">
  import { eraLabel } from "$lib/eras";
  import { humanize } from "$lib/format";
  import type { BbrFeature, BuildingFeature } from "$lib/types";

  let {
    building,
    landmark,
    hasPlaces
  }: {
    building: BbrFeature | null;
    landmark: BuildingFeature | null;
    hasPlaces: boolean;
  } = $props();
</script>

<section class="detail">
  {#if building}
    {@const props = building.properties}
    <span class="eyebrow">{eraLabel(props.year)}</span>
    <h2>{props.address}</h2>
    <div class="year">{props.year ?? "Unknown"}</div>

    <dl>
      <dt>Use</dt>
      <dd>{humanize(props.currentUse)}</dd>
      <dt>Status</dt>
      <dd>{humanize(props.conditionOfConstruction)}</dd>
      <dt>Area</dt>
      <dd>{props.officialArea ?? "unknown"} m²</dd>
      <dt>Floors</dt>
      <dd>{props.floorsAboveGround ?? "unknown"}</dd>
      <dt>Wall</dt>
      <dd>{humanize(props.materialOfWall)}</dd>
      <dt>Roof</dt>
      <dd>{humanize(props.materialOfRoof)}</dd>
      <dt>Source</dt>
      <dd><a href={props.sourceUrl} target="_blank" rel="noreferrer">INSPIRE BBR</a></dd>
    </dl>

    <p class="note">
      Public INSPIRE BBR point extracted from the national GeoPackage. Placeholder and non-year values are treated as unknown.
    </p>
  {:else if landmark}
    <span class="eyebrow">Landmark source</span>
    <h2>{landmark.properties.name}</h2>
    <div class="year">{landmark.properties.yearLabel ?? landmark.properties.year}</div>
    <p class="note">Manual landmark source retained as a QA/reference layer beside the BBR points.</p>
  {:else}
    <span class="eyebrow">Local-first tool</span>
    <h2>{hasPlaces ? "Select a building" : "Generate a Danish city"}</h2>
    <p class="note">
      {hasPlaces
        ? "Click a point on the map to inspect the BBR record behind it."
        : "This open-source checkout starts without generated BBR/OSM data. Generate a city locally, then it will appear in the place selector."}
    </p>
  {/if}
</section>

<style>
  .detail {
    display: grid;
    gap: 12px;
  }

  .year {
    font-size: 42px;
    font-weight: 900;
    line-height: 1;
    color: #241f1a;
  }

  .note {
    padding-top: 12px;
    border-top: 1px solid #d2c7b9;
    color: #4e463c;
    line-height: 1.45;
  }
</style>
