import unittest
from copilot import *


class Engine(unittest.TestCase):
    def test_unlock(self):
        self.assertTrue(
            unlock("Ashe", dict(board=["Zoe"], holders={"Zoe": ["a", "b"]}))["eligible"]
        )
        self.assertFalse(
            unlock(
                "Ashe",
                dict(board=["Zoe", "Taric"], holders={"Zoe": ["a"], "Taric": ["b"]}),
            )["eligible"]
        )
        self.assertIsNone(unlock("Kobuko", dict(board=["Ziggs"]))["eligible"])
        self.assertTrue(
            unlock(
                "Kobuko",
                dict(board=["Ziggs"], stars={"Ziggs": 2}, holders={"Ziggs": ["Bow"]}),
            )["eligible"]
        )
        for casts in (9, 10):
            self.assertEqual(
                unlock("Lulu", dict(active_casts=casts))["eligible"], casts == 10
            )

    def test_unique(self):
        b = ["Annie", "Ashe", "Taric", "Taric", "Syndra"]
        for level, board, ok in [
            (7, b, False),
            (6, b + ["Zoe"], False),
            (7, b + ["Zoe"], True),
        ]:
            self.assertEqual(
                unlock("Zac", dict(level=level, board=board))["eligible"], ok
            )
        self.assertEqual(traits(b)["Juggernaut"]["tier"], 2)
        self.assertEqual(traits(["Ziggs", "Kobuko"])["Hyperpop"]["tier"], 2)
        self.assertEqual(traits(PLAN["boards"]["9"])["Beach Pop"]["tier"], 5)
        self.assertEqual(
            traits(PLAN["boards"]["8"], {"Lulu": ["Beach Pop"]})["Beach Pop"]["tier"], 5
        )

    def test_pairs(self):
        self.assertEqual(len(DB["recipes"]), 55)
        self.assertEqual(
            builds(["Tear", "Vest"]), [dict(items=["Protector's Vow"], left=[])]
        )
        self.assertEqual(
            {tuple(x["items"]) for x in builds(["Tear", "Sword", "Vest"])},
            {("Spear of Shojin",), ("Protector's Vow",), ("Edge of Night",)},
        )
        self.assertEqual(
            {tuple(x["items"]) for x in builds(["Bow", "Tear", "Tear", "Gloves"])},
            {
                ("Last Whisper",),
                ("Blue Buff",),
                ("Void Staff",),
                ("Hand Of Justice",),
                ("Last Whisper", "Blue Buff"),
                ("Void Staff", "Hand Of Justice"),
            },
        )

    def test_money(self):
        self.assertEqual(
            economy(7, 51, 52),
            dict(buy_xp=12, interest=5, affordable=True, gold_after=40),
        )
        self.assertEqual(economy(6, 0, 19)["interest"], 1)
        self.assertEqual(ask(dict(scope=SCOPE, op="copies", owned=7))["data"], 2)
        self.assertTrue(all(sum(row) == 100 for row in DB["odds"].values()))
        self.assertEqual(DB["pool"]["4"], 10)

    def test_hype(self):
        self.assertEqual(rewards(14)["next"], (15, "tiny duplicator"))
        self.assertEqual(rewards(15)["next"][0], 50)
        self.assertIsNone(rewards(3750)["next"])

    def test_state(self):
        s = update({}, dict(inferred={"hp": 20}, gold=42))
        self.assertNotIn("hp", s)
        self.assertEqual(update(s, {"hp": 40})["inferred"], {})
        self.assertEqual(update(s, {"reset": True}), {"inferred": {}})
        self.assertEqual(
            normalize("爱奇艺录录七个丝狂帝约瑞科"), "艾希露露吉格斯狂D约里克"
        )

    def test_routes(self):
        for scope in [None, *[dict(SCOPE, **{k: "different"}) for k in SCOPE]]:
            self.assertEqual(ask(dict(op="rules", scope=scope))["route"], "verify")
        self.assertEqual(
            ask(dict(scope=SCOPE, op="unlock", unit="Unknown"))["route"], "verify"
        )
        self.assertEqual(
            ask(dict(scope=SCOPE, op="review", state={"comp": "主宰艾希"}))["route"],
            "guide",
        )
        self.assertEqual(
            ask(dict(scope=SCOPE, op="review", state={"comp": "other"}, replay=True))[
                "route"
            ],
            "verify",
        )

    def test_variants(self):
        for extra, expected in [
            ({"gold": 18}, "save"),
            ({"hp": 15}, "stabilize"),
            ({"locks": {"Lulu": True}}, "unlock"),
            ({"contested": ["Ashe"], "copies": {"Ashe": 3}}, "pivot"),
            ({"contested": ["Ashe"], "copies": {"Ashe": 8}}, "roll"),
        ]:
            self.assertEqual(review(dict(level=6, **extra))[0], expected)
