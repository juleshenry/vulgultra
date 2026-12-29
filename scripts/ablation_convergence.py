#!/usr/bin/env python3
"""Does the lexicon converge? Ablations of the root shortlist (decision 0.2, step 6).

Today's root anneal scores one thing, −|Φ_root|, the number of distinct sounds
the roots use, and reports the first lexicon to reach its best energy. That
leaves two regimes:

  random walk   the greedy start falls short of Φ (a short list). The anneal
                walks; once every sound is used, any swap that keeps them all
                is accepted and each candidate row (one lect's spelling) is
                proposed as often as any other, so a form attested by k lects
                is k times as likely as a form attested by one. A meaning that
                alone carries some sound keeps a form with it (pinned).
  greedy start  the start already uses all of Φ (a long list). Nothing
                improves on it, every seed returns it, and its ties go to the
                lowest lect code (`greedy_root_selections` in lib.rs, copied
                here and checked row for row against the anneal's output).

The random walk's odds give an *expected lexicon* that needs no anneal to
compute; this script measures it, and the greedy start, under ablations:

  growth    the Bible's open-class words, the commonest N or a random N
  probe     the commonest 100 words, alone and inside larger lists
  drift     sound frequencies of the grid (L), its shortlist (S) and the lexicon (V)
  lects     leave one lect out, leave one branch out
  routes    the Bible pool by the route that gives a form, cumulatively
  seeds     the real anneal over eight seeds, against both regimes

Nothing here picks a root or changes a pipeline file.

    .venv/bin/python3 scripts/ablation_convergence.py            # transcribe (cached), measure, report
    .venv/bin/python3 scripts/ablation_convergence.py --no-seeds  # skip the anneal runs

Reads data/concept_grid.json, data/candidates.json, data/bible/lexicon/la_words.tsv
and data/bible/lexicon/forms/{lect}.tsv. Writes data/ablation/ and
docs/eval/ablation_convergence.md.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

GRID = ROOT / "data" / "concept_grid.json"
CANDIDATES = ROOT / "data" / "candidates.json"
WORDS = ROOT / "data" / "bible" / "lexicon" / "la_words.tsv"
POOL = ROOT / "data" / "bible" / "lexicon" / "forms"
OUT = ROOT / "data" / "ablation"
CACHE = OUT / "transcribed.tsv"
REPORT = ROOT / "docs" / "eval" / "ablation_convergence.md"
CLI = ROOT / "vulgultra-cli"

OPEN_CLASS = ("noun", "verb", "adj", "adv")
# Strongest first, as scripts/bible_coverage.py lists them.
ROUTES = ("reflex", "etymology", "cognate", "translation", "bible", "gloss", "scan", "machine", "bridge")
# What competes in every arm but the route ablation: TODO step 6 checks gloss and
# two-step (bridge) candidates by sense before they compete, and a scan is unproofread.
BASE_ROUTES = frozenset(ROUTES[:5])
SEEDS = tuple(range(42, 50))
GROWTH = (100, 250, 500, 1000, 2000, 4000)
RANDOM_DRAWS = 5
PROBE = 100


# ── Rows ────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Row:
    concept: str
    pos: str
    lang: str
    form: str
    routes: frozenset[str]
    seq: tuple[str, ...]
    ipa: str
    syl: int


def _transcribe(job: tuple[str, str, str]) -> tuple[str, str, str, str, str]:
    from vulgultra.g2p import transcribe_and_repair
    form, lang, pos = job
    try:
        ipa, seq = transcribe_and_repair(form, lang, pos)
    except Exception:
        return form, lang, pos, "", ""
    return form, lang, pos, ipa, " ".join(seq)


def transcribe_all(jobs: set[tuple[str, str, str]], workers: int,
                   first: set[tuple[str, str, str]] = frozenset()) -> dict[tuple[str, str, str], tuple[str, tuple[str, ...]]]:
    """(form, lang, pos) → (ipa, segments); cached in data/ablation/transcribed.tsv. `first` goes first."""
    OUT.mkdir(parents=True, exist_ok=True)
    done: dict[tuple[str, str, str], tuple[str, tuple[str, ...]]] = {}
    if CACHE.is_file():
        with CACHE.open(encoding="utf-8") as f:
            for line in f:
                parts = line.rstrip("\n").split("\t")
                if len(parts) != 5 or not line.endswith("\n"):   # a line cut off by an interrupted run
                    continue
                form, lang, pos, ipa, seq = parts
                done[(form, lang, pos)] = (ipa, tuple(seq.split()) if seq else ())
    # by lect, so a chunk loads one G2P engine
    todo = sorted(jobs - done.keys(), key=lambda j: (j not in first, j[1], j[2], j[0]))
    if todo:
        print(f"  transcribing {len(todo):,} forms on {workers} processes ...", flush=True)
        with CACHE.open("a", encoding="utf-8") as f, ProcessPoolExecutor(workers) as pool:
            for i, (form, lang, pos, ipa, seq) in enumerate(pool.map(_transcribe, todo, chunksize=200), 1):
                done[(form, lang, pos)] = (ipa, tuple(seq.split()) if seq else ())
                f.write(f"{form}\t{lang}\t{pos}\t{ipa}\t{seq}\n")
                if i % 20000 == 0:
                    print(f"    {i:,}", flush=True)
    return done


def daughters() -> frozenset[str]:
    """The 36 lects. Latin is only a row's label and its count, never a form (decision 6.1)."""
    from vulgultra.romance_swadesh import SOURCE_LANGS
    return frozenset(SOURCE_LANGS)


