<script lang="ts">
  import { colorFor } from "$lib/eras";
  import { formatNumber } from "$lib/format";
  import { busiestBin, topBins, type ActivityBin } from "$lib/stats";

  const SHOWN_DECADES = 14;

  let { bins, placeName }: { bins: ActivityBin[]; placeName: string } = $props();

  const highlights = $derived(topBins(bins, SHOWN_DECADES));
  const busiest = $derived(busiestBin(bins));
  const maxCount = $derived(Math.max(...bins.map((bin) => bin.count), 1));
</script>

<section class="activity" aria-label="Development activity by decade">
  <div class="section-title">
    <h3>Construction activity</h3>
    {#if busiest}
      <span>{SHOWN_DECADES} busiest decades · {busiest.decade}s peak</span>
    {/if}
  </div>

  <div class="activity-bars" role="img" aria-label={`Busiest construction decades in ${placeName}`}>
    {#each highlights as bin}
      <div class="activity-row" title={`${bin.decade}s: ${formatNumber(bin.count)} buildings`}>
        <span>{bin.decade}s</span>
        <div class="activity-track">
          <div class="activity-bar" style={`width:${Math.max(4, (bin.count / maxCount) * 100)}%; --c:${colorFor(bin.decade)}`}></div>
        </div>
        <strong>{formatNumber(bin.count)}</strong>
      </div>
    {/each}
  </div>
</section>

<style>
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
</style>
