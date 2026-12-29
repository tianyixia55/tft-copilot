from unittest import TestCase
import json
from pathlib import Path
from copilot import DB, SCOPE, ask, unlock
from maintain import changes, validate


class Regression(TestCase):
    def test_factual_gates(self):
        rules = DB["rules"]
        for phrase in ["94", "32", "最右"]:
            self.assertIn(phrase, rules["locks"])
        for unit, phrases in {
            "Ashe": ["同一名", "两件", "无需开三人"],
            "Kobuko": ["二星吉格斯", "一件"],
            "Lulu": ["激活期间", "十次"],
            "Zac": ["七级", "五名不同", "只算一次"],
        }.items():
            for phrase in phrases:
                self.assertIn(phrase, unlock(unit, {})["rule"])
        self.assertEqual([DB["odds"][k][3] for k in ("7", "8")], [10, 30])
        self.assertEqual(DB["cost"]["Kobuko"], 1)
        self.assertIn("自动", rules["hype"])

    def test_snapshot(self):
        validate(DB)
        self.assertEqual(
            list(changes(DB, dict(DB, verified="x"))),
            [["/verified", DB["verified"], "x"]],
        )
        with self.assertRaises(ValueError):
            validate(dict(DB, recipes={}))

    def test_unknown_scope(self):
        for q in [
            {"op": "question", "text": "帮忙查询扎克的解锁规则", "refresh": True},
            {"op": "question", "text": "下个赛季的卡？"},
            {"op": "traits", "state": {"board": ["unknown"]}},
        ]:
            self.assertEqual(ask(dict(q, scope=SCOPE))["route"], "verify")

    def test_heldout(self):
        for row in json.loads(
            (Path(__file__).parents[1] / "evals/heldout.json").read_text()
        ):
            result = ask(
                dict(
                    scope=SCOPE,
                    op="question",
                    state=row["state"],
                    text=row["question"],
                    replay=True,
                )
            )
            self.assertEqual(result["data"]["review"]["action"], row["action"])
