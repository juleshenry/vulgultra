#!/usr/bin/env python3
"""The Bible's words and a root for each (decision 0.2, 21 December 2026; every word, 1 January 2027).

The rule:

- **The words.** A meaning of the Bible's list counts where ``MIN_DAUGHTERS``
  daughters say it with the same word. "The same" is recorded descent from one
  Latin word (a reflex, an entry's etymology, a sister entry's cognate note);
  a daughter with no recorded descent joins when its form looks like at least
  a third of the family's spellings (``align_bible.resemblance``). Small words
  and numerals are left out: they are picked by hand, as are the user's nine
  irregular verbs, and no root takes a form picked by hand
  (``pinned_words.py``).
- **The forms** a word may take are those half the daughters that have the
  word recognise (``floor_for``: at least 2, at most ``FLOOR``, so 5 for the
  words ten or more daughters share, as decision 0.2 set it), that is, have within one sound of theirs, the three r's counted
  as one (``smoothing.HEARD_AS_ONE``); where none is, the best recognised.
- **The choice**, commonest words first, in slices that are locked before the
  next: fewest syllables, counted on the words built on the root (a quarter of
  a syllable a word is a tie), then fewest homophones, then the user's order
  of form answer 4 (1 January 2027): recognisability, sound-pair variety, and
  last fewest near misses (words one property of one sound apart, *sor* and
  *sol*: ``vulgultra.near_sounds``). Homophones never pass ``CEILING`` percent
  of the words chosen so far.
- **A homophone** is one written form for two words (the letters of
  ``phonology.written``: every r is *r*, so *par* with a throat r and *par*
  with a tapped one are a homophone) that fewer than three daughters also say
  alike; where three do, it is one word with two senses.

Nothing here is an approved pick. Each slice is solved exactly, tier by tier.

    .venv/bin/python scripts/shared_words.py            # reuses the cached stages
    .venv/bin/python scripts/shared_words.py --fresh    # reads the sources again (some minutes)

Writes ``data/shared_words.json`` and the page ``docs/eval/shared_words.html``.
"""

from __future__ import annotations

import argparse
import collections
import csv
import datetime
import html
import json
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import bible_slice  # noqa: E402
from align_bible import resemblance, shape  # noqa: E402
from vulgultra.near_sounds import frames, near_misses, one_apart  # noqa: E402
from vulgultra.pipeline_constants import LANGUAGES  # noqa: E402

CACHE = ROOT / "data" / "shared_words"
OUT = ROOT / "data" / "shared_words.json"
PAGE = ROOT / "docs" / "eval" / "shared_words.html"
WORDS = ROOT / "data" / "bible" / "lexicon" / "la_words.tsv"
NORMS = ROOT / "data" / "sound_norms.json"
MIN_DAUGHTERS = 1      # every word of the list some daughter has (the user, 1 January 2027: "go go go")
WIDE = 10              # the words of decision 0.2, shared by ten or more
FLOOR = 5
CEILING = 1.2     # percent of the words chosen
LIKE = 0.55       # as bible_coverage.COGNATE_SHAPE
SLICE = 250
TIE = 0.25        # syllables a word, as vulgultra.word_length.TOLERANCE
SENSE = 3         # daughters that must say two words alike for it to be one word
WORKERS = 7
NEAR_WORTH = 5    # daughters' recognition given up, at most, to be rid of one near miss
SHOWN = ("es", "pt", "fr", "it", "ro")

Seq = tuple[str, ...]


def table(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))


def word_class(row: dict) -> str:
    return row["pos"].split(",")[0].strip()


def alike(pair_of: set[tuple[str, str]], a: str, b: str) -> bool:
    return ((a, b) if a < b else (b, a)) in pair_of


# ---- 1. which Latin words each daughter's forms come from

def descent_of(lects: list[str]) -> dict[str, dict[str, set[str]]]:
    """Lect → form → the Latin words it is recorded as coming from (the whole dictionary, not only the Bible)."""
    import bible_coverage as cov
    import build_bible_lexicon as bible
    words, forms = bible.dictionary(), bible.inflected()
    cognates = cov.named_cognates(forms, words)
    _, foreign = cov.other_editions(words, forms)
    out = {}
    for lect in lects:
        index: dict[str, set[str]] = collections.defaultdict(set)
        cited, _, _ = cov.lect_evidence(lect, forms, words, foreign.get(lect, []))
        for source in (cited, cognates.get(lect, {}), {w: e["reflexes"].get(lect, ()) for w, e in words.items()}):
            for latin, found in source.items():
                for form in found:
                    index[bible_slice.norm(form)].add(latin)
        out[lect] = dict(index)
    return out


