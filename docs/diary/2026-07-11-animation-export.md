# Diary: Social animation export

Build an in-app animation exporter that shows a generated Danish city evolving as the Built by slider moves, with MP4 output for LinkedIn and GIF output for GitHub.

## Step 1: Build the export pipeline and web UI

**Author:** main

### Prompt Context

**Verbatim prompt:** I would like you to make a gif animation of the Built by slider going slowly from lowest to highest, for sharing on social media. please make a feature to generate such a image/gif/animation or what ever you call it. It shuold be possible to share it on linkedin. when you're done, lets try make one for helsingør
**Interpretation:** Add a reusable web-app feature that exports a 12-second, 4:5 portrait city-development animation as MP4 and GIF, then generate Helsingør examples.
**Inferred intent:** Make the project visually demonstrable in social feeds and its GitHub README without requiring manual screen recording or terminal use.

### What I did

I added `/frontend/src/lib/server/animation-export.ts`, which reads any city registered in `/data/places.json`, renders deterministic SVG frames through Sharp, and encodes MP4 and GIF files with FFmpeg. I added POST and download routes under `/frontend/src/routes/export/[placeId]/`, and added an Export animation panel to `/frontend/src/routes/+page.svelte`. I also added Vitest coverage for timeline progression and path-safe city identifiers. The generated `/exports/` directory is now ignored.

### Why

Server-side rendering gives the browser a simple, reliable generation action while allowing FFmpeg to produce a LinkedIn-compatible H.264 MP4 and a GitHub-compatible GIF from the same frames.

### What worked

Sharp and FFmpeg fit the local-first architecture. `npm run check` reports 0 errors and 0 warnings, and all four initial tests pass.

### What didn't work

The first Svelte check reported: `Warn: Non-interactive element \`<section>\` cannot have interactive role 'dialog'`. Replacing the panel's `section` element with a `div` resolved the warning. Installing dependencies also reported three low-severity audit findings; no forced dependency changes were made.

### What I learned

The app runs with the frontend directory as its working directory, so export routes resolve the repository root one level above `process.cwd()`. Generated city files remain local and ignored, while the tracked registry makes cities available to the exporter.

### What was tricky

The same animation must remain readable in both a full-resolution portrait MP4 and a smaller GIF. The renderer therefore uses a fixed SVG composition, deterministic sampling, a 15 fps master sequence, and a reduced 12 fps GIF encode.

### What warrants review

Review `/frontend/src/lib/server/animation-export.ts` for map composition and FFmpeg settings, and `/frontend/src/routes/+page.svelte` for the export interaction. Validate generation with Helsingør and confirm both download endpoints return the expected media types.

### Future work

Run and visually inspect the real Helsingør export, optimize file size if needed, embed the resulting GIF in the README, and complete browser-level verification.

## Step 2: Generate and validate Helsingør media

**Author:** main

### Prompt Context

**Verbatim prompt:** yes build it
**Interpretation:** Implement the approved design fully and create the first real animation for Helsingør.
**Inferred intent:** Finish with shareable media, not only an untested export control.

### What I did

I generated `/exports/helsingor/helsingor-building-years.mp4` and `/exports/helsingor/helsingor-building-years.gif`, inspected frames from the beginning, midpoint, and end, and verified both files with FFprobe. I corrected the on-card building count to use the full active dataset rather than sampled display points, reduced the master rate to 12 fps, and rendered frames in parallel batches. I copied the optimized GIF to `/docs/assets/helsingor-building-years.gif`, embedded it in `/README.md`, and documented the UI workflow and FFmpeg requirement. I also opened the local app in Chrome, confirmed the Helsingør export dialog content and accessibility structure, and checked the console.

### Why

Actual media generation and browser verification expose composition, metadata, performance, and integration problems that unit and type checks cannot find.

### What worked

The final MP4 is H.264/yuv420p at 1080×1350, 12 fps, and exactly 12 seconds. The final GIF is 720×900, 12 fps, exactly 12 seconds, and about 622 KB. The moving slider and accumulated city points are legible at the beginning, midpoint, and end. Browser verification found 0 console errors and 0 warnings. The final render completed in about 87 seconds.

### What didn't work

The first complete render took roughly three minutes because 180 Sharp renders ran serially. It also displayed only `7,000 dated buildings` at the final frame because the label used the sampled render array. The revised renderer uses 144 frames in parallel batches and counts the full filtered dataset, producing `9,509 dated buildings` for Helsingør. Browser snapshot invocation with `playwright-cli snapshot --depth=5` failed with `error: unknown '--depth' option`; using `playwright-cli snapshot` succeeded.

### What I learned

At this visual density, 12 fps is smooth enough for the gradual timeline and materially reduces local rendering time. A palette-limited 720-pixel GIF can remain under 1 MB even with a detailed map when most of the background is static.

### What was tricky

Generated Helsingør data is intentionally ignored, while the README demo must be tracked. Testing therefore used local city data, then restored `/data/places.json` to the repository's empty-checkout state and retained only the optimized documentation GIF.

### What warrants review

Review the share-card composition in `/docs/assets/helsingor-building-years.gif`, the export modal at the top of `/frontend/src/routes/+page.svelte`, and the route validation under `/frontend/src/routes/export/`. Re-run `npm run check`, `npm --prefix frontend test`, and `npm run build` before merge.

### Future work

If export demand grows beyond local use, add queued background jobs and progress events. The synchronous endpoint is appropriate for the current local-first, single-user app.
