#!/usr/bin/env python3
"""The words the user picked by hand, which no root may take.

Form answer 5 (1 January 2027): "yes, the verb stems are to be chosen as I lay
out". So the small words, the numbers and the forms of the nine irregular
verbs are taken before any root is chosen, and the Latin verbs those nine
stand for are not chosen at all (``PINNED_VERBS``). scripts/shared_words.py
reads this.

The picks are read from the pages that hold them: the tables
(docs/tables/*.html, scripts/build_word_tables.py) and the verb forms
(docs/eval/verb_forms.html). They are written with the letters of 1 January
2027 where those settle them by rule: no k (*kest* is *quest*, *ke* is
*que*), *gn* is *ñ* (*begna* is *beña*). A tentative pick, marked (?), is
taken too: it holds its form until it is replaced.

    .venv/bin/python scripts/pinned_words.py        # prints the forms
"""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

TABLES = ROOT / "docs" / "tables"
VERB_FORMS = ROOT / "docs" / "eval" / "verb_forms.html"
# The Latin verbs the user's irregular verbs stand for: chosen by hand, not by the rule.
PINNED_VERBS = {
    "sum": "esse", "habeo": "habere", "sto": "stare", "teneo": "tenere", "do": "dare",
    "vado": "andare", "sapio": "savere", "venio": "venire", "pono": "ponere",
}
IRREGULAR = frozenset(PINNED_VERBS.values())
# Roots the user chose over the rule's form: the Latin word, and the form as written.
PINNED_ROOTS = {
    "carus": "sher",    # dear: "chere, from french then huh?" French *cher, chère*, said /ʃɛʀ/
}
_NOT_A_WORD = re.compile(r"^(n/a|-.*|)$")


def respelled(word: str) -> str:
    """A hand-written pick in the letters of 1 January 2027, where a rule settles it."""
    word = word.lower().replace("gn", "ñ").replace("x", "sh")
    return re.sub(r"k(?=[eiéèíì])", "qu", word).replace("k", "c")


def _word(text: str) -> str:
    """The pick itself: no (?) mark, no note in brackets, no [a] ending."""
    return re.sub(r"\s*\(.*?\)|\[.*?\]", "", html.unescape(text)).strip()


def table_picks() -> list[tuple[str, str]]:
    from verb_ending_candidates import read_picks
    out = []
    for page in sorted(TABLES.glob("*.html")):
        if page.stem in ("index", "lexicon_rules"):
            continue
        for key, pick in read_picks(page)["picks"].items():
            word = _word(pick.get("text") or "")
            if not key.endswith("/_note") and not _NOT_A_WORD.match(word) and " " not in word:
                out.append((word, key))
    return out


def verb_picks() -> list[tuple[str, str]]:
    text = VERB_FORMS.read_text(encoding="utf-8")
    out = []
    for key, cell in re.findall(r'<td data-key="([^"]+)"[^>]*>(.*?)</td>', text):
        word = _word(re.sub(r"<[^>]+>", "", cell))
        if key.split("/")[0] in IRREGULAR and not _NOT_A_WORD.match(word):
            out.append((word, key))
    return out


def pinned() -> dict[str, list[str]]:
    """Each written form taken by hand → what took it."""
    out: dict[str, list[str]] = {}
    for word, what in table_picks() + verb_picks():
        out.setdefault(respelled(word), []).append(what)
    return out


# The tables of small words a Bible row can stand for; not the verb tables (infinitives_participles) nor the
# endings (adverb_endings), whose forms are built, not chosen.
SMALL_WORD_TABLES = ("articles", "comparison", "conjunctions", "contractions", "demonstratives", "numbers",
                     "possessives", "prepositions", "pronouns", "question_words", "small_adverbs", "yes_no")


def pick_cells() -> dict[str, set[tuple[str, str]]]:
    """Each small word picked by hand (table/meaning/slot) → the daughters' forms its table shows, as (lect, form)."""
    from bible_slice import norm
    from verb_ending_candidates import read_picks
    out: dict[str, set[tuple[str, str]]] = {}
    for stem in SMALL_WORD_TABLES:
        page = TABLES / f"{stem}.html"
        picked = {k for k, v in read_picks(page)["picks"].items() if not _NOT_A_WORD.match(_word(v.get("text") or ""))}
        text = page.read_text(encoding="utf-8")
        for cell in re.split(r'<input class="pick"', text)[1:]:
            key = re.search(r'data-key="([^"]+)"', cell)
            if not key or key.group(1) not in picked:
                continue
            forms = out.setdefault(key.group(1), set())
            for form, lects in re.findall(r'class="form">([^<]*)</button>((?:<span class="lect[^>]*>[^<]*</span>)+)', cell):
                forms |= {(lect, norm(html.unescape(form))) for lect in re.findall(r'data-lect="([^"]+)"', lects)}
    return out


def served_by_picks(pool: dict[str, dict]) -> dict[str, str]:
    """Bible rows a small word picked by hand already stands for → that pick: a third or more of the row's
    daughters' words, and three at least (all, where it has fewer), are among the forms the pick's table shows
    for it. A third, since a table shows a meaning's leading forms, not every daughter's: *non* has 11 of its 28
    in "no", *sic* 13 of 29 in "yes"; under a third the matches go wrong (*novus* "new" and "nine")."""
    cells = pick_cells()
    index: dict[tuple[str, str], set[str]] = {}
    for key, forms in cells.items():
        for cell in forms:
            index.setdefault(cell, set()).add(key)
    out = {}
    for word, p in pool.items():
        members = p["first"]
        hits: dict[str, int] = {}
        for cell in members.items():
            for key in index.get(cell, ()):
                hits[key] = hits.get(key, 0) + 1
        if hits:
            key, n = max(sorted(hits.items()), key=lambda kv: kv[1])
            if 3 * n >= len(members) and n >= min(3, len(members)):
                out[word] = key
    return out


if __name__ == "__main__":
    forms = pinned()
    print(f"{len(forms)} forms taken by hand; Latin verbs chosen by hand: {', '.join(PINNED_VERBS)}")
    print(" ".join(sorted(forms)))
