# TFT Copilot

**接手开发**　从 [AGENTS.md](AGENTS.md#development-handoff) 开始。读完[原始需求](PROJECT_SPEC.md)和下方的变更说明，运行 `python3 check.py`。仓库包含接手所需的代码、数据、评测和个人 ChatGPT 项目配置，无需之前的聊天记录或额外提示词。

**日常使用**　在已配置的 ChatGPT 项目里直接提问。新账号可按[配置指南](https://tianyixia55.github.io/tft-copilot/)重建私人项目，也可以在能运行 Python 的 Agent 中直接使用本仓库。

A Chinese and English TFT reference and replay coach for international standard Set 19, patch 19.2. The first composition is Juggernaut Ashe. This historical reference covers selected units and three traits. Verify other versions separately.

## Start in ChatGPT

In an existing TFT Copilot project, ask a question directly. For another account, create a personal ChatGPT project with project-only memory. Set its instructions once from [PROJECT_INSTRUCTIONS.md](PROJECT_INSTRUCTIONS.md) and add [copilot.py](copilot.py), [knowledge.json](knowledge.json) and [CHATGPT.md](CHATGPT.md) as project files. The [kit](docs/tft-copilot.zip) includes all four files. Ask normally in a new chat. The project is private. Anyone can clone the code without access to that project.

Verify setup with a 19.2 replay. One Bow, one Gloves and two Tears yield Last Whisper + Blue Buff or Void Staff + Hand of Justice when all components are consumed. Check that the client ran Python before reporting a tool result. Text-only clients can use the reference. Voice support depends on the client.

For an optional GPT with Actions, import [the OpenAPI schema](https://tianyixia55.github.io/tft-copilot/openapi.json) with no authentication. The five read-only GET operations return versioned tables. They accept no personal inputs. Python calculations and state updates run in your own environment. No user state is hosted here. Never send private data to a public repository. Use static information during play and personalized coaching during replay.

For a Dot proxy maintained from this checkout, see [first useful answer telemetry and the fast path](LATENCY.md). This is an optional private local adapter; the public kit does not collect telemetry.

## Requirements and current scope

Read the [original specification](PROJECT_SPEC.md) for the product goals, 17 historical scenarios, evaluation plan and definition of done. It preserves the original wording. Apply these updates when assessing the implementation.

- **Visibility**. The owner chose a public personal repository after writing sections 3 and 15. Keep credentials, personal chat histories and live game states private.
- **Coaching**. Follow [AGENTS.md](AGENTS.md) for live reference and post-game coaching. The original real-time examples describe the initial product goal.
- **Evidence**. Verify the sample expectations against the relevant patch. The historical session did not specify an exact patch. The [runnable replay](evals/session.json) uses rewritten prompts and a 19.2 reference. A passing route check alone cannot establish answer quality. See the [rubric](evals/RUBRIC.md).
- **Integration**. The ChatGPT project uses a snapshot of the engine and data. Git pushes do not update those files automatically. Voice interaction and end-to-end latency still need measurement.

## Continue development

Use Python 3.10+ and Git. No additional dependencies. The source of truth is main. Read [AGENTS.md](AGENTS.md) and [PROJECT_SPEC.md](PROJECT_SPEC.md), then run the checks.

```sh
git clone https://github.com/tianyixia55/tft-copilot.git
cd tft-copilot
python3 check.py
```

The check runs offline and requires no account. It validates the checked-in distribution, then runs the replay and prints current latency measurements. The replay uses 17 rewritten questions. The original private transcript is excluded. Tests check tool selection, state changes, calculations and structured actions. They do not certify the quality of a model's free-form answers. See [evaluation criteria](evals/RUBRIC.md) and [baseline](evals/baseline.json).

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
