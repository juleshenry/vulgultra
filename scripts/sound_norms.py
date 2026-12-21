#!/usr/bin/env python3
"""The daughters' sound norms: which sounds, how many, and how often.

Vulgultra's inventory should be as realistic as any real language's: the
sounds a majority of the 36 daughters use, about as many as a typical daughter
has, each about as frequent as in the average daughter (the user, 2026-12-19).
This script measures those norms on about 1,900 meanings: the 213 test
meanings and every meaning of the Bible's word list that at least half the
lects have a sure form for (scripts/sound_sample.py; 213 alone were too few,
the user, 2026-12-21). The forms are transcribed as prep transcribes them.
Every lect weighs the same, and in a lect every meaning weighs the same,
shared among its forms where it has several:

  inventory   a sound is in a lect's inventory if it occurs in at least
              --min-share of the lect's meanings, and in --min-count of them
  consensus   sounds in the inventories of more than half the lects
              (with two lects: the sounds both have)
  kept        the consensus plus the nasal vowels ã ẽ ĩ õ ũ (the user: tilde, as in
              Portuguese): Vulgultra's sounds
  smoothed    every lect's forms smoothed onto the kept sounds (scripts/smoothing.py),
              so Vulgultra, whose sounds are smoothed, is compared like for like
  units       consonants, vowels, diphthongs and triphthongs (scripts/syllable_units.py)
  target      each unit's mean share in the smoothed lects
  distance    how far each lect's shares are from the mean (total variation):
              the yardstick for how average a lexicon's sounds are

Writes data/sound_norms.json (read by rank_features.py --norms),
docs/eval/sound_norms.md, and docs/eval/smoothing.md: every smoothing rule with
the lects and words it changes, assumptions in question first.

    .venv/bin/python scripts/sound_norms.py
    .venv/bin/python scripts/sound_norms.py --sample test --json data/sound_norms_test213.json \\
        --report /tmp/norms.md --smoothing-report /tmp/smoothing.md     # the 213 alone, as before
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import sound_sample  # noqa: E402
from smoothing import (  # noqa: E402
    NASAL_AS_SPELLED, NASAL_VOWELS, SMOOTH, SMOOTH_BY_LECT, _smooth_segments, norm_inventory, rule_for, smooth,
)
from syllable_units import kind, units  # noqa: E402
from vulgultra.phonology_constants import IPA_TO_ORTHO  # noqa: E402
from vulgultra.pipeline_constants import LANGUAGES  # noqa: E402


def measure(grid: dict, langs: list[str], split=lambda seq, lang: seq) -> tuple[dict, dict, Counter]:
    """→ sound counts, meanings each sound occurs in, and meanings, by lect; a meaning's forms
    share its one vote. ``split`` turns a form into what is counted (its sounds, or its units)."""
    counts: dict[str, Counter] = {lang: Counter() for lang in langs}
    occurs: dict[str, Counter] = {lang: Counter() for lang in langs}
    meanings: Counter = Counter()
    for cells in grid.values():
        for lang, seqs in cells.items():
            meanings[lang] += 1
            for seq in seqs:
                parts = split(seq, lang)
                for x in parts:
                    counts[lang][x] += 1 / len(seqs)
                for x in set(parts):
                    occurs[lang][x] += 1 / len(seqs)
    return counts, occurs, meanings


def average(counts: dict[str, Counter]) -> tuple[dict, dict]:
    """→ each lect's shares, and their mean over the lects."""
    share = {lang: {s: n / sum(c.values()) for s, n in c.items()} for lang, c in counts.items() if c}
    sounds = {s for v in share.values() for s in v}
    return share, {s: statistics.fmean(share[lang].get(s, 0.0) for lang in share) for s in sounds}


def apart(a: dict, b: dict) -> float:
    return 0.5 * sum(abs(a.get(s, 0.0) - b.get(s, 0.0)) for s in set(a) | set(b))


def halves(grid: dict, langs: list[str], times: int = 10) -> float:
    """How far apart the averages of two random halves of the meanings are: the sample's own noise."""
    rng, ids, out = random.Random(0), sorted(grid), []
    for _ in range(times):
        rng.shuffle(ids)
        half = len(ids) // 2
        a, b = ({i: grid[i] for i in part} for part in (ids[:half], ids[half:]))
        out.append(apart(average(measure(a, langs)[0])[1], average(measure(b, langs)[0])[1]))
    return statistics.fmean(out)


