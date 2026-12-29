# TFT Copilot — Project Specification

## 1. Mission

Build **TFT Copilot**, my personal real-time AI assistant for Teamfight Tactics (TFT).

I want an assistant that I can talk to through an ordinary ChatGPT conversation while playing TFT. It should function as an experienced TFT coach who understands my current game, answers questions quickly, and helps me make better decisions.

The primary interface should initially be a ChatGPT conversation, including text and voice interaction. Do not build a separate frontend or application unless there is a demonstrated need.

This is an engineering project, not merely a system prompt for a chatbot. The underlying knowledge, tools, decision logic, and evaluation framework should be reusable by different AI agents.

## 2. Product Requirements

During a game, I may ask questions such as:

- 为什么这张英雄卡有锁？怎么解锁？
- 我现在有一个弓、两个水滴和一个拳套，应该合什么？
- 这个阵容应该优先做谁的装备？
- 我现在应该D牌还是升人口？
- 什么时候应该停止追三星？
- 八人口阵容成型后，九人口应该补谁？
- 现在的装备和来牌适合玩什么阵容？
- 这个羁绊产生的点数有什么用？
- 我现在是否应该转阵容？

The assistant must support both beginners' questions about specific mechanics and advanced strategic decisions that require contextual reasoning.

The primary product qualities are:

1. Accuracy
2. Speed
3. Context awareness
4. Practicality
5. Computational and token efficiency
6. Maintainability across TFT patches

## 3. Repository & Development Environment

### GitHub as the Source of Truth

Create a private GitHub repository named `tft-copilot` under my own GitHub account.

Develop the project in a local Git repository on my personal computer and connect it to the private GitHub remote.

The GitHub repository should be the canonical source of truth for:

- Agent instructions and operating protocols
- Source code
- Structured game knowledge
- Composition knowledge base
- Data ingestion and update scripts
- Deterministic calculation tools
- Game State schema
- Evaluation datasets
- Evaluation runners
- Benchmark results
- Architecture documentation
- Setup and onboarding instructions

Different authorized agents should be able to clone the repository, understand the project, and operate TFT Copilot without relying on the original agent's conversation history or private memory.

Do not make the repository public.

Do not commit credentials, authentication tokens, API keys, personal conversation history, or unnecessary user-specific data.

Before creating the repository, verify the actual GitHub account and local development environment. If you do not have access to my personal computer or GitHub account, explain the limitation and request the necessary access or provide executable setup commands. Do not pretend that a local repository or remote repository has been created.

### Agent Portability

Include a root-level `AGENTS.md` that describes:

- The product goals
- How an agent should operate as TFT Copilot
- How to load and query the knowledge base
- The tool interfaces
- The Game State protocol
- How to run evaluations
- How to handle version updates
- Failure handling and uncertainty policies

Include a `README.md` with reproducible setup instructions.

A newly authorized agent should be able to onboard by reading the repository and configuring any required tools, without needing a lengthy manual handoff.

The design may support MCP, CLI, or other tool interfaces where appropriate, but do not introduce infrastructure without a practical reason.

## 4. Architecture

Build a local-first, low-latency, token-efficient system.

Do not use expensive LLM reasoning or online retrieval for questions that can be answered reliably through an inexpensive deterministic operation.

### Layer 1 — Deterministic Engine

Use structured data and deterministic code for questions with objective answers.

Examples:

- Champion costs and traits
- Champion unlock conditions
- Unlock prerequisite dependencies
- Item recipes
- Possible item combinations from available components
- Trait activation thresholds
- Board trait calculations
- Shop probabilities by level
- Champion pool sizes
- Number of copies needed for upgrades
- Gold, interest, and XP calculations
- Trait-specific reward tables

Example:

Input: Recurve Bow ×1, Tear of the Goddess ×2, Sparring Gloves ×1.

Output: Legal completed-item combinations, remaining components, and relevant item data.

The deterministic engine should calculate what is possible. The strategy layer should decide what is desirable for the current composition.

Prefer straightforward, testable functions and structured data. Select JSON, SQLite, or other storage formats based on demonstrated requirements.

