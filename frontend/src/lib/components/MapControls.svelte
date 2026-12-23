<script lang="ts">
  import type { PlaceSummary } from "$lib/types";

  let {
    places,
    activePlaceId,
    onselectplace,
    minYear,
    maxSelectableYear,
    maxYear = $bindable(),
    showUnknown = $bindable(),
    showInactive = $bindable(),
    disabled,
    onexport,
    exportButton = $bindable()
  }: {
    places: PlaceSummary[];
    activePlaceId: string;
    onselectplace: (placeId: string) => void;
    minYear: number;
    maxSelectableYear: number;
    maxYear: number;
    showUnknown: boolean;
    showInactive: boolean;
    disabled: boolean;
    onexport: () => void;
    exportButton?: HTMLButtonElement;
  } = $props();
</script>

<section class="controls" aria-label="Map controls">
  <label>
    <span>Place</span>
    <select
      value={activePlaceId}
      disabled={places.length === 0}
      onchange={(event) => onselectplace((event.currentTarget as HTMLSelectElement).value)}
    >
      {#if places.length === 0}
        <option value="">No cities generated</option>
      {:else}
        {#each places as place}
          <option value={place.id}>{place.name}</option>
        {/each}
      {/if}
    </select>
  </label>

  <label>
    <span>Built by {maxYear}</span>
    <input type="range" min={minYear} max={maxSelectableYear} bind:value={maxYear} {disabled} />
  </label>

  <label class="toggle">
    <input type="checkbox" bind:checked={showUnknown} />
    <span>Unknown</span>
  </label>

  <label class="toggle">
    <input type="checkbox" bind:checked={showInactive} />
    <span>Inactive</span>
  </label>

  <button bind:this={exportButton} class="primary-button export-trigger" type="button" {disabled} onclick={onexport}>
    Export animation
  </button>
</section>

<style>
  .controls {
    display: grid;
    grid-column: 1 / -1;
    grid-template-columns: 180px minmax(280px, 1fr) auto auto auto;
    align-items: center;
    gap: 18px;
    padding-top: 14px;
    border-top: 1px solid #d2c7b9;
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

  @media (max-width: 1080px) {
    .controls {
      grid-template-columns: 180px minmax(240px, 1fr) auto auto;
    }

    .export-trigger {
      grid-column: 1 / -1;
    }
  }

  @media (max-width: 640px) {
    .controls {
      grid-template-columns: 1fr;
      gap: 14px;
    }
  }
</style>
