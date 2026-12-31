# Deterministic visual cards (optional local module)

This offline tool is a separate static reference surface. It never reads the live
game client, tracks a match, or tells a player which action to take during live
play. Existing engine commands and knowledge are unchanged.

Install the optional Pillow dependency (`python -m pip install -r requirements-visual.txt`)
and Noto Sans CJK regular/bold TTC fonts at `/usr/share/fonts/opentype/noto/`.
A different font or Pillow version may render different pixels; the tested cloud
environment used Pillow 13.0.0. The renderer hashes its script, normalized
JSON, local font files and verified referenced source images for its cache key.

## Source acquisition (first ingestion)
Use the exact MetaTFT public composition URL and scope (set, patch, mode,
region), open that row's details, and select the final board level. Run the
read-only function from `metatft_extract.js` against that authorized public
browser DOM, passing exact composition ID and board level. Save its JSON
result to a local snapshot. It does not fetch undocumented endpoints, read
credentials, automate sign-in, bypass a block or inspect game state. If the
site DOM changes, fail closed and revise this adapter rather than guessing.

```sh
python ingest_metatft.py source.json --scope-json '{"set":19,"patch":"19.2b","mode":"standard","region":"international"}' --date YYYY-MM-DD --title 'Local label' --out card.json --asset-cache ./private-assets
```

The adapter extracts exact units, source star labels, items, board hexes,
source stats, stage medians and authentic public CDN URLs, validates the
board against the roster, and downloads only observed public asset URLs.
Reusing a cached, verified source image avoids the download. Do not treat
source boards as proof of ideal positioning or historical aggregate stats
as current stats. Scope must be verified before ingestion. Preserve stage
medians as observations, rather than rigid XP instructions.

Optional independently sourced data (not fabricated by renderer): edit a
copy of normalized data to add `timeline` rows (stage, level, unit IDs,
optional notes and replacement arrows), `unlocks`, `flex`, `recipes`,
`augments`, and isolated-unit checks, with source/enrichment provenance and
static positioning label. Unverified sections remain marked unknown.
Use an additional local asset manifest for verified public icons of extra
units/items/augments. This is the initial evidence acquisition and curation
step; it may require human/agent research. Browser capture and all enriched
content are not yet universally automatic for all future patches.

## Render and cache
```sh
python visual_card.py card.json --assets private-assets/asset_manifest.json \
  --out card.png --cache ./private-render-cache \
  --scope-json '{"set":19,"patch":"19.2b","mode":"standard","region":"international"}'
```
Repeat with same inputs for a content-addressed cached PNG. Multiple
`--assets` flags merge cache manifests. Missing images are explicitly
marked rather than generated. Use `--no-cache` for forced render without
cache read/write. No network or LLM is used by the renderer; use the result
JSON to inspect hit/miss, SHA-256, missing images and renderer latency.
Cache and enriched records are local/private as appropriate, not tracked.

## Verification
`python -m unittest discover -s tests -v` includes synthetic source parsing,
scope, missing data, corrupt asset hashes, determinism and diagonal hex
isolation tests. `bench_visual.py` alternates equal-sample process runs from
one warmed cache, with and without render cache, checks identical output
digests and records paired times; use multiple fixtures and report p50/p95
and practical absolute difference. It does not measure initial source
acquisition, provider chat delivery or historical user wait time.

Cloud evidence: 15 alternating pairs per each of two separately verified
real source compositions, 30 matched pairs, byte-identical output for every
pair. For one 7-unit composition p50 2500.08→287.69ms (88.49%),
p95 4180.18→547.26ms; for a distinct 8-unit composition p50
1897.62→255.45ms (86.54%), p95 3006.69→558.91ms. These are complete local
CLI process timings for cache-disabled rerender versus verified cached
retrieval, including validation, not a claimed end-to-end speedup.

For a richer single-schema staged guide with item-holder transfers, full boards,
optional branches, and exact transition validation, see [UNIFIED_GUIDE.md](UNIFIED_GUIDE.md).
The full guide complements rather than replaces existing snapshot cards.
