#!/usr/bin/env python3
"""Fail-closed, deterministic validation of adjacent TFT guide board transitions."""
import argparse
import collections
import json
import sys

class Invalid(ValueError): pass

def require(condition, label):
    if not condition:
        raise Invalid(label)

def obj(x, label, allowed=None):
    require(isinstance(x, dict), f"{label}: expected object")
    if allowed is not None:
        require(set(x) == set(allowed), f"{label}: keys must be {sorted(allowed)}")
    return x

def seq(x, label):
    require(isinstance(x, list), f"{label}: expected array")
    return x

def name(x, label):
    require(isinstance(x, str) and bool(x.strip()) and x == x.strip(), f"{label}: nonempty trimmed string required")
    return x

def unique(xs, label):
    seq(xs,label)
    names = [name(x,label) for x in xs]
    require(len(names) == len(set(names)), f"{label}: duplicate ID")
    return set(names)

def json_obj(pairs):
    d = {}
    for k,v in pairs:
        require(k not in d, f"JSON: duplicate key {k!r}")
        d[k] = v
    return d

def assert_exact(got, expected, label):
    counts = collections.Counter(got)
    duplicates = sorted(k for k,v in counts.items() if v != 1)
    missing = sorted(expected - set(got))
    extra = sorted(set(got) - expected)
    require(not duplicates and not missing and not extra,
            f"{label}: missing={missing}; extra={extra}; duplicates={duplicates}")

def lint(doc):
    obj(doc, "manifest", ("stages","transitions"))
    stages = seq(doc["stages"],"stages")
    require(len(stages)>=2,"stages: need at least two boards")
    byid = {}
    ordered = []
    for n, s in enumerate(stages):
        p = f"stage[{n}]"
        obj(s,p,("id","board","item_holders"))
        sid = name(s["id"], p+".id")
        require(sid not in byid, f"{p}: duplicate stage ID {sid}")
        board = unique(s["board"], p+".board")
        require(bool(board), f"{p}: empty board")
        holders = obj(s["item_holders"], p+".item_holders")
        for role, holder in holders.items():
            name(role, p+".role")
            require(name(holder,p+".holder") in board, f"{p}: {role} holder {holder} not on board")
        byid[sid]=(board, holders)
        ordered.append(sid)
    steps = seq(doc["transitions"],"transitions")
    require(len(steps)==len(stages)-1, "transitions: exactly one per adjacent stage pair")
    for n,t in enumerate(steps):
        p=f"transition[{n}] {ordered[n]}->{ordered[n+1]}"
        obj(t,p,("from","to","retained","swaps","removed","added","item_transfers"))
        require((t["from"],t["to"])==(ordered[n],ordered[n+1]),f"{p}: out-of-order or missing transition")
        before,old = byid[ordered[n]]
        after,new = byid[ordered[n+1]]
        retained = unique(t["retained"],p+".retained")
        removed = unique(t["removed"],p+".removed")
        added = unique(t["added"],p+".added")
        require(retained == before & after, f"{p}: incorrect retained classification; expected {sorted(before & after)}, got {sorted(retained)}")
        outs,ins=[],[]
        for i,s in enumerate(seq(t["swaps"],p+".swaps")):
            obj(s,p+f".swap[{i}]",("out","in"))
            outs.append(name(s["out"],p+".swap.out"))
            ins.append(name(s["in"],p+".swap.in"))
        assert_exact(outs+sorted(removed),before-after,p+" outgoing")
        assert_exact(ins+sorted(added),after-before,p+" incoming")
        # A swap is a distinct one-for-one departing/arriving pair. The exact
        # outgoing/incoming constraints already exclude retained or unknown IDs.
        actual = {}
        for i,x in enumerate(seq(t["item_transfers"],p+".item_transfers")):
            obj(x,p+f".item_transfer[{i}]")
            require(set(x) in ({"role","from","to"},{"role","from","to","method"}), f"{p}: invalid item transfer fields")
            if "method" in x:
                name(x["method"], p+".item_transfer.method")
            role=name(x["role"], p+".item_transfer.role")
            require(role not in actual, f"{p}: duplicate item transfer role {role}")
            a,b=x["from"],x["to"]
            if a is not None:
                require(name(a,p+".item_transfer.from") in before,f"{p}: unknown outgoing holder {a}")
            if b is not None:
                require(name(b,p+".item_transfer.to") in after,f"{p}: unknown incoming holder {b}")
            if a is not None and b is not None and a in after and a != b:
                require("method" in x, f"{p}: retained holder {a} transfer needs method (remover/duplicate)")
            actual[role]=(a,b)
        expected={role:(old.get(role),new.get(role)) for role in old.keys() | new.keys() if old.get(role)!=new.get(role)}
        require(actual == expected, f"{p}: item transfer mismatch; expected {dict(sorted(expected.items()))}, got {dict(sorted(actual.items()))}")
    return len(stages),len(steps)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    args=parser.parse_args(argv)
    try:
        with open(args.manifest,encoding="utf-8") as f:
            data=json.load(f,object_pairs_hook=json_obj)
        boards,steps=lint(data)
    except (Invalid, OSError, json.JSONDecodeError) as e:
        print(f"FAIL: {e}",file=sys.stderr)
        return 1
    print(f"PASS: {boards} stage boards, {steps} complete transitions")
    return 0
if __name__=="__main__":
    sys.exit(main())
