# TFT Copilot

[中文使用指南](https://tianyixia55.github.io/tft-copilot/) · [下载 ChatGPT 工具包](https://tianyixia55.github.io/tft-copilot/tft-copilot.zip) · [启动指令](START.txt) · [Agent instructions](AGENTS.md)

A Chinese and English TFT reference and replay coach for international standard Set 19, patch 19.2. The first composition is Juggernaut Ashe. This historical reference covers selected units and three traits. Verify other versions separately.

## Start in ChatGPT

Download the kit and attach it with [this prompt](START.txt) to a text chat with Python and file analysis enabled. The ZIP includes the actual engine and snapshot. The first calculation should find two complete item pairs. The assistant should report if it cannot run code. Use the same conversation for further questions. A standalone Markdown file is only a reference. Voice and file execution depend on the client. Download a new copy to receive changes.

For an optional GPT with Actions, import [the OpenAPI schema](https://tianyixia55.github.io/tft-copilot/openapi.json) with no authentication. The five read-only GET operations return versioned tables. They accept no personal inputs. Python calculations and state updates run in your own environment. No user state is hosted here. Never send private data to a public repository. Use static information during play and personalized coaching during replay.

## Continue development

Use Python 3.10+ and Git. No additional dependencies. The source of truth is main. A fresh coding agent should read AGENTS.md, then run the checks.

```sh
git clone https://github.com/tianyixia55/tft-copilot.git
cd tft-copilot
python3 publish.py
python3 -m unittest discover -s tests -v
python3 evaluate.py
git diff --exit-code -- CHATGPT.md docs
```

The replay uses 17 rewritten questions. The original private transcript is excluded. Tests check tool selection, state changes, calculations and structured actions. They do not certify the quality of a model's free-form answers. See [evaluation criteria](evals/RUBRIC.md) and [baseline](evals/baseline.json).

## Agent interface

Start `python3 copilot.py` and send one JSON object per line over stdin. Import `copilot.ask` for an in-process agent. Use a persistent process to reuse the snapshot. For example, send these separate lines.

```json
{"op":"question","scope":{"set":19,"patch":"19.2","mode":"standard","region":"international"},"state":{"comp":"主宰艾希","level":7,"stars":{"Ashe":3,"Lulu":3,"Annie":3}},"text":"应该D牌还是上八？","replay":true}
{"op":"builds","scope":{"set":19,"patch":"19.2","mode":"standard","region":"international"},"state":{"parts":["Bow","Tear","Tear","Gloves"]}}
{"op":"update","state":{"gold":42},"delta":{"level":7,"stars":{"Ashe":3}}}
```

| Operation | Input besides scope | Result |
|---|---|---|
| normalize, update | text or state + delta, scope optional | voice substitutions or merged state. Pass the returned data on the next call |
| question | text and state | limited intent routing for the replay, returns evidence for the conversational agent |
| rules, unlock | no extra input or unit and state | rule summaries, observed lock, optional eligibility |
| traits, builds | state.board with optional emblems, or state.parts | three tracked traits or every nonempty craft plan up to ten components |
| pool, odds, cost, sources | key as tier, level, unit or source name | scoped lookup |
| copies, economy, hype | owned base copies, state with level/xp/gold, or points | copies to three-star, XP purchase and interest, or reward progress |
| plan, review, items | state.comp and relevant state fields | static plan by default. Set replay to true for post-game evaluation |

The chat agent interprets free speech and supplies state updates. The CLI does not transcribe audio. Treat verify as a request to confirm missing inputs or check sources. Pass refresh=true for an explicit research request. No external requests run inside the engine. Review SOURCES.md for maintenance and evals/RUBRIC.md for grading and limits. Run python3 publish.py after changes to rebuild the versioned package, reference and action endpoints. Use sh package.sh for an optional local transfer archive including Git history.
