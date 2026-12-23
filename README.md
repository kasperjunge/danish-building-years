# Danske bygningers byggeår

Et lokalt værktøj til at generere historiske kort over bygningers alder i danske byer.

Vælg en by, generér lokale udtræk fra BBR og OpenStreetMap, og udforsk derefter:

- `Punkter`: BBR-bygningspunkter farvelagt efter byggeperiode.
- `Byggeaktivitet`: de travleste byggeårtier for den valgte by.

Genererede data bliver ikke gemt i Git. En frisk checkout starter uden data og
lader dig tilføje de byer, du er interesseret i.

![Animation af bygningernes byggeår i Helsingør](docs/assets/helsingor-building-years.gif)

## Teknologier

- `frontend/`: SvelteKit, TypeScript og Vite
- `pipeline/`: Python-pakke (Typer, `uv`) med `building-years`-CLI'en, der genererer bydata
- `data/generated/`: genererede bydata og registret `places.json` (gemmes ikke i Git)

Bydata indlæses efter behov gennem `frontend/src/routes/data/[placeId]/+server.ts`.

## Kom hurtigt i gang

```bash
npm install --prefix frontend
uv --project pipeline run building-years download-bbr
uv --project pipeline run building-years add-city --name "Roskilde" --postal "4000 Roskilde" --bbox "55.613,12.03,55.675,12.145"
npm run dev
```

Åbn `http://localhost:5173`.

`uv --project pipeline run building-years download-bbr` downloader og udpakker den
offentlige landsdækkende INSPIRE BBR-GeoPackage til
`data/generated/downloads/DK_INSPIRE_BBR.gpkg`.

`uv --project pipeline run building-years add-city` henter bygninger og kortkontekst
fra OSM, udtrækker BBR-poster inden for det angivne område, skriver de
genererede datafiler og opdaterer `data/generated/places.json`.

## Tilføj en by

### Med en AI-agent

Åbn projektmappen i Codex, Claude Code eller en anden AI-kodeagent, og skriv en
prompt som denne:

```text
Tilføj [BYNAVN] til Danish Building Years. Brug projektets lokale
add-building-year-city-skill, find det korrekte postnummer og et passende bbox,
undersøg BBR-adresseformatet, generér byens BBR- og OpenStreetMap-data, og
verificér til sidst kortet i browseren samt kør projektets checks.
```

Erstat `[BYNAVN]` med den ønskede by, for eksempel `Helsingør`. Agenten kan
finde hele arbejdsgangen i `.agents/skills/add-building-year-city/SKILL.md`.

### Manuelt

Grundlæggende eksempel:

```bash
uv --project pipeline run building-years add-city \
  --id roskilde \
  --name "Roskilde" \
  --postal "4000 Roskilde" \
  --bbox "55.613,12.03,55.675,12.145"
```

For mindre byer, hvor BBR gemmer et lokalnavn mellem vejnavn og postnummer/by,
skal du bruge `--locality`:

```bash
uv --project pipeline run building-years add-city \
  --id svaneke \
  --name "Svaneke" \
  --locality "Svaneke" \
  --postal "3740 Svaneke" \
  --bbox "55.13,15.13,55.1455,15.1555"
```

Hvis BBR-adresseformatet er usædvanligt, kan du angive det præcise SQL
`LIKE`-mønster:

```bash
uv --project pipeline run building-years add-city \
  --id aarsdale \
  --name "Årsdale" \
  --postal "3740 Svaneke" \
  --address-pattern "%, Aarsdale, 3740 Svaneke" \
  --bbox "55.1005,15.134,55.1145,15.1585"
```

Eksempler på bydefinitioner fra prototypen findes i
`data/places.example.json`.

## Kør appen

```bash
npm run dev
```

Førstegangsskærmen forklarer, hvordan du genererer bydata, hvis
`data/generated/places.json` mangler eller er tom.

## Eksportér en animation til sociale medier

Vælg en genereret by, og klik på **Export animation**. Vælg en varighed på 12,
20 eller 30 sekunder. Appen opretter en animation i højformat med en bevægelig
`Built by`-skyder, et tydeligt årstal på kortet og mulighed for at hente i to
formater:

- MP4 (1080 × 1350) til LinkedIn.
- Optimeret GIF (720 × 900) til GitHub-README-filer.

Tidslinjen tilpasser automatisk tempoet efter byggeaktiviteten: stille perioder
passerer hurtigt, mens år med mange nye bygninger vises langsommere.

Animationen genereres lokalt og kræver, at
[FFmpeg](https://ffmpeg.org/) er installeret på maskinen, der kører appen. De
genererede medier gemmes i `exports/<city>/` og bliver ikke gemt i Git.

## Verificering

```bash
npm run check   # svelte-check samt ruff for pipeline
npm test        # vitest samt pytest for pipeline
npm run build
```

Kontrollér kortet, tidslinjen, bygningsdetaljerne og eksportflowet i en browser.
Browserkonsollen skal vise 0 fejl og 0 advarsler.

## Data

Genererede filer ignoreres af Git. Se `docs/DATA.md` for kilder og
licensoplysninger.

Alle genererede filer ligger i `data/generated/`:

- `places.json`: registret over genererede byer
- `*-bbr-inspire-points.geojson` og `*-bbr-inspire-records.json`
- `*-osm-buildings.geojson` og `*-osm-context.geojson`
- `downloads/`: den landsdækkende BBR-GeoPackage

Sæt miljøvariablen `BUILDING_YEARS_DATA_DIR` til en absolut sti for at gemme
data et andet sted; både CLI'en og appen bruger den. Animationer gemmes i
`exports/` eller i `BUILDING_YEARS_EXPORT_DIR`.

Har du data fra før denne struktur (filer direkte i `data/`), så flyt dem med:

```bash
uv --project pipeline run building-years migrate-data
```

## Licens

Koden udgives under MIT-licensen. Datakilderne har deres egne licenser; se
`docs/DATA.md`.
