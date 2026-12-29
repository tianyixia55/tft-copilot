# Release checks

Run the tests before evaluating. All unit checks, all 17 independent tool routes and all 17 sequential state checks must pass. Zero unnecessary online calls on covered questions. All seven strategy action categories and the three separate synthetic cases must pass. Unknown scope or unsupported data requires verification. These gates apply even when latency improves.

The session contains rewritten regression questions and structured fixtures. The references are newly written review targets. Do not pass references, expected tools or actions to the answering agent. The chronological replay injects the structured updates, so it tests merging separately from language understanding. The synthetic holdout is outside the development replay and is small, not a blind external validation.

For an independent chat trial, give the agent only the scope, state and question. For replay, give each delta and question once, including spoken aliases. Use the same prompt sequence with and without the chat kit. Save anonymized ratings, never personal audio. Check each response against the reference and cited evidence.

Score each dimension 0 or 1 for action, factual reason, material tradeoff, uncertainty, correct patch, comp relevance and brevity (normally one to three sentences). Accept an equivalent line if justified. Require at least 6/7 per strategic response. Any wrong unlock, illegal recipe, invented star level, lost confirmed update or repeated request for known facts fails the run. Human grading of conversational responses is pending.

Baseline JSON compares a fresh JSON read per question with a resident snapshot over 100 passes. It times JSON decoding, routing, local calculation and response encoding using the monotonic clock. It excludes process launch, transport, model time and voice. Sample p50 and p95 are nearest ranks in microseconds. A warm p95 under 1 ms per category on the baseline machine is a regression target, not a cross-device promise. No ChatGPT control run, model tokens, price, time to first useful response or full voice latency were available.
