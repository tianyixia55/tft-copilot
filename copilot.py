"""Offline agent tools. Run as a JSON-lines process or import ask()."""

import json
import sys
import re
from itertools import combinations
from pathlib import Path

DB = json.loads(Path(__file__).with_name("knowledge.json").read_text(encoding="utf8"))
SCOPE = DB["scope"]
PLAN = DB["strategy"]
ALIASES = {
    "爱西": "艾希",
    "爱奇艺": "艾希",
    "路路": "露露",
    "录录": "露露",
    "吉克斯": "吉格斯",
    "七个丝": "吉格斯",
    "狂帝": "狂D",
    "约瑞科": "约里克",
}


def normalize(text):
    for heard, name in ALIASES.items():
        text = text.replace(heard, name)
    return text


def update(state, delta):
    """Maps merge by key. Lists replace. Explicit null clears a previous fact."""
    out = {} if delta.get("reset") else dict(state)
    for key, value in delta.items():
        if key == "reset":
            continue
        if key in ("stars", "locks", "bench", "holders", "copies", "inferred"):
            value = {**out.get(key, {}), **value}
        out[key] = value
    out["inferred"] = {
        k: v
        for k, v in out.get("inferred", {}).items()
        if out.get(k) is None and k not in delta
    }
    return out


def builds(parts):
    if len(parts) > 10:
        raise ValueError("Use at most ten loose components")
    for part in parts:
        DB["recipes"][part + "+" + part]
    results = {}

    def visit(left, made, minimum=""):
        for a, b in sorted(set(combinations(left, 2))):
            key = a + "+" + b
            if key < minimum:
                continue
            rest = left.copy()
            rest.remove(a)
            rest.remove(b)
            items = made + [DB["recipes"][key]]
            results[tuple(items)] = {"items": items, "left": rest}
            visit(rest, items, key)

    visit(sorted(parts), [])
    return list(results.values())


def traits(board, emblems=None):
    """Emblems map holder to granted traits. Only three tracked lines."""
    units = set(board)
    if units - DB["cost"].keys():
        raise KeyError("untracked unit")
    result = {}
    for name, levels in DB["traits"].items():
        counted = sorted(
            u
            for u in units
            if u in DB["members"][name] or name in (emblems or {}).get(u, [])
        )
        result[name] = dict(
            units=counted, tier=max([0] + [x for x in levels if x <= len(counted)])
        )
    return result


def unlock(unit, s):
    rule = DB["unlocks"][unit]
    # Eligibility is separate from an observed shop or a previously earned unlock.
    eligible = None
    if unit == "Lulu" and s.get("active_casts") is not None:
        eligible = s["active_casts"] >= 10
    if s.get("board") is not None:
        t = traits(s["board"], s.get("emblems"))
        if unit == "Zac" and s.get("level") is not None:
            unique = set(t["Beach Pop"]["units"]) | set(t["Juggernaut"]["units"])
            eligible = s["level"] >= 7 and len(unique) >= 5
            if s.get("emblems"):
                eligible = None  # emblem eligibility needs separate verification
        if unit in ("Ashe", "Kobuko"):
            candidates = (
                set(s["board"]) & set(DB["members"]["Beach Pop"])
                if unit == "Ashe"
                else set(s["board"]) & {"Ziggs"}
            )
            holders = s.get("holders", {})
            if (
                unit == "Kobuko"
                and candidates
                and s.get("stars", {}).get("Ziggs") is None
            ):
                candidates = None
            elif unit == "Kobuko" and (s.get("stars", {}).get("Ziggs") or 0) < 2:
                candidates = set()
            if candidates is not None:
                need = 2 if unit == "Ashe" else 1
                if any(len(holders.get(u) or []) >= need for u in candidates):
                    eligible = True
                elif all(holders.get(u) is not None for u in candidates):
                    eligible = False
    return dict(rule=rule, eligible=eligible, locked=s.get("locks", {}).get(unit))


