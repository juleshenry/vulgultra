#!/usr/bin/env python3
"""Measure what each ranking tier of the root anneal would use (decision 0.2).

Reads prep's σ-shortlist and the full aligned grid, and writes one option per
distinct shortest form of each meaning, with every lect that attests it:

  support    lects with a form, of any length, within ``--radius`` sounds of it
  phones     its number of sounds
  unspelled  its sounds with no letter in the present spelling map

The output feeds ``vulgultra-cli/examples/anneal_ranked.rs`` and
``scripts/anneal_exact.py``. Nothing here picks a root, and the pipeline's own
files are not changed.

    .venv/bin/python scripts/rank_features.py
    .venv/bin/python scripts/rank_features.py --langs es,pt \\
        --candidates data/candidates_espt.json --output data/candidates_ranked_espt.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import unicodedata
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from vulgultra.g2p import transcribe_and_repair  # noqa: E402
from vulgultra.grid import form_records  # noqa: E402
from vulgultra.morphology_constants import ARTICLES, COPULA_PRS  # noqa: E402
from vulgultra.phonology import (  # noqa: E402
    IPA_TO_ORTHO, configure_inventory, count_syllables, count_violations, from_orthography,
    phonemic_edit_distance, to_letters, to_orthography,
)
from smoothing import NASAL_VOWELS, norm_inventory, smooth, spell  # noqa: E402
from syllable_units import units  # noqa: E402
from vulgultra.pipeline import gold_concepts  # noqa: E402
from vulgultra.pipeline_constants import LANGUAGES  # noqa: E402
from vulgultra.word_length import MEASURES, measure as length_measure, words_built  # noqa: E402

SCHEMA = "vulgultra.ranked_candidates.v1"


def transcribe_grid(concepts: dict, langs: list[str], words: dict | None = None) -> tuple[dict, Counter]:
    """Every grid form of every wanted lect, transcribed as prep does it.

    If ``words`` is given, it is filled with the written forms, aligned with
    the sequences: words[cid][lang][k] is the word of out[cid][lang][k]."""
    out: dict[str, dict[str, list[list[str]]]] = {}
    rejected: Counter[str] = Counter()
    for cid, cells in concepts.items():
        meta = cells.get("__meta__", {})
        pos = str(meta.get("pos") or "") if isinstance(meta, dict) else ""
        for lang, raw in cells.items():
            if lang == "__meta__" or lang not in langs:
                continue
            for record in form_records(raw):
                try:
                    _ipa, seq = transcribe_and_repair(record["form"], lang, pos)
                except Exception:
                    rejected[lang] += 1
                    continue
                if seq:
                    out.setdefault(cid, {}).setdefault(lang, []).append(seq)
                    if words is not None:
                        words.setdefault(cid, {}).setdefault(lang, []).append(record["form"])
    return out, rejected


def alphabet_key(seq: list[str], smoothed: bool) -> str:
    """Where a form stands among equal forms: its sounds in the tables' notation
    (a smoothed form's nasal vowels as their tilde letters, as they were spelled
    when the order was first set)."""
    if not smoothed:
        return to_letters(seq)
    return "".join(unicodedata.normalize("NFC", p) if p in NASAL_VOWELS else to_letters([p]) for p in seq)


def reserved_forms() -> list[dict]:
    """Closed-class forms already in the spec (placeholders until step 2)."""
    # ``meaning`` is the grid meaning the small word stands for: the grid's own
    # article or copula is that word, not its homophone.
    rows = [(form, f"article {cell}", "def_art") for cell, form in ARTICLES.items()]
    rows += [(form, f"copula {cell}", "copula") for cell, form in COPULA_PRS.items()]
    return [
        {"form": form, "phonemes": from_orthography(form), "what": what, "meaning": meaning}
        for form, what, meaning in sorted(rows)
    ]


def build(args: argparse.Namespace) -> dict:
    langs = [x.strip() for x in args.langs.split(",") if x.strip()] if args.langs else list(LANGUAGES)
    order = {lang: i for i, lang in enumerate(LANGUAGES)}
    cand_path = Path(args.candidates)
    raw = json.loads(cand_path.read_text(encoding="utf-8"))

    print(f"Transcribing the full grid for {len(langs)} lects...", flush=True)
    grid, rejected = transcribe_grid(gold_concepts(langs, getattr(args, "bible_grid", None)), langs)
    if rejected:
        print("  rejected by G2P: " + ", ".join(f"{k} {v}" for k, v in rejected.most_common()))
    # Prep configures the inventory from the whole grid before counting syllables.
    configure_inventory({p for cells in grid.values() for seqs in cells.values() for s in seqs for p in s})

    # Optional: smooth every sound outside the daughters' norm (scripts/smoothing.py).
    norm_set: set[str] | None = None
    norm_out: dict = {}
    if args.norms:
        norms = json.loads(Path(args.norms).read_text(encoding="utf-8"))
        norm_set = norm_inventory(norms["consensus"])
        # The sound-share tier counts units: a diphthong or triphthong is one.
        targets = norms["unit_target_share"]
        norm_out = {
            "source": args.norms,
            "consensus": norms["consensus"],
            "inventory": sorted(norm_set),
            "units": True,
            "targets_per_mille": {s: round(1000 * v) for s, v in targets.items() if round(1000 * v) > 0},
        }
    # What "shortest" counts: the bare root, or the words built on it.
    length = length_measure(args.measure, langs, args.tolerance)
    raw_grid = grid
    if norm_set is not None:
        grid = {cid: {lang: [smooth(s, lang, norm_set) for s in seqs] for lang, seqs in cells.items()}
                for cid, cells in raw_grid.items()}
    left_outside: Counter[str] = Counter()

    mismatched = 0
    concepts_out: dict[str, dict] = {}
    for cid, rows in sorted(raw["concepts"].items()):
        if not rows:
            continue
        rows = [dict(r) for r in rows]
        for r in rows:
            seq0 = r["vulgultra_phonemes"]
            if tuple(seq0) not in {tuple(s) for s in raw_grid.get(cid, {}).get(r["source_lang"], [])}:
                mismatched += 1
            r["before"] = r["orthography"]
            if norm_set is not None:
                seq = smooth(seq0, r["source_lang"], norm_set)
                left_outside.update(p for p in seq if p not in norm_set)
                r["vulgultra_phonemes"] = seq
                r["orthography"] = spell(seq)
                r["syllables"] = count_syllables(seq)
                r["violations"] = count_violations(seq)
        # The lects that attest a form: they say what its last sound is (inflection.theme).
        attested: dict[tuple[str, ...], set[str]] = {}
        for r in rows:
            attested.setdefault(tuple(r["vulgultra_phonemes"]), set()).add(r["source_lang"])
        for r in rows:
            r["length"] = (r["syllables"] if args.measure == "root"
                           else length(r["vulgultra_phonemes"], r.get("pos", ""), cid,
                                       attested[tuple(r["vulgultra_phonemes"])]))
        # A form stays while it is legal as the best and no more than the slack longer.
        slack = length.slack(rows[0].get("pos", ""), cid)
        fewest, shortest = min((r["violations"], r["length"]) for r in rows)
        grouped: dict[tuple[str, ...], dict] = {}
        for r in rows:
            if r["violations"] != fewest or r["length"] > shortest + slack:
                continue
            seq = tuple(r["vulgultra_phonemes"])
            opt = grouped.setdefault(seq, {
                "phonemes": list(seq),
                "orthography": r["orthography"],
                "ipa": r["ipa"],
                "syllables": r["syllables"],
                "violations": r["violations"],
                "sources": [],
                **({} if args.measure == "root" else {"word_syllables": r["length"]}),
            })
            opt["sources"].append({
                "lang": r["source_lang"], "word": r["source_word"], "ipa": r["ipa"],
                "evidence": r.get("evidence", ""), "relation": r.get("relation", "direct"),
                "before": r["before"],
            })
        options = []
        for seq, opt in grouped.items():
            opt["sources"].sort(key=lambda s: (order.get(s["lang"], 99), s["word"]))
            opt["ipa"] = opt["sources"][0]["ipa"]
            near = sorted(
                (lang for lang, seqs in grid.get(cid, {}).items()
                 if any(phonemic_edit_distance(list(seq), s) <= args.radius for s in seqs)),
                key=lambda x: order.get(x, 99),
            )
            for src in opt["sources"]:  # an option always supports itself
                if src["lang"] not in near:
                    near.append(src["lang"])
            opt["support"] = len(near)
            opt["support_lects"] = near
            opt["unspelled"] = sorted({p for p in seq if p not in IPA_TO_ORTHO and p not in NASAL_VOWELS})
            if norm_set is not None:
                opt["units"] = units(list(seq))
            options.append(opt)
        # The order of the last tier ("alphabet", a free choice): by the sounds, one
        # letter each, so that a change of spelling cannot change which form wins.
        options.sort(key=lambda o: (alphabet_key(o["phonemes"], norm_set is not None),
                                    order.get(o["sources"][0]["lang"], 99)))
        # Each lect's shortest form, legal or not: for comparisons such as "always Spanish".
        lect_syllables = {
            lang: min(count_syllables(s) for s in seqs)
            for lang, seqs in sorted(raw_grid.get(cid, {}).items(), key=lambda kv: order.get(kv[0], 99))
        }
        concepts_out[cid] = {"pos": rows[0].get("pos", ""), "weight": 1, "options": options,
                             "lect_syllables": lect_syllables}
        if args.measure != "root":
            # The same comparison in words: each lect's shortest form as this measure counts it.
            pos = rows[0].get("pos", "")
            concepts_out[cid]["words_built"] = words_built(pos, cid, langs)
            concepts_out[cid]["slack"] = slack
            concepts_out[cid]["lect_word_syllables"] = {
                lang: min(length(s, pos, cid, (lang,)) for s in seqs)
                for lang, seqs in sorted(grid.get(cid, {}).items(), key=lambda kv: order.get(kv[0], 99))
            }

    if mismatched:
        print(f"  warning: {mismatched} shortlisted forms differ from this script's transcription")
    if left_outside:
        print("  warning: sounds still outside the norm (no rule): "
              + ", ".join(f"{p} {n}" for p, n in left_outside.most_common()))

    pins = json.loads(Path(args.pins).read_text(encoding="utf-8")) if args.pins else {}
    catalog = raw["ending_catalog"]
    if args.catalog_langs:
        # A demo on a few lects keeps only their attested tables: no other
        # lect's, and not the productive grid-inventory table either.
        keep = {x.strip() for x in args.catalog_langs.split(",") if x.strip()}
        catalog = dict(catalog)
        catalog["verb_blocks"] = {k: v for k, v in catalog["verb_blocks"].items() if k in keep}
        catalog["noun_blocks"] = {
            k: v for k, v in catalog["noun_blocks"].items()
            if k.startswith("lect:") and k.split(":", 1)[1] in keep
        }
    return {
        "schema": SCHEMA,
        "source": {
            "candidates": str(cand_path),
            "candidates_sha256_16": hashlib.sha256(cand_path.read_bytes()).hexdigest()[:16],
            "langs": langs,
            "radius": args.radius,
            "catalog_langs": args.catalog_langs or "all",
            "smoothed_to_norm": bool(args.norms),
            "reserved": args.reserved,
            "measure": args.measure,
            "tolerance": length.tolerance,
            **({"bible_grid": args.bible_grid} if getattr(args, "bible_grid", None) else {}),
        },
        "lang_order": [lang for lang in LANGUAGES if lang in langs],
        "reserved": reserved_forms() if args.reserved == "spec" else [],
        "norm": norm_out,
        "pins": pins,
        "concepts": concepts_out,
        "ending_catalog": catalog,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--candidates", default="data/candidates.json")
    parser.add_argument("--output", default="data/candidates_ranked.json")
    parser.add_argument("--langs", default=None, help="comma-separated lects; default all 36")
    parser.add_argument("--radius", type=int, default=1, help="sounds of difference that still count as support")
    parser.add_argument("--pins", default=None, help="JSON object: concept id -> orthography of the approved root")
    parser.add_argument("--norms", default=None,
                        help="sound_norms.py output: smooth every sound outside its consensus (DRAFT)")
    parser.add_argument("--reserved", choices=("none", "spec"), default="none",
                        help="small words a root must not equal: none (default; the grid's own article and "
                             "copula are meanings like any other) or the spec's placeholder article and copula")
    parser.add_argument("--measure", choices=MEASURES, default="root",
                        help="what the shortlist counts as shortest: the bare root (default), or every "
                             "word the lects' endings build on it (vulgultra/word_length.py)")
    parser.add_argument("--tolerance", type=float, default=None,
                        help="with --measure word: how much longer than the shortest a form's words may "
                             "be, in syllables a word, and stay (default 0.25; 0 for the exact total)")
    parser.add_argument("--bible-grid", default=None,
                        help="the Bible grid prep merged (prep --bible-grid), so support is read on the same "
                             "rows; default data/bible/concept_grid.json when it exists")
    parser.add_argument("--catalog-langs", default=None,
                        help="keep only these lects' ending tables (e.g. es,pt for a two-lect demo)")
    args = parser.parse_args()
    out = build(args)
    Path(args.output).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    n_opt = sum(len(c["options"]) for c in out["concepts"].values())
    multi = sum(1 for c in out["concepts"].values() if len(c["options"]) > 1)
    print(f"Wrote {args.output}: {len(out['concepts'])} meanings, {n_opt} distinct shortest forms, "
          f"{multi} meanings with a choice")


if __name__ == "__main__":
    main()
