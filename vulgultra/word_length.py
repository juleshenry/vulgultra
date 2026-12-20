"""A root's length as words: the syllables of every word its own lects build on it.

Stage 1 has counted the bare root. A root is a word as it stands (the
singular of a noun, the masculine of an adjective, the infinitive of a verb),
but it is not the only word it gives. Catalan *petit* is a syllable shorter
than Italian *piccolo*, and its feminine *petita* is not; Spanish *sol* is
one syllable and *soles* is two, where French *soleil* and *soleils* are
said alike.

``word_syllables`` counts, under each given lect's own habit, the words a
daughter has: the singular and plural of a noun, the two genders and two
numbers of an adjective (``inflection.plural``, ``inflection.feminine``), and
the 41 cells of a verb (``paradigms.VERB_TEMPLATES``). A part of speech that
takes no ending is counted as it stands. No sentence and no frequency
enters: every word counts once.

There is no case to count. Vulgultra restores none (the user, 20 December
2026), and an accusative *-n* or a genitive would be a word no daughter has
(*solon* for *sol*).

The total is exact, and at 36 lects that is too sharp: one form would take a
meaning by one syllable in several hundred. ``Measure.slack`` is the
tolerance. A form stays on the shortlist while its words are, on average, no
more than ``TOLERANCE`` of a syllable longer than the shortest form's.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from functools import lru_cache

from vulgultra.inflection import conjugation_vowel, feminine, plural, verbal
from vulgultra.optimizer import VERB_SLOTS
from vulgultra.paradigms import VERB_TEMPLATES
from vulgultra.phonology import count_syllables
from vulgultra.realize import gender_of

MEASURES = ("root", "word")
TOLERANCE = 0.25
INFLECTED = ("noun", "adj", "verb")
PRS_3SG = VERB_SLOTS.index("prs_3sg")


# A noun's singular and plural; an adjective's two genders in both numbers.
NOMINAL_WORDS = {"noun": 2, "adj": 4}


def paradigm(root: list[str], pos: str, gender: str, lang: str,
             lects: Iterable[str] = ()) -> list[list[str]]:
    """Every word one lect builds on a root; the root where it takes no
    ending. ``lects``: the lects that attest the root (``inflection.theme``).
    ``gender`` changes nothing: a noun's gender shows on its article."""
    root = list(root)
    if pos == "verb":
        table = VERB_TEMPLATES[lang]
        vowel = conjugation_vowel(table[PRS_3SG])
        return [verbal(root, ending, vowel) for ending in table]
    if pos == "noun":
        return [root, plural(root, lang)]
    if pos == "adj":
        fem = feminine(root, lang, lects)
        return [root, fem, plural(root, lang), plural(fem, lang)]
    return [root]


def word_syllables(root: list[str], pos: str, concept: str, langs: Iterable[str],
                   lects: Iterable[str] = ()) -> int:
    """The syllables of every word the lects' endings build on a root."""
    return _word_syllables(tuple(root), pos, gender_of(concept), tuple(langs), tuple(sorted(set(lects))))


@lru_cache(maxsize=None)
def _word_syllables(root: tuple[str, ...], pos: str, gender: str, langs: tuple[str, ...],
                    lects: tuple[str, ...]) -> int:
    if pos not in INFLECTED:
        return count_syllables(list(root))
    return sum(count_syllables(w) for lang in langs for w in paradigm(list(root), pos, gender, lang, lects))


def words_built(pos: str, concept: str, langs: Iterable[str]) -> int:
    """How many words ``word_syllables`` counts for a meaning: its divisor."""
    if pos not in INFLECTED:
        return 1
    return sum(len(VERB_TEMPLATES[lang]) if pos == "verb" else NOMINAL_WORDS[pos] for lang in langs)


class Measure:
    """What "shortest" counts, and how close to the shortest still counts as it.

    Called with a form's sounds, part of speech, meaning and the lects that
    attest it, it gives the form's length. ``slack`` is how much longer than
    the shortest a form of that meaning may be and stay on the shortlist.
    """

    def __init__(self, name: str, langs: Iterable[str], tolerance: float | None = None):
        if name not in MEASURES:
            raise ValueError(f"no measure {name!r}; one of {', '.join(MEASURES)}")
        self.name = name
        self.langs = tuple(langs)
        self.tolerance = 0.0 if name == "root" else TOLERANCE if tolerance is None else tolerance
        if self.tolerance < 0:
            raise ValueError("a tolerance cannot be negative")

    def __call__(self, seq: list[str], pos: str, concept: str, lects: Iterable[str] = ()) -> int:
        if self.name == "root":
            return count_syllables(list(seq))
        return word_syllables(seq, pos, concept, self.langs, lects)

    def slack(self, pos: str, concept: str) -> int:
        """Whole syllables: lengths are whole, so the fraction rounds down."""
        if self.name == "root":
            return 0
        return math.floor(self.tolerance * words_built(pos, concept, self.langs) + 1e-9)


def measure(name: str, langs: Iterable[str], tolerance: float | None = None) -> Measure:
    """``root``: the bare root's syllables, exact. ``word``: ``word_syllables``,
    within ``tolerance`` of a syllable a word (default ``TOLERANCE``)."""
    return Measure(name, langs, tolerance)