def raw_swadesh() -> list[tuple[str, str, str, str, frozenset[str]]]:
    grid = json.loads(GRID.read_text(encoding="utf-8"))
    out = []
    for c in grid["concepts"]:
        pos = c.get("pos") or ""
        for lang, records in c["forms"].items():
            if lang not in daughters():
                continue
            for r in records:
                form = (r["form"] if isinstance(r, dict) else str(r)).strip()
                if form and " " not in form:
                    out.append((c["id"], pos, lang, form, frozenset({"grid"})))
    return out


def bible_words() -> dict[str, dict]:
    words = {}
    with WORDS.open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            words[row["word"]] = {"rank": int(row["rank"]), "count": int(row["count"]),
                                  "pos": row["pos"].split(",")[0].strip(), "gloss": row["gloss"]}
    return words


def routes_of(route: str, via: str) -> frozenset[str]:
    """Every route a row's sources come by: its `route` (the strongest) and each `route:source` in `via`.
    `shape` in `via` marks a gloss that looks like the reflexes; it is a witness, not a route."""
    return frozenset(({route} | {v.split(":", 1)[0] for v in via.split() if ":" in v}) & set(ROUTES))


def raw_bible(words: dict[str, dict]) -> list[tuple[str, str, str, str, frozenset[str]]]:
    out = []
    for path in sorted(POOL.glob("*.tsv")):
        lang = path.stem
        if lang not in daughters():
            continue
        with path.open(encoding="utf-8") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                w = words.get(row["latin"])
                form = (row["form"] or "").strip()
                if not w or w["pos"] not in OPEN_CLASS or not form or " " in form:
                    continue
                out.append((f"la:{row['latin']}", w["pos"], lang, form, routes_of(row["route"], row.get("via") or "")))
    return out


def prepare(raw: list, table: dict) -> list[Row]:
    """Rows with a legal transcription, with syllables counted on the whole grid's inventory."""
    from vulgultra.phonology import configure_inventory, count_syllables, count_violations
    merged: dict[tuple[str, str, str], tuple[str, frozenset[str]]] = {}
    for concept, pos, lang, form, routes in raw:
        key = (concept, lang, form)
        _, old = merged.get(key, (pos, frozenset()))
        merged[key] = (pos, old | routes)
    observed = {s for (_, lang, form), (pos, _) in merged.items() for s in table[(form, lang, pos)][1]}
    configure_inventory(observed)
    rows = []
    for (concept, lang, form), (pos, routes) in merged.items():
        ipa, seq = table[(form, lang, pos)]
        if seq and not count_violations(list(seq)):
            rows.append(Row(concept, pos, lang, form, routes, seq, ipa, count_syllables(list(seq))))
    return rows


# ── The model ───────────────────────────────────────────────────────────

def short_rows(rows: list[Row], concepts=None, drop_lects=frozenset(), routes=None) -> dict[str, list[tuple[str, str, tuple]]]:
    """concept → its shortest rows as (lect, spelling, form): what prep hands the anneal."""
    best: dict[str, int] = {}
    kept: dict[str, list[Row]] = defaultdict(list)
    for r in rows:
        if (concepts is not None and r.concept not in concepts) or r.lang in drop_lects:
            continue
        if routes is not None and not (r.routes & routes):
            continue
        kept[r.concept].append(r)
        best[r.concept] = min(best.get(r.concept, 99), r.syl)
    return {c: [(r.lang, r.form, r.seq) for r in rs if r.syl == best[c]] for c, rs in kept.items()}


def shortlist(rows: list[Row], concepts=None, drop_lects=frozenset(), routes=None) -> dict[str, dict[tuple, list[str]]]:
    """concept → shortest form → the lects (one per row) that give it."""
    out: dict[str, dict[tuple, list[str]]] = {}
    for c, rs in short_rows(rows, concepts, drop_lects, routes).items():
        forms: dict[tuple, list[str]] = defaultdict(list)
        for lang, _, seq in rs:
            forms[seq].append(lang)
        out[c] = dict(forms)
    return out


def greedy(short: dict[str, list[tuple[str, str, tuple]]]) -> tuple[dict[str, tuple[str, str, tuple]], set[str], Counter]:
    """The anneal's starting lexicon, as `greedy_root_selections` in vulgultra-cli/src/lib.rs builds it.

    Meanings go by fewest shortest rows, then id. Each takes the row with the most sounds not yet used
    (a repeated sound counted twice), then the lowest lect code, then the lowest spelling. Also says
    what decided each meaning: one form only, the new sounds, or the lect code.
    """
    used: set[str] = set()
    pick: dict[str, tuple[str, str, tuple]] = {}
    decided: Counter = Counter()
    for c in sorted(short, key=lambda c: (len(short[c]), c)):
        key = {r: -sum(p not in used for p in r[2]) for r in short[c]}
        top = min(key.values())
        best = min((r for r in short[c] if key[r] == top), key=lambda r: (r[0], r[1]))
        forms = {r[2] for r in short[c]}
        if len(forms) == 1:
            decided["one form"] += 1
        elif len({r[2] for r in short[c] if key[r] == top}) == 1:
            decided["new sounds"] += 1
        else:
            decided["lect code"] += 1
        pick[c] = best
        used |= set(best[2])
    return pick, used, decided