# ---- 2. the word most daughters share for each meaning

def share(cells: dict, descent: dict, shapes: dict, own: str | None = None) -> tuple[int, str | None, dict[str, str]]:
    """(daughters by descent alone, the Latin word they share, lect → form, look-alikes included). Between
    families as large, the Latin word's own (``own``) goes first: facio keeps hacer/fazer over adivinar/adivinhar."""
    by: dict[str, dict[str, str]] = collections.defaultdict(dict)
    for lect, forms in cells.items():
        for form, _, _ in forms:
            for latin in sorted(descent[lect].get(form, ())):
                by[latin].setdefault(lect, form)
    best: tuple[int, str | None, dict[str, str]] = (0, None, {})
    for latin, members in sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0] != own, kv[0]))[:6]:
        family = [shapes.setdefault(f, shape(f)) for f in sorted(set(members.values()))]
        grown = dict(members)
        for lect, forms in cells.items():
            for form, _, _ in forms if lect not in grown else ():
                if descent[lect].get(form):
                    continue    # recorded as another word
                seen = shapes.setdefault(form, shape(form))
                hits = sum(resemblance(seen, other) >= LIKE for other in family)
                if hits and hits * 3 >= len(family):
                    grown[lect] = form
                    break
        if len(grown) > len(best[2]):
            best = (len(members), latin, grown)
    return best


def families(descent: dict, lects: tuple[str, ...] = tuple(LANGUAGES)) -> tuple[dict[str, dict], dict]:
    """(Latin word → its row, class, gloss, forms and use; the counts for every k)."""
    rows = {r["word"]: r for r in table(WORDS)}
    cells = {w: {l: f for l, f in c.items() if l in lects} for w, c in bible_slice.lect_forms(set(rows)).items()}
    shapes: dict[str, frozenset] = {}
    shared = {w: share(cells.get(w) or {}, descent, shapes, w) for w in rows}
    today = {r["latin"]: float(r["median"]) for r in table(bible_slice.FREQUENCY)
             if r["modern_rank"] and int(r["langs"]) >= 2}
    widest: dict[str, int] = collections.defaultdict(int)
    for _, latin, members in shared.values():
        if latin:
            widest[latin] = max(widest[latin], len(members))
    curve = [{"k": k, "meanings_with_a_word": sum(len(cells.get(w) or {}) >= k for w in rows),
              "words_shared": sum(n >= k for n in widest.values())} for k in range(1, len(lects) + 1)]

    served: dict[str, list[str]] = collections.defaultdict(list)
    for w, (_, latin, members) in shared.items():
        if len(members) >= MIN_DAUGHTERS and word_class(rows[w]) in bible_slice.KEEP_POS:
            served[latin].append(w)
    pool: dict[str, dict] = {}
    for latin, meanings in served.items():
        head = latin if latin in meanings else max(meanings, key=lambda w: (len(shared[w][2]), int(rows[w]["count"])))
        forms: dict[str, set[str]] = collections.defaultdict(set)
        for w in meanings:
            if word_class(rows[w]) == word_class(rows[head]):
                for lect, form in shared[w][2].items():
                    forms[lect].add(form)
        pool[latin] = {"meanings": meanings, "pos": word_class(rows[head]), "gloss": rows[head]["gloss"],
                       "first": shared[head][2], "forms": {l: sorted(f) for l, f in forms.items()},
                       "daughters": len(forms), "by_descent": shared[head][0],
                       "today": max((today.get(w, 0.0) for w in meanings), default=0.0),
                       "count": sum(int(rows[w]["count"]) for w in meanings)}
    # Two Latin entries can be one word (mel, melem): half or more of their forms coincide.
    holders: dict[tuple[str, str], set[str]] = collections.defaultdict(set)
    for latin in sorted(pool, key=lambda e: -pool[e]["daughters"]):
        mine = set(pool[latin]["first"].items())
        hits = collections.Counter(other for cell in mine for other in sorted(holders[cell]))
        twin = next((other for other, n in hits.most_common(1) if 2 * n >= len(mine)), None)
        if twin:
            gone = pool.pop(latin)
            pool[twin]["meanings"] += gone["meanings"]
            pool[twin]["today"] = max(pool[twin]["today"], gone["today"])
            continue
        for cell in mine:
            holders[cell].add(latin)
    # A word is shared by as many daughters as say it for one meaning, the count the curve uses.
    for p in pool.values():
        p["daughters"] = max(len(shared[w][2]) for w in p["meanings"])
    return pool, {"curve": curve}


