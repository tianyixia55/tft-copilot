# Full deterministic composition guides (optional, local)
Use the lightweight `visual_card.py` for source-card snapshots; use
`unified_guide.py` for full staged guides. They share the same drawing primitives,
Pillow/Noto font requirements and offline operation. Full guides are an independent
versioned staged-data format, not an automatic claim that a composition is current,
optimal, or suitable for a particular live match.

The local JSON guide references local transition manifests and verified source icon
manifests. `transition_lint.py` checks exact adjacent board changes (retained,
swaps, adds, removals) and item-holder transfers, including a method for transfers
from units that remain on-board. Every route lists the full roster and positions
for each stage. Roster order, item priority, source caveats, and optional branches
come from the reviewed JSON, not LLM-drawn pixels. Validation and rendering are
deterministic; source acquisition and evidence judgement are separate.

Example (replace paths with local reviewed assets, no source icons in this repo):
```sh
python -B unified_guide.py --guide ./private/guide.json --asset-root ./private \
  --output ./private/guide.png --report ./private/render-receipt.json
```
The asset root is an explicit path boundary for all local input files.
Do not commit source images, private guide data, user links, telemetry,
or render receipts to the public repository. The legacy public ChatGPT ZIP
and read-only endpoints are unchanged.

Paired performance evaluation against a lossless PNG baseline:
```sh
python -B bench_unified_guide.py --asset-root ./private \
  --guide ./private/guide.json --pairs 15 --level 4 --report ./private/bench.json
```
The paired benchmark compares the same input, validation, drawing and PNG encoding
without rendered-image cache, alternating order. It verifies decoded RGB pixel
hash and dimensions, candidate PNG SHA determinism, and caps byte growth and output
size. Both p50 and p95 must improve by at least 30% and 10 ms. It does not measure
initial source ingestion, asset retrieval, chat latency, network delivery, or
compare the old and new guide content as if they were equivalent.

## Measured local lossless encoding change

Pillow 13.0.0, Noto CJK fonts, three independent complete guide fixtures (private
asset inputs, no private fixture data in this repository), 10 alternating
uncached before/after runs per fixture after symmetric warm-up. Baseline used
the same final guide layout with PNG `optimize=True`; candidate uses
`optimize=False, compress_level=4`. Full validation + drawing + PNG encoding to
memory was timed; pixel decoding and comparisons were outside timing.

| Fixture dimensions | Before p50 | After p50 | Reduction | Before p95 | After p95 | Reduction | PNG growth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1200 × 5034 | 2432 ms | 1105 ms | 54.57% | 2661 ms | 1201 ms | 54.88% | 2.42% |
| 1200 × 4247 | 2176 ms | 967 ms | 55.56% | 2470 ms | 1169 ms | 52.69% | 2.34% |
| 1200 × 6879 | 3374 ms | 1519 ms | 54.96% | 5397 ms | 2243 ms | 58.44% | 2.17% |

All 30 decoded RGB/dimension comparisons matched exactly; candidate PNG bytes
were deterministic across each fixture's ten repetitions. All outputs were
under 5 MiB. A separate level-6 candidate failed the per-fixture p95 gate and
was not accepted. The numbers above are the subsequent level-4 candidate's
independent matched sample, not a repeat selected to make level 6 pass. These
measure local generation only, not end-to-end chat or delivery latency.

## Stage feasibility release gate (Set 19 / 19.2b / international standard)

The renderer fails closed before loading images if any displayed stage lacks
`feasibility` evidence or violates the supported versioned facts. This is
normal-shop feasibility and source-link validation, **not** a combat simulator,
probability proof of a specific board, or automated proof of an external article.
A separately reviewed exact stage roster is stronger evidence than a synthesis
from an authored guide. Preserve that distinction; never label a synthesized
board "exact".

Every stage includes `feasibility.kind` (`exact_board` or
`guide_adaptation`), an existing guide source URL, source board, check date and
extraction/review method. Adaptations include why the roster differs. New locked
units need a valid acquisition witness: a distinct board, level, stars/items and
where relevant accumulated casts, trait thresholds, or Beach Pop hex geometry.
Witnesses can use already acquired locked units; circular/self-dependent
witnesses and lvl-locked units below the unlock level are rejected. The next
guaranteed unlocked champion is different from normal shop odds; a normal-shop
0% warning must not incorrectly reject a legitimate unlock guarantee. The source
fact snapshot covers reviewed units only; an unknown unit or patch fails closed
until the facts are extended.

Default early boards are inexpensive and do not depend on a locked 2-cost or
natural 3-cost highroll. Optional slot alternatives are ordered primary then
backups, with source, visible acquisition condition, and witness for newly
unlocked alternatives. Melee/ranged role changes require an explicit free
reposition rather than suggesting a misleading same-hex swap. Slot choices are
a source-backed recommendation, not a universal proof of relative strength.
Conditions must appear in visible notes or route/commit headings.

