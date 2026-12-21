#!/usr/bin/env python3
"""Evidence for decision 0.2: today's root anneal against ranked variants.

Runs today's annealer (``vulgultra`` binary) over several seeds, then the ranked
prototype (``examples/anneal_ranked.rs``) under each variant of the open
choices, checks every variant against the exact optimum
(``scripts/anneal_exact.py``), and writes docs/eval/root_selection.md.

    .venv/bin/python scripts/anneal_measure.py
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "vulgultra-cli"
sys.path.insert(0, str(ROOT / "scripts"))

from anneal_exact import load_problem, sa_selection, solve, tiers_of  # noqa: E402
from syllable_units import kind, units  # noqa: E402

# (key, input, tier order, inventory mode, description). "norm" input: every
# sound smoothed onto the daughters' consensus inventory (scripts/smoothing.py).
VARIANTS = [
    ("N1", "norm", "hom,phones,support,inv,last", "average",
     "your order so far (homophones, then fewer sounds), then recognisability, sound shares, alphabet"),
    ("N2", "norm", "hom,phones,inv,last", "average",
     "homophones, fewer sounds, sound shares, alphabet: no recognisability"),
    ("P1", "norm", "hom,phones,support,bigrams,inv,last", "average",
     "N1 with sound-pair variety after recognisability: density as a tie-breaker"),
    ("S1", "norm", "hom,support,phones,inv,last", "average",
     "my earlier suggestion: recognisability before fewer sounds"),
    ("R0", "raw", "inv,last", "max", "not smoothed; today's rule (more distinct sounds) with a fixed last resort"),
]
SUGGESTED = "N1"


def run(cmd: list[str], cwd: Path) -> str:
    return subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True).stdout


def old_runs(cand: Path, seeds: list[int], outdir: Path) -> dict[int, dict]:
    out = {}
    for s in seeds:
        path = outdir / f"lexicon_today_seed{s}.json"
        run(["cargo", "run", "--release", "-q", "--bin", "vulgultra", "--",
             "--input", str(cand), "--output", str(path), "--seed", str(s)], CLI)
        out[s] = json.loads(path.read_text(encoding="utf-8"))
    return out


def homophones(roots: dict[str, dict], reserved: list[tuple]) -> tuple[list[tuple[str, ...]], list[str]]:
    by_form: dict[tuple, list[str]] = {}
    for cid, r in roots.items():
        by_form.setdefault(tuple(r["ipa"]), []).append(cid)
    groups = sorted(tuple(sorted(v)) for v in by_form.values() if len(v) > 1)
    small = sorted(cid for cid, r in roots.items()
                   if any(tuple(r["ipa"]) == phon and cid != meaning for phon, meaning in reserved))
    return groups, small


def n_pairs(groups: list[tuple[str, ...]]) -> int:
    return sum(len(g) * (len(g) - 1) // 2 for g in groups)


def colexifying_lects(grid: dict[str, dict], a: str, b: str) -> list[str]:
    """Lects whose grid gives the same written form for both meanings."""
    fa, fb = grid.get(a, {}), grid.get(b, {})
    out = []
    for lang in fa:
        wa = {r["form"] if isinstance(r, dict) else r for r in fa[lang]}
        wb = {r["form"] if isinstance(r, dict) else r for r in fb.get(lang, [])}
        if wa & wb:
            out.append(lang)
    return sorted(out)


def zero_delta_share(cand: dict, roots: dict[str, dict]) -> tuple[int, int, int]:
    """From a final state of today's anneal: single swaps, swaps that change
    nothing in −|Φ_root|, and of those, swaps to a different form."""
    used = Counter()
    for r in roots.values():
        used.update(set(r["ipa"]))
    total = zero = zero_new_form = 0
    for cid, rows in cand["concepts"].items():
        cur = roots[cid]["ipa"]
        for row in rows:
            alt = row["vulgultra_phonemes"]
            if row["source_lang"] == roots[cid]["source_lang"] and row["source_word"] == roots[cid]["source_word"]:
                continue
            total += 1
            after = used.copy()
            after.subtract(set(cur))
            after.update(set(alt))
            if sum(1 for v in after.values() if v > 0) == sum(1 for v in used.values() if v > 0):
                zero += 1
                zero_new_form += alt != cur
    return total, zero, zero_new_form


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--candidates", default="data/candidates.json")
    ap.add_argument("--ranked", default="data/candidates_ranked.json")
    ap.add_argument("--ranked-norm", default="data/candidates_ranked_norm.json")
    ap.add_argument("--norms", default="data/sound_norms.json")
    ap.add_argument("--grid", default="data/concept_grid.json")
    ap.add_argument("--outdir", default="data/root_selection")
    ap.add_argument("--report", default="docs/eval/root_selection.md")
    ap.add_argument("--restarts", type=int, default=16)
    args = ap.parse_args()

    cand_path, ranked_path = ROOT / args.candidates, ROOT / args.ranked
    inputs = {"raw": ranked_path, "norm": ROOT / args.ranked_norm}
    probs = {k: load_problem(path) for k, path in inputs.items()}
    norms = json.loads((ROOT / args.norms).read_text(encoding="utf-8"))
    # Smoothed lexicons are compared with smoothed daughters, raw with raw.
    # Smoothed lexicons are counted in units (a diphthong once), like the
    # smoothed daughters; raw ones in segments, like the raw daughters.
    mean_of = {"raw": norms["mean_share"], "norm": norms["unit_target_share"]}
    daughters = {"raw": norms["distance_from_mean"], "norm": norms["unit_distance_from_mean"]}
    diph_rate = norms["diphthong_rate"]
    mean_share = mean_of["raw"]
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)
    cand = json.loads(cand_path.read_text(encoding="utf-8"))
    ranked = json.loads(ranked_path.read_text(encoding="utf-8"))
    grid = {row["id"]: row["forms"] for row in json.loads((ROOT / args.grid).read_text(encoding="utf-8"))["concepts"]}
    reserved = [(tuple(r["phonemes"]), r.get("meaning", "")) for r in ranked["reserved"]]
    prob = load_problem(ranked_path)
    n = len(prob["concepts"])
    choice = sum(1 for c in prob["concepts"] if len(c["allowed"]) > 1)
    slice_rows = sum(len(v) for v in cand["concepts"].values())
    raw_choice = sum(1 for v in cand["concepts"].values() if len(v) > 1)

    # Today's anneal over several seeds.
    print("today's anneal...", flush=True)
    seeds = list(range(42, 50))
    old = old_runs(cand_path, seeds, outdir)
    base = old[42]["roots"]
    differ_43 = sum(1 for c in base if base[c]["ipa"] != old[43]["roots"][c]["ipa"])
    differ_any = sum(1 for c in base if any(old[s]["roots"][c]["ipa"] != base[c]["ipa"] for s in seeds))
    old_groups, old_small = homophones(base, reserved)
    old_pairs = [n_pairs(homophones(old[s]["roots"], reserved)[0]) for s in seeds]
    reachable = {p for v in cand["concepts"].values() for r in v for p in r["vulgultra_phonemes"]}
    phi_old = {p for r in base.values() for p in r["ipa"]}
    total, zero, zero_new = zero_delta_share(cand, base)

    # Ranked variants, each checked against the exact optimum.
    results = {}
    for key, inp, order, inv, what in VARIANTS:
        print(f"variant {key}: {inp} {order} / {inv}", flush=True)
        path = outdir / f"lexicon_{key}.json"
        run(["cargo", "run", "--release", "-q", "--example", "anneal_ranked", "--",
             "-i", str(inputs[inp]), "-o", str(path), "--order", order, "--inventory", inv,
             "--restarts", str(args.restarts)], CLI)
        lex = json.loads(path.read_text(encoding="utf-8"))
        rs = lex["ranked_selection"]
        prob_v = probs[inp]
        exact = solve(prob_v, order.split(","), inv, alternatives=5, time_limit=240.0)
        sa = tiers_of(prob_v, sa_selection(prob_v, lex), inv)
        groups, small = homophones(lex["roots"], reserved)
        picks = [lex["roots"][c] for c in prob["ids"]]
        phi = {p for r in picks for p in r["ipa"]}
        lects = Counter(s["lang"] for r in picks for s in r["sources"])
        tok = Counter(u for r in picks for u in (units(r["ipa"]) if inp == "norm" else r["ipa"]))
        nuc = Counter(kind(u) for r in picks for u in units(r["ipa"]) if kind(u) != "consonant")
        n_tok = sum(tok.values())
        ms = mean_of[inp]
        tv = 0.5 * sum(abs(tok.get(x, 0) / n_tok - ms.get(x, 0)) for x in set(tok) | set(ms))
        results[key] = {
            "input": inp, "order": order, "inv": inv, "what": what, "lex": lex, "tv": tv,
            "diph": (nuc["diphthong"] + nuc["triphthong"]) / max(sum(nuc.values()), 1),
            "gap": {t: sa[t] - exact["optimum"][t] for t in order.split(",")},
            "pairs": n_pairs(groups), "groups": groups, "small": small,
            "support": sum(r["support"] for r in picks) / n,
            "phones": sum(len(r["ipa"]) for r in picks),
            "phi": len(phi), "unspelled": sorted({u for r in picks for u in r["unspelled"]}),
            "decided": rs["decided_by"],
            "reached": rs["restarts"]["reached_best"], "n_restarts": rs["restarts"]["n"],
            "ties": exact["other_optima"],
            "optimal": all(sa[t] == exact["optimum"][t] for t in order.split(",")) and exact["proven"],
            "vs_today": sum(1 for c in prob["ids"]
                            if (base[c]["source_lang"], base[c]["source_word"])
                            not in {(x["lang"], x["word"]) for x in lex["roots"][c]["sources"]}),
            "top_lects": lects.most_common(6),
        }

    # Daughters that colexify each homophone pair seen anywhere.
    pairs_seen = sorted({p for r in [old_groups] + [v["groups"] for v in results.values()]
                         for g in r for p in combinations(g, 2)})
    colex = {p: colexifying_lects(grid, *p) for p in pairs_seen}

    write_report(ROOT / args.report, locals())
    print(f"wrote {args.report}")


# The anneal's short tier names, in words.
TIER_WORDS = {"only shortest form": "only one", "hom": "no homophones", "support": "recognisability",
              "phones": "fewer sounds", "inv": "sound shares", "bigrams": "sound-pair variety",
              "last": "alphabet"}
INVENTORY_WORDS = {"average": "sound shares", "max": "more distinct sounds", "min": "fewer distinct sounds",
                   "spelled": "fewer sounds with no letter"}


def tier_words(order: str, inv: str) -> str:
    """``hom,phones,inv`` as ``no homophones › fewer sounds › sound shares``."""
    return " › ".join(INVENTORY_WORDS.get(inv, inv) if t == "inv" else TIER_WORDS.get(t, t)
                      for t in order.split(","))


def fmt_decided(d: dict) -> str:
    order = ["only shortest form", "pin", "hom", "support", "phones", "bigrams", "inv", "last", "exact tie"]
    return ", ".join(f"{TIER_WORDS.get(k, k)} {d[k]}" for k in order if d.get(k))


def write_report(path: Path, v: dict) -> None:
    res = v["results"]
    A = res[SUGGESTED]["lex"]
    dist, dist_raw = v["daughters"]["norm"], v["daughters"]["raw"]
    tv_today = 0.5 * sum(abs(c / sum(_tok(v).values()) - v["mean_share"].get(x, 0))
                         for x, c in _tok(v).items()) + 0.5 * sum(
        m for x, m in v["mean_share"].items() if x not in _tok(v))
    L: list[str] = []
    w = L.append
    w("<!-- GENERATED by scripts/anneal_measure.py; do not edit by hand. -->")
    w("# Choosing among equally short forms: evidence for decision 0.2")
    w("")
    w(f"Grid: the {v['n']} Swadesh meanings in all 36 lects, read on "
      f"{v['ranked']['source']['candidates_sha256_16']} (sha256 prefix of `{v['args'].candidates}`). "
      "The Bible slice waits on the step-6 importer; nothing here uses it.")
    w("")
    w("## Today's anneal")
    w("")
    w(f"- Prep keeps {v['slice_rows']} shortest legal forms; {v['raw_choice']} of {v['n']} meanings have more than one, "
      f"and {v['choice']} have more than one *distinct* form (the same form from several lects is one option).")
    w(f"- The only term that moves during the anneal is −|Φ_root|. Today's result uses "
      f"{len(v['phi_old'])} of the {len(v['reachable'])} sounds reachable in the shortlist"
      + (", i.e. all of them: the term is saturated" if len(v['phi_old']) == len(v['reachable']) else "")
      + ".")
    w(f"- From that final state, {v['zero']} of {v['total']} single swaps ({100*v['zero']/max(v['total'],1):.0f}%) "
      f"leave the energy unchanged, {v['zero_new']} of them to a different form. "
      "The anneal is a random walk among those.")
    w(f"- Seed 43 instead of 42 gives {v['differ_43']} different roots of {v['n']}; across seeds 42–49, "
      f"{v['differ_any']} meanings change at least once.")
    w(f"- Homophones: {v['old_pairs'][0]} pairs of meanings share a form at seed 42 "
      f"(seeds 42–49: {min(v['old_pairs'])}–{max(v['old_pairs'])}).")
    w("")
    w("## The ranked anneal")
    w("")
    w("`vulgultra-cli/examples/anneal_ranked.rs`, fed by `scripts/rank_features.py`. Each tier outweighs "
      "every possible change of all tiers below it; σ is still the hard filter in front of all of them.")
    w("")
    w("- **homophone**: two meanings with one form (the same part of speech costs double). The article "
      "and copula are meanings of the grid like any other, so a root that equals the article counts here; "
      "the spec's placeholder small words are no longer used.")
    w("- **fewer sounds**: among forms of the same syllable count.")
    w("- **recognisability**: how many of the 36 lects have a word for that meaning, of any length, "
      "within one sound of the pick: a reader of those lects would likely recognise it "
      "(*gat* for cat: 21 lects, among them Spanish *gato*; French *chat* [ʃa] is two sounds away and "
      "does not count).")
    w("- **inventory**: `average` (*sound shares*) brings how often each sound occurs, as a share of all "
      "sounds in the roots, as close as it can to the average daughter "
      "([sound_norms.md](sound_norms.md)): if a is 12% of the average daughter's sounds, about 12% of "
      "Vulgultra's should be a. It is about frequencies across the whole vocabulary, not about related "
      "words sharing a stem. `max` is today's rule (more distinct sounds).")
    w("- **alphabet**: the form that sorts first. A fixed last resort, so no choice is left to chance.")
    w("")
    w("Before any tier, the *norm* inputs smooth every sound outside the daughters' consensus inventory "
      f"(the {len(v['norms']['consensus'])} sounds more than half the lects use) onto one inside it, by the "
      "draft table in `scripts/smoothing.py`; the *raw* inputs keep every sound the readers produce.")
    w("")
    w(f"Each variant ran {res[SUGGESTED]['n_restarts']} restarts from random starts, and was solved exactly "
      "(OR-Tools CP-SAT, one tier at a time) to check the anneal. *Distance from the average daughter* is the "
      "total variation distance between the roots' sound shares and the daughters' mean shares, like for like: "
      "a smoothed lexicon, counted in units (a diphthong or triphthong is one), against the smoothed daughters "
      "counted the same way, which range from "
      f"{min(dist.values()):.3f} ({min(dist, key=dist.get)}) to {max(dist.values()):.3f} ({max(dist, key=dist.get)}); "
      f"a raw one against the raw daughters, from {min(dist_raw.values()):.3f} ({min(dist_raw, key=dist_raw.get)}) "
      f"to {max(dist_raw.values()):.3f} ({max(dist_raw, key=dist_raw.get)}).")
    w("")
    rates = sorted(v["diph_rate"].values())
    w(f"*Diphthongs* is the share of syllable nuclei that are diphthongs or triphthongs; in the smoothed "
      f"daughters it runs from {100 * rates[0]:.0f}% to {100 * rates[-1]:.0f}% "
      f"(median {100 * rates[len(rates) // 2]:.0f}%).")
    w("")
    w("| | input | tier order | inventory | restarts at best | exact optimum | distance from the average daughter | "
      "diphthongs | distinct sounds | sounds with no letter | homophone pairs | mean recognisability | "
      "sounds in all roots | roots ≠ today |")
    w("|---|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for key, r in res.items():
        missed = ", ".join(f"{t} +{g}" for t, g in r["gap"].items() if g)
        w(f"| {key} | {r['input']} | {tier_words(r['order'], r['inv'])} | {r['inv']} | {r['reached']}/{r['n_restarts']} | "
          f"{'reached' if r['optimal'] else 'missed: ' + missed} | {r['tv']:.3f} | {100 * r['diph']:.0f}% | "
          f"{r['phi']} | {len(r['unspelled'])} | "
          f"{r['pairs']} | {r['support']:.1f} | {r['phones']} | {r['vs_today']} |")
    nuc0 = Counter(kind(u) for r in v["base"].values() for u in units(r["ipa"]) if kind(u) != "consonant")
    w(f"| today | raw | −\\|Φ\\| only | max | — | — | {tv_today:.3f} | "
      f"{100 * (nuc0['diphthong'] + nuc0['triphthong']) / max(sum(nuc0.values()), 1):.0f}% | {len(v['phi_old'])} | "
      f"{len({p for r in v['base'].values() for p in r['ipa'] if p not in _spelled(v)})} | "
      f"{v['old_pairs'][0]} | "
      f"{sum(_support(v, c, r) for c, r in v['base'].items())/v['n']:.1f} | "
      f"{sum(len(r['ipa']) for r in v['base'].values())} | 0 |")
    w("")
    for key, r in res.items():
        w(f"- **{key}**, {r['what']}. Decided by: {fmt_decided(r['decided'])}. "
          f"Lects that attest most picks: {', '.join(f'{l} {n}' for l, n in r['top_lects'])}.")
    w("")
    w("## What is still a free choice")
    w("")
    w("Other assignments that tie with the exact optimum on every tier. These are the roots to pick by hand.")
    w("")
    for key, r in res.items():
        if r["ties"]:
            w(f"- **{key}**: " + " | ".join("; ".join(t) for t in r["ties"]))
        else:
            w(f"- **{key}**: none; the optimum is unique.")
    w("")
    w("## Homophones the daughters already have")
    w("")
    w("Every pair of meanings that shares a form in any run above, with the lects whose grid writes the "
      "two meanings the same way. A pair many daughters colexify may not need to cost anything.")
    w("")
    for (a, b), lects in v["colex"].items():
        w(f"- {a} / {b}: {len(lects)} lects" + (f" ({', '.join(lects)})" if lects else ""))
    w("")
    w(f"## Variant {SUGGESTED}, root by root")
    w("")
    w("Each root with what came second and the tier that separated them. *Alphabet* rows are the ones "
      "a ranking rule would have to settle, or you by hand.")
    w("")
    w("| meaning | root | attested in | recognisability | choices | decided by | runner-up |")
    w("|---|---|---|---:|---:|---|---|")
    for cid in sorted(A["roots"]):
        r = A["roots"][cid]
        s = r["selection"]
        src = ", ".join(f"{x['lang']} {x['word']}" for x in r["sources"][:4]) + (" …" if len(r["sources"]) > 4 else "")
        src = ", ".join(f"{x['lang']} {x.get('word')}" for x in r["sources"][:4]) + (" …" if len(r["sources"]) > 4 else "")
        w(f"| {cid} | **{r['orthography']}** | {src} | {r['support']} | {s['choices']} | {TIER_WORDS.get(s['decided_by'], s['decided_by'])} | "
          f"{s['runner_up'] or '—'} |")
    w("")
    w("## Rerun")
    w("")
    w("```")
    w(".venv/bin/python -m vulgultra.pipeline prep")
    w(".venv/bin/python scripts/sound_norms.py")
    w(".venv/bin/python scripts/rank_features.py")
    w(".venv/bin/python scripts/rank_features.py --norms data/sound_norms.json --output data/candidates_ranked_norm.json")
    w(".venv/bin/python scripts/anneal_measure.py")
    w("```")
    w("")
    path.write_text("\n".join(L), encoding="utf-8")


def _tok(v: dict) -> Counter:
    return Counter(p for r in v["base"].values() for p in r["ipa"])


def _spelled(v: dict) -> set[str]:
    sys.path.insert(0, str(ROOT))
    from vulgultra.phonology_constants import IPA_TO_ORTHO
    return set(IPA_TO_ORTHO)


def _support(v: dict, cid: str, root: dict) -> int:
    for o in v["ranked"]["concepts"][cid]["options"]:
        if o["phonemes"] == root["ipa"]:
            return o["support"]
    return 0


if __name__ == "__main__":
    main()