# ---- 3. their sounds

def sounds_of(job: tuple[str, list[tuple[str, str]]]) -> tuple[str, dict[tuple[str, str], Seq], int]:
    from smoothing import norm_inventory, smooth
    from vulgultra.g2p import transcribe_and_repair
    lect, forms = job
    norm = norm_inventory(json.loads(NORMS.read_text(encoding="utf-8"))["consensus"])
    out, refused = {}, 0
    for form, pos in forms:
        try:
            _, seq = transcribe_and_repair(form, lect, pos)
        except Exception:
            refused += 1
            continue
        if seq:
            out[form, pos] = tuple(smooth(list(seq), lect, norm))
    return lect, out, refused


# ---- 4. each word's possible roots

def configure(inventory: list[str]) -> None:
    from vulgultra.phonology import configure_inventory
    configure_inventory(set(inventory))


def heard(seq: Seq) -> list[str]:
    """A word as a listener takes it: the three r's as one (smoothing.HEARD_AS_ONE)."""
    from smoothing import HEARD_AS_ONE
    return [HEARD_AS_ONE.get(s, s) for s in seq]


def options_of(jobs: list[tuple[str, str, dict[Seq, set[str]], tuple[str, ...]]]) -> dict[str, list[dict]]:
    from smoothing import spell
    from syllable_units import units
    from vulgultra.phonology import count_syllables, count_violations, phonemic_edit_distance
    from vulgultra.word_length import word_syllables, words_built
    out = {}
    for latin, pos, attested, langs in jobs:
        built = words_built(pos, f"bib_{latin}", langs)
        scored = [(count_violations(list(s)), count_syllables(list(s)), s) for s in attested]
        fewest = min(v for v, _, _ in scored)
        shortest = min(n for v, n, _ in scored if v == fewest)
        out[latin] = []
        for violations, syllables, seq in scored:
            if violations != fewest or syllables > shortest + 2:
                continue
            near = set(attested[seq]).union(*(lects for other, lects in attested.items() if abs(len(other) - len(seq)) <= 1
                                              and phonemic_edit_distance(heard(seq), heard(other)) <= 1))
            out[latin].append({
                "sounds": seq, "spelling": spell(list(seq)), "syllables": syllables,
                "word_length": word_syllables(list(seq), pos, f"bib_{latin}", langs, attested[seq]) / built,
                "from": sorted(attested[seq]), "recognised_by": len(near), "units": units(list(seq))})
    return out


# ---- 5. the choice

def neighbours(seq: Seq) -> set[tuple[str, str]]:
    edged = ("#", *seq, "#")
    return set(zip(edged, edged[1:]))


def one_word_two_senses(pool: dict, sounds: dict, need: int = SENSE) -> set[tuple[str, str]]:
    """Pairs of words that ``need`` or more daughters say alike (``SENSE``, or every lect of a pair)."""
    said_alike: collections.Counter = collections.Counter()
    for lect, seqs in sounds.items():
        by: dict[Seq, list[str]] = collections.defaultdict(list)
        for latin, p in pool.items():
            seq = seqs.get((p["first"].get(lect), p["pos"]))
            if seq:
                by[seq].append(latin)
        said_alike.update(pair for same in by.values() for pair in combinations(sorted(same), 2))
    return {pair for pair, n in said_alike.items() if n >= need}


