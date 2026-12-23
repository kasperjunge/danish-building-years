<script lang="ts">
  import { onMount } from "svelte";

  type Duration = 12 | 20 | 30;
  type ExportResponse = { mp4Url: string; gifUrl: string; startYear: number; endYear: number; durationSeconds: number };

  const DURATIONS: { seconds: Duration; label: string }[] = [
    { seconds: 12, label: "Quick" },
    { seconds: 20, label: "Balanced" },
    { seconds: 30, label: "Story" }
  ];

  let { placeId, placeName, onclose }: { placeId: string; placeName: string; onclose: () => void } = $props();

  let duration = $state<Duration>(12);
  let status = $state<"idle" | "generating" | "done" | "error">("idle");
  let errorMessage = $state<string | null>(null);
  let result = $state<ExportResponse | null>(null);
  let generateButton = $state<HTMLButtonElement>();

  onMount(() => generateButton?.focus());

  async function generate() {
    status = "generating";
    errorMessage = null;
    result = null;

    try {
      const response = await fetch(`/export/${placeId}`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ durationSeconds: duration })
      });
      const body = await response.json();
      if (!response.ok) throw new Error(body.message ?? "Animation generation failed");
      result = body;
      status = "done";
    } catch (error) {
      errorMessage = error instanceof Error ? error.message : "Animation generation failed";
      status = "error";
    }
  }
</script>

<svelte:window onkeydown={(event) => event.key === "Escape" && onclose()} />

<div class="export-backdrop" role="presentation" onclick={(event) => event.currentTarget === event.target && onclose()}>
  <div class="export-panel" role="dialog" aria-modal="true" aria-labelledby="export-title">
    <button class="export-close" type="button" aria-label="Close export panel" onclick={onclose}>×</button>
    <span class="eyebrow">Social animation</span>
    <h2 id="export-title">Export {placeName}</h2>
    <p>Create a portrait animation whose pace follows the city’s construction activity.</p>

    {#if status === "idle" || status === "error"}
      <fieldset class="duration-picker">
        <legend>Duration</legend>
        <div>
          {#each DURATIONS as option}
            <button
              type="button"
              class:active={duration === option.seconds}
              aria-pressed={duration === option.seconds}
              onclick={() => (duration = option.seconds)}
            >
              <strong>{option.seconds}s</strong>
              <span>{option.label}</span>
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

    {#if status === "generating"}
      <div class="export-progress" role="status">
        <span class="spinner"></span>
        <div><strong>Rendering {duration}-second animation</strong><small>Longer versions can take a few minutes.</small></div>
      </div>
    {:else if status === "error"}
      <div class="export-error" role="alert">{errorMessage}</div>
    {:else if status === "done" && result}
      <div class="export-complete" role="status">
        <strong>Animation ready</strong>
        <span>{result.durationSeconds}s · {result.startYear}–{result.endYear}</span>
      </div>
      <div class="export-downloads">
        <a class="primary-button" href={result.mp4Url}>Download MP4</a>
        <a class="secondary-button" href={result.gifUrl}>Download GIF</a>
      </div>
    {/if}

    {#if status === "idle" || status === "error"}
      <button bind:this={generateButton} class="primary-button" type="button" onclick={generate}>Generate animation</button>
    {/if}
  </div>
</div>

<style>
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
    to {
      transform: rotate(360deg);
    }
  }
</style>
