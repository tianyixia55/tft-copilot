"""Check a manually reviewed candidate, show changes, export a text-only chat kit."""

from datetime import datetime, timezone
from itertools import combinations_with_replacement
import json
from pathlib import Path
import sys
from copilot import DB, ALIASES

root = Path(__file__).parent


def validate(d):
    if not DB.keys() <= d.keys() or d["scope"].keys() != DB["scope"].keys():
        raise ValueError("Incomplete snapshot")
    if any(not v for v in d["scope"].values()):
        raise ValueError("Missing scope")
    stamp = datetime.fromisoformat(d["verified"].replace("Z", "+00:00"))
    if stamp > datetime.now(timezone.utc):
        raise ValueError("Future verification time")
    if not DB["sources"].keys() <= d["sources"].keys() or not all(
        x.startswith("https://") for x in d["sources"].values()
    ):
        raise ValueError("Source URLs required")
    parts = sorted("Sword Vest Pan Belt Rod Cloak Bow Gloves Spatula Tear".split())
    pairs = {a + "+" + b for a, b in combinations_with_replacement(parts, 2)}
    if set(d["recipes"]) != pairs or not all(d["recipes"].values()):
        raise ValueError("Incomplete recipe matrix")
    for level, board in d["strategy"]["boards"].items():
        if len(set(board)) != int(level) or set(board) - d["cost"].keys():
            raise ValueError("Check board " + level)
    for odds in d["odds"].values():
        if sum(odds) != 100 or len(odds) != 5:
            raise ValueError("Invalid odds")


def changes(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for key in sorted(a.keys() | b.keys()):
            yield from changes(a.get(key), b.get(key), path + "/" + key)
    elif a != b:
        yield [path, a, b]


def export():
    protocol = (
        (root / "AGENTS.md").read_text().split("<!-- coaching-protocol -->", 1)[1]
    )
    instructions = (
        "# TFT Copilot\n\n" + protocol.split("## Python tools", 1)[0].lstrip()
    )
    data = json.dumps(dict(DB, voice=ALIASES), ensure_ascii=False, indent=1)
    (root / "CHATGPT.md").write_text(
        instructions + "\n## Offline reference\n\n```json\n" + data + "\n```\n"
    )


if __name__ == "__main__":
    validate(DB)
    if len(sys.argv) > 1:
        candidate = json.loads(Path(sys.argv[1]).read_text())
        validate(candidate)
        print(json.dumps(list(changes(DB, candidate)), ensure_ascii=False, indent=2))
        if DB["scope"] != candidate["scope"]:
            print(
                "New scope. Recheck every unchanged rule, strategy and test before release."
            )
    else:
        export()
