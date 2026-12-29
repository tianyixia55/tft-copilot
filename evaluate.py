"""Measure actual offline tool calls. No model or network in this benchmark."""

from collections import defaultdict
import json
import math
from pathlib import Path
from time import perf_counter_ns
import copilot as c

ROOT = Path(__file__).parent
cases = json.loads((ROOT / "evals/session.json").read_text())
expected = {
    8: "carry",
    9: "tank",
    11: "tank",
    12: "roll",
    13: "level",
    14: "level",
    17: "cap",
}


def check(row, state):
    result = c.ask(
        dict(
            scope=c.SCOPE, state=state, op="question", text=row["question"], replay=True
        )
    )
    data = result["data"]
    assert set(data) == set(row["tools"]), (row["id"], data.keys())
    assert result["route"] == ("strategy" if row["id"] in expected else "local")
    if row["id"] in expected:
        advice = data.get("items", data.get("review"))
        assert advice["action"] == expected[row["id"]]
        assert len(advice["data"]) <= 110
    return len(data)


def run():
    assert len(cases) == 17
    state = {}
    calls = 0
    for row in cases:
        check(row, row["state"])
        state = c.update(state, row["delta"])
        assert state == dict(row["state"], inferred={}), row["id"]
        calls += check(row, state)
    assert state["stars"]["Zac"] is None
    assert c.update(state, {"reset": True}) == {"inferred": {}}
    samples = defaultdict(list)
    for mode in ["reload", "cached"]:
        for _ in range(100):
            for row in cases:
                req = json.dumps(
                    dict(
                        scope=c.SCOPE,
                        state=row["state"],
                        op="question",
                        text=row["question"],
                        replay=True,
                    )
                )
                start = perf_counter_ns()
                if mode == "reload":
                    c.DB = json.loads((ROOT / "knowledge.json").read_text())
                    c.PLAN = c.DB["strategy"]
                result = c.ask(json.loads(req))
                json.dumps(result, ensure_ascii=False)
                elapsed = perf_counter_ns() - start
                samples[
                    mode + "_" + row["tools"][0]
                    if row["id"] in expected
                    else mode + "_facts"
                ].append(elapsed)
    stats = {
        key: dict(
            n=len(v),
            p50_us=sorted(v)[math.ceil(0.5 * len(v)) - 1] / 1000,
            p95_us=sorted(v)[math.ceil(0.95 * len(v)) - 1] / 1000,
        )
        for key, v in samples.items()
    }
    print(
        json.dumps(
            dict(
                independent=len(cases),
                replay=len(cases),
                strategy_actions=len(expected),
                local_hits=len(cases),
                outer_calls=len(cases),
                internal_lookups=calls,
                network_requests=0,
                latency=stats,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O for assertions")
    run()