Use `stage.item_roles` for an ordered subset of a declared final role's items,
including an empty array when no gear is advisable. Every temporary holder must
have an explicit subset; final roster item strips must preserve the full declared
priority. Never copy a carry's entire final build onto an unsuitable temporary
holder. Item icons are ordered left to right; portrait numbers indicate which
champion to equip first, distinct from within-unit item ordering. Duplicate
actual items are legal (e.g. two copies of the same completed item).

The source fact snapshot reconciles the older raw extraction that listed
Syndra/Galio as locked against the current complete live unlock lists and unit
pages from LoLChess, MetaTFT and TFT Flow (both natural). The 6-star Yasuo gate
is corroborated by current TFT Flow and LoLChess. Smeech requires level 9 and
nine active non-unique traits; K/DA is counted by total native stars, not unit
count. The exact patch remains important; update the facts before changing
patch. The user-approved standard Mordekaiser Lv8 after unlock is seven native
Pentakill with one additional tank; this is a product constraint on the
standard route, not a universal assertion that seven always beats five.

Run tests:
```
python -B -m unittest discover -s tests -p 'test_stage_feasibility.py'
python -B -m unittest discover -s tests -p 'test_unified_guide.py'
```
The old synthetic structural tests call `load(..., strict_feasibility=False)`
by name; there is intentionally no bypass in the published renderer CLI.
Use `stage_feasibility.audit(guide)` to inspect legacy failures without creating
a misleading new rendered image. The independently reviewed source data and
strict CLI gate receipt must accompany release, and follow-up/source revisions
must preserve explicit transition and shared-prefix coordinate checking.

## Board-anchored transition layout and OR path gate

The board is drawn from the exact reviewed stage positions. Every destination
cell contains its current portrait, ordered gear icons, and an upward arrow
from any eligible replaced portrait(s). Current OR choices occupy that slot in
priority order (a repositioned alternative is drawn at its actual alternative
hex); they do not occupy additional population. An explicit addition is marked
`+`; standalone removals are shown above the board. Gear transferred from
retained holders is marked at the destination, with duplicate/remover method
kept visible. Current role ordering and within-role item priority remain
separate.

`alternative_next.py` checks every prior/current OR combination, including
exact roster changes and item transfer roles. `role_redirects` supplies explicit
role continuity when a reviewed route merges/reassigns equipment. The visual
projection in `board_swap_layout.py` preserves these receipts but suppresses
unhelpful mathematical downgrades, e.g. replacing a pre-owned upgraded target
with its absence-only backup. Suppression is visual only: all raw transition
pairs remain in the receipt; it is not a combat-strength claim. The report
records the visible transition pairs and the suppressed set. Stage conditions
and alternate acquisition gates remain in reviewed model notes, not invented
by the renderer.

The layout is not a simulation or a source validator for combat-strength
rankings. It cannot establish that a recommended unit is always stronger than
an alternative; such evidence belongs in the guide model. It ensures each
reviewed transition is accounted for and each rendered swap is anchored to its
destination. Screenshots and private guide assets/receipts stay outside the repo.

```sh
python -B -m unittest discover -s tests -p 'test_alternative_next.py'
python -B -m unittest discover -s tests -p 'test_board_swap_layout.py'
```

## Equipment slots: one deterministic recommendation channel

The canonical `role_items` list is ordered. Optional `role_item_options`
adds slot-level priority (rank 1, 2, 3; same rank explicitly means equal
priority) and at most two alternatives per slot. The primary sequence must
match the canonical ordered list exactly. Each alternative names an allowed
actual recipient, an existing guide source URL, and a build witness with exactly
the canonical items except for the one replaced slot. A duplicate backup, a
wrong slot witness, an unrelated holder, or inconsistent primary sequence
fails closed. Alternative evidence remains observational or authored advice,
not causal proof.

Every portrait reads this same projection in the roster and each board stage.
Partial temporary-holder lists are ordered subsets of the canonical role;
backups for the final recipient are not automatically recommended for
temporary holders. Numeric item rank and OR alternatives are shown under the
portrait; choose one item from each column. Item slots are separate from
champion role priorities. Gear-only legacy panel headings or item icons in
general panels are prohibited, including item assets identified by source path,
so a second contradictory equipment recommendation cannot enter that channel.
Non-gear panels such as music mixer, augment and tactical notes remain.
The linter cannot automatically prove free-text prose truth or the correctness
of external evidence; the structured item evidence must be reviewed separately.

Run `python -B -m unittest discover -s tests -p 'test_equipment_slots.py'`.
The regression fixtures include the previous contradictory equipment panel,
a disguised item icon, mismatched role order, wrong single-slot build, missing
source, wrong recipient, duplicates and tied priorities.
