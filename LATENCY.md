# Dot proxy: first useful answer latency

`evaluate.py` measures offline engine execution. It does **not** measure waiting on Dot. `proxy.py` (POSIX, standard library) is a private operator adapter: a journal, reporting command and optional single-process fast engine path. It does not send chat messages, install a daemon or instrument other clients automatically.

## Operator contract: every TFT inquiry, no sampling

1. Save the opaque incoming message ID and its actual server receive/delivery timestamp. Choose a fixed `category` and `path`. Do not store prompts, transcripts, player state, URLs, tokens, names, or raw error messages. The scope of coverage is the gateway that follows this contract. Never count progress acknowledgments as useful answers.
2. If storage is available, `begin` on receipt (or use `fast`, which does this for you). For an already verified fact in exactly the same version/mode/region, use the verified session result and mark `cache`. If inputs changed, use `fast`: send one or several typed JSON lines through one process. It runs real `copilot.ask`, preserves `verify`/guide routes and does not fetch or launch an LLM. Do not guess missing scope or board state. Use the worker for actual strategy synthesis; use targeted retrieval only for a missing or conflicting fact. Keep existing competition limits. Do not start a new worker or load the entire repo just to repeat a verified fact.
3. Mark `ready` only if you observed when the first substantive reply was ready; after its first successful send `finish` using the message service's first substantive `sent_at`/accept time. Use the same incoming ID, not the outbound ID as a new request. Include the outbound ID only with `--message-id` (hashed). Unknown stages stay absent. A clarifying or negative answer counts only when it is itself useful, not a holding reply. A multipart answer ends this metric at its **first useful part**, not final completion. No device display, user's reading, speech-to-text or first audible audio is inferred.
4. For a failed run/timeout/cancellation, `finish --outcome failed|cancelled --at <observed time>`. If killed after `begin`, the report shows the unanswered inquiry as pending, and slow once it crosses the budget. If it recovers and gets a useful answer, the first successful send wins. Failures with no subsequent answer stay separate from successful latency percentiles.
5. **Don't delay the answer for telemetry.** If the executor is cold/unavailable, send first. Put the ID, source and receipt timestamps, route/category/outcome into a private durable outbox (or use authoritative conversation records). When available, use `record` below after send to ingest the observed timestamps in one process. Ingest failed requests as well. Retry after transient storage failure; logical stats deduplicate by request ID and stage attempt. Reconcile inbound IDs against the gateway/room history for misses; unactioned/missing timestamps should be flagged, not invented. Without access to that gateway/history, a process cannot know about calls it never saw. `record` is a sink for the outbox, **not** an installed message-platform hook.

```sh
# Optional; use a durable private directory outside Git, not a public synced folder.
export TFT_COPILOT_TELEMETRY_DIR="$HOME/.local/state/tft-copilot"
export TFT_COPILOT_SLOW_MS=5000   # inclusive; override per request with --sla-ms
python3 -B proxy.py begin --id "$IN" --received-at "$RECEIVED" --path agent --category strategy
# Or: scoped deterministic fast path (begins the inquiry automatically).
python3 -B proxy.py fast --id "$IN" --received-at "$RECEIVED" --category fact < scoped-ops.jsonl
python3 -B proxy.py ready --id "$IN" --at "$READY"  # optional
python3 -B proxy.py finish --id "$IN" --outcome sent --at "$FIRST_USEFUL_SENT" --message-id "$OUT"
# Or in ONE call after send; works for cache, worker and offline-imported receipts:
python3 -B proxy.py record --id "$IN" --received-at "$RECEIVED" --category unlock_plan --path agent+source \
  --outcome sent --at "$FIRST_USEFUL_SENT" --message-id "$OUT"
python3 -B proxy.py report
```

Use full ISO-8601 timestamps **with offset**. Completed latency is wall-clock receive → service send/accept, so use synchronized service timestamps and honor source precision. Local spans use monotonic clocks. `fast` measures engine-adapter work from immediately after writing begin through engine import, stdin parse, `ask`, and stdout flush (not worker startup, chat/model/voice or asynchronous sending). `fast` returns engine results, not a user-visible sent receipt. For separately measured work:

```sh
python3 -B proxy.py span --id "$IN" --stage retrieval --token search1 --status ok --ms "$MEASURED_MS"
```

Use a stable opaque attempt token on retry; distinct operations use distinct tokens. Optional stages: routing, worker, retrieval, model, engine, engine_process, send. Time the actual stage using a monotonic timer around that call. A stage may include or overlap another stage: **never subtract or add them to claim a measured model duration**. Read `--help` for structured categories; choose `other` for unmatched topics. `fast` automatically records failure if execution raises; `verify` is a legitimate routing result, not an engine crash. Never count a failed send as sent.

## Diagnosis

`report` lists **every** known slow inquiry with its category, route, timestamps, ready latency (if available) and measured stages; includes failed, cancelled and still-pending inquiries. Also shows coverage counts, orphan IDs, successful P50/P95 (nearest rank), measured-stage distributions and per-route distributions. Always give `n`; with just a few inquiries P95 may simply be the maximum. Event-level retries can be present in the append-only file; inquiry/attempt statistics deduplicate them. Start/finish timestamps that disagree are not treated as successful durations. An invalid JSONL/corrupt file gives an error instead of quietly losing history. Directory permissions must be private; the journal itself is 0600. Back up privately if needed.

For investigation, compare like categories/scopes and separate cache, engine, agent, and agent+source. Verify improvements against **new real** received→useful reply samples. `python3 -B bench_proxy.py` compares warmed engine, cold engine CLI and cold instrumented fast CLI for a historical scoped rule: disposable samples only, not end-to-end response time. No synthetic or benchmark samples in the real journal. Default SLA is a diagnostic threshold, not a service guarantee.


## 2026-12-31: deterministically reject conflicting equipment advice

Correctness regression, not a general latency optimization. Five alternating cold
CLI pairs on the same actual conflicting Viego guide (private fixture; the
synthetic failure is covered by `test_old_conflicting_equipment_panel`):

| Same input | Accepted main `454f7ed` | New renderer |
|---|---:|---:|
| Median CLI wall time | 2,137.68 ms | 380.91 ms |
| Max of five samples | 2,650.42 ms | 415.36 ms |
| Incorrect output produced | 5/5 | 0/5 |

82.18% reduction in work spent on invalid requests; new validation rejects
before PNG generation. Five old/new paired milliseconds: 2650.42/372.43,
2531.78/411.30, 2137.68/415.36, 1809.93/343.89, 1465.92/380.91.
A separate intermediate-layout comparison measured corrected valid output
1,863.74 ms vs 1,589.15 ms for the old invalid output. The format and content
changed; this is not evidence of faster valid renders or chat responses.
101 tests passed; 17 independent plus 17 stateful replay inquiries passed with
zero network requests; each of five revised guide artifacts reproduced
byte-identically in three renders. No private fixtures or images are published.
