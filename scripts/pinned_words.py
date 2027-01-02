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


if __name__ == "__main__":
    forms = pinned()
    print(f"{len(forms)} forms taken by hand; Latin verbs chosen by hand: {', '.join(PINNED_VERBS)}")
    print(" ".join(sorted(forms)))
