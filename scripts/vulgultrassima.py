#!/usr/bin/env python3
"""Vulgultrassima: the Our Father of scripts/our_father.py with every word the
shortest any daughter has, to see how dense the words alone could make it
(the user, 2 January 2027: "an absolute shortest word in any language attempt
on our father, and just kind of fudged the conjugation", and "naturalistically
without sound smoothing; just syllable focus").

- **Each word as a daughter writes and says it**: no smoothing, no respelling.
  Syllables are counted on the daughter's own pronunciation (``vulgultra.g2p``).
- **A word** (root, noun, adjective) is the shortest form any of the 36
  daughters has for the Latin word (``bible_slice.lect_forms``, every family),
  from the rows that state descent or come from the daughters' Bibles. A
  dictionary's gloss is left out: it carries the Latin word's other senses
  (*sum* "to have", *voluntas* "choice"). A plural adds *-s*.
- **A small word** is the shortest form its table shows for the meaning
  (``pinned_words.pick_cells``).
- **A verb** is the shortest stem any daughter's infinitive gives (its final
  vowels and *r* taken off: *vir* → *v-*, *scusâ* → *scus-*) and a stand-in
  ending of one syllable, [σ]: the user's "[-syl1]". Only a form shaped like an
  infinitive counts (``looks_infinitive``): the stem of the adjective *santo*
  would be no verb.
- ``WRONG`` strikes by hand the forms left with another sense.

    .venv/bin/python scripts/vulgultrassima.py

Prints the text, each word's source and the count beside v1 and the daughters.
"""

from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import bible_slice  # noqa: E402
import our_father as of  # noqa: E402
from pinned_words import pick_cells  # noqa: E402
from vulgultra.g2p import transcribe_and_repair  # noqa: E402
from vulgultra.phonology import count_syllables, is_vowel  # noqa: E402

VERB_LATIN = {"esse": "sum", "venire": "venio", "dare": "do"}
ROUTES = {"reflex", "etymology", "bible", "translation"}
# Forms with another sense than the prayer's, struck by hand: Latin word → forms.
WRONG = {
    "sum": {"haber", "aber", "tener", "estar", "avè", "avar", "avêr"},       # to have, to hold, to stand
    "cotidianus": {"común", "comum"},                                        # common
    "voluntas": {"gând"},                                                    # thought
    "tentatio": {"massa"},                                                   # a misaligned Bible row
    "terra": {"pays", "sol"},                                                # country, soil
}
RHOTICS = {"r", "ɾ", "ʀ", "ʁ", "ɹ"}
EASTERN = {"ro", "rup", "ruo", "ruq", "ist", "dlm"}   # infinitives without -r: a sfinți, a veni
LETTER_VOWELS = "aeiouyàáâãäåèéêëìíîïòóôõöùúûüăąęǫ"


def sounds(form: str, lect: str, pos: str | None) -> list[str] | None:
    try:
        _, seq = transcribe_and_repair(form, lect, pos)
    except Exception:
        return None
    return list(seq) or None


def syllables(seq: list[str]) -> int:
    return count_syllables(seq) if any(is_vowel(p) for p in seq) else 0


def stem(seq: list[str]) -> list[str]:
    """An infinitive without its ending: final vowels, then an r, then final vowels again."""
    s = list(seq)
    for strip in (is_vowel, lambda p: p in RHOTICS, is_vowel):
        while s and strip(s[-1]):
            s.pop()
    return s


def looks_infinitive(form: str, lect: str) -> bool:
    """A verb's dictionary form, so that a stem and [σ] build a verb: -r, -re, -ri (ser, faire, scusari), a
    stressed final vowel (Venetan santificà, Friulian scusâ), or in the eastern lects whatever form their
    dictionaries cite a verb by, the infinitive without -r, the first person or the stem (Romanian sfinți,
    Aromanian ljertu, ljert). Venetan santo, "holy", is no verb."""
    form = unicodedata.normalize("NFC", form.lower())
    return lect in EASTERN or bool(re.search(r"r[ei]?$|[àáâèéêìíîòóôùúû]$", form))


