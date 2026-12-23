<script lang="ts">
  import { ERAS, UNKNOWN_COLOR } from "$lib/eras";
</script>

<section class="legend" aria-label="Era colors">
  <h3>Era Color</h3>
  {#each ERAS as era}
    <span style={`--c:${era.color}`}>{era.range}</span>
  {/each}
  <span style={`--c:${UNKNOWN_COLOR}`}>Unknown</span>
</section>

<style>
  .legend {
    display: grid;
    gap: 8px;
  }

  .legend span {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 13px;
  }

  .legend span::before {
    content: "";
    display: block;
    width: 13px;
    height: 13px;
    border: 1px solid rgba(36, 31, 26, 0.48);
    background: var(--c);
  }
</style>
