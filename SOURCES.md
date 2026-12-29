# Patch and evidence register

All records inherit the scope and verification time in knowledge.json. Its sources map holds the URLs. This is a curated international 19.2 reference reviewed December 28, 2026 Pacific. Replay scenarios are illustrative. Some pages are rolling Set 19 tables. Their historical hotfix precision is lower than dated patch notes. Do not silently relabel the snapshot as current.

| Source | Evidence and reliability | Access and update suitability |
|---|---|---|
| [Riot](https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/) | Primary authority for changes, shop rules and roster totals. Read launch, overview and patch together. Patch notes alone omit unchanged rules. | Dated HTML. [Developer docs](https://developer.riotgames.com/docs/tft) describe versioned Data Dragon files. Review terms and verify the TFT build before any import. |
| [TFT Flow](https://tftflow.com/composition/set19/juggernaut-ashe-2?variation=2) | Patch 19.2 guide, individual unlock text, items and alternatives. Set 19 economy table for pool, odds and XP. Opinions vary by author. | HTML guide and tables. Manual review after balance changes. |
| [TFT Academy](https://tftacademy.com/tools/tables/hyperpop-rewards) | Set 19 Hype scaling and [shop odds](https://tftacademy.com/tools/tables/shop-odds), cross-check against LoLChess and Flow. | Readable tables with image labels. Review units and rates manually. |
| [LoLChess](https://lolchess.gg/rewards/set19/hyperpop?hl=en) | Set 19 reward thresholds and payout categories. The dataset summarizes random branches. | HTML and icons. Verify changes per patch. |
| [Mobalytics](https://mobalytics.gg/tft/guides/set-19-unlockable-champions) | Set 19 unlock guide and leveling guides. Use explicit conditions over suggested routes. | Editorial HTML, manually compare with Flow. |
| [Tactics.tools](https://tactics.tools/info/set-update) | Set 19 index and statistical context. No patch-specific win rates imported. | Interactive pages. Check region, rank and sample before use. |
| [MetaTFT](https://www.metatft.com/new-set) | Set guide and item statistics. Useful for triangulation, subject to selection bias. | Dynamic pages. No ingestion enabled. |
| [HexKey](https://hexkey.app/database) | Secondary database for trait and item checks. Confirm patch and original source. | Searchable UI. Avoid double counting syndicated guides. |
| [Noxu](https://noxutft.com/tft-cheat-sheet), [PivotTFT](https://www.pivottft.com/guides/set-19-traits/), [TFT Build](https://tft.build/comps/juggernaut-ashe/) | Set 19 recipe matrix, tracked traits and costs, and a 19.2 example progression respectively. Levels 7 and 9 are our synthesis from unlock rules and guide options. | HTML references. Cross-check critical pairs and boards on each change. |

Public visibility establishes no scraping license. No third-party API, redistribution permission or unattended polling was assumed. Only summarized facts and original guidance are stored. Do not collect credentials, bypass controls or copy guides.

## Updating

1. Confirm the requested ruleset and exact hotfix. Check Riot first, then relevant table and guide. Record conflicts and treat disputed data as unknown. No freshness requests per turn after confirmation.
2. Make a separate candidate JSON outside the tracked tree. Review every inherited value and dependent board. Update scope, URLs and UTC verification time. Run `python3 maintain.py private/candidate.json` to validate and print field changes without overwriting anything.
3. Preserve the historical fixture and its snapshot in Git. For another patch, keep a separate snapshot and bind fixtures to the correct scope before switching defaults. Check text rules, decision thresholds, recipes, level odds, board breakpoints and strategy prose together. The current runner intentionally supports only one snapshot.
4. Run the README checks, regenerate the chat kit, inspect the diff and report unsupported facts. Commit reviewed files locally and regenerate the transfer package. Open gaps include other compositions, nonstandard economies, untracked traits, emblem unlock eligibility and exact timing of bench-only item checks.
