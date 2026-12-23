<script lang="ts">
  import { colorFor } from "$lib/eras";
  import type { BuildingFeature } from "$lib/types";

  let {
    landmarks,
    selectedId,
    onselect
  }: {
    landmarks: BuildingFeature[];
    selectedId: string | null;
    onselect: (feature: BuildingFeature) => void;
  } = $props();
</script>

<section class="timeline" aria-label="Landmark references">
  <h3>Landmark References</h3>
  {#each landmarks as feature}
    <button type="button" class:selected={feature.properties.id === selectedId} onclick={() => onselect(feature)}>
      <span class="dot" style={`--c:${colorFor(feature.properties.year)}`}></span>
      <span>{feature.properties.yearLabel ?? feature.properties.year}</span>
      <strong>{feature.properties.name ?? feature.properties.id}</strong>
    </button>
  {/each}
</section>

<style>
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
    font-size: 13px;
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

  .dot {
    width: 13px;
    height: 13px;
    border: 1px solid rgba(36, 31, 26, 0.48);
    background: var(--c);
  }
</style>
