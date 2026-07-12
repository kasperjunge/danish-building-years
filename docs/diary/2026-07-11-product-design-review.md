# Diary: Product design review and iteration

Review the live Danish Building Years experience as a product designer, improve its UI and UX across desktop and mobile, and iterate from browser evidence until the experience is coherent and reliable.

## Step 1: Repair layout hierarchy and heatmap reliability

**Author:** main

### Prompt Context

**Verbatim prompt:** this is great, please use the browser to view the actual building-years application and teh stats and graphs and ui ux, reviews it and improve it and keep iterating over it untill you're satisfied . act like a product designer with high standards.
**Interpretation:** Audit the rendered application, make product-design improvements rather than offering recommendations, and repeatedly verify the results in a real browser.
**Inferred intent:** Turn the functional prototype into a credible, legible product experience whose map, statistics, graphs, controls, responsive layout, and export action work together.

### What I did

I inspected the live Helsingør app at 1440×1000 and 390×844. I reorganized `/frontend/src/routes/+page.svelte` so the header has a clear title-and-metrics row followed by a full-width controls row, preventing the export action from clipping. I made the map panel use its actual map aspect ratio so the mode controls remain visible and mobile no longer spends most of its map area on empty space. Mobile statistics and map modes now flow above the map. I turned unknown-year points off by default so the Built by timeline represents actual construction, and removed the arbitrary default building selection so detail content follows explicit user intent.

I then tested Heatmap mode at 1950. The browser screenshot showed severe black compositing artifacts caused by thousands of blurred SVG kernels. I lowered the individual-kernel threshold from 5,000 to 700, capped heatmap point dots at 2,500, and reduced their radius. I also simplified the construction-activity heading so it fits the sidebar and mobile layout.

### Why

The original desktop layout hid a primary action and the mode switch, while the mobile layout delayed the actual map behind blank rendering space. Default unknown points and an unrequested detail selection also made the state model misleading. The heatmap artifact was a correctness issue, not cosmetic polish.

### What worked

Browser screenshots immediately made the structural problems unambiguous. The first pass produces a balanced desktop header, keeps the complete city visible, exposes the Points/Heatmap switch, and gives mobile a compact landscape map with its controls immediately above it.

### What didn't work

The in-app browser connection could not initialize because its environment metadata was unavailable, so I used the local Playwright browser fallback against the same running application. The initial combined patch for the heatmap failed because one expected duplicate longitude line was not present in the current file; a narrower evidence-based patch applied cleanly.

### What I learned

The SVG viewBox is landscape, so assigning a viewport-relative height on narrow screens creates large letterboxed regions. Matching the panel to the viewBox is both simpler and more predictable. Heatmap load is worst at intermediate years because the previous 5,000-point threshold kept thousands of individual blurred gradients just below its aggregation boundary.

### What was tricky

The desktop map and sidebar have different natural heights. Letting the map align to its own aspect ratio keeps controls anchored to the actual visual surface while allowing the insight sidebar to continue vertically without stretching the map.

### What warrants review

Review the header and responsive rules near the bottom of `/frontend/src/routes/+page.svelte`, the default state around `showUnknown` and `selectedBbr`, and the aggregation threshold in `buildHeatCells`. Re-test the 1950 heatmap state on mobile to confirm compositing artifacts are gone.

### Future work

Complete the heatmap re-test, review point selection and detail behavior, refine graph labeling and lower-page hierarchy, then run all automated checks and a final cross-viewport audit.

## Step 2: Refine meaning, interaction, and responsive behavior

**Author:** main

### Prompt Context

**Verbatim prompt:** this is great, please use the browser to view the actual building-years application and teh stats and graphs and ui ux, reviews it and improve it and keep iterating over it untill you're satisfied . act like a product designer with high standards.
**Interpretation:** Continue iterating beyond the first layout repair until the rendered product is clear, stable, and polished at all relevant viewport sizes.
**Inferred intent:** Deliver a map experience that users can understand and trust, with controls and data language that accurately describe what they see.

### What I did

I re-tested Heatmap mode at the 1950 midpoint and reduced its aggregation grid to a maximum of 640 cells, which removed the remaining black GPU-compositing artifacts. Heatmap mode now shows density without rendering the point layer over it. I changed the unknown-year statistic to show the real count and explicitly say whether those records are hidden or shown. I removed thousands of SVG points from the keyboard tab sequence while retaining pointer inspection, eliminating an unusable accessibility tree.

I added thousands separators throughout the statistics and activity graph, converted raw BBR enum values such as `individualResidence` and `concreteTile` into readable labels, and made the construction-activity heading describe that the graph shows the 14 busiest decades. I tested a real point selection and confirmed the detail hierarchy reads clearly.