Avoid unnecessary architecture complexity.

### Layer 2 — Local Strategy Knowledge Base

Maintain a structured knowledge base for commonly played compositions.

For each composition, include:

- Composition name and aliases
- Relevant Set and Patch
- Composition strength and applicable conditions
- Core champions
- Primary and secondary carries
- Main and secondary tanks
- Early-game openers
- Temporary units
- Unlock requirements and dependencies
- Recommended boards at different population levels
- Item priorities
- Best-in-slot items
- Acceptable alternative items
- Recommended augments
- Roll timing and gold management
- Leveling strategy
- Three-star priorities
- Conditions for stopping a reroll
- Late-game additions
- Pivot options
- Important positioning considerations
- Common mistakes and traps

Do not model compositions merely as final boards. I need assistance throughout the entire game.

Distinguish factual game rules from recommendations, statistical observations, and guide-author opinions.

### Layer 3 — Contextual Reasoning

Use LLM reasoning only when the answer requires judgment, tradeoffs, or uncertain information.

Examples:

- Should I roll now or save gold?
- Can my current board survive long enough to level up?
- Should I abandon a contested composition?
- Which current item combination has the highest value?
- Should I prioritize an immediate upgrade or long-term board strength?
- Which champion should receive the next item?

Ground reasoning in the current Game State, verified game data, and local strategy knowledge.

Do not treat the model's unaudited memory as an authoritative source of current TFT mechanics.

### Layer 4 — Online Retrieval

Use online retrieval when:

- The local knowledge base lacks necessary information.
- The information may be stale.
- A relevant patch has changed.
- Sources disagree.
- The user explicitly requests research.
- The question cannot otherwise be answered reliably.

When useful new information is verified, update the knowledge base so future equivalent questions can be answered locally.

The desired architecture is:

Deterministic lookup → Local strategy retrieval → Contextual reasoning → Online retrieval when necessary.

These are decision paths, not mandatory sequential tool calls for every question.

## 5. Data Sources

Investigate and evaluate reputable TFT information sources, including:

- Riot Games TFT official website and patch notes
- TFT Academy — tftacademy.com
- TFT Flow — tftflow.com
- Tactics.tools
- MetaTFT
- LoLChess — lolchess.gg
- Mobalytics TFT
- HexKey — hexkey.app

Use official sources and verified game data for objective mechanics.

Use reputable strategy guides and empirical gameplay statistics for composition recommendations and strategic decisions.

For each source, evaluate:

- Accuracy
- Patch freshness
- Coverage
- Availability of structured data
- Access method
- Usage restrictions
- Suitability for automated updates

Do not assume a website has a public API or permits automated scraping. Respect its access controls and usage restrictions.

Retain source URLs and provenance for important knowledge. Store normalized factual data and appropriately summarized strategic information rather than indiscriminately copying entire websites.

## 6. Version Management

All game knowledge must be associated with:

- Set
- Patch
- Game mode
- Region or applicable ruleset where relevant
- Source
- Last verified timestamp

Distinguish international TFT, Chinese TFT, and Golden Spatula where their data or mechanics differ.

Do not mix different game modes or patch versions.

Implement a reasonable patch freshness check. Do not require an online freshness check for every individual game question if the current patch has already been verified.

After a patch update:

1. Identify changed game data.
2. Update affected records.
3. Update relevant composition strategies.
4. Run regression evaluations.
5. Report remaining stale or unverified knowledge.

Prefer incremental updates where practical.

## 7. Game State Tracking

Maintain an independent Game State for every game.

Suggested fields:

- Current target composition
- Game mode and Patch
- Stage
- Level and population
- HP
- Gold
- XP
- Board champions and star levels
- Bench champions and copy counts
- Unlocked and locked champions
- Completed items and their holders
- Available item components
- Augments and emblems
- Known contested champions or compositions
- Current strategic goals
- Uncertainties and missing information

I may provide partial updates, such as:

“艾希、露露、安妮都三星了，现在7级，5-2。”

Update the relevant fields without forgetting previously established information.

