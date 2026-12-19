#!/usr/bin/env python3
"""The daughters' sound norms: which sounds, how many, and how often.

Vulgultra's inventory should be as realistic as any real language's: the
sounds a majority of the 36 daughters use, about as many as a typical daughter
has, each about as frequent as in the average daughter (the user, 2026-12-19).
This script measures those norms on the Swadesh grid, transcribed as prep
transcribes it, every lect weighted equally:

  inventory   a sound is in a lect's inventory if it occurs in at least
              --min-count of the lect's forms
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
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from rank_features import transcribe_grid  # noqa: E402
from smoothing import (  # noqa: E402
    NASAL_AS_SPELLED, NASAL_VOWELS, SMOOTH, SMOOTH_BY_LECT, _smooth_segments, norm_inventory, rule_for, smooth,
)
from syllable_units import kind, units  # noqa: E402
from vulgultra.phonology_constants import IPA_TO_ORTHO  # noqa: E402
from vulgultra.pipeline import gold_concepts  # noqa: E402
from vulgultra.pipeline_constants import LANGUAGES  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--min-count", type=int, default=2)
    ap.add_argument("--langs", default=None, help="comma-separated lects; default all 36")
    ap.add_argument("--json", default="data/sound_norms.json")
    ap.add_argument("--report", default="docs/eval/sound_norms.md")
    ap.add_argument("--smoothing-report", default="docs/eval/smoothing.md")
    args = ap.parse_args()

    langs = [x.strip() for x in args.langs.split(",")] if args.langs else list(LANGUAGES)
    print("Transcribing the full grid...", flush=True)
    words: dict = {}
    grid, _ = transcribe_grid(gold_concepts(langs), langs, words)

    counts: dict[str, Counter] = {lang: Counter() for lang in langs}
    forms: dict[str, int] = Counter()
    for cells in grid.values():
        for lang, seqs in cells.items():
            for seq in seqs:
                counts[lang].update(seq)
                forms[lang] += 1
    occurs_in_forms: dict[str, Counter] = {lang: Counter() for lang in langs}
    for cells in grid.values():
        for lang, seqs in cells.items():
            for seq in seqs:
                occurs_in_forms[lang].update(set(seq))

    inventory = {lang: {s for s, n in occurs_in_forms[lang].items() if n >= args.min_count} for lang in langs}
    sizes = {lang: len(inv) for lang, inv in inventory.items()}
    lects_with = Counter(s for inv in inventory.values() for s in inv)
    half = len(langs) / 2
    consensus = sorted((s for s, n in lects_with.items() if n > half), key=lambda s: (-lects_with[s], s))

    share = {lang: {s: n / sum(c.values()) for s, n in c.items()} for lang, c in counts.items() if c}
    mean_share = {s: statistics.fmean(share[lang].get(s, 0.0) for lang in share) for s in lects_with}
    covered = sum(mean_share[s] for s in consensus)
    distance = {lang: 0.5 * sum(abs(share[lang].get(s, 0.0) - mean_share[s]) for s in mean_share)
                for lang in share}

    # The same, with every lect smoothed onto the kept sounds.
    norm = norm_inventory(consensus)
    sm_counts: dict[str, Counter] = {lang: Counter() for lang in langs}
    unit_counts: dict[str, Counter] = {lang: Counter() for lang in langs}
    unit_in_forms: dict[str, Counter] = {lang: Counter() for lang in langs}
    changes: dict[tuple[str, str], Counter] = {}  # (sound, lang) -> Counter(result)
    examples: dict[tuple[str, str], list[str]] = {}
    for cid, cells in grid.items():
        for lang, seqs in cells.items():
            for k, seq in enumerate(seqs):
                sm = smooth(seq, lang, norm)
                sm_counts[lang].update(sm)
                us = units(sm)
                unit_counts[lang].update(us)
                unit_in_forms[lang].update(set(us))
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
    sm_share = {lang: {s: n / sum(c.values()) for s, n in c.items()} for lang, c in sm_counts.items() if c}
    sm_sounds = {s for v in sm_share.values() for s in v}
    sm_mean = {s: statistics.fmean(sm_share[lang].get(s, 0.0) for lang in sm_share) for s in sm_sounds}
    sm_distance = {lang: 0.5 * sum(abs(sm_share[lang].get(s, 0.0) - sm_mean[s]) for s in sm_sounds)
                   for lang in sm_share}
    left = {s: v for s, v in sm_mean.items() if s not in norm}

    # Units: diphthongs and triphthongs count as one.
    u_share = {lang: {u: n / sum(c.values()) for u, n in c.items()} for lang, c in unit_counts.items() if c}
    all_units = {u for v in u_share.values() for u in v}
    u_mean = {u: statistics.fmean(u_share[lang].get(u, 0.0) for lang in u_share) for u in all_units}
    u_distance = {lang: 0.5 * sum(abs(u_share[lang].get(u, 0.0) - u_mean[u]) for u in all_units)
                  for lang in u_share}
    target = dict(u_mean)
    nuclei = {lang: Counter(kind(u) for u in c.elements() if kind(u) != "consonant")
              for lang, c in unit_counts.items() if c}
    diph_rate = {lang: (c["diphthong"] + c["triphthong"]) / max(sum(c.values()), 1) for lang, c in nuclei.items()}
    diph_inv = {lang: {u for u, n in c.items() if n >= args.min_count and kind(u) in ("diphthong", "triphthong")}
                for lang, c in unit_in_forms.items()}
    diph_lects = Counter(u for inv in diph_inv.values() for u in inv)
    diph_consensus = sorted((u for u, n in diph_lects.items() if n > half), key=lambda u: (-diph_lects[u], u))

    out = {
        "schema": "vulgultra.sound_norms.v1",
        "min_count": args.min_count,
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
    w(f"Measured on the 213 Swadesh meanings of all {len(langs)} lects, transcribed as prep transcribes them "
      f"(with the merges of grammar.tex §2.4). A sound belongs to a lect's inventory if it occurs in at least "
      f"{args.min_count} of the lect's forms. Every lect counts equally.")
    w("")
    w(f"- A daughter's inventory has **{statistics.median(sizes.values()):g}** sounds at the median "
      f"(from {min(sizes.values())} to {max(sizes.values())}).")
    w(f"- **{len(consensus)}** sounds are in the inventories of more than half the lects. Together they are "
      f"{100 * covered:.1f}% of the average daughter's running sounds; everything else is "
      f"{100 * (1 - covered):.1f}%.")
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
    w(f"In more than half the lects (each in at least {args.min_count} forms): "
      + (", ".join(f"{u} ({diph_lects[u]})" for u in diph_consensus) or "none") + ".")
    w("")
    w("| unit | kind | lects | share of units in the average daughter |")
    w("|---|---|---:|---:|")
    for u, n in diph_lects.most_common(30):
        w(f"| {u} | {kind(u)} | {n} | {100 * u_mean.get(u, 0):.2f}% |")
    if left:
        w("")
        w("Sounds no rule smooths: " + ", ".join(f"{s} {100 * v:.2f}%" for s, v in left.items()))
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
      "of times it occurs in their Swadesh forms. A rule marked **in question** rests on an assumption "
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
        w(", ".join(f"{s} ({100 * v:.2f}% of the average daughter's sounds)" for s, v in left.items()))
    w("")
    path.write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