def economy(level, xp, gold):
    needed = DB["xp"][str(level)]
    if not 0 <= xp < needed or gold < 0:
        raise ValueError("Check XP and gold")
    price = ((needed - xp + 3) // 4) * 4
    return dict(
        buy_xp=price,
        affordable=gold >= price,
        interest=min(5, gold // 10),
        gold_after=gold - price if gold >= price else None,
    )


def rewards(points):
    if points < 0:
        raise ValueError("Negative Hype")
    rows = sorted((int(k), v) for k, v in DB["rewards"].items())
    return dict(
        reached=[r for r in rows if r[0] <= points],
        next=next((r for r in rows if r[0] > points), None),
    )


def review(s):
    level = s.get("level")
    hp, gold = s.get("hp"), s.get("gold")
    danger = (hp is not None and hp <= 30) or s.get("strength") == "weak"
    targets = PLAN["targets"]
    missing = [u for u in targets if s.get("stars", {}).get(u) != 3]
    if any(s.get("locks", {}).get(u) for u in missing):
        return "unlock", "先看锁，没解锁的卡刷不到。"
    if level is None:
        return "conditional", "六级看核心进度，三星齐了就转向升级。"
    if level < 6:
        return "opener", "先用吉格斯和库博过渡，解锁后再换核心。"
    if level >= 8:
        if danger or s.get("stars", {}).get("Zac") == 1:
            return "stabilize", "先在八级补前排和关键二星，稳住再看九级。"
        return (
            "cap",
            "先确认扎克星级和经济。稳且有余钱再上九，塔莉垭已解锁可补五海滩，否则看佐伊或可用的格雷福斯。",
        )
    if danger:
        return "stabilize", "掉血快就小D补即时战力，稳住再存钱。"
    if any(
        u in (s.get("contested") or [])
        and (s.get("copies", {}).get(u) or 0) < 6
        and s.get("copies", {}).get(u) is not None
        for u in missing
    ):
        return "pivot", "同行多又差得远，别硬追，保留装备转强势打工卡。"
    if not missing:
        return (
            "level",
            "二星塔里克可先拿能拆的副坦装，扎克需七级凑五名不同海滩或主宰。停止追三星，稳就存钱上八找扎克和约里克，四费概率从七级10%升到八级30%。扛不住就先小D。",
        )
    if level == 6 and gold is not None and gold < 50:
        return "save", "稳得住先攒到五十，再慢D。"
    return (
        "roll",
        "六级稳就用五十以上的利息慢D艾希、露露和安妮，血少可提前花钱，核心齐就升级。"
        if level == 6
        else "看差几张，近就补，差得远就上八。",
    )


def item_review(s):
    options = builds(s["parts"])
    available = {row["items"][0] for row in options if len(row["items"]) == 1}
    mana = (s.get("completed") or []).count("Spear of Shojin")
    if "Protector's Vow" in available and (s.get("frontline") == "bare" or mana >= 2):
        tip = "安妮缺坦装可先合圣盾使的誓约，稳得住可留锁子甲等斗篷合石像鬼。"
        return (
            "tank",
            (
                "已有两把青龙刀，露露可补法强。"
                if mana >= 2
                else "前排先倒就先保安妮，能扛再考虑给露露青龙刀。"
            )
            + tip,
            options,
        )
    for holder in ("Ashe", "Annie", "Lulu"):
        for item in PLAN["items"][holder]:
            if item in available and not (
                holder == "Lulu" and mana >= 2 and item == "Spear of Shojin"
            ):
                if item == "Last Whisper" and "Blue Buff" in available:
                    return (
                        "carry",
                        "轻语给艾希，双泪可合蓝霸符或留给露露等青龙刀。艾希未解锁可先用海滩打工卡带两件装备。",
                        options,
                    )
                return (
                    "carry",
                    f"{item} 给 {holder}，未解锁可先用过渡卡，别为解锁浪费散件。",
                    options,
                )
    return "hold", "没有匹配的核心装，先看下轮散件。", options


def ask(q):
    op, s = q["op"], q.get("state", {})
    if op == "question":
        return question(q)
    if op == "normalize":
        return dict(route="local", data=normalize(q["text"]))
    if op == "update":
        return dict(route="local", data=update(s, q["delta"]))
    if q.get("scope") != SCOPE or s.get("scope", SCOPE) != SCOPE or q.get("refresh"):
        return dict(
            route="verify",
            reason="Confirm patch, set, mode and region",
            source=DB["sources"]["patch"],
        )
    try:
        if op in ("review", "items", "plan"):
            if s.get("comp") not in PLAN["aliases"]:
                raise KeyError("composition")
            if op == "plan" or not q.get("replay"):
                return dict(route="guide", data=PLAN)
            if op == "items":
                action, tip, options = item_review(s)
                return dict(route="strategy", action=action, data=tip, options=options)
            action, tip = review(s)
            return dict(route="strategy", action=action, data=tip)
        if op == "unlock":
            data = unlock(q["unit"], s)
        elif op == "builds":
            data = builds(s["parts"])
        elif op == "traits":
            data = traits(s["board"], s.get("emblems"))
        elif op == "economy":
            data = economy(s["level"], s["xp"], s["gold"])
        elif op == "copies":
            if q["owned"] < 0:
                raise ValueError("Negative copies")
            data = max(0, 9 - q["owned"])
        elif op == "hype":
            data = rewards(q["points"])
        elif op in ("pool", "odds", "cost", "sources"):
            data = DB[op][str(q["key"])]
        elif op == "reward_table":
            data = DB["rewards"]
        elif op == "rules":
            data = DB["rules"]
        else:
            raise KeyError(op)
        return dict(route="local", data=data)
    except KeyError as exc:
        return dict(route="verify", reason=str(exc))


def question(q):
    """Small intent router. Agents can call typed tools directly for other phrasing."""
    text = normalize(q["text"])
    s = q.get("state", {})
    tools = []
    if re.search("哪里写|来源|source", text, re.I):
        tools = ["Ashe", "Lulu", "sources"]
    elif re.search("点数|Hype", text, re.I):
        tools = ["rules", "hype"]
    elif (
        re.search("装备|优先|应该合", text)
        and "库博" not in text
        and "副坦" not in text
    ):
        tools = ["items"]
    elif re.search("副坦|上九|上9", text):
        tools = ["review", "plan"]
        if "副坦" not in text:
            tools.append("Taliyah")
    elif (
        re.search("狂D|上八|升人口|D牌|roll or level", text, re.I)
        and "库博" not in text
    ):
        tools = ["review"]
    elif re.search("库博|Kobuko", text, re.I) and "一定" not in text:
        tools = ["rules", "Kobuko", "Lulu"]
    elif re.search("大部分|这个赛季", text):
        tools = ["rules"]
    elif re.search("锁|需要|Beach Pop|unlock", text, re.I):
        if "锁的标志" in text:
            tools.append("rules")
        for name, cn in zip(
            ["Ashe", "Lulu", "Zac", "Taliyah"], ["艾希", "露露", "扎克", "塔莉垭"]
        ):
            if cn in text or name.lower() in text.lower():
                tools.append(name)
    if not tools:
        return dict(route="verify", reason="Unsupported wording or missing context")
    evidence = {}
    for tool in tools:
        params = {"op": tool}
        if tool in DB["unlocks"]:
            params = dict(op="unlock", unit=tool)
        if tool == "sources":
            params["key"] = "guide"
        if tool == "hype" and s.get("points") is None:
            # A general question asks for the table, not an assumed zero balance.
            params = dict(op="reward_table")
        result = ask({**q, **params, "points": s.get("points")})
        if result["route"] == "verify":
            return result
        evidence[tool] = result
    return dict(
        route="strategy"
        if any(v["route"] == "strategy" for v in evidence.values())
        else "guide"
        if "guide" in [v["route"] for v in evidence.values()]
        else "local",
        data=evidence,
    )


if __name__ == "__main__":
    for line in sys.stdin:
        try:
            print(json.dumps(ask(json.loads(line)), ensure_ascii=False), flush=True)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            print(json.dumps({"error": str(exc)}), flush=True)