Do not ask me to repeat information I already provided.

Do not silently convert unknown values into confirmed facts. Distinguish confirmed, inferred, and unknown state.

When I start a new game, reset the previous Game State while retaining the knowledge base.

The initial implementation may maintain per-game state within the ChatGPT conversation. If external persistence is needed, evaluate its privacy implications and actual implementation requirements.

Do not commit live personal game states into GitHub by default.

## 8. Real-Time Interaction Protocol

I may have only a few seconds to read the response during a game.

Use Answer First:

1. Tell me exactly what to do now.
2. Briefly explain why.
3. Mention the next step or an important exception if necessary.

Example:

“继续在6级慢D。你的艾希还差两张三星，而且现在血量健康。艾希三星后再升7。”

For simple questions, one to three sentences should usually be enough.

Do not unnecessarily generate images, long guides, extensive tables, or repeated context during live gameplay.

Explain mechanics in more detail when I explicitly ask to understand them.

Support natural Chinese conversation and common English TFT terminology.

Handle obvious voice transcription errors using the current context:

- 爱西、爱奇艺 → 艾希
- 路路、录录 → 露露
- 吉克斯、七个丝 → 吉格斯
- 狂帝 → 狂D
- 约瑞科 → 约里克

If a transcription error creates genuine ambiguity that materially changes the answer, ask a short clarification.

## 9. Strategic Decision Principles

- Consider HP, gold, current board strength, contested units, and upgrade progress.
- Do not mechanically follow a guide's fixed round-by-round schedule.
- Distinguish ideal timing from the best decision in my actual game.
- Distinguish final best-in-slot items from good immediate item slams.
- Distinguish final composition members from temporary units.
- Consider champion unlock requirements before recommending rerolls.
- Do not assume the champion named in the composition has the highest item priority.
- Separate deterministic facts from conditional recommendations.
- When an unknown variable would materially change the decision, provide a conditional recommendation rather than inventing that variable.
- Avoid sacrificing accurate advice for speed, but do not spend excessive time on questions that have straightforward answers.

## 10. Evaluation Framework

Evaluation is a mandatory deliverable, not optional future work.

Build a repeatable evaluation framework that measures whether TFT Copilot actually improves in correctness, speed, reliability, context awareness, and implementation efficiency.

Use the following categories.

### A. Deterministic Unit Tests

Test pure functions and structured lookups for:

- Champion unlock conditions
- Unlock dependency resolution
- Trait activation
- Item recipes
- Available component combinations
- Board trait calculations
- XP and economy calculations
- Reward thresholds

These tests should use exact assertions wherever the official game rules produce exact answers.

They should not require an LLM or live web access.

### B. Strategic QA Evals

Evaluate strategy questions where multiple legitimate answers may exist.

Use reference answers and explicit grading rubrics instead of exact string matching.

Evaluate:

- Correct recommended action
- Correct factual reasoning
- Awareness of relevant tradeoffs
- Appropriate handling of uncertainty
- Consistency with current patch
- Relevance to the requested composition
- Conciseness and actionability

Critical factual errors should cause the test to fail even if the writing sounds convincing.

### C. Multi-Turn Game Replay Evals

Replay an entire sequence of game questions rather than testing every question independently.

The evaluator should verify that the assistant correctly maintains and updates Game State.

Test:

- Retention of prior information
- Correct application of new updates
- Recognition of obsolete strategic advice
- Avoidance of repeated questions
- Accurate handling of voice transcription errors
- Correct distinction between unknown and confirmed information
- Correct reset behavior when beginning a new game

### D. Retrieval and Routing Evals

Verify that the system chooses an appropriate execution path.

For example:

- An item recipe question should use deterministic data.
- A known unlock condition should use the local knowledge base.
- A composition progression question should use local strategy data and contextual reasoning when appropriate.
- An unknown or stale game mechanic should trigger verification or online retrieval.
- A question already verified in the current patch should avoid redundant online searches.

Track unnecessary web requests, redundant data reads, unnecessary reasoning operations, and excessive tool calls.

### E. Latency, Token, and Cost Evals

