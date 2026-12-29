"""Build a reproducible ChatGPT kit and read-only reference endpoints."""

import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from copilot import DB
from maintain import validate, export

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs"
BASE = "https://tianyixia55.github.io/tft-copilot"


def build(out=OUT):
    validate(DB)
    out.mkdir(exist_ok=True, parents=True)
    (out / ".nojekyll").touch()
    sections = {
        "unlocks": ["unlocks", "rules", "cost"],
        "items": ["recipes"],
        "traits": ["members", "traits", "rewards"],
        "economy": ["xp", "pool", "odds"],
        "strategy": ["strategy"],
    }
    paths = {}
    for section, keys in sections.items():
        payload = {k: DB[k] for k in ["scope", "verified", "sources", *keys]}
        (out / f"{section}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        )
        paths[f"/{section}.json"] = {
            "get": {
                "operationId": "get" + section.title(),
                "summary": "S19 19.2 standard TFT only. Read " + ", ".join(keys),
                "x-openai-isConsequential": False,
                "responses": {
                    "200": {
                        "description": "Versioned public reference",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        k: {
                                            "type": "string"
                                            if k == "verified"
                                            else "object"
                                        }
                                        for k in payload
                                    },
                                }
                            }
                        },
                    }
                },
            }
        }
    schema = {
        "openapi": "3.1.0",
        "info": {"title": "TFT Copilot reference", "version": "19.2.0"},
        "servers": [{"url": BASE}],
        "paths": paths,
    }
    (out / "openapi.json").write_text(json.dumps(schema, indent=2) + "\n")
    with ZipFile(out / "tft-copilot.zip", "w") as z:
        for name in [
            "AGENTS.md",
            "copilot.py",
            "knowledge.json",
            "CHATGPT.md",
            "PROJECT_INSTRUCTIONS.md",
        ]:
            z.writestr(
                ZipInfo(name), (ROOT / name).read_bytes(), compress_type=ZIP_DEFLATED
            )


if __name__ == "__main__":
    export()
    build()