def floor_for(daughters: int, floor: int = FLOOR) -> int:
    """Half the daughters that have the word must recognise its form, at least 2 and at most ``floor``:
    5 for a word ten or more share, as decision 0.2 set it."""
    return min(floor, max(2, -(-daughters // 2)))


def allowed(options: list[dict], floor: int) -> list[dict]:
    best = max(o["recognised_by"] for o in options)
    kept = [o for o in options if o["recognised_by"] >= min(floor, best)]
    shortest = min(o["word_length"] for o in kept)
    kept = [{**o, "excess": max(0, round(100 * (o["word_length"] - shortest - TIE)))} for o in kept]
    return sorted(kept, key=lambda o: (o["excess"], -o["recognised_by"], o["spelling"]))[:40]


def choose(order: list[str], options: dict, senses: set, floor: int | dict[str, int], ceiling: float,
           worth: int = NEAR_WORTH) -> tuple[dict, set[str], bool]:
    """(word → its option, the words in a homophone, whether every tier of every slice is proven)."""
    from ortools.sat.python import cp_model
    chosen: dict[str, dict] = {}
    holders: dict[str, list[str]] = collections.defaultdict(list)    # a written form → the words that took it
    around: dict[tuple[Seq, Seq], list[str]] = collections.defaultdict(list)    # the sounds chosen words put there
    homophones: set[str] = set()
    used: set[tuple[str, str]] = set()
    proven = True
    over_ceiling = 0    # homophones past the ceiling, where no choice could keep under it
    for start in range(0, len(order), SLICE):
        words = order[start:start + SLICE]
        opts = {w: allowed(options[w], floor[w] if isinstance(floor, dict) else floor) for w in words}
        m = cp_model.CpModel()
        x = {(w, j): m.NewBoolVar("") for w in words for j in range(len(opts[w]))}
        clash = {w: m.NewBoolVar("") for w in words}
        locked: dict[str, cp_model.IntVar] = {}    # words already chosen that a new one would make homophones
        takers: dict[str, list[tuple[str, int]]] = collections.defaultdict(list)
        for w in words:
            m.AddExactlyOne(x[w, j] for j in range(len(opts[w])))
            for j, o in enumerate(opts[w]):
                takers[o["spelling"]].append((w, j))    # written alike is a homophone (1 January 2027)
        for seq, rivals in takers.items():
            for w, j in rivals:
                for old in holders.get(seq, ()):
                    if not alike(senses, w, old):
                        m.AddImplication(x[w, j], clash[w])
                        if old not in homophones:
                            m.AddImplication(x[w, j], locked.setdefault(old, m.NewBoolVar("")))
            for (a, i), (b, j) in combinations(rivals, 2):
                if a != b and not alike(senses, a, b):
                    m.AddBoolOr(x[a, i].Not(), x[b, j].Not(), clash[a])
                    m.AddBoolOr(x[a, i].Not(), x[b, j].Not(), clash[b])
        count = sum(clash.values()) + sum(locked.values())
        over = m.NewIntVar(0, 2 * len(words), "")
        m.Add(count <= int(ceiling / 100 * (start + len(words))) - len(homophones) + over)
        misses = []    # one term a near miss: with a word already chosen, or between two of this slice
        beside: dict[tuple[Seq, Seq], list[tuple[str, int, str]]] = collections.defaultdict(list)
        for w in words:
            for j, o in enumerate(opts[w]):
                old = 0
                for frame, sound in frames(o["sounds"]):
                    old += sum(one_apart(sound, other) for other in around.get(frame, ()))
                    beside[frame].append((w, j, sound))
                if old:
                    misses.append(old * x[w, j])
        for rivals in beside.values():
            for (a, i, s), (b, j, t) in combinations(rivals, 2):
                if a != b and one_apart(s, t):
                    misses.append(m.NewBoolVar(""))
                    m.AddBoolOr(x[a, i].Not(), x[b, j].Not(), misses[-1])
        bringing: dict[tuple[str, str], list] = collections.defaultdict(list)
        for (w, j), var in x.items():
            for pair in neighbours(opts[w][j]["sounds"]) - used:
                bringing[pair].append(var)
        fresh = []
        for pair in sorted(bringing):
            fresh.append(m.NewBoolVar(""))
            m.AddBoolOr(*bringing[pair], fresh[-1].Not())
        solver = cp_model.CpSolver()
        solver.parameters.num_workers = WORKERS
        solver.parameters.max_time_in_seconds = 20
        known = sum(opts[w][j]["recognised_by"] * var for (w, j), var in x.items())
        # The user's order, form answer 4 (1 January 2027): "recognisability -> sound pair variety -> near
        # misses", after syllables and homophones. ``worth`` was the earlier draft's price of a near miss.
        for tier in (over, sum(opts[w][j]["excess"] * var for (w, j), var in x.items()), count,
                     -known, -sum(fresh), sum(misses)):
            m.Minimize(tier)
            status = solver.Solve(m)
            if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                raise SystemExit(f"words {start + 1} on: no choice keeps homophones under {ceiling}%")
            proven &= status == cp_model.OPTIMAL
            m.Add(tier <= round(solver.ObjectiveValue()))
            if tier is over:
                over_ceiling += round(solver.ObjectiveValue())
            m.ClearHints()
            for var in x.values():
                m.AddHint(var, solver.Value(var))
        for w in words:
            pick = next(o for j, o in enumerate(opts[w]) if solver.Value(x[w, j]))
            for old in holders[pick["spelling"]]:
                if not alike(senses, w, old):
                    homophones |= {w, old}
            holders[pick["spelling"]].append(w)
            for frame, sound in frames(pick["sounds"]):
                around[frame].append(sound)
            used |= neighbours(pick["sounds"])
            chosen[w] = pick
    choose.over_ceiling = over_ceiling
    return chosen, homophones, proven


# ---- the outputs

def page(pool: dict, chosen: dict, homophones: set[str], summary: dict, shown: tuple[str, ...] = SHOWN) -> str:
    esc = html.escape
    rows = []
    for w in sorted(chosen, key=lambda w: (-pool[w]["daughters"], -pool[w]["today"], -pool[w]["count"])):
        p, o = pool[w], chosen[w]
        rows.append(
            f"<tr><td>{p['daughters']}</td><td><i>{esc(w)}</i></td><td>{esc(p['gloss'][:70])}</td><td>{p['pos']}</td>"
            f"<td><b>{esc(o['spelling'])}</b>{' ⚠' if w in homophones else ''}</td><td>{esc(', '.join(o['from'][:5]))}</td>"
            f"<td>{o['recognised_by']}</td><td class=f>{esc(' · '.join(p['first'].get(l, '–') for l in shown))}</td></tr>")
    steps = "".join(f"<tr><td>{'all 36' if c['k'] == 36 else str(c['k']) + ' or more'}</td><td>{c['meanings_with_a_word']:,}</td>"
                    f"<td>{c['words_shared']:,}</td></tr>" for c in summary["curve"] if c["k"] in (5, 10, 15, 20, 25, 30, 33, 35, 36))
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>The Bible's words and their roots</title>
<style>
:root {{ color-scheme: light dark }}
body {{ font: 15px/1.5 system-ui, sans-serif; max-width: 76rem; margin: 0 auto; padding: 1rem }}
table {{ border-collapse: collapse }} #words {{ width: 100% }}
td, th {{ padding: .25rem .6rem; border-bottom: 1px solid #8884; text-align: left; vertical-align: top }}
#words th {{ position: sticky; top: 0; background: Canvas }}
input {{ font: inherit; padding: .4rem; width: 22rem; max-width: 100% }} .f {{ opacity: .75 }}
</style></head><body>
<h1>The Bible's words and their roots</h1>
<p>Made by <code>scripts/shared_words.py</code> on {summary['made']}; do not edit by hand. The rule is decision 0.2 of
21 December 2026. No pick here is approved. Words are spelled with the letters of 1 January 2027, in which every r
sound is <i>r</i> and open and closed e and o are plain <i>e</i> and <i>o</i>.</p>
<ul>
<li><b>{summary['words']:,} words</b> of the Bible's list, small words and numerals left out. Your nine irregular verbs
({', '.join(summary['verbs_by_hand'])}) are yours, not chosen here, and no root takes one of the
{summary['taken_by_hand']} forms you picked by hand (<code>scripts/pinned_words.py</code>).</li>
<li>Homophones: <b>{summary['homophones_percent']}%</b> of them, under a ceiling of {summary['ceiling_percent']}%. They are marked ⚠.
Two words written alike count as one, even where their r or their e differs.</li>
<li>Near misses: <b>{summary['near_miss_percent']}%</b> of them are one property of one sound away from another word (as
<i>lun</i> is from <i>lum</i>, <i>p</i> from <i>b</i>). Among forms equally short and equally free of homophones, the one
more daughters recognise is taken, then the one that brings new pairs of sounds, and near misses break the last tie.</li>
<li><b>{summary['syllables_a_root']}</b> syllables a root on average; {summary['one_syllable_percent']}% have one syllable.</li>
<li>{summary['widely_shared']:,} of them are shared by ten or more daughters (decision 0.2); the rest by fewer, under the
same rule (1 January 2027).</li>
<li>Each form is the one with the fewest syllables among those half the daughters that have the word recognise
(at least 2, at most {summary['floor']}), that is,
have within one sound of theirs. The three r's count as one sound here: a daughter that rolls its r still
knows a tapped one.</li>
<li>A daughter shares a word when its form is recorded as coming from the same Latin word or, where no origin is
recorded, when it looks like the forms that are.</li>
</ul>
<h2>How much the daughters share</h2>
<table><thead><tr><th>daughters<th>meanings they have a word for<th>words they share</tr></thead><tbody>{steps}</tbody></table>
<h2>The words</h2>
<p><input id="q" placeholder="Filter: a word, a meaning, a pick" aria-label="Filter the words"></p>
<table id="words"><thead><tr><th>daughters<th>Latin word<th>meaning<th>class<th>pick<th>from<th>recognised by<th>{' · '.join(shown)}</tr></thead>
<tbody>{''.join(rows)}</tbody></table>
<script>
const rows = [...document.querySelectorAll('#words tbody tr')].map(t => [t, t.textContent.toLowerCase()]);
q.oninput = () => {{ const s = q.value.toLowerCase(); for (const [t, text] of rows) t.hidden = !text.includes(s) }};
</script></body></html>
"""


def stage(name: str, fresh: bool, make):
    path = CACHE / f"{name}.pkl"
    if path.is_file() and not fresh:
        return pickle.loads(path.read_bytes())
    print(f"{name}...", flush=True)
    made = make()
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pickle.dumps(made))
    return made


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fresh", action="store_true", help="read the sources again instead of the cached stages")
    ap.add_argument("--floor", type=int, default=FLOOR, help="daughters that must recognise a form")
    ap.add_argument("--ceiling", type=float, default=CEILING, help="homophones, percent of the words")
    ap.add_argument("--near-worth", type=int, default=NEAR_WORTH, help="daughters given up to avoid one near miss")
    ap.add_argument("--output", default=str(OUT))
    ap.add_argument("--page", default=str(PAGE), help="'-' for no page")
    ap.add_argument("--lects", help="two or more lects, comma-separated: the same rule on them alone (a two-lect "
                    "experiment), with no hand-picked words; its own cache, data/mix/<lects>.json and "
                    "docs/eval/pair_<lects>.html unless --output and --page say otherwise")
    args = ap.parse_args()
    global CACHE
    lects = tuple(args.lects.split(",")) if args.lects else tuple(LANGUAGES)
    if args.lects:
        tag = "_".join(lects)
        CACHE = CACHE / tag
        if args.output == str(OUT):
            args.output = str(ROOT / "data" / "mix" / f"{tag}.json")
        if args.page == str(PAGE):
            args.page = str(ROOT / "docs" / "eval" / f"pair_{tag}.html")
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    def read_descent() -> dict:
        with ProcessPoolExecutor(4) as ex:    # each worker holds the whole Latin dictionary
            parts = [list(lects[i::4]) for i in range(4) if lects[i::4]]
            return {l: d for part in ex.map(descent_of, parts) for l, d in part.items()}

    def read_sounds() -> dict:
        wanted: dict[str, set[tuple[str, str]]] = collections.defaultdict(set)
        for p in pool.values():
            for lect, forms in p["forms"].items():
                wanted[lect] |= {(form, p["pos"]) for form in forms}
        jobs = sorted(((l, sorted(f)) for l, f in wanted.items()), key=lambda job: -len(job[1]))
        with ProcessPoolExecutor(WORKERS) as ex:
            done = list(ex.map(sounds_of, jobs))
        print("  no reading for: " + ", ".join(f"{l} {n}" for l, _, n in done if n))
        return {l: seqs for l, seqs, _ in done}

    def read_options() -> dict:
        jobs = []
        for latin, p in pool.items():
            attested: dict[Seq, set[str]] = collections.defaultdict(set)
            for lect, forms in p["forms"].items():
                for form in forms:
                    if (form, p["pos"]) in sounds[lect]:
                        attested[sounds[lect][form, p["pos"]]].add(lect)
            if attested:
                jobs.append((latin, p["pos"], dict(attested), lects))
        inventory = sorted({s for seqs in sounds.values() for seq in seqs.values() for s in seq})
        with ProcessPoolExecutor(WORKERS, initializer=configure, initargs=(inventory,)) as ex:
            return {w: o for part in ex.map(options_of, [jobs[i::56] for i in range(56)]) for w, o in part.items()}

    descent = stage("descent", args.fresh, read_descent)
    pool, counts = stage("families", args.fresh, lambda: families(descent, lects))
    sounds = stage("sounds", args.fresh, read_sounds)
    options = stage("options", args.fresh, read_options)
    # Taken by hand first (form answer 5): the user's nine verbs are not chosen, and no root takes a form
    # the user picked for a small word, a number or a verb, unless it has no other form.
    from pinned_words import PINNED_ROOTS, PINNED_VERBS, pinned, served_by_picks
    taken = pinned() if not args.lects else {}
    by_pick = served_by_picks(pool) if not args.lects else {}    # ubi is the "where" picked by hand
    if args.lects:                          # an experiment: the rule alone
        PINNED_VERBS, PINNED_ROOTS = {}, {}
    options = {w: [o for o in opts if o["spelling"] not in taken] or opts
               for w, opts in options.items() if w not in PINNED_VERBS and w not in by_pick}
    for w, form in PINNED_ROOTS.items():    # a root the user chose over the rule's
        options[w] = [o for o in options[w] if o["spelling"] == form]
        if not options[w]:
            raise SystemExit(f"{w}: no daughter has the form picked by hand, {form}")
    senses = one_word_two_senses(pool, sounds, min(SENSE, len(lects)))
    order = sorted(options, key=lambda w: (-pool[w]["today"], -pool[w]["count"], w))
    floors = {w: floor_for(pool[w]["daughters"], args.floor) for w in order}
    chosen, homophones, proven = choose(order, options, senses, floors, args.ceiling, args.near_worth)

    n = len(chosen)
    near = near_misses({w: o["sounds"] for w, o in chosen.items()})
    summary = {
        "made": datetime.date.today().isoformat(), "words": n, "min_daughters": MIN_DAUGHTERS, "floor": args.floor,
        "ceiling_percent": args.ceiling, "homophones_percent": round(100 * len(homophones) / n, 2),
        "near_worth": args.near_worth, "near_misses": len(near), "near_miss_percent": round(100 * len({w for pair in near for w in pair}) / n, 1),
        "syllables_a_root": round(sum(o["syllables"] for o in chosen.values()) / n, 2),
        "one_syllable_percent": round(100 * sum(o["syllables"] == 1 for o in chosen.values()) / n, 1),
        "recognised_by_one_percent": round(100 * sum(o["recognised_by"] == 1 for o in chosen.values()) / n, 1),
        "recognised_by_mean": round(sum(o["recognised_by"] for o in chosen.values()) / n, 2),
        "widely_shared": sum(pool[w]["daughters"] >= WIDE for w in chosen),
        "served_by_picks": len(by_pick), "lects": list(lects), "over_ceiling": getattr(choose, "over_ceiling", 0), "proven": proven, "taken_by_hand": len(taken), "verbs_by_hand": sorted(PINNED_VERBS), **counts,
    }
    Path(args.output).write_text(json.dumps({"summary": summary, "words": {
        w: {"rank": i, "gloss": pool[w]["gloss"], "pos": pool[w]["pos"], "daughters": pool[w]["daughters"],
            "by_descent": pool[w]["by_descent"], "meanings": pool[w]["meanings"], "homophone": w in homophones,
            **{k: v for k, v in chosen[w].items() if k not in ("excess", "units")}}
        for i, w in enumerate(order, 1)}}, ensure_ascii=False, indent=1), encoding="utf-8")
    if args.page != "-":
        shown = lects if args.lects else SHOWN
        Path(args.page).write_text(page(pool, chosen, homophones, summary, shown), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "curve"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