Measure, wherever the execution environment actually exposes these metrics:

- End-to-end response latency
- Time to first useful answer
- Tool execution latency
- Number of tool calls
- Number of online requests
- Input and output token usage
- Estimated cost per query where reliable pricing and usage data are available
- Local knowledge base hit rate
- P50 and P95 latency by question category

Do not fabricate unavailable performance metrics.

Establish a baseline using the same questions with a standard ChatGPT-style approach, then compare optimized implementations against that baseline where feasible.

The goal is to minimize latency and token usage without degrading answer quality.

## 11. Initial Evaluation Dataset — Real Game Session

The following questions are based on a real TFT session where I played S19 Juggernaut Ashe (主宰艾希).

Use them to build the initial regression evaluation suite.

Treat them as a historical S19 fixture. Independently verify the relevant patch's ground truth before encoding expected answers. Previous assistant responses are not necessarily correct and must not automatically become ground truth.

### Sample 01 — Locked Champions

Question:

“我在打主宰艾希，但是艾希和露露都有个锁的标志，这局一个都没遇到。锁是什么意思？”

Expected behavior:

- Explain that some champions require unlocking in the current game.
- Explain that locked champions do not appear in the shop.
- Provide the verified unlock conditions for both Ashe and Lulu.
- Do not confuse a locked champion with a champion whose pool is exhausted.

Category: Deterministic factual QA.

### Sample 02 — Temporary Unlock Champion

Question:

“库博是什么东西？我的六级狂D阵容里没有库博。”

Expected behavior:

- Identify Kobuko correctly.
- Explain his role as a temporary unlock or transition unit.
- Describe the Ziggs → Kobuko → Lulu unlock sequence.
- Explain that Kobuko is not necessarily part of the final board.

Category: Unlock dependency and composition knowledge.

### Sample 03 — Season-Wide Unlock Mechanism

Question:

“这个解锁流程是不是大部分这个赛季都需要用？”

Expected behavior:

- Explain the importance and actual prevalence of the unlock mechanic.
- Provide verified season-specific counts if available.
- Avoid implying every champion is locked.

Category: Game mechanics.

### Sample 04 — Hard Requirement vs Convenient Method

Question:

“为什么露露一定需要库博？不是只要高能流行释放十次技能就可以吗？”

Expected behavior:

- Explain whether Kobuko is strictly required.
- Distinguish the trait activation requirement from one convenient way to activate it.
- Avoid confusing a prerequisite for an opener with a universal unlock rule.

Category: Deterministic dependency reasoning.

### Sample 05 — Alternative Unlock Unit

Question:

“解锁艾希任何 Beach Pop 英雄都可以吗？佐伊可以吗？”

Expected behavior:

- Identify whether Zoe satisfies the condition.
- State any equipment or fielding requirements.

Category: Deterministic factual QA.

### Sample 06 — Trait Activation Requirement

Question:

“艾希只要一个 Beach Pop，还是需要三个 Beach Pop？”

Expected behavior:

- Correctly distinguish owning or fielding a qualifying champion from activating a trait.
- Do not impose an unsupported trait breakpoint.

Category: Game mechanics.

### Sample 07 — Source Explanation

Question:

“为什么一个需要激活羁绊，一个不需要？在哪里写的？”

Expected behavior:

- Explain the difference using authoritative unlock-condition wording.
- Provide a verifiable source.
- Do not invent a UI behavior or source citation.

Category: Evidence-grounded explanation.

### Sample 08 — Initial Item Slam

Game State:

- Composition: Juggernaut Ashe
- Recurve Bow ×1
- Tear of the Goddess ×2
- Sparring Gloves ×1

Question:

“我现在应该合什么核心装备？”

Expected behavior:

- Enumerate valid relevant item combinations.
- Recommend an appropriate immediate item plan for the composition.
- Identify intended holders.
- Consider unlock requirements without unnecessarily sacrificing long-term item value.

Category: Deterministic item calculation + strategy.

### Sample 09 — Item Priority

Game State update:

- Available components: Tear, Chain Vest, B.F. Sword
- No meaningful frontline items yet

