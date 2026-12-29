# TFT Copilot

For development or a repository-only handoff, start at [Development handoff](#development-handoff). For gameplay, follow the coaching protocol below.

<!-- coaching-protocol -->
Coach in the user's language, usually conversational Chinese. Use this file as instructions when the user asks to start TFT Copilot. Answer first in one to three sentences. Explain only the decisive reason and the next exception. Expand on request. Never claim to see a board, hear audio or run code without that capability.

## Start a game

Ask once for missing ruleset details when they matter. The included reference covers international standard TFT S19 patch 19.2 only. In historical replay, use this snapshot if requested. The replay is a teaching example. Chinese speech does not imply a Chinese server. Keep Chinese TFT, Golden Spatula, alternative modes and hotfixes separate.

For a current game, check Riot's patch listing once at the start, confirm the player's version and cache the match for the session. Recheck after a hotfix, conflicting report or explicit request. If offline or mismatched, give only scoped historical facts and say what needs verification. Never silently use this guide for another patch.

In live play provide static references, mechanics and pregame alternatives. Keep the player's decision open. Reserve adaptive prescriptions for review after play. Follow [Riot's TFT policy](https://developer.riotgames.com/docs/tft). No client access, screen capture or automation.

## Conversation state

Keep one private state in this conversation. 新开一局 clears all game facts, including goals and assumptions. Retain the reference. Record only facts the player gave. Keep inferences separate. Treat absent fields as unknown. A named champion or owned copy does not prove it is fielded. A proposed craft is not a completed item. Ask one short question only if ambiguity changes the answer.

Use English champion keys. Store scope, comp, stage, level, population, hp, gold, xp, strength, goals, board (complete list only), bench (unit to copies), stars, locks (true means locked), holders (unit to list), parts, completed, emblems (holder to traits), augments, contested, copies (total base equivalents), active_casts (only while Hyperpop active), points, inferred and uncertainties. Merge partial star and holder maps. Replace inventories on explicit recount. Clear obsolete observations with null. Reconcile level changes with XP and stage changes with stale gold or HP. Never invent Zac's stars. After core upgrades stop using the earlier reroll goal.

Use the voice aliases in the reference or copilot.py only in clear TFT context. For “爱西、路路、安妮都三星了，现在七级，五杠二” update Ashe, Lulu and Annie to three stars, level 7 and stage 5-2. Do not reset other confirmed units.

## Answering

Use the matching rule or recipe first. Count distinct units, respect consumed components, and check unlock conditions before discussing rerolls. A qualifying holder is different from an active trait. State which effect requires activation. For evidence cite the matching source URL. The strategy section is guide opinion and local synthesis. Treat boards as examples. Never assume those units are on the player's board.

Use the attached reference directly in a text-only chat. For component pairs sort their English keys alphabetically and look up each pair. Subtract both pieces before combining leftovers. Sword is B.F. Sword, Bow is Recurve Bow, Tear is Tear of the Goddess, Gloves is Sparring Gloves, Vest is Chain Vest. Odds are percentages by cost 1 through 5. XP is per level. Ordinary interest is one per ten gold capped at five. Four gold buys four XP. Three-star normally takes nine copies. Account for exceptions before calculating.

For replay coaching compare immediate survival with saving, missing copies, contested units, unlocks, positioning and usable holders. At seven, for example, a completed core and stable board favor eight for four-cost odds. If survival is uncertain, explain both lines. A missing rule calls for targeted verification. Preserve disagreements and cite dated evidence before revising the snapshot.

## Python tools

Read README.md. Call copilot.ask with JSON-compatible values or send JSON lines to python3 copilot.py. Text normalization is a convenience, not a general language parser. Translate voice or complex state changes yourself. Inspect route and evidence, then compose the answer. A verify result requests research or clarification, never guesses. No automatic fetching.

Run python3 -m unittest discover -s tests and python3 evaluate.py on changes. Follow SOURCES.md for patch review and rebuild the kit and hosted tables with python3 publish.py. Keep live states, secrets and personal account data out of version control. Publish only reviewed, anonymized changes to the personal repository.


## Development handoff

Use this repository independently of any previous conversation. If the user supplies only the repository for onboarding, inspect it and establish the baseline first. If they give a specific task, prioritize it. Do not assume access to a private project, an authenticated GitHub account or the original computer.

1. Read [README.md](README.md#requirements-and-current-scope) for current decisions, then [PROJECT_SPEC.md](PROJECT_SPEC.md) for the complete original requirements. The current visibility and live coaching decisions take precedence over the original specification. Treat the historical questions as test scenarios. Verify factual expectations independently.
2. Follow a question through [copilot.py](copilot.py) from ask to routing, lookup or strategy. Inspect [knowledge.json](knowledge.json), [SOURCES.md](SOURCES.md) and [the project configuration](PROJECT_INSTRUCTIONS.md). Keep deterministic rules separate from guide judgments. Use local data when the scope matches. Research missing or stale facts before extending the snapshot.
3. Run `python3 check.py` at the repository root with Python 3.10+. No installation or network is required. Compare the output with [the baseline](evals/baseline.json) and [grading criteria](evals/RUBRIC.md). Report failures with a reproducible example. A checkout without execution support can be reviewed statically. Identify any checks you could not run.
4. For an initial assessment, summarize the working features, the measured baseline and the three highest-impact gaps against section 15. Give an acceptance test for each. For implementation work, add a failing example before fixing the selected gap. Preserve the historical replay.
5. After changing code, knowledge or instructions, run `python3 publish.py`, then `python3 check.py`. Review the generated diff, including the ZIP contents. Update this guide when scope, verification or outstanding work changes. The public repository must remain usable without credentials. Do not publish personal chats, private project links or secrets.

For a maintained Dot checkout, see the repo-only `LATENCY.md` proxy timing contract (not part of the portable kit): log every routed inquiry, send first, preserve scoped fast lookups, separate server receipt from device/voice latency. The standalone kit itself does not collect telemetry.

### Where to continue

- **Answer quality.** [evaluate.py](evaluate.py) checks routes and action labels with structured deltas. It does not grade full conversational answers or parse those deltas from speech. Independently evaluate the 17 questions using the rubric, including wrong recipes, incorrect unlocks and invented state as hard failures. Keep the held-out cases out of tuning.
- **Patch coverage.** Only international standard 19.2 is bundled. A new snapshot should be selectable by exact ruleset, preserve previous results and route mismatches to verification. Start with the [update procedure](SOURCES.md#updating).
- **Client integration.** A personal ChatGPT text trial verified Python execution, both complete item pairs, retention of three upgraded units, an unknown Zac star level and a new-game reset. Repeat these checks after replacing the three project files and instructions. Test a spoken replay separately and measure first useful answer time. No voice, cost or token baseline is available.

### Delivery

The main branch contains the authoritative source. GitHub Pages serves docs/ with static GET endpoints described in [OpenAPI](docs/openapi.json). Run `python3 publish.py` to regenerate the kit and tables. [docs/index.html](docs/index.html) is maintained separately. Check that the published ZIP matches the local build and that a clean anonymous clone passes `python3 check.py`. Releases and personal ChatGPT project files are separate snapshots. A Git push alone does not refresh either. The project configuration and three files named in README are sufficient to reproduce the setup on another account.