The export modal now fits a 390-pixel viewport, moves focus to its primary action, closes with Escape, and restores focus to the trigger. I removed CSS backdrop filters after browser captures exposed intermittent black compositing rectangles. At the 768-pixel breakpoint, I added a deliberate two-row controls layout so Export animation no longer clips. The UI now has explicit layouts for desktop, tablet, and mobile rather than only desktop and phone extremes.

### Why

Accurate labels, readable source values, deterministic rendering, and intentional breakpoints are product-quality requirements. A graph or statistic that technically computes correctly but misstates hidden data still damages user trust.

### What worked

The final browser interaction script verified timeline accumulation at year 1200, unknown-year toggle semantics, building detail selection, Heatmap controls, modal focus entry, Escape dismissal, and trigger focus restoration. Browser console review showed 0 errors and 0 warnings. Final screenshots at 1440×1000, 768×900, and 390×844 show stable hierarchy with no clipped controls or rendering artifacts.

### What didn't work

The first heatmap reduction still produced black blocks because the aggregation grid could contain several thousand cells. Reducing the grid to 32×20 fixed it. The first mobile modal used content-box sizing, so `width: calc(100vw - 40px)` plus padding overflowed; `box-sizing: border-box` and `width: min(460px, 100%)` fixed it. CSS backdrop blur later produced separate compositing artifacts and was removed. The first final check warned that `exportActionButton` was non-reactive; declaring both bound button references with `$state` produced a clean rerun.

### What I learned

GPU-sensitive SVG filters and backdrop filters can fail independently in headless mobile rendering even when ordinary desktop interaction looks fine. Avoiding ornamental compositing effects is a better fit for this data-heavy product. Intermediate tablet widths need their own layout logic because they combine a desktop control density with a single-column content layout.

### What was tricky

The heatmap needed enough spatial resolution to communicate neighborhoods without crossing the browser's stable SVG filter budget. The 32×20 grid preserves the broad city pattern while capping work predictably for any large generated city.

### What warrants review

Review the final state and formatting logic near the top of `/frontend/src/routes/+page.svelte`, the map layer conditionals, export modal focus functions, and the three responsive tiers at the bottom of that file. The authoritative checks are `npm run check`, `npm --prefix frontend test`, and `npm run build`.

### Future work

A future accessibility project could add a searchable building list so keyboard users can inspect individual BBR records without navigating the visual map. That is a distinct interaction surface rather than a reason to expose thousands of SVG nodes as tab stops.

## Step 3: Remove the heatmap

**Author:** main

### Prompt Context

**Verbatim prompt:** remove the heatmap feature it looks terrible
**Interpretation:** Remove the Heatmap experience completely rather than attempting another visual iteration.
**Inferred intent:** Keep the product focused on the stronger construction-era point map and avoid shipping a visualization that reduces perceived quality.

### What I did

I removed the Heatmap mode state, aggregation model, SVG filters and gradients, radius and intensity controls, mode switch, conditional rendering, and all related styles from `/frontend/src/routes/+page.svelte`. The point map is now the single map visualization. I also removed Heatmap claims and verification instructions from `/README.md`.

### Why

The point map directly communicates building age and supports individual record inspection. The heatmap obscured that core story and introduced unnecessary visual and technical complexity.

### What worked

Removing the feature simplified the state model and map surface without affecting the timeline, statistics, building selection, construction-activity graph, or social-animation export.

### What didn't work

Nothing failed during removal.

### What I learned

The strongest product decision was subtraction. A secondary visualization is not valuable merely because the data can support it.

### What was tricky

The feature crossed state, derived data, SVG definitions, markup, responsive styles, and README claims, so complete removal required checking all of those surfaces.

### What warrants review

Verify that the point map now has no residual mode controls and that searches for Heatmap implementation references return none outside this historical diary.

### Future work

None specific to the removed heatmap.

## Step 4: Correct geographic projection

**Author:** main

### Prompt Context

**Verbatim prompt:** please make a proper fix so maps look like the shapes on google maps
**Interpretation:** Replace the distorted map projection with standard geographic projection and preserve real-world aspect ratios everywhere maps are rendered.
**Inferred intent:** Make city outlines visually trustworthy and comparable with familiar north-up web maps such as Google Maps.

### What I did

I added `/frontend/src/lib/map-projection.ts` with Web Mercator coordinate conversion, projected-bound calculation, and uniform fit-to-viewport scaling. The live application and server-side animation renderer now share this projection. The fit uses one scale for both axes and centers any unused canvas space rather than stretching longitude and latitude independently. I added `/frontend/src/lib/map-projection.test.ts` to verify Mercator latitude scaling and equal x/y viewport scale.

I browser-verified Helsingør at 1440×1000 and confirmed its north-up coastline and tall coastal shape match the geographic orientation in the supplied Google Maps reference. I regenerated both Helsingør exports and replaced `/docs/assets/helsingor-building-years.gif` so the README demo uses the corrected projection.

### Why

The previous renderer normalized longitude and latitude separately to the canvas width and height. At Helsingør's latitude, this ignored the physical shortening of longitude degrees and then applied two different display scales, producing a wide, skewed city outline.