def letter_stem(form: str) -> str:
    return re.sub(rf"[{LETTER_VOWELS}]*r?[{LETTER_VOWELS}]*$", "", form) or form[:1]


def shortest(candidates: list[tuple[str, str]], pos: str | None, verb: bool = False) -> dict | None:
    """The shortest of (lect, form), in the daughter's own syllables; ties to more daughters, then fewer sounds."""
    by: dict[str, dict] = {}
    for lect, form in candidates:
        if not form or " " in form or form.strip("-'") != form or verb and not looks_infinitive(form, lect):
            continue
        seq = sounds(form, lect, pos)
        if not seq:
            continue
        shown = letter_stem(form) + "[σ]" if verb else form
        n = syllables(stem(seq)) + 1 if verb else syllables(seq)
        entry = by.setdefault(shown, {"spelling": shown, "syllables": n, "lects": set(), "sounds": len(seq)})
        entry["lects"].add(lect)
        entry["syllables"] = min(entry["syllables"], n)
    if not by:
        return None
    return min(by.values(), key=lambda e: (e["syllables"], -len(e["lects"]), e["sounds"], e["spelling"]))


def wanted_latin(roots: dict) -> set[str]:
    out = set()
    for clause in of.PRAYER:
        for tok in clause:
            if not isinstance(tok, str) and tok[0] != "pick":
                latin = VERB_LATIN.get(tok[1].split("/")[0], tok[1]) if tok[0] == "verb" else tok[1]
                out |= {latin, roots.get(latin, {}).get("head", latin)}
    return out


def build() -> dict:
    """{text, rows: [(slot, word, syllables, daughters)] in the prayer's order, syllables, words, letters}."""
    cells = pick_cells()
    roots = of.roots()
    forms = bible_slice.lect_forms(wanted_latin(roots))    # every daughter's word files, read once

    def daughters_of(latin: str) -> list[tuple[str, str]]:
        return [(lect, form) for lect, found in forms.get(latin, {}).items() for form, route, *_ in found
                if route in ROUTES and form not in WRONG.get(latin, ())]

    out, rows, total = [], [], 0
    for clause in of.PRAYER:
        words = []
        for tok in clause:
            if isinstance(tok, str):
                words.append(tok)
                continue
            kind, what, *how = tok
            if kind == "pick":
                best = shortest(sorted(cells.get(what.replace(":", "/", 1), ())), None)
            else:
                latin = VERB_LATIN.get(what.split("/")[0], what) if kind == "verb" else what
                verb = kind in ("verb", "fin", "pp")
                found = daughters_of(latin) or daughters_of(roots.get(latin, {}).get("head", latin))
                best = shortest(found, "verb" if verb else None, verb)
                if best and kind == "noun":
                    best = {**best, "spelling": best["spelling"] + "s"}
            if not best:
                words.append("⟨?⟩")
                rows.append((what, "⟨?⟩", 0, "no form"))
                continue
            words.append(best["spelling"])
            total += best["syllables"]
            rows.append((what, best["spelling"], best["syllables"], " ".join(sorted(best["lects"]))))
        out.append(words)
    text = ""
    for words in out:
        for w in words:
            text += w if w in ",.;" else (" " if text else "") + w
    text = re.sub(r"(^|[.] )(\w)", lambda m: m.group(1) + m.group(2).upper(), text.strip())
    return {"text": text, "rows": rows, "syllables": total,
            "words": len(re.findall(r"[^\W\d_]+(?:\[σ\])?", text)),
            "letters": sum(ch.isalpha() for ch in text.replace("[σ]", ""))}


def main() -> None:
    made = build()
    print(made["text"])
    print()
    for what, spelling, n, where in made["rows"]:
        print(f"  {what[:38]:38} {spelling:14} {n}  {where[:60]}")
    print(f"\nVulgultrassima: {made['syllables']} syllables, {made['words']} words (v1 78 syllables and 51 words, "
          f"French 81 and 58, Latin 97 and 49, median daughter 99)")


if __name__ == "__main__":
    main()