def unsmoothed(left: dict[str, float]) -> str:
    """The sounds without a rule, those of 1 in 10,000 sounds or more by name."""
    named = sorted((s for s, v in left.items() if v >= 1e-4), key=lambda s: -left[s])
    rest = len(left) - len(named)
    text = ", ".join(f"{s} {100 * left[s]:.2f}%" for s in named)
    return text + (f"{' and ' if named else ''}{rest} rarer than 0.01%" if rest else "")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", choices=("lexicon", "test"), default="lexicon",
                    help="lexicon: the test meanings and the Bible's; test: the 213 test meanings alone")
    ap.add_argument("--min-count", type=int, default=2)
    ap.add_argument("--min-share", type=float, default=None,
                    help="share of a lect's meanings a sound must occur in (default 0.01; 0 with --sample test)")
    ap.add_argument("--langs", default=None, help="comma-separated lects; default all 36")
    ap.add_argument("--json", default="data/sound_norms.json")
    ap.add_argument("--report", default="docs/eval/sound_norms.md")
    ap.add_argument("--smoothing-report", default="docs/eval/smoothing.md")
    args = ap.parse_args()

    langs = [x.strip() for x in args.langs.split(",")] if args.langs else list(LANGUAGES)
    min_share = args.min_share if args.min_share is not None else (0.01 if args.sample == "lexicon" else 0.0)
    grid, words, tests, left_out = sound_sample.load(langs, args.sample)

    counts, occurs, meanings = measure(grid, langs)

    def enough(n: float, lang: str) -> bool:
        return n + 1e-9 >= max(args.min_count, min_share * meanings[lang])

    inventory = {lang: {s for s, n in occurs[lang].items() if enough(n, lang)} for lang in langs}
    sizes = {lang: len(inv) for lang, inv in inventory.items()}
    lects_with = Counter(s for inv in inventory.values() for s in inv)
    half = len(langs) / 2
    consensus = sorted((s for s, n in lects_with.items() if n > half), key=lambda s: (-lects_with[s], s))

    share, mean_share = average(counts)
    covered = sum(mean_share[s] for s in consensus)
    distance = {lang: apart(share[lang], mean_share) for lang in share}

    test_grid = {cid: cells for cid, cells in grid.items() if cid in tests}
    test_mean = average(measure(test_grid, langs)[0])[1]
    noise = {"sample": halves(grid, langs), "test": halves(test_grid, langs)}

    # The same, with every lect smoothed onto the kept sounds.
    norm = norm_inventory(consensus)
    smoothed: dict = {}
    changes: dict[tuple[str, str], Counter] = {}  # (sound, lang) -> Counter(result)
    examples: dict[tuple[str, str], list[str]] = {}
    for cid, cells in grid.items():
        for lang, seqs in cells.items():
            for k, seq in enumerate(seqs):
                sm = smooth(seq, lang, norm)
                smoothed.setdefault(cid, {}).setdefault(lang, []).append(sm)
                pre = _smooth_segments(seq, lang, norm, 0)
                if pre != sm:
                    n = sum(x in NASAL_VOWELS for x in pre) - sum(x in NASAL_VOWELS for x in sm)
                    changes.setdefault(("nasal vowel", lang), Counter())["vowel + n/m"] += max(n, 1)
                    ex = examples.setdefault(("nasal vowel", lang), [])
                    if len(ex) < 2:
                        ex.append(f"*{words[cid][lang][k]}* {''.join(seq)} → {''.join(sm)}")
                for p in set(seq):
                    r = _smooth_segments([p], lang, norm, 0)  # the nasal rule is counted above
                    if r != [p]:
                        changes.setdefault((p, lang), Counter())[" ".join(r) or "∅"] += seq.count(p)
                        ex = examples.setdefault((p, lang), [])
                        if len(ex) < 2:
                            ex.append(f"*{words[cid][lang][k]}* {''.join(seq)} → {''.join(sm)}")
    sm_share, sm_mean = average(measure(smoothed, langs)[0])
    sm_distance = {lang: apart(sm_share[lang], sm_mean) for lang in sm_share}
    left = {s: v for s, v in sm_mean.items() if s not in norm}

    # Units: diphthongs and triphthongs count as one.
    unit_counts, unit_occurs, _ = measure(smoothed, langs, lambda seq, _lang: units(seq))
    u_share, u_mean = average(unit_counts)
    u_distance = {lang: apart(u_share[lang], u_mean) for lang in u_share}
    target = dict(u_mean)
    nuclei: dict[str, Counter] = {}
    for lang, c in unit_counts.items():
        for u, n in c.items():
            if kind(u) != "consonant":
                nuclei.setdefault(lang, Counter())[kind(u)] += n
    diph_rate = {lang: (c["diphthong"] + c["triphthong"]) / sum(c.values()) for lang, c in nuclei.items()}
    diph_inv = {lang: {u for u, n in c.items() if enough(n, lang) and kind(u) in ("diphthong", "triphthong")}
                for lang, c in unit_occurs.items()}
    diph_lects = Counter(u for inv in diph_inv.values() for u in inv)
    diph_consensus = sorted((u for u, n in diph_lects.items() if n > half), key=lambda u: (-diph_lects[u], u))

    out = {
        "schema": "vulgultra.sound_norms.v1",
        "min_count": args.min_count,
        "min_share": min_share,
        "sample": {"name": args.sample, "meanings": len(grid), "test_meanings": len(tests),
                   "meanings_by_lect": dict(meanings), "forms": sum(len(x) for c in grid.values() for x in c.values()),
                   "forms_left_out": dict(left_out), "noise": noise},
        "lects": len(langs),
        "inventory_size": {"median": statistics.median(sizes.values()), "min": min(sizes.values()),
                           "max": max(sizes.values()), "by_lect": sizes},
        "consensus": consensus,
        "inventory": sorted(norm, key=lambda s: (s not in consensus, consensus.index(s) if s in consensus else 0, s)),
        "lects_with": dict(lects_with.most_common()),
        "mean_share": dict(sorted(mean_share.items(), key=lambda kv: -kv[1])),
        "unit_target_share": dict(sorted(target.items(), key=lambda kv: -kv[1])),
        "unit_distance_from_mean": dict(sorted(u_distance.items(), key=lambda kv: kv[1])),
        "diphthong_rate": dict(sorted(diph_rate.items(), key=lambda kv: kv[1])),
        "diphthong_consensus": diph_consensus,
        "share_outside_consensus": 1 - covered,
        "distance_from_mean": dict(sorted(distance.items(), key=lambda kv: kv[1])),
        "smoothed_mean_share": dict(sorted(sm_mean.items(), key=lambda kv: -kv[1])),
        "smoothed_distance_from_mean": dict(sorted(sm_distance.items(), key=lambda kv: kv[1])),
        "smoothed_left_outside": left,
        "share_by_lect": {lang: dict(sorted(v.items(), key=lambda kv: -kv[1])) for lang, v in share.items()},
    }
    (ROOT / args.json).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    L: list[str] = []
    w = L.append
    w("<!-- GENERATED by scripts/sound_norms.py; do not edit by hand. -->")
    w("# The daughters' sound norms")
    w("")
    n_forms = sum(len(x) for c in grid.values() for x in c.values())
    bar = (f"at least {100 * min_share:g} in 100 of the lect's meanings" if min_share
           else f"at least {args.min_count} of the lect's meanings")
    if args.sample == "lexicon":
        fewest = sorted(langs, key=lambda lang: meanings[lang])[:5]
        w(f"Measured on **{len(grid):,} meanings** in all {len(langs)} lects ({n_forms:,} forms): the {len(tests)} test "
          f"meanings, and the {len(grid) - len(tests):,} content words of the Bible's word list that at least "
          f"{sound_sample.MIN_LECTS} lects have a sure form for (`scripts/sound_sample.py`). A lect has "
          f"{statistics.median(meanings.values()):,.0f} of them at the median; the fewest are "
          + ", ".join(f"{lang} {meanings[lang]}" for lang in fewest) + ".")
        w("")
        w(f"The forms are transcribed as prep transcribes them (with the merges of grammar.tex §2.4). A sound belongs "
          f"to a lect's inventory if it occurs in {bar}. Every lect counts equally, and so does every meaning in a "
          "lect, however many forms it has.")
    else:
        w(f"Measured on the {len(tests)} test meanings of all {len(langs)} lects, transcribed as prep transcribes them "
          f"(with the merges of grammar.tex §2.4). A sound belongs to a lect's inventory if it occurs in {bar}. "
          "Every lect counts equally.")
    w("")
    w(f"- A daughter's inventory has **{statistics.median(sizes.values()):g}** sounds at the median "
      f"(from {min(sizes.values())} to {max(sizes.values())}).")
    w(f"- **{len(consensus)}** sounds are in the inventories of more than half the lects. Together they are "
      f"{100 * covered:.1f}% of the average daughter's running sounds; everything else is "
      f"{100 * (1 - covered):.1f}%.")
    if args.sample == "lexicon":
        moved = sorted(mean_share, key=lambda x: -abs(mean_share[x] - test_mean.get(x, 0.0)))[:6]
        w(f"- **How far the sample can be trusted:** the averages of two random halves of these meanings are "
          f"{100 * noise['sample']:.1f}% apart. For the {len(tests)} test meanings alone, which this page used until "
          f"21 December 2026, it is {100 * noise['test']:.1f}%.")
        w("- **What the larger sample moved most:** " + ", ".join(
            f"{x} {100 * test_mean.get(x, 0.0):.1f}% → {100 * mean_share[x]:.1f}%" for x in moved) + ".")
    w("")
    w("## Sounds in more than half the lects")
    w("")
    w("| sound | letter today | lects | share in the average daughter |")
    w("|---|---|---:|---:|")
    for s in consensus:
        w(f"| {s} | {IPA_TO_ORTHO.get(s, '—')} | {lects_with[s]} | {100 * mean_share[s]:.1f}% |")
    w("")
    w("## The rest")
    w("")
    w("| sound | lects | share in the average daughter |")
    w("|---|---:|---:|")
    for s, n in lects_with.most_common():
        if s not in consensus:
            w(f"| {s} | {n} | {100 * mean_share[s]:.2f}% |")
    w("")
    w("## Inventory size by lect")
    w("")
    w(", ".join(f"{lang} {sizes[lang]}" for lang in langs))
    w("")
    w("## How far each lect is from the average")
    w("")
    w("Total variation distance between a lect's sound shares and the mean shares (0 = exactly average, "
      "1 = nothing in common). The yardstick for Vulgultra: a lexicon is as average as a real daughter "
      "when its distance is within this range.")
    w("")
    w(", ".join(f"{lang} {d:.3f}" for lang, d in sorted(distance.items(), key=lambda kv: kv[1])))
    w("")
    w("## The same, after smoothing")
    w("")
    w("Every lect's forms smoothed onto the consensus sounds plus the nasal vowels ã ẽ ĩ õ ũ by "
      "`scripts/smoothing.py` ([smoothing.md](smoothing.md) lists every rule), and each lect's distance from "
      "the mean of the smoothed lects, counting a diphthong or triphthong as one unit. Vulgultra's roots are "
      "smoothed and counted the same way, so this is the like-for-like yardstick; the sound-share tier aims "
      "at this mean.")
    w("")
    w(", ".join(f"{lang} {d:.3f}" for lang, d in sorted(u_distance.items(), key=lambda kv: kv[1])))
    w("")
    w("## Diphthongs and triphthongs")
    w("")
    rates = sorted(diph_rate.values())
    w(f"Share of a lect's syllable nuclei (after smoothing) that are diphthongs or triphthongs: "
      f"{100 * statistics.median(rates):.1f}% at the median, from {100 * rates[0]:.1f}% "
      f"({min(diph_rate, key=diph_rate.get)}) to {100 * rates[-1]:.1f}% ({max(diph_rate, key=diph_rate.get)}). "
      f"A glide between two vowels is an onset consonant, not part of a diphthong.")
    w("")
    w(f"In more than half the lects (each in {bar}): "
      + (", ".join(f"{u} ({diph_lects[u]})" for u in diph_consensus) or "none") + ".")
    w("")
    w("| unit | kind | lects | share of units in the average daughter |")
    w("|---|---|---:|---:|")
    for u, n in diph_lects.most_common(30):
        w(f"| {u} | {kind(u)} | {n} | {100 * u_mean.get(u, 0):.2f}% |")
    if left:
        w("")
        w("Sounds no rule smooths: " + unsmoothed(left) + ".")
    w("")
    (ROOT / args.report).write_text("\n".join(L), encoding="utf-8")
    write_smoothing_report(ROOT / args.smoothing_report, langs, consensus, norm, changes, examples, left)
    print(f"median inventory {statistics.median(sizes.values()):g}; consensus {len(consensus)}: {' '.join(consensus)}")
    print(f"outside consensus: {100 * (1 - covered):.1f}% of the average daughter's sounds")


