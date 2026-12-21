#!/usr/bin/env python3
"""Portugespanhol: the root method run on Spanish and Portuguese only.

Material for the white paper's section on a two-lect mixture.

Sounds: every sound is smoothed onto the sounds Spanish and Portuguese share,
plus the nasal vowels ã ẽ ĩ õ ũ, written with a tilde as in Portuguese
(scripts/smoothing.py; norm from scripts/sound_norms.py --langs es,pt).

Roots: per meaning, the shorter of the two forms; among equally short forms,
the ranked tie-break of decision 0.2 in the order variant N1 of
docs/eval/root_selection.md uses: homophones, fewer sounds, recognisability,
sound shares, alphabet.

Grammar: none is invented. Until one is picked from the sources, every word of
a sample sentence is the real inflected word (article, verb ending, pronoun,
adjective agreement and all) of the language its meaning's root comes from,
smoothed like the roots. Where both languages give the root, the word is the
shorter of the two inflected words.

    .venv/bin/python -m vulgultra.pipeline prep --langs es,pt \\
        --output data/candidates_espt.json --grid-output data/concept_grid_espt.json
    .venv/bin/python scripts/sound_norms.py --langs es,pt --json data/sound_norms_espt.json \\
        --report /dev/null --smoothing-report /dev/null
    .venv/bin/python scripts/rank_features.py --langs es,pt --catalog-langs es,pt \\
        --norms data/sound_norms_espt.json \\
        --candidates data/candidates_espt.json --output data/candidates_ranked_espt.json
    (cd vulgultra-cli && cargo run --release --example anneal_ranked -- --inventory average \\
        --order hom,phones,support,inv,last \\
        -i ../data/candidates_ranked_espt.json -o ../data/lexicon_espt.json)
    .venv/bin/python scripts/portugespanhol.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from smoothing import NASAL_VOWELS, smooth, spell  # noqa: E402
from syllable_units import kind, units  # noqa: E402
from vulgultra.g2p import transcribe_and_repair  # noqa: E402
from vulgultra.phonology import count_syllables  # noqa: E402
from portugespanhol_sentences import SENTENCES  # noqa: E402
from vulgultra.romance_swadesh import concepts as swadesh_concepts  # noqa: E402

DECIDED = {
    "only shortest form": "shorter, or the same in both",
    "hom": "avoids a homophone",
    "support": "closer to the other language",
    "phones": "fewer sounds",
    "inv": "closer to the average sound shares",
    "last": "alphabet (free choice)",
    "exact tie": "tie",
    "pin": "pinned",
}

# eSpeak can read a word of one letter as the letter's name: Portuguese é comes
# out as "é agudo" [ɛjaɡudu]. These are the words themselves. Other one-letter
# words are left to the transcriber, whose reading of them is not stable (o has
# come out [ɔ] in one run and [u] in another; reported, as it reaches the grid
# through prep).
LONE_LETTERS = {("pt", "é"): ["ɛ"], ("pt", "e"): ["i"]}


def origin(root: dict) -> str:
    langs = [s["lang"] for s in root["sources"]]
    return "es = pt" if set(langs) >= {"es", "pt"} else "/".join(dict.fromkeys(langs))


def transcribe(word: str, lang: str, pos: str) -> list[str]:
    w = word.lower().strip(".,;:!?¡¿")
    if (lang, w) in LONE_LETTERS:
        return list(LONE_LETTERS[(lang, w)])
    return transcribe_and_repair(w, lang, pos)[1]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ranked", default="data/candidates_ranked_espt.json")
    ap.add_argument("--lexicon", default="data/lexicon_espt.json")
    ap.add_argument("--norms", default="data/sound_norms_espt.json")
    ap.add_argument("--output", default="docs/eval/portugespanhol.md")
    args = ap.parse_args()

    ranked = json.loads((ROOT / args.ranked).read_text(encoding="utf-8"))
    lex = json.loads((ROOT / args.lexicon).read_text(encoding="utf-8"))
    nm = json.loads((ROOT / args.norms).read_text(encoding="utf-8"))
    if ranked["source"]["langs"] != ["es", "pt"]:
        raise SystemExit(f"{args.ranked} is not a Spanish+Portuguese grid: {ranked['source']['langs']}")
    norm = ranked.get("norm") or {}
    if not norm.get("units"):
        raise SystemExit(f"{args.ranked} was not smoothed with this norm (rank_features.py --norms)")
    kept = set(norm["inventory"])
    # One r after smoothing: write it r on this page (decision 0.1 is still open).
    extra = {"ɾ": "r"} if "ɾ" in kept and "r" not in kept else {}

    def sp(seq: list[str]) -> str:
        return spell(seq, extra)

    gold = {row["id"]: row for row in swadesh_concepts()}
    roots = lex["roots"]
    ids = sorted(roots)

    # Syllables: the mixture against always-Spanish and always-Portuguese.
    both = [c for c in ids if {"es", "pt"} <= set(ranked["concepts"][c]["lect_syllables"])]
    sig = {lang: sum(ranked["concepts"][c]["lect_syllables"][lang] for c in both) for lang in ("es", "pt")}
    mix_both = sum(roots[c]["syllables"] for c in both)
    for c in ids:
        assert roots[c]["syllables"] == min(ranked["concepts"][c]["lect_syllables"].values()), c

    org = Counter(origin(roots[c]) for c in ids)
    tok = Counter(u for c in ids for u in units(roots[c]["ipa"]))
    n_tok = sum(tok.values())
    ms = nm["unit_target_share"]
    tv = 0.5 * sum(abs(tok.get(x, 0) / n_tok - ms.get(x, 0)) for x in set(tok) | set(ms))
    d = nm["unit_distance_from_mean"]
    nuc = Counter(kind(u) for c in ids for u in units(roots[c]["ipa"]) if kind(u) != "consonant")
    diph = (nuc["diphthong"] + nuc["triphthong"]) / max(sum(nuc.values()), 1)
    decided = Counter(roots[c]["selection"]["decided_by"] for c in ids)
    homs = lex["ranked_selection"]["homophones"]
    order = lex["ranked_selection"]["order"]

    # Which sounds each language gives up, and what they become.
    lost: dict[tuple[str, str], set[str]] = {}
    for lang in ("es", "pt"):
        for s in nm["share_by_lect"][lang]:
            if s not in kept:
                lost.setdefault((s, " ".join(smooth([s], lang, kept)) or "∅"), set()).add(lang)

    L: list[str] = []
    w = L.append
    w("<!-- GENERATED by scripts/portugespanhol.py; do not edit by hand. -->")
    sha = hashlib.sha256((ROOT / args.lexicon).read_bytes()).hexdigest()[:16]
    w(f"<!-- lexicon {args.lexicon} sha256 {sha} -->")
    w("# Portugespanhol")
    w("")
    w("Vulgultra's root method run on two lects only, Spanish and Portuguese. Material for the white "
      "paper's section on a two-lect mixture.")
    w("")
    nasals = sorted({spell([p]) for c in ids for p in roots[c]["ipa"] if p in NASAL_VOWELS})
    w(f"- **Sounds.** The {len(norm['consensus'])} sounds the two languages share "
      f"({' '.join(norm['consensus'])}), plus the nasal vowels Portuguese writes with a tilde "
      f"({' '.join(nasals)}: *cão, mãe, irmã, põe*). A nasal written with *n* or *m* is that consonant "
      "(*grande*, *bom*). Every other sound is smoothed onto one of these: "
      + "; ".join(f"{s} → {r} ({', '.join(sorted(ls))})" for (s, r), ls in sorted(lost.items())) + ".")
    w("- **Roots.** For each of the "
      f"{len(ids)} Swadesh meanings, the shorter of the two forms in syllables; where both are equally "
      "short and differ, the ranked tie-break of decision 0.2, in this order: "
      + " › ".join({"hom": "no homophones", "phones": "fewer sounds", "support": "closer to the other language",
                    "inv": "sound shares closest to the average of the two", "last": "alphabet"}[t]
                   for t in order) + ".")
    w("- **Grammar.** None invented. Until a grammar is picked from the sources, each word of a sentence is "
      "the real inflected word, article, verb ending, pronoun and adjective agreement included, of the "
      "language its meaning's root comes from, smoothed like the roots. Where both languages give the root, "
      "the word is the shorter of the two inflected words (fewer syllables, then fewer sounds, then the "
      "alphabet).")
    w("")
    w("## The mixture in numbers")
    w("")
    w(f"- From Spanish only: **{org['es']}** roots; from Portuguese only: **{org['pt']}**; "
      f"the same in both: **{org['es = pt']}**.")
    scope = f"all {len(ids)} meanings" if len(both) == len(ids) else f"the {len(both)} meanings both languages have"
    w(f"- Syllables over {scope}: Portugespanhol **{mix_both}**, "
      f"always-Spanish {sig['es']}, always-Portuguese {sig['pt']}.")
    w(f"- Sound shares: {tv:.3f} from the average of the two languages, both smoothed the same way and "
      f"counted with a diphthong as one sound (Spanish itself is {d['es']:.3f} from it, Portuguese "
      f"{d['pt']:.3f}; total variation distance). Diphthongs are {100 * diph:.0f}% of the roots' syllable "
      f"nuclei (Spanish {100 * nm['diphthong_rate']['es']:.0f}%, Portuguese {100 * nm['diphthong_rate']['pt']:.0f}%).")
    w("- What settled each root: " + ", ".join(
        f"{DECIDED.get(k, k)} {n}" for k, n in decided.most_common()) + ".")
    if homs:
        w("- Homophones left: " + "; ".join(f"*{h['form']}* ({', '.join(h['meanings'])})" for h in homs) + ".")
    w("")
    samples: list[str] = []
    tally: Counter[str] = Counter()
    for sent in SENTENCES:
        toks = list(sent["tokens"])  # type: ignore[arg-type]
        es_w = str(sent["es"]).split()
        pt_w = str(sent["pt"]).split()
        missing = [t for t in toks if t not in roots]
        if missing or not (len(toks) == len(es_w) == len(pt_w)):
            why = "meanings missing: " + ", ".join(missing) if missing else "words do not align"
            samples += [f"- *{sent['es']}*: skipped ({why})", ""]
            continue
        words, tags = [], []
        sig_es = sig_pt = sig_mix = 0
        for t, we, wp in zip(toks, es_w, pt_w):
            pos = roots[t].get("pos", "")
            raw = {"es": transcribe(we, "es", pos), "pt": transcribe(wp, "pt", pos)}
            seq = {lg: smooth(s, lg, kept) for lg, s in raw.items()}
            sig_es += count_syllables(raw["es"])
            sig_pt += count_syllables(raw["pt"])
            src = origin(roots[t])
            if src not in ("es", "pt"):
                if seq["es"] == seq["pt"]:
                    src = "es = pt"
                else:
                    src = min(("es", "pt"), key=lambda lg: (count_syllables(seq[lg]), len(seq[lg]), sp(seq[lg])))
            pick = seq["pt" if src == "pt" else "es"]
            sig_mix += count_syllables(pick)
            punct = wp[len(wp.rstrip(".,;:!?")):]
            words.append(sp(pick) + punct)
            tags.append(f"{sp(pick)}[{src}]")
            tally[src] += 1
        line = " ".join(words)
        n_es, n_pt = sum(t.endswith("[es]") for t in tags), sum(t.endswith("[pt]") for t in tags)
        samples += [
            f"**{line[:1].upper() + line[1:]}**  ",
            f"*{sent['en']}*  ",
            f"es *{sent['es']}* · pt *{sent['pt']}*  ",
            f"<small>{' '.join(tags)} · {len(tags)} words: es {n_es}, pt {n_pt}, both {len(tags) - n_es - n_pt}"
            f" · {sig_mix}σ (es {sig_es}σ, pt {sig_pt}σ)</small>",
            "",
        ]
    w("## Sample translations")
    w("")
    n_words = sum(tally.values())
    w(f"{len(SENTENCES)} sentences, {n_words} words: **{tally['es']}** taken from Spanish, **{tally['pt']}** "
      f"from Portuguese, **{tally['es = pt']}** the same in both (sentences: "
      "scripts/portugespanhol_sentences.py). Each word is tagged with the language it is taken from; σ counts "
      "syllables. The article follows its own meaning's root like any other word, with the gender and number "
      "its language gives it in the sentence; where Spanish and Portuguese nouns differ in gender (*el árbol*, "
      "*a árvore*) that would need a rule, and these sentences leave such nouns out.")
    w("")
    L.extend(samples)
    w("## Every root")
    w("")
    w("| meaning | Spanish | Portuguese | Portugespanhol | σ | from | settled by | runner-up |")
    w("|---|---|---|---|---:|---|---|---|")
    for c in ids:
        r = roots[c]
        g = gold.get(c, {})
        s = r["selection"]
        w(f"| {c.replace('_', ' ')} | {g.get('es') or '—'} | {g.get('pt') or '—'} | **{sp(r['ipa'])}** | "
          f"{r['syllables']} | {origin(r)} | {DECIDED.get(s['decided_by'], s['decided_by'])} | "
          f"{s['runner_up'] or '—'} |")
    w("")
    w("Spelling is the present map (decision 0.1, still open), with a nasal vowel written with a tilde, and "
      + ("the one r written r; " if extra else "")
      + "sounds with no letter yet in brackets. Runner-ups are in the anneal's spelling.")
    w("")
    (ROOT / args.output).write_text("\n".join(L), encoding="utf-8")
    print(f"wrote {args.output}: es {org['es']}, pt {org['pt']}, both {org['es = pt']}; "
          f"σ {mix_both} vs es {sig['es']} / pt {sig['pt']}; shares {tv:.3f}")


if __name__ == "__main__":
    main()
