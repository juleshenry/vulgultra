#!/usr/bin/env python3
"""Exact optimum of the ranked root selection, to check the anneal (decision 0.2).

Solves the same ranked tiers as ``vulgultra-cli/examples/anneal_ranked.rs``
with OR-Tools CP-SAT, one tier at a time (each tier's optimum is fixed before
the next is solved). It then recounts the tiers of the anneal's lexicon, and
looks for other assignments that tie with the optimum on every tier.

    .venv/bin/python scripts/anneal_exact.py \\
        --input data/candidates_ranked.json --lexicon data/lexicon_ranked.json
"""

from __future__ import annotations

import argparse
import json
import sys
from itertools import combinations
from pathlib import Path

from ortools.sat.python import cp_model

TIERS = ("hom", "support", "phones", "inv", "last", "bigrams")


def load_problem(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    pins = data.get("pins", {})
    ids = sorted(data["concepts"])
    concepts = []
    for cid in ids:
        c = data["concepts"][cid]
        opts = c["options"]
        # As anneal_ranked.rs: with rank_features --measure word, length is the built words' syllables,
        # and a form within the meaning's slack of the shortest stays.
        def length(o: dict) -> int:
            return o["word_syllables"] if o.get("word_syllables") is not None else o["syllables"]
        best = min((o["violations"], length(o)) for o in opts)
        slack = int(c.get("slack", 0))
        allowed = [j for j, o in enumerate(opts) if o["violations"] == best[0] and length(o) <= best[1] + slack]
        if cid in pins:
            allowed = [j for j in allowed if opts[j]["orthography"] == pins[cid]]
            if not allowed:
                raise SystemExit(f"pin {cid}={pins[cid]} is not one of its shortest forms")
        concepts.append({
            "id": cid, "pos": c.get("pos", ""), "weight": max(int(c.get("weight", 1)), 1),
            "opts": opts, "allowed": allowed,
            "max_support": max(opts[j]["support"] for j in allowed),
        })
    reserved = [(tuple(r["phonemes"]), r.get("meaning", "")) for r in data.get("reserved", [])]
    targets = (data.get("norm") or {}).get("targets_per_mille", {})
    return {"ids": ids, "concepts": concepts, "reserved": reserved, "targets": targets}


def reserved_count(reserved: list[tuple], form: tuple, cid: str) -> int:
    """Spec small words with this form, other than the meaning's own."""
    return sum(1 for phon, meaning in reserved if phon == form and meaning != cid)


def pair_cost(a: dict, b: dict) -> int:
    same = bool(a["pos"]) and a["pos"] == b["pos"]
    return a["weight"] * b["weight"] * (2 if same else 1)


def reachable_segments(prob: dict) -> set[str]:
    return {p for c in prob["concepts"] for j in c["allowed"] for p in c["opts"][j]["phonemes"]}


def bigrams_of(phonemes: list[str]) -> set[tuple[str, str]]:
    """Pairs of neighbouring sounds, with # for the word's edges (sound-pair variety)."""
    s = ["#", *phonemes, "#"]
    return set(zip(s, s[1:]))


def reachable_bigrams(prob: dict) -> set[tuple[str, str]]:
    return {b for c in prob["concepts"] for j in c["allowed"] for b in bigrams_of(c["opts"][j]["phonemes"])}


def unspelled_segments(prob: dict) -> set[str]:
    return {p for c in prob["concepts"] for o in c["opts"] for p in o.get("unspelled", [])}


def toks(o: dict) -> list[str]:
    """What the average mode counts: units (a diphthong once) if the input has them."""
    return o.get("units") or o["phonemes"]


def tiers_of(prob: dict, sel: list[int], inv: str) -> dict[str, int]:
    """Recount every tier for an assignment, as the Rust annealer defines them."""
    t = dict.fromkeys(TIERS, 0)
    by_form: dict[tuple, list[int]] = {}
    used: set[str] = set()
    used_bigrams: set[tuple[str, str]] = set()
    reserved = prob["reserved"]
    for i, (c, j) in enumerate(zip(prob["concepts"], sel)):
        o = c["opts"][j]
        form = tuple(o["phonemes"])
        by_form.setdefault(form, []).append(i)
        t["hom"] += reserved_count(reserved, form, c["id"]) * 2 * c["weight"]
        t["support"] += c["max_support"] - o["support"]
        t["phones"] += len(o["phonemes"])
        t["last"] += j
        used.update(o["phonemes"])
        used_bigrams.update(bigrams_of(o["phonemes"]))
    t["bigrams"] = len(reachable_bigrams(prob)) - len(used_bigrams)
    for users in by_form.values():
        for a, b in combinations(users, 2):
            t["hom"] += pair_cost(prob["concepts"][a], prob["concepts"][b])
    if inv == "max":
        t["inv"] = len(reachable_segments(prob)) - len(used)
    elif inv == "min":
        t["inv"] = len(used)
    elif inv == "spelled":
        t["inv"] = len(used & unspelled_segments(prob))
    elif inv == "average":
        tok: dict[str, int] = {}
        for c, j in zip(prob["concepts"], sel):
            for ph in toks(c["opts"][j]):
                tok[ph] = tok.get(ph, 0) + 1
        n = sum(tok.values())
        q = prob["targets"]
        t["inv"] = sum(abs(1000 * tok.get(ph, 0) - q.get(ph, 0) * n) for ph in set(tok) | set(q))
    return t


def solve(prob: dict, order: list[str], inv: str, alternatives: int, time_limit: float) -> dict:
    m = cp_model.CpModel()
    cs = prob["concepts"]
    x = {(i, j): m.NewBoolVar(f"x{i}_{j}") for i, c in enumerate(cs) for j in c["allowed"]}
    for i, c in enumerate(cs):
        m.AddExactlyOne(x[i, j] for j in c["allowed"])

    terms: dict[str, list] = {t: [] for t in TIERS}
    takers: dict[tuple, list[tuple[int, int]]] = {}
    for i, c in enumerate(cs):
        for j in c["allowed"]:
            o = c["opts"][j]
            form = tuple(o["phonemes"])
            takers.setdefault(form, []).append((i, j))
            res = reserved_count(prob["reserved"], form, c["id"]) * 2 * c["weight"]
            if res:
                terms["hom"].append(res * x[i, j])
            terms["support"].append((c["max_support"] - o["support"]) * x[i, j])
            terms["phones"].append(len(o["phonemes"]) * x[i, j])
            terms["last"].append(j * x[i, j])
    for form, ts in takers.items():
        for (a, ja), (b, jb) in combinations(ts, 2):
            if a == b:
                continue
            y = m.NewBoolVar("")
            m.Add(y >= x[a, ja] + x[b, jb] - 1)
            terms["hom"].append(pair_cost(cs[a], cs[b]) * y)

    segs = sorted(reachable_segments(prob))
    unspelled = unspelled_segments(prob)
    holders: dict[str, list] = {s: [] for s in segs}
    for i, c in enumerate(cs):
        for j in c["allowed"]:
            for s in set(c["opts"][j]["phonemes"]):
                holders[s].append(x[i, j])
    z = {s: m.NewBoolVar(f"z_{s}") for s in segs}
    if inv == "max":
        for s in segs:
            m.Add(z[s] <= sum(holders[s]))
        terms["inv"] = [len(segs) - sum(z.values())]
    elif inv in ("min", "spelled"):
        for s in segs:
            for v in holders[s]:
                m.AddImplication(v, z[s])
        terms["inv"] = [z[s] for s in segs if inv == "min" or s in unspelled]
    elif inv == "average":
        q = prob["targets"]
        total = sum(len(toks(c["opts"][j])) * x[i, j] for i, c in enumerate(cs) for j in c["allowed"])
        bound = 1000 * sum(max(len(c["opts"][j]["phonemes"]) for j in c["allowed"]) for c in cs) * 2
        units_all = {u for c in cs for j in c["allowed"] for u in toks(c["opts"][j])}
        for s in sorted(units_all | set(q)):
            n_s = sum(toks(c["opts"][j]).count(s) * x[i, j]
                      for i, c in enumerate(cs) for j in c["allowed"] if s in toks(c["opts"][j]))
            dev = m.NewIntVar(0, bound, f"dev_{s}")
            m.Add(dev >= 1000 * n_s - q.get(s, 0) * total)
            m.Add(dev >= q.get(s, 0) * total - 1000 * n_s)
            terms["inv"].append(dev)

    # Sound-pair variety: the reachable pairs no chosen root uses.
    pair_holders: dict[tuple[str, str], list] = {}
    for i, c in enumerate(cs):
        for j in c["allowed"]:
            for b in bigrams_of(c["opts"][j]["phonemes"]):
                pair_holders.setdefault(b, []).append(x[i, j])
    used_pair = {b: m.NewBoolVar("") for b in pair_holders}
    for b, hs in pair_holders.items():
        m.Add(used_pair[b] <= sum(hs))
    terms["bigrams"] = [len(pair_holders) - sum(used_pair.values())]

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = 8
    optimum: dict[str, int] = {}
    proven = True
    for t in order:
        expr = sum(terms[t]) if terms[t] else 0
        m.Minimize(expr)
        status = solver.Solve(m)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            raise SystemExit(f"tier {t}: no solution ({solver.StatusName(status)})")
        proven &= status == cp_model.OPTIMAL
        optimum[t] = int(round(solver.ObjectiveValue()))
        m.Add(expr == optimum[t])
        m.ClearHints()
        for key, var in x.items():
            m.AddHint(var, solver.Value(var))
    sel = [next(j for j in c["allowed"] if solver.Value(x[i, j])) for i, c in enumerate(cs)]

    # Every tier is now fixed at its optimum: any other feasible assignment ties.
    m.ClearObjective()
    m.ClearHints()
    others: list[list[str]] = []
    m.Add(sum(x[i, s] for i, s in enumerate(sel)) <= len(sel) - 1)
    for _ in range(alternatives):
        status = solver.Solve(m)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            break
        alt = [next(j for j in c["allowed"] if solver.Value(x[i, j])) for i, c in enumerate(cs)]
        others.append([
            f"{c['id']}: {c['opts'][sel[i]]['orthography']} / {c['opts'][alt[i]]['orthography']}"
            for i, c in enumerate(cs) if alt[i] != sel[i]
        ])
        m.Add(sum(x[i, s] for i, s in enumerate(alt)) <= len(sel) - 1)
    return {"optimum": optimum, "proven": proven, "selection": sel, "other_optima": others}


def sa_selection(prob: dict, lexicon: dict) -> list[int]:
    sel = []
    for c in prob["concepts"]:
        ortho = lexicon["roots"][c["id"]]["orthography"]
        sel.append(next(j for j in c["allowed"] if c["opts"][j]["orthography"] == ortho))
    return sel


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", default="data/candidates_ranked.json")
    ap.add_argument("--lexicon", default=None, help="anneal output to check; its order and inventory are used")
    ap.add_argument("--order", default="hom,support,phones,inv,last")
    ap.add_argument("--inventory", default="max", choices=["max", "min", "spelled", "average", "off"])
    ap.add_argument("--alternatives", type=int, default=5, help="other optimal assignments to look for")
    ap.add_argument("--time-limit", type=float, default=120.0)
    ap.add_argument("--json", default=None, help="write the result here")
    args = ap.parse_args()

    prob = load_problem(Path(args.input))
    order, inv = args.order.split(","), args.inventory
    lexicon = None
    if args.lexicon:
        lexicon = json.loads(Path(args.lexicon).read_text(encoding="utf-8"))
        rs = lexicon["ranked_selection"]
        order, inv = rs["order"], rs["inventory"]

    res = solve(prob, order, inv, args.alternatives, args.time_limit)
    exact = {t: res["optimum"][t] for t in order}
    print(f"exact optimum ({'proven' if res['proven'] else 'time limit hit'}): {exact}")
    out = {"order": order, "inventory": inv, "exact": exact, "proven": res["proven"],
           "other_optima": res["other_optima"]}
    if lexicon is not None:
        sa = tiers_of(prob, sa_selection(prob, lexicon), inv)
        sa = {t: sa[t] for t in order}
        rust = {t: lexicon["ranked_selection"]["tiers"][t] for t in order}
        out.update({"anneal": sa, "anneal_rust_count": rust, "anneal_is_optimal": sa == exact,
                    "counts_agree": sa == rust})
        print(f"anneal recounted here:          {sa}")
        print(f"anneal as Rust counted it:      {rust}")
        print(f"anneal reaches the optimum: {sa == exact}; counts agree: {sa == rust}")
    for k, diff in enumerate(res["other_optima"], 1):
        print(f"other optimum {k}: " + "; ".join(diff))
    if args.json:
        Path(args.json).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    if lexicon is not None and not (out["anneal_is_optimal"] and out["counts_agree"]):
        sys.exit(1)


if __name__ == "__main__":
    main()