def write_smoothing_report(path: Path, langs, consensus, norm, changes, examples, left) -> None:
    """Every rule that changes a sound under this norm, assumptions in question first."""
    rows = []  # (in_question, sound, by_lect, lects->counter)
    by_sound: dict[tuple[str, bool], dict[str, Counter]] = {}
    for (p, lang), res in changes.items():
        by_lect = p in SMOOTH_BY_LECT.get(lang, {})
        by_sound.setdefault((p, by_lect), {})[lang] = res
    for (p, by_lect), per_lang in by_sound.items():
        if p == "nasal vowel":
            rule = NASAL_AS_SPELLED
        else:
            rule = rule_for(p, next(iter(per_lang))) if by_lect else SMOOTH[p]
        rows.append((not rule.check, -sum(sum(c.values()) for c in per_lang.values()), p, by_lect, rule, per_lang))
    rows.sort(key=lambda r: (r[0], r[3], r[1]))
    unused = sorted(p for p in SMOOTH if not any(k[0] == p and not k[1] for k in by_sound))

    L: list[str] = []
    w = L.append
    w("<!-- GENERATED by scripts/sound_norms.py from scripts/smoothing.py; do not edit by hand. -->")
    w("# Smoothing: every rule, with the lects and words it changes")
    w("")
    w(f"DRAFT for combing by hand. Vulgultra keeps the {len(consensus)} sounds more than half of the "
      f"{len(langs)} lects use, plus the nasal vowels ã ẽ ĩ õ ũ (written with a tilde, as in Portuguese, "
      "never vowel + n). Every other sound is smoothed onto a kept one by the rule below; the table "
      "itself is `scripts/smoothing.py`, and nothing in the transcriber or the spec changes until it is "
      "approved.")
    w("")
    w(f"Kept: {' '.join(sorted(norm))}.")
    w("")
    w("Each rule: the sound, what it becomes here, the ground, and the lects it changes with the number "
      "of times it occurs in their forms ([sound_norms.md](sound_norms.md) says which). A rule marked **in question** rests on an assumption "
      "that is not settled; its note gives the alternative. *Reverse VL* restores the Latin sound the "
      "daughter's sound came from.")
    current = None
    for in_q_not, _n, p, by_lect, rule, per_lang in rows:
        section = ("Assumptions in question" if not in_q_not else "Firm rules") + (" (one lect group)" if by_lect else "")
        if section != current:
            w("")
            w(f"## {section}")
            current = section
        results = Counter()
        for c in per_lang.values():
            results.update(c)
        res_txt = " / ".join(results)
        total = sum(results.values())
        w("")
        w(f"### {p} → {res_txt}" + (f" ({', '.join(sorted(per_lang))} only)" if by_lect else ""))
        w("")
        w(f"- **Ground:** {rule.ground}.")
        if rule.check:
            w(f"- **In question:** {rule.check}.")
        if len(rule.alts) > 1:
            w("- **Order of preference:** " + ", then ".join(" ".join(a) or "∅" for a in rule.alts)
              + " (the first whose sounds are all kept).")
        w(f"- **Changes** {total} occurrences in {len(per_lang)} lects: "
          + ", ".join(f"{lang} {sum(c.values())}" for lang, c in
                      sorted(per_lang.items(), key=lambda kv: -sum(kv[1].values()))) + ".")
        ex = [f"{lang} {e}" for lang in sorted(per_lang, key=lambda l: -sum(per_lang[l].values()))
              for e in examples.get((p, lang), [])[:1]]
        w("- **Examples:** " + "; ".join(ex[:6]) + ".")
    w("")
    w("## Rules that change nothing under this norm")
    w("")
    w("Their sound is kept (it is in the norm) or never occurs: " + ", ".join(unused) + ".")
    if left:
        w("")
        w("## Sounds no rule smooths")
        w("")
        w("Share of the average daughter's sounds: " + unsmoothed(left) + ".")
    w("")
    path.write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