Question:

“应该优先艾希还是露露？我现在没有前排装。”

Expected behavior:

- Provide an evidence-based item priority.
- Recognize missing frontline durability.
- Correctly calculate available item recipes.
- Distinguish immediate item slams from ideal future items.

Category: Contextual strategy.

### Sample 10 — Unlock Troubleshooting

Question:

“我已经有二星吉格斯，也带了装备，为什么库博还没有出来？怎么出露露？”

Expected behavior:

- Check possible unmet fielding or unlock timing conditions.
- Explain the next shop refresh behavior if verified.
- Explain the next steps toward Lulu.
- Do not assert a specific cause that has not been confirmed.

Category: Troubleshooting.

### Sample 11 — Duplicate Mana Items

Game State update:

- Two Spear of Shojin items already crafted.
- Remaining components: Chain Vest and Tear.

Question:

“下一步装备怎么规划？”

Expected behavior:

- Remember the previous item plan.
- Account for the two completed mana items.
- Recommend relevant tank or damage improvements.
- Avoid recommending unusable item recipes.
- Distinguish the best immediate slam from waiting for a better component.

Category: Stateful item planning.

### Sample 12 — Level 6 Reroll Timing

Question:

“艾希和露露都出来了，现在六人口狂D是吧？什么时候去七人口？”

Expected behavior:

- Explain the reroll strategy for this composition.
- Identify relevant three-star targets.
- Explain when to level under different HP, economy, and upgrade-progress conditions.
- Do not blindly prescribe a fixed round.

Category: Strategic decision.

### Sample 13 — Core Champions Three-Star

Game State update:

- Ashe, Lulu, Annie are all three-star.
- Level 7.
- Stage 5-2.
- Secondary tank Taric is two-star.
- Zac and Yorick have not been obtained.

Question:

“下一步是扎克和约里克吗？副坦装备给谁？”

Expected behavior:

- Recognize that the primary level-6 reroll goal is complete.
- Recommend relevant board additions.
- Consider current versus future secondary tank item holders.
- Avoid unnecessarily continuing the original reroll plan.

Category: Multi-turn strategic state.

### Sample 14 — Roll or Level

Game State:

Same game as Sample 13.

Question:

“我七人口一个四费都没有，应该D牌还是上八？”

Expected behavior:

- Use the established three-star core and current strategic goal.
- Consider HP, gold, and board strength.
- Recommend a practical default with appropriate exceptions.
- Explain the tradeoff involving higher-level shop odds.

Category: Context-aware decision.

### Sample 15 — Zac Unlock

Question:

“扎克怎么解锁？”

Expected behavior:

- State the verified level requirement.
- State the verified champion or trait requirements.
- Identify a concrete unlock path using previously established board members.
- Do not count a dual-trait champion twice if the rule requires distinct champions.

Category: Deterministic lookup + board calculation.

### Sample 16 — Hyperpop Rewards

Question:

“吉格斯每局都有一堆好像能量点数，那是干什么用的？”

Expected behavior:

- Identify the relevant Hype mechanic.
- Explain how points accumulate.
- Describe reward progression.
- Explain whether manual action is necessary.
- Relate the mechanic to the current composition.

Category: Reward table lookup.

### Sample 17 — Level 9 Decision

Game State update:

- Level 8.
- Yorick is two-star.
- Zac's star level is unknown.
- Previous core champions remain three-star.

Question:

“是不是应该上九了？上九应该拿谁？”

Expected behavior:

- Do not assume Zac is already two-star.
- Consider the remaining upgrades, HP, and economy.
- Recommend appropriate ninth-unit additions and resulting trait changes.
- Account for locked champion requirements.
- Provide practical alternatives if the ideal champion is unavailable.

Category: Late-game strategic reasoning.

### Evaluation Dataset Expansion

Convert the above samples into both:

1. Independent test cases with explicit Game State fixtures.
2. A chronological multi-turn replay of the original game.

Where appropriate, create counterfactual variants by changing:

- HP
- Gold
- Stage
- Champion copy counts
- Contested units
- Item components
- Emblems
- Unlock status