### What worked

Web Mercator plus a single fit scale produces the expected north-up geometry in both the app and portrait export. The full suite now has six passing tests, Svelte reports 0 errors and 0 warnings, and the production build passes. The regenerated MP4 remains H.264/yuv420p at 1080×1350, 12 fps, and exactly 12 seconds.

### What didn't work

Nothing failed during the projection implementation.

### What I learned

Correct projection changes Helsingør substantially because the real generated-city footprint is tall and narrow along the coast. The previously wide triangular appearance came from filling the canvas, not from the underlying BBR or OSM data.

### What was tricky

Projection alone is insufficient: using Web Mercator coordinates but separately fitting x and y would preserve the same distortion. The uniform viewport scale is the essential second half of the fix.

### What warrants review

Review `/frontend/src/lib/map-projection.ts`, its tests, and both call sites in `/frontend/src/routes/+page.svelte` and `/frontend/src/lib/server/animation-export.ts`. Compare the live Helsingør coastline with the supplied north-up Google Maps image.

### Future work

None. The shared projection applies automatically to every generated city.

## Step 5: Fit the desktop map to the viewport

**Author:** main

### Prompt Context

**Verbatim prompt:** great, now helsingør has a wierd crop with the new map, can yoou redo it?
**Interpretation:** Preserve the corrected projection while preventing the desktop map panel from extending below the visible browser viewport.
**Inferred intent:** Show the complete city at the largest useful scale without distortion or requiring vertical scrolling to see the map edge.

### What I did

I changed the desktop page shell in `/frontend/src/routes/+page.svelte` to a two-row, viewport-height grid. The header occupies its natural height and the map/sidebar layout receives exactly the remaining height. The SVG continues to use uniform Web Mercator fitting inside that available surface. Tablet and mobile retain their document-flow layouts and landscape map aspect ratio.

### Why

The previous map panel derived its height from a fixed 1280:820 aspect ratio. On wide or short desktop windows, that height could exceed the space below the header, so the lower city edge appeared cropped by the browser viewport even though the projection itself was correct.

### What worked

Browser verification at 2048×1200 and 1440×1000 showed the complete building footprint fitted inside the visible map area. The city remains north-up and undistorted.

### What didn't work

Including every context line in the fit bounds prevented clipping but over-zoomed the map because OSM ways can extend far outside the generated city. Using the configured bbox avoided that tail but left too much unused space. The final framing therefore fits actual buildings and BBR points while allowing peripheral context lines to end at the viewport edge.

### What I learned

The data extent and the decorative context extent serve different purposes. Building geometry should control the camera; long crossing roads and coastline ways should not.

### What was tricky

The fix needed to distinguish geographic distortion from browser cropping. Changing projection or stretching the map would have hidden the symptom while reintroducing incorrect geometry.

### What warrants review

Review the desktop `main` grid and breakpoint overrides in `/frontend/src/routes/+page.svelte`, then resize a desktop browser vertically to confirm the city remains visible.

### Future work

None.

## Step 6: Translate and prepare the repository for publication

**Author:** main

### Prompt Context

**Verbatim prompt:** This is great. since this project is danish traslate the README to danish and add teh Helsingør gif to the readme for demoing when you're done push
**Interpretation:** Translate all user-facing README prose into Danish, retain the generated Helsingør animation as the primary demo, and publish the completed feature branch.
**Inferred intent:** Present the open-source project coherently to a Danish audience and make the accumulated work available remotely.

### What I did

I translated `/README.md` into Danish while preserving executable commands, paths, API routes, and exact in-app control labels. I embedded `/docs/assets/helsingor-building-years.gif` directly after the introduction. I added a copy-ready Danish prompt explaining how to ask an AI coding agent opened in the project root to add and verify another city through the repository's local skill. I restored `/data/places.json` to its tracked empty-checkout state so the published repository does not reference local ignored city data.

### Why

The project concerns Danish cities and BBR data, so Danish documentation better matches its intended audience. The tracked GIF demonstrates the product without requiring readers to download the multi-gigabyte BBR source first.

### What worked

The optimized Helsingør GIF is tracked at roughly 532 KB and uses the corrected Web Mercator projection.

### What didn't work

Nothing failed during translation.

### What I learned

Exact UI labels such as `Export animation` and `Built by` should remain untranslated in usage instructions until the application UI itself is localized, otherwise readers cannot match the documentation to the controls.

### What was tricky

The local demo requires a populated `data/places.json`, but committing that registry would create broken references because generated GeoJSON and BBR files are intentionally ignored. The README animation provides the demo while the committed registry remains empty.

### What warrants review

Review the Danish wording in `/README.md`, verify the GIF path on GitHub, and confirm the clean checkout instructions remain accurate.

### Future work

Translate the application UI in a separate localization change if a fully Danish interface is desired.
