"""Offline acceptance checks for a fresh checkout. Never regenerate tracked files here."""

import re
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent


def check():
    spec = (root / "PROJECT_SPEC.md").read_text(encoding="utf-8")
    for pattern, count in [(r"^## (\d+)\.", 15), (r"^### Sample (\d+)", 17)]:
        if [int(n) for n in re.findall(pattern, spec, re.M)] != list(
            range(1, count + 1)
        ):
            raise SystemExit(f"Check completeness of PROJECT_SPEC.md ({pattern})")
    for file in ["README.md", "AGENTS.md"]:
        for path in re.findall(
            r"\]\(([^)#]+)", (root / file).read_text(encoding="utf-8")
        ):
            if "://" not in path and not (root / path).is_file():
                raise SystemExit(f"Missing {file} target {path}")
    for args in [["-m", "unittest", "discover", "-s", "tests", "-v"], ["evaluate.py"]]:
        subprocess.run([sys.executable, *args], cwd=root, check=True)


if __name__ == "__main__":
    check()