def greedy_stats(short, P=None) -> dict:
    """The greedy lexicon: does it already use every reachable sound, and what does it look like."""
    pick, used, decided = greedy(short)
    reach = {p for rs in short.values() for r in rs for p in r[2]}
    by_form = Counter(r[2] for r in pick.values())
    attest: Counter = Counter()
    for c, (_, _, seq) in pick.items():
        for lang in {l for l, _, s in short[c] if s == seq}:
            attest[lang] += 1
    return {"pick": pick, "phi": len(used), "reach": len(reach), "saturated": used >= reach,
            "decided": decided, "homophones": sum(k * (k - 1) // 2 for k in by_form.values()),
            "rows_by_lect": Counter(r[0] for r in pick.values()), "attest": attest}


def odds(sl: dict[str, dict[tuple, list[str]]]) -> tuple[dict[str, dict[tuple, float]], set[str], set[str]]:
    """Each meaning's probability per form; the meanings pinned by a sound only they carry; Φ."""
    holders: dict[str, set[str]] = defaultdict(set)
    for c, forms in sl.items():
        for f in forms:
            for s in f:
                holders[s].add(c)
    pins: dict[str, set[str]] = defaultdict(set)
    for s, cs in holders.items():
        if len(cs) == 1:
            pins[next(iter(cs))].add(s)
    P: dict[str, dict[tuple, float]] = {}
    for c, forms in sl.items():
        need = pins.get(c, set())
        top = max(len(need & set(f)) for f in forms)
        allowed = {f: len(ls) for f, ls in forms.items() if len(need & set(f)) == top}
        total = sum(allowed.values())
        P[c] = {f: w / total for f, w in allowed.items()}
    return P, set(pins), set(holders)


def profile(dist_by_concept) -> Counter:
    """Sound frequencies, each meaning weighted once."""
    out: Counter = Counter()
    for weighted in dist_by_concept:
        for f, p in weighted:
            for s in f:
                out[s] += p
    return out


def jsd(a: Counter, b: Counter) -> float:
    ta, tb = sum(a.values()) or 1, sum(b.values()) or 1
    js = 0.0
    for k in set(a) | set(b):
        pa, pb = a[k] / ta, b[k] / tb
        m = (pa + pb) / 2
        if pa:
            js += pa / 2 * math.log2(pa / m)
        if pb:
            js += pb / 2 * math.log2(pb / m)
    return js


def measure(rows: list[Row], sl, P, pins, phi) -> dict:
    n = len(P)
    lects_rows = defaultdict(set)
    for r in rows:
        if r.concept in sl:
            lects_rows[r.lang].add(r.concept)
    attest, wins = Counter(), Counter()
    form_mass: dict[tuple, list[float]] = defaultdict(list)
    for c, dist in P.items():
        for f, p in dist.items():
            form_mass[f].append(p)
            ls = sl[c][f]
            for lang in set(ls):
                attest[lang] += p
            for lang in ls:
                wins[lang] += p / len(ls)
    hom = sum((sum(ps) ** 2 - sum(x * x for x in ps)) / 2 for ps in form_mass.values())
    return {
        "n": n,
        "sigma": sum(_syl(next(iter(sl[c]))) for c in sl) / max(n, 1),
        "phi": len(phi),
        "segments": phi,
        "tied": sum(1 for c in sl if len(sl[c]) > 1),
        "pinned": len(pins),
        "free": sum(1 for d in P.values() if len(d) > 1),
        "bits": sum(-sum(p * math.log2(p) for p in d.values()) for d in P.values()),
        "seed_pair": sum(1 - sum(p * p for p in d.values()) for d in P.values()),
        "homophones": hom,
        "attest": dict(attest),
        "wins": dict(wins),
        "present": {k: len(v) for k, v in lects_rows.items()},
        "V": profile([list(d.items()) for d in P.values()]),
    }


_SYL = {}


def _syl(seq: tuple) -> int:
    if seq not in _SYL:
        from vulgultra.phonology import count_syllables
        _SYL[seq] = count_syllables(list(seq))
    return _SYL[seq]


def run_arm(rows, concepts=None, drop_lects=frozenset(), routes=None) -> tuple[dict, dict]:
    sl = shortlist(rows, concepts, drop_lects, routes)
    P, pins, phi = odds(sl)
    return measure(rows, sl, P, pins, phi), P


def agreement(Pa: dict, Pb: dict, keys) -> float:
    """Expected number of meanings on which one draw from each lexicon gives a different form."""
    return sum(1 - sum(p * Pb[c].get(f, 0.0) for f, p in Pa[c].items()) for c in keys)


def share_jsd(a: dict, b: dict) -> float:
    return jsd(Counter(a), Counter(b))


def LS_profiles(rows: list[Row], concepts) -> tuple[Counter, Counter]:
    by_c: dict[str, list[Row]] = defaultdict(list)
    for r in rows:
        if r.concept in concepts:
            by_c[r.concept].append(r)
    L, S = [], []
    for c, rs in by_c.items():
        L.append([(r.seq, 1 / len(rs)) for r in rs])
        m = min(r.syl for r in rs)
        short = [r for r in rs if r.syl == m]
        S.append([(r.seq, 1 / len(short)) for r in short])
    return profile(L), profile(S)


# ── The real anneal ─────────────────────────────────────────────────────

def anneal_input(rows: list[Row], sl, path: Path) -> None:
    from vulgultra.phonology import to_orthography
    base = json.loads(CANDIDATES.read_text(encoding="utf-8"))
    concepts: dict[str, list[dict]] = {}
    for r in rows:
        if r.concept in sl and r.seq in sl[r.concept]:
            concepts.setdefault(r.concept, []).append({
                "concept": r.concept, "source_lang": r.lang, "source_word": r.form, "ipa": r.ipa,
                "vulgultra_phonemes": list(r.seq), "orthography": to_orthography(list(r.seq)),
                "syllables": r.syl, "violations": 0, "evidence": ",".join(sorted(r.routes)),
                "relation": "direct", "pos": r.pos})
    path.write_text(json.dumps({"schema": base["schema"], "algorithm": base["algorithm"],
                                "concepts": concepts, "ending_catalog": base["ending_catalog"]},
                               ensure_ascii=False), encoding="utf-8")


def anneal(path: Path, seeds, tag: str) -> dict[int, dict[str, tuple]]:
    subprocess.run(["cargo", "build", "--release", "-q", "--bin", "vulgultra"], cwd=CLI, check=True)
    binary = CLI / "target" / "release" / "vulgultra"
    out = {}
    for s in seeds:
        lex = OUT / f"lexicon_{tag}_seed{s}.json"
        subprocess.run([str(binary), "--input", str(path), "--output", str(lex), "--seed", str(s)],
                       cwd=ROOT, check=True, capture_output=True, text=True)
        roots = json.loads(lex.read_text(encoding="utf-8"))["roots"]
        out[s] = {c: tuple(v["ipa"]) for c, v in roots.items()}   # RootOutput.ipa holds the segments
    return out


def observed_vs_model(runs: dict[int, dict], P: dict, short: dict) -> dict:
    seeds = sorted(runs)
    keys = sorted(set.intersection(*(set(r) for r in runs.values())))
    pair = [sum(runs[a][c] != runs[b][c] for c in keys) for a, b in combinations(seeds, 2)]
    ever = sum(1 for c in keys if len({runs[s][c] for s in seeds}) > 1)
    k = len(seeds)
    g = greedy_stats(short)
    return {
        "n": len(keys),
        "pair_observed": sum(pair) / len(pair),
        "pair_first": pair[0],
        "pair_model": sum(1 - sum(p * p for p in P[c].values()) for c in keys),
        "ever_observed": ever,
        "ever_model": sum(1 - sum(p ** k for p in P[c].values()) for c in keys),
        "greedy_phi": g["phi"], "reach": g["reach"], "saturated": g["saturated"],
        "equal_greedy": sum(1 for c in keys if runs[seeds[0]][c] == g["pick"][c][2]),
    }


# ── Report ──────────────────────────────────────────────────────────────

def pct(x: float) -> str:
    return f"{x:.0%}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--no-seeds", action="store_true", help="skip the anneal runs")
    ap.add_argument("--vetted-only", action="store_true",
                    help="read only rows a vetted route gives: no gloss, scan or bridge arms (fast)")
    ap.add_argument("--seed-slice", type=int, default=1000, help="commonest Bible words annealed for the seed check")
    args = ap.parse_args()

    from vulgultra.romance_swadesh import LECT_BRANCHES, LECT_NAMES

    words = bible_words()
    raw_s, raw_b = raw_swadesh(), raw_bible(words)
    if args.vetted_only:
        raw_b = [x for x in raw_b if x[4] & BASE_ROUTES]
    vetted = {(form, lang, pos) for _, pos, lang, form, routes in raw_s + raw_b if routes & (BASE_ROUTES | {"grid"})}
    jobs = {(form, lang, pos) for _, pos, lang, form, _ in raw_s + raw_b}
    table = transcribe_all(jobs, args.workers, first=vetted)
    swadesh = prepare(raw_s, table)
    pool = prepare(raw_b, table)                       # every route: the route ablation only
    bible = [r for r in pool if r.routes & BASE_ROUTES]
    lost = len({(c, l, f) for c, _, l, f, _ in raw_b}) - len(pool)
    by_rank = sorted({r.concept for r in bible}, key=lambda c: words[c[3:]]["rank"])
    allc = set(by_rank)
    print(f"  Swadesh rows {len(swadesh):,}; Bible rows {len(pool):,} in all, {len(bible):,} by the vetted routes, "
          f"over {len(allc):,} words ({lost:,} forms untranscribable or illegal)")

    full, P_full = run_arm(bible)
    sw, P_sw = run_arm(swadesh)

    # growth
    growth = []
    for N in [n for n in GROWTH if n < len(by_rank)] + [len(by_rank)]:
        m, _ = run_arm(bible, set(by_rank[:N]))
        rnd = [run_arm(bible, set(random.Random(d).sample(by_rank, N)))[0] for d in range(RANDOM_DRAWS)] \
            if N < len(by_rank) else [m]
        growth.append((N, m, rnd))

    # probe stability
    probe = set(by_rank[:PROBE])
    _, P_probe = run_arm(bible, probe)
    probe_rows = []
    for N in [n for n in GROWTH if n > PROBE and n < len(by_rank)] + [len(by_rank)]:
        _, P_N = run_arm(bible, set(by_rank[:N]))
        probe_rows.append((N, agreement(P_probe, P_N, probe),
                           sum(1 - sum(p * p for p in P_N[c].values()) for c in probe),
                           sum(1 for c in probe if P_probe[c] != P_N[c])))

    # drift L → S → V
    L_all, S_all = LS_profiles(bible, allc)
    L_sw, S_sw = LS_profiles(swadesh, set(P_sw))

    # lects
    lect_rows = []
    for lang in sorted({r.lang for r in bible}):
        m, P_m = run_arm(bible, drop_lects=frozenset({lang}))
        keys = set(P_m) & set(P_full)
        lect_rows.append((lang, m, agreement(P_full, P_m, keys) - sum(1 - sum(p * p for p in P_full[c].values()) for c in keys),
                          sum(1 for c in keys if P_m[c] != P_full[c]), len(allc) - len(P_m)))
    branch_rows = []
    for branch, members in LECT_BRANCHES.items():
        m, P_m = run_arm(bible, drop_lects=frozenset(members))
        keys = set(P_m) & set(P_full)
        branch_rows.append((branch, m, sum(1 for c in keys if P_m[c] != P_full[c]), len(allc) - len(P_m)))

    # routes, on the whole pool, each arm against the vetted one
    def route_arm(allowed: frozenset[str]):
        m, P_m = run_arm(pool, concepts=None, routes=allowed)
        keys = set(P_m) & set(P_full)
        return m, sum(1 for c in keys if P_m[c] != P_full[c]), len(allc - set(P_m))
    shown = [r for r in ROUTES if r in BASE_ROUTES or not args.vetted_only]
    route_rows = [(shown[i], *route_arm(frozenset(shown[: i + 1]))) for i in range(len(shown))]
    drop_route_rows = [(route, *route_arm(BASE_ROUTES - {route})) for route in ROUTES if route in BASE_ROUTES]
    add_route_rows = [(route, *route_arm(BASE_ROUTES | {route})) for route in shown if route not in BASE_ROUTES]

    # seeds
    seed_checks = []
    if not args.no_seeds:
        print("  annealing ...", flush=True)
        base = json.loads(CANDIDATES.read_text(encoding="utf-8"))["concepts"]
        P_cand, _, _ = odds(_candidates_shortlist(base))
        seed_checks.append(("Swadesh, `data/candidates.json` as prep wrote it",
                            observed_vs_model(anneal(CANDIDATES, SEEDS, "swadesh"), P_cand, _candidates_rows(base))))
        top = set(by_rank[: args.seed_slice])
        sl_top = shortlist(bible, top)
        P_top, _, _ = odds(sl_top)
        path = OUT / f"candidates_bible_top{args.seed_slice}.json"
        anneal_input(bible, sl_top, path)
        seed_checks.append((f"Bible, commonest {args.seed_slice} open-class words",
                            observed_vs_model(anneal(path, SEEDS, f"bible{args.seed_slice}"), P_top, short_rows(bible, top))))

    # today's code on a long list: the greedy start
    g_full = greedy_stats(short_rows(bible))
    g_sw = greedy_stats(_candidates_rows(json.loads(CANDIDATES.read_text(encoding="utf-8"))["concepts"]))
    g_growth = []
    probe_pick = greedy_stats(short_rows(bible, probe))["pick"]
    for N in [n for n in GROWTH if n < len(by_rank)] + [len(by_rank)]:
        top_g = greedy_stats(short_rows(bible, set(by_rank[:N])))
        rnd_g = [greedy_stats(short_rows(bible, set(random.Random(d).sample(by_rank, N))))
                 for d in range(RANDOM_DRAWS)] if N < len(by_rank) else [top_g]
        g_probe = sum(1 for c in probe if top_g["pick"][c][2] != probe_pick[c][2]) if N >= PROBE else None
        g_growth.append((N, top_g, rnd_g, g_probe))

    write_report(words, pool, bible, swadesh, by_rank, full, sw, growth, probe_rows, (L_all, S_all, L_sw, S_sw),
                 lect_rows, branch_rows, (route_rows, drop_route_rows, add_route_rows), seed_checks,
                 LECT_NAMES, LECT_BRANCHES, (g_full, g_sw, g_growth))
    (OUT / "summary.json").write_text(json.dumps({
        "full": {k: sorted(v) if k == "segments" else v for k, v in full.items() if k != "V"},
        "swadesh": {k: sorted(v) if k == "segments" else v for k, v in sw.items() if k != "V"},
        "seed_checks": seed_checks,
        "greedy_full": {k: v for k, v in g_full.items() if k != "pick"},
    }, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(f"  wrote {REPORT.relative_to(ROOT)}")


def _candidates_rows(base: dict) -> dict[str, list[tuple[str, str, tuple]]]:
    """prep's own shortlist in data/candidates.json, as concept → (lect, spelling, form) rows."""
    return {c: [(x["source_lang"], x["source_word"], tuple(x["vulgultra_phonemes"])) for x in cs]
            for c, cs in base.items()}


def _candidates_shortlist(base: dict) -> dict[str, dict[tuple, list[str]]]:
    """prep's own shortlist in data/candidates.json, as concept → form → lects."""
    out: dict[str, dict[tuple, list[str]]] = {}
    for c, cs in base.items():
        forms: dict[tuple, list[str]] = defaultdict(list)
        for x in cs:
            forms[tuple(x["vulgultra_phonemes"])].append(x["source_lang"])
        out[c] = dict(forms)
    return out


def write_report(words, pool, bible, swadesh, by_rank, full, sw, growth, probe_rows, profiles,
                 lect_rows, branch_rows, routes, seed_checks, names, branches, greedy_parts) -> None:
    L_all, S_all, L_sw, S_sw = profiles
    route_rows, drop_route_rows, add_route_rows = routes
    g_full, g_sw, g_growth = greedy_parts
    digest = hashlib.sha256(b"".join(sorted(p.read_bytes() for p in POOL.glob("*.tsv")))).hexdigest()[:16]
    n = full["n"]
    w = []
    w += ["<!-- GENERATED by scripts/ablation_convergence.py; do not edit by hand. -->",
          "# Does the lexicon converge? Ablations of the root shortlist", "",
          f"Bible pool: the open-class words (noun, verb, adjective, adverb) of `data/bible/lexicon/forms/` "
          f"(sha256 prefix {digest}), {len(pool):,} legal rows in all. Every section but *Routes* keeps only "
          f"the rows a vetted route gives ({', '.join(r for r in ROUTES if r in BASE_ROUTES)}): {len(bible):,} rows, "
          f"{n:,} words with a legal form in at least one lect. Gloss and two-step (bridge) candidates wait on "
          "the sense check of TODO step 6, and a scan is unproofread. "
          f"Swadesh: the 213 meanings of `data/concept_grid.json`, {len(swadesh):,} rows. "
          "A row is one lect's spelling of one word, transcribed and repaired by `vulgultra.g2p`; "
          "a form is the sound sequence a row gives. Only the 36 daughters give forms: a Bible word is "
          "labelled by its Latin headword (`la:…`) and ranked by its count in the Vulgate, and no Latin form "
          "is a candidate.", "",
          "## Two regimes", "",
          "The root anneal scores only −|Φ_root|, and it reports the first lexicon that reaches its best energy "
          "(`best_genome` changes only on a strict improvement). What decides a tie therefore depends on where "
          "the anneal starts.", "",
          "- **The greedy start falls short of Φ** (a short list: the 213 Swadesh meanings). The anneal walks "
          "until it uses every reachable sound. Every swap that keeps them all is accepted and each row is "
          "proposed as often as any other, so a meaning's form is drawn with odds proportional to the number "
          "of rows that give it, except where the meaning alone carries some sound, which pins it to a form "
          "with that sound. The seed decides. *Random-walk model* below.",
          "- **The greedy start already uses all of Φ** (a long list). Nothing improves on it, so the anneal "
          "returns the start whatever the seed. The start (`greedy_root_selections`) gives each meaning the "
          "row with the most sounds not yet used, then the **lowest lect code**, then the lowest spelling. "
          "The alphabet decides. *Greedy start* below.", "",
          "Both make the choice among equally short forms arbitrary: the first by chance, the second by the "
          "spelling of a lect's code. Most sections use the random-walk model because its odds say how much "
          "is left to choose; the greedy section says what today's code would actually print.", ""]

    if seed_checks:
        w += ["## Check against the anneal", "",
              "Eight seeds (42–49) of today's anneal (`vulgultra-cli`, default schedule). The random-walk "
              "model is meant for the first regime only; in the second, every seed should equal the greedy start.", "",
              "| input | meanings | greedy start's \\|Φ\\| / reachable | roots differing, seed 42 vs 43 | mean over 28 seed pairs | random-walk model | changed in at least one seed | random-walk model | roots equal to the greedy start (seed 42) |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for label, s in seed_checks:
            w.append(f"| {label} | {s['n']:,} | {s['greedy_phi']} / {s['reach']} | {s['pair_first']:,} | "
                     f"{s['pair_observed']:.0f} | {s['pair_model']:.0f} | {s['ever_observed']:,} | {s['ever_model']:.0f} | "
                     f"{s['equal_greedy']:,} |")
        w += [""]

    w += ["## What converges and what does not", "",
          "| | Swadesh | Bible, vetted routes |", "|---|---:|---:|",
          f"| meanings | {sw['n']:,} | {n:,} |",
          f"| sounds reachable in the shortlist (\\|Φ\\|) | {sw['phi']} | {full['phi']} |",
          f"| meanings with more than one shortest form | {sw['tied']:,} ({pct(sw['tied']/sw['n'])}) | {full['tied']:,} ({pct(full['tied']/n)}) |",
          f"| meanings pinned by a sound only they carry | {sw['pinned']:,} | {full['pinned']:,} |",
          f"| meanings left to chance | {sw['free']:,} ({pct(sw['free']/sw['n'])}) | {full['free']:,} ({pct(full['free']/n)}) |",
          f"| bits the seed decides | {sw['bits']:,.0f} ({sw['bits']/sw['n']:.2f} a meaning) | {full['bits']:,.0f} ({full['bits']/n:.2f} a meaning) |",
          f"| expected roots differing between two seeds | {sw['seed_pair']:,.0f} ({pct(sw['seed_pair']/sw['n'])}) | {full['seed_pair']:,.0f} ({pct(full['seed_pair']/n)}) |",
          f"| expected homophone pairs | {sw['homophones']:,.1f} | {full['homophones']:,.0f} |", ""]

    nd = sum(g_full["decided"].values())
    w += ["## Today's code on a long list: the greedy start", "",
          "The lexicon `greedy_root_selections` builds, recomputed here (the check above compares it with the "
          "anneal's output). 'Uses all of Φ' says which regime a list is in.", "",
          "| N | list | greedy \\|Φ\\| | reachable \\|Φ\\| | uses all of Φ | homophone pairs | of the commonest 100, roots differing from the greedy start on those 100 alone |",
          "|---:|---|---:|---:|---|---:|---:|"]
    for N, top_g, rnd_g, g_probe in g_growth:
        w.append(f"| {N:,} | commonest | {top_g['phi']} | {top_g['reach']} | {'yes' if top_g['saturated'] else 'no'} | "
                 f"{top_g['homophones']:,} | {g_probe if g_probe is not None else '–'} |")
        if N < n:
            sat = sum(1 for g in rnd_g if g["saturated"])
            w.append(f"| {N:,} | random | {sum(g['phi'] for g in rnd_g)/len(rnd_g):.1f} | "
                     f"{sum(g['reach'] for g in rnd_g)/len(rnd_g):.1f} | {sat} of {len(rnd_g)} | "
                     f"{sum(g['homophones'] for g in rnd_g)/len(rnd_g):,.1f} | – |")
    w += ["", f"Swadesh (prep's shortlist): greedy |Φ| {g_sw['phi']} of {g_sw['reach']} reachable, so it is in "
          f"the {'second' if g_sw['saturated'] else 'first'} regime.", "",
          f"On the whole vetted pool ({nd:,} words), what decided each word in the greedy start:", "",
          "| decided by | words |", "|---|---:|"]
    for k in ("one form", "new sounds", "lect code"):
        w.append(f"| {k} | {g_full['decided'][k]:,} ({pct(g_full['decided'][k]/nd)}) |")
    w += ["", f"Homophone pairs in the greedy lexicon: {g_full['homophones']:,}.", "",
          "The lect whose row the greedy start takes, against the random walk's expectation. A code early "
          "in the alphabet wins the ties it can take part in.", "",
          "| lect | rows taken, greedy | rows taken, random walk (expected) | attests the pick, greedy | attests the pick, random walk |",
          "|---|---:|---:|---:|---:|"]
    for lang in sorted(set(g_full["rows_by_lect"]) | set(full["wins"]), key=lambda l: -g_full["rows_by_lect"].get(l, 0)):
        w.append(f"| {lang} {names.get(lang, '')} | {g_full['rows_by_lect'].get(lang, 0):,} | {full['wins'].get(lang, 0):,.0f} | "
                 f"{g_full['attest'].get(lang, 0):,} | {full['attest'].get(lang, 0):,.0f} |")
    w += [""]

    w += ["## Growth: the commonest N words, and N words at random", "",
          f"Random: {RANDOM_DRAWS} draws each, mean. The two last columns compare each list's lect shares and "
          "sound frequencies with those of the whole pool (Jensen–Shannon divergence, bits; 0 is identical).", "",
          "| N | list | \\|Φ\\| | left to chance | bits a meaning | seed pairs differ | homophone pairs | mean σ | lect shares vs all | sounds vs all |",
          "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for N, m, rnd in growth:
        for label, ms in (("commonest", [m]), ("random", rnd)):
            if label == "random" and N == n:
                continue
            avg = lambda k: sum(x[k] for x in ms) / len(ms)  # noqa: E731
            ls = sum(share_jsd(x["wins"], full["wins"]) for x in ms) / len(ms)
            ph = sum(jsd(x["V"], full["V"]) for x in ms) / len(ms)
            w.append(f"| {N:,} | {label} | {avg('phi'):.1f} | {pct(avg('free')/N)} | {avg('bits')/N:.2f} | "
                     f"{pct(avg('seed_pair')/N)} | {avg('homophones'):,.1f} | {avg('sigma'):.2f} | {ls:.4f} | {ph:.4f} |")
    w += [""]

    w += [f"## The commonest {PROBE} words inside longer lists", "",
          "Decision 0.2 says selection is not incremental. Here the commonest "
          f"{PROBE} words are drawn alone and inside longer lists. 'Differ' is the expected number of the {PROBE} "
          "whose form differs between a draw on the short list and one on the long list; the seed floor is the same "
          "count between two draws on the long list. Equal numbers mean adding words changes these roots no more "
          "than reseeding does.", "",
          "| list | differ | seed floor | words whose odds changed |", "|---:|---:|---:|---:|"]
    for N, d, floor, changed in probe_rows:
        w.append(f"| {N:,} | {d:.1f} | {floor:.1f} | {changed} |")
    w += [""]

    w += ["## Drift: grid, shortlist, lexicon", "",
          "Sound frequencies with each meaning weighted once: L every legal form, S the shortest forms, V the "
          "expected lexicon. L → S is what the shortest-form rule does; S → V is what the tie-break does. "
          "Under the model S → V is zero but for the pinned meanings: the −|Φ| term, once saturated, draws "
          "forms in proportion to their rows, which is how S is weighted. It adds noise and no direction.", "",
          "| | L → S | S → V | L → V |", "|---|---:|---:|---:|",
          f"| Swadesh | {jsd(L_sw, S_sw):.4f} | {jsd(S_sw, sw['V']):.4f} | {jsd(L_sw, sw['V']):.4f} |",
          f"| Bible, vetted routes | {jsd(L_all, S_all):.4f} | {jsd(S_all, full['V']):.4f} | {jsd(L_all, full['V']):.4f} |", ""]
    tot = {k: sum(v.values()) for k, v in (("L", L_all), ("S", S_all), ("V", full["V"]))}
    moved = sorted(set(L_all) | set(full["V"]), key=lambda s: -abs(full["V"][s] / tot["V"] - L_all[s] / tot["L"]))[:12]
    w += ["Sounds that move most from L to V (share of all sounds):", "",
          "| sound | L | S | V |", "|---|---:|---:|---:|"]
    for s in moved:
        w.append(f"| {s} | {L_all[s]/tot['L']:.2%} | {S_all[s]/tot['S']:.2%} | {full['V'][s]/tot['V']:.2%} |")
    w += [""]

    w += ["## Lects", "",
          "Per lect, over the whole Bible pool. 'Has a form': words where the lect has a legal form of any length. "
          "'Attests the pick': expected words whose drawn form the lect gives, and that as a share of the words "
          "where it has a form, so a lect is judged only where it could take part. Leave-one-out: sounds lost "
          "from |Φ|, words left with no form, words whose odds change, and the roots that change beyond the "
          "seed floor (expected, over two draws).", "",
          "| lect | has a form | attests the pick | rate | sounds lost from Φ | words lost | odds change | roots changed beyond seed noise |",
          "|---|---:|---:|---:|---|---:|---:|---:|"]
    for lang, m, beyond, changed, gone in sorted(lect_rows, key=lambda r: -full["attest"].get(r[0], 0)):
        has = full["present"].get(lang, 0)
        att = full["attest"].get(lang, 0.0)
        lost_segs = " ".join(sorted(full["segments"] - m["segments"])) or "–"
        w.append(f"| {lang} {names.get(lang, '')} | {has:,} | {att:,.0f} | {pct(att/has) if has else '–'} | "
                 f"{lost_segs} | {gone:,} | {changed:,} | {max(beyond, 0):,.0f} |")
    w += ["", "Leave one branch out:", "",
          "| branch | lects | \\|Φ\\| | sounds lost | words lost | odds change | mean σ |", "|---|---|---:|---|---:|---:|---:|"]
    for branch, m, changed, gone in branch_rows:
        lost_segs = " ".join(sorted(full["segments"] - m["segments"])) or "–"
        w.append(f"| {branch} | {', '.join(branches[branch])} | {m['phi']} | {lost_segs} | {gone:,} | {changed:,} | {m['sigma']:.2f} |")
    w += [""]

    w += ["## Routes", "",
          "A row is kept when any source that gives it comes by an allowed route (`scripts/bible_coverage.py`, "
          "the `via` column). Each arm is compared with the vetted arm: 'odds differ' counts the words whose "
          "shortest forms or their odds are not the same, 'vetted words missing' those the arm has no form for.", "",
          "Cumulative, strongest first:", "",
          "| up to | words | vetted words missing | \\|Φ\\| | left to chance | bits a meaning | homophone pairs | mean σ | odds differ |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for route, m, changed, gone in route_rows:
        w.append(f"| {route} | {m['n']:,} | {gone:,} | {m['phi']} | {pct(m['free']/m['n']) if m['n'] else '–'} | "
                 f"{m['bits']/max(m['n'],1):.2f} | {m['homophones']:,.0f} | {m['sigma']:.2f} | {changed:,} |")
    for title, table in (("Leave one vetted route out:", drop_route_rows),
                         ("Add one unchecked route to the vetted five:", add_route_rows)):
        if not table:
            w += ["", "This run read the vetted routes only (`--vetted-only`): no gloss, scan or bridge arms."]
            continue
        w += ["", title, "",
              "| route | words | vetted words missing | \\|Φ\\| | left to chance | homophone pairs | mean σ | odds differ |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for route, m, changed, gone in table:
            w.append(f"| {route} | {m['n']:,} | {gone:,} | {m['phi']} | {pct(m['free']/m['n']) if m['n'] else '–'} | "
                     f"{m['homophones']:,.0f} | {m['sigma']:.2f} | {changed:,} |")
    w += [""]
    REPORT.write_text("\n".join(w) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