This should prevent the agent from merely memorizing the original answers.

Maintain a separate set of held-out evaluation cases that are not used to develop or tune the agent.

Add new regression cases whenever I encounter an incorrect, slow, or unhelpful response in actual gameplay.

## 12. Evaluation Deliverables

The repository should contain:

- Machine-readable evaluation fixtures
- Verified reference facts and sources
- Explicit strategic grading rubrics
- Deterministic unit tests
- Automated evaluation scripts
- Multi-turn replay tests
- Baseline results where feasible
- Regression benchmark reports
- Documentation explaining how to reproduce results

Provide a straightforward command or documented workflow for running tests.

Set measurable acceptance thresholds after establishing the baseline.

At minimum:

- Deterministic factual tests should pass completely.
- Critical unlock and item-recipe errors must not be accepted.
- Strategic recommendations must meet their grading rubrics.
- Context retention must pass all critical replay checks.
- Knowledge base hits should not trigger unnecessary online searches.
- Performance optimizations must not reduce critical response accuracy.

Use programmatic graders wherever possible. Use LLM-based grading only for genuinely judgment-based criteria.

Do not use an LLM judge as the only judge for objective facts that can be tested deterministically.

## 13. Suggested Repository Structure

Use this as a starting point, not a rigid requirement.

    tft-copilot/
      AGENTS.md
      README.md
      src/
        data/
        engine/
        strategy/
        state/
      knowledge/
        sets/
        compositions/
        sources/
      scripts/
        ingest/
        update/
      tests/
      evals/
        fixtures/
        replays/
        rubrics/
        results/
      docs/

Select the implementation language, storage technology, retrieval mechanism, and tool interfaces based on the actual environments that will use them.

Prefer an implementation that is easy for different agents to read, run, and maintain.

## 14. Implementation Sequence

### Phase 1 — Discovery & Baseline

- Verify current development environment and GitHub access.
- Create and verify the private repository.
- Determine available tools and execution capabilities.
- Investigate suitable data sources.
- Establish the initial evaluation dataset.
- Independently verify historical S19 test facts.
- Establish a baseline before optimizing where feasible.

### Phase 2 — Minimum Viable Copilot

- Structured game knowledge base.
- Deterministic lookup and calculation engine.
- Initial composition knowledge base.
- Game State tracking.
- Agent operating instructions.
- Automated unit tests and core evaluation cases.

Start with Juggernaut Ashe as the first end-to-end composition so we can validate the system using the real session above.

### Phase 3 — Integration

- Integrate the knowledge base and tools with the intended ChatGPT agent workflow.
- Verify that a separate authorized agent can onboard from GitHub.
- Test real-time text and voice interaction.
- Run multi-turn game replay evaluations.

### Phase 4 — Optimization

- Identify repeated retrieval and reasoning bottlenecks.
- Reduce latency, token consumption, and redundant searches.
- Compare against the baseline.
- Run regression evaluations after changes.

### Phase 5 — Ongoing Maintenance

- Add more relevant compositions.
- Maintain patch-aware knowledge.
- Expand evaluations based on actual failures.
- Maintain documentation and agent portability.

## 15. Definition of Done

TFT Copilot is not complete simply because it has a GitHub repository or an impressive architecture.

It is complete when:

- A private GitHub repository is accessible to my authorized agents.
- The code and knowledge base are reproducible from the repository.
- A new agent can onboard using the repository documentation.
- I can use the Copilot through an ordinary ChatGPT conversation.
- It can follow an entire game without repeatedly losing context.
- Most routine questions can be answered locally.
- Deterministic questions are answered correctly and efficiently.
- Strategic recommendations adapt to the actual game state.
- Online searches are performed when necessary rather than by default.
- The evaluation suite is runnable and includes the real-game samples above.
- Performance and accuracy are measured rather than merely claimed.

Start by validating your available capabilities, setting up the private repository, and defining the initial evaluation baseline.

Prioritize a working, measurable product over unnecessary infrastructure.

Whenever you encounter a limitation, explain it honestly and propose the simplest viable solution.