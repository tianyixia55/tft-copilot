import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import TestCase
from zipfile import ZipFile

from copilot import DB
from publish import build, OUT


class Distribution(TestCase):
    def test_clean_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build(root)
            for name in root.glob("*.json"):
                self.assertEqual(name.read_bytes(), (OUT / name.name).read_bytes())
            with (
                ZipFile(root / "tft-copilot.zip") as fresh,
                ZipFile(OUT / "tft-copilot.zip") as z,
            ):
                self.assertEqual(z.namelist(), fresh.namelist())
                for key in z.namelist():
                    self.assertEqual(z.read(key), fresh.read(key))
                z.extractall(root)
            check = """import copilot as c
r=c.ask({"op":"builds","scope":c.SCOPE,"state":{"parts":["Bow","Gloves","Tear","Tear"]}})
assert {tuple(x['items']) for x in r['data'] if not x['left']}=={('Last Whisper','Blue Buff'),('Void Staff','Hand Of Justice')}
"""
            subprocess.run(
                [sys.executable, "-E", "-s", "-c", check], cwd=root, check=True
            )
            for path in json.loads((root / "openapi.json").read_text())["paths"]:
                self.assertEqual(
                    json.loads((root / path[1:]).read_text())["scope"], DB["scope"]
                )
