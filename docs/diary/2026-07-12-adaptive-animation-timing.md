# Diary: Adaptive animation timing

Make social animations move quickly through quiet historical periods and slow down when many buildings emerge, then produce a new Helsingør MP4 and GIF for visual evaluation.

## Step 1: Build and validate an activity-weighted timeline

**Author:** main

### Prompt Context

**Verbatim prompt:** Please implement that and when you're done please try to make a GIF or video so I can see what it's like
**Interpretation:** Replace fixed chronological animation timing with the previously discussed 80/20 construction-density and chronological blend, then render real Helsingør media.
**Inferred intent:** Make the 12-second animation tell the city's growth story rather than spending most of its opening on centuries where almost nothing changes.

### What I did

I replaced the fixed easing function in `/frontend/src/lib/server/animation-export.ts` with `buildAnimationTimeline`. It builds a cumulative score for every year using 80% building-arrival progress and 20% chronological progress, then maps each animation frame back to the first year reaching that score. The timeline holds the oldest state for roughly half a second and the completed city for roughly one second. I added four timing tests in `/frontend/src/lib/server/animation-export.test.ts` covering endpoint holds, monotonicity, dense-versus-quiet frame allocation, and datasets without building events.

I generated `/exports/helsingor/helsingor-building-years.mp4` and `/exports/helsingor/helsingor-building-years.gif`, inspected nine representative frames, and copied the adaptive GIF to `/docs/assets/helsingor-building-years.gif`. I also documented adaptive pacing in `/README.md`.

### Why

Uniform chronological motion gives the same screen time to empty centuries and transformative building booms. A blended cumulative timeline keeps the year slider meaningful while spending most frames where the map changes visibly.

### What worked

The final sampled sequence progresses through 1200, 1361, 1720, 1898, 1930, 1959, 1979, 2009, and 2026. By three seconds the city has 760 visible dated buildings; the middle of the animation then dwells on the major twentieth-century growth waves. The MP4 remains H.264/yuv420p at 1080×1350, 12 fps, and exactly 12 seconds. The GIF is about 588 KB.

### What didn't work

The first adaptive render retained the previous 8% opening hold, leaving the first meaningful acceleration until around one second. Reducing the opening hold to 5% made the beginning feel more responsive without losing the oldest-building moment.

### What I learned

The chronological component prevents a purely event-driven timeline from freezing or becoming undefined in sparse datasets. The density component naturally creates holds around high-activity years because many cumulative events share a small calendar interval.

### What was tricky

The mapping must remain monotonic so the slider never moves backward, and it must reach exact endpoint years despite the nonlinear timing. Binary-searching a monotonic cumulative score makes both properties explicit.

### What warrants review

Watch the generated Helsingør MP4 at normal speed and judge the transition from the sparse opening into the 1890–1980 growth period. Review the 80% density weight and 5% opening hold in `/frontend/src/lib/server/animation-export.ts` if a different storytelling rhythm is desired.

### Future work

The export panel could expose pacing presets such as chronological, adaptive, and dramatic if users later need editorial control.

## Step 2: Add duration presets and a prominent year badge

**Author:** main

### Prompt Context

**Verbatim prompt:** this is so great. maybe also show the year as a number going up in the cornor or something like that, so it is clear what year it is. And then also when we have optimized for things going on in the image, it would actually make sense to make it 30 seconds instead of only 12. Please make two versions or make it maybe an option to have three different lengths and you can actually make it
**Interpretation:** Make the animated year unmistakable, offer three practical duration choices, default to the longer storytelling version, and render a real 30-second example.
**Inferred intent:** Let users choose between social brevity and slower historical storytelling while ensuring viewers can always orient themselves in time.

### What I did

I added 12-second Quick, 20-second Balanced, and 30-second Story presets to the export panel in `/frontend/src/routes/+page.svelte`, with Story selected by default. The selected duration is sent as JSON to `/frontend/src/routes/export/[placeId]/+server.ts`, validated against the supported presets, and included in distinct filenames so versions do not overwrite one another. The download endpoint now accepts only those duration-specific filenames.

The share-card renderer now places a large `BUILT BY` year badge in the map's upper-right corner while retaining the moving slider below. I generated `/exports/helsingor/helsingor-building-years-30s.mp4` and its GIF companion, inspected nine frames, and replaced `/docs/assets/helsingor-building-years.gif` with the 30-second version. The Danish README now documents all three durations and adaptive pacing.

### Why

Adaptive pacing makes a longer runtime useful because extra time is concentrated on visible urban transformation. The corner badge makes nonlinear slider movement immediately legible even when the animation is viewed silently or at small social-media size.

### What worked

The 30-second sampled sequence progresses through 1200, 1438, 1800, 1919, 1949, 1959, 1969, 2003, and 2026. The final MP4 is H.264/yuv420p at 1080×1350, 12 fps, exactly 30 seconds, and about 781 KB. The GIF is about 914 KB. The duration picker fits cleanly at a 390×844 viewport.

### What didn't work

Nothing failed during implementation. Longer rendering naturally takes roughly two to three times as long because the 30-second preset contains 360 full-resolution frames.

### What I learned

The large year badge and adaptive curve reinforce each other: the badge communicates rapid historical jumps during quiet periods, while the visible map explains why the year movement slows later.

### What was tricky

Supporting multiple versions required the duration to be validated consistently in the UI request, generation function, output filenames, and download route. Distinct filenames prevent a completed 30-second export from silently replacing a 12-second version.

### What warrants review

Review the duration picker on mobile, the year badge placement in the 30-second media, and the supported-duration validation in both export routes.

### Future work

If rendering time becomes a concern, cache completed versions by city, duration, data timestamp, and renderer version.

## Step 3: Make the quick version the default

**Author:** main

### Prompt Context

**Verbatim prompt:** great. please make 12 default and generate it on 12 instead
**Interpretation:** Retain all three duration presets but select 12 seconds initially and use a newly rendered 12-second Helsingør animation as the repository demo.
**Inferred intent:** Keep the flexible export feature while presenting the concise social version as the standard experience.

### What I did

I changed the export panel, server endpoint fallback, and generation-function default from 30 seconds to 12 seconds. I generated `/exports/helsingor/helsingor-building-years-12s.mp4` and its GIF companion with the adaptive timeline and prominent year badge, then replaced `/docs/assets/helsingor-building-years.gif` with the 12-second version.

### Why

Twelve seconds is a stronger default for social sharing, while the 20- and 30-second options remain available for slower storytelling.

### What worked

The new filenames retain the duration suffix, and the tracked README demo now matches the default UI selection.

### What didn't work

Nothing failed.

### What I learned

Defaulting to the concise version does not require removing editorial choice; presets keep the decision reversible at export time.

### What was tricky

The default exists at three layers—UI, HTTP fallback, and renderer API—and all three must agree.

### What warrants review

Open the export panel and confirm Quick is selected, then inspect the README GIF and 12-second MP4.

### Future work

None.
