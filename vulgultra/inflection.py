"""How a root and an ending make a word, on sounds.

One builder for the sentence printer (realize.py) and for the count of a
root's length as words (word_length.py), so that what is printed is what is
counted.

A root is an attested word, not a stem waiting for an ending. The builder
never rewrites what the sources say: Portuguese *mulher* is *muher*, not
*muhera*; *grande* is *grande*, not *grando*; *come* is *kome*, not *koma*.

A noun or adjective has gender and number and nothing else. There is no
case: no daughter marks one on a noun, and none is restored (an accusative
*-n* would make *solon* of *sol*, a word nobody says).

Two ways to the same forms:

- ``plural`` and ``feminine`` build them by one lect's own habit. The word
  count uses these, so each root is counted as its own lect inflects it.
- ``nominal`` builds them from a table of four cells (masculine singular
  and plural, feminine singular and plural), for a sentence printer whose
  language has one table.

Nouns and adjectives (grammar.tex ch. 3):

- The singular is the root itself, whatever it ends in: *omem*, *sol*,
  *gato*, *grande*, *kãw*. For an adjective that is the masculine.
- ``theme`` finds the root's own theme vowel: its final vowel, where another
  vowel comes before it. A root that ends in a consonant, or whose only
  vowel is its last (French *chat* [ʃa]), has none.
- The plural keeps the theme vowel where the table's plural is its singular
  plus s: *gatos*, *grandes*. A plural with a vowel of its own (Italian and
  Romanian i, e) takes the theme vowel's place: *gati*.
- The theme vowel gives the class, as in Latin. A root in a takes the
  table's feminine cells (*agwa, agwas*; *dia, dias*, whatever its gender).
  Any other takes the masculine cells.
- A root with no theme vowel is never given one. Its plural adds only what
  the table's plural adds to the theme: s (*gat, gats*; with the e of
  repair where the cluster is illegal), or the plural's own vowel (*lup,
  lupi*).
- An adjective changes for gender only where the sources do. A root in o or
  u takes a for the feminine (*frio, fria*). A root in e is the same for
  both (*grande*), and so is one whose masculine is attested in a (*belga*).
  One that ends in a consonant adds the feminine vowel only where every
  lect that attests it does (Romansh *grond, gronda*); elsewhere it has one
  form (*bom*, *azul*).
- A final glide is a theme vowel said short where the root's own lect ends
  a noun in that vowel: Portuguese *cão* [kɐ̃w] is *cã* + *o* (said [u]),
  Romanian *nou* is *no* + *u*. The glide stays before a plural s (*kãws*)
  and gives way to a plural vowel (*kãj*). French *feuille* [fœj], Catalan
  *peu* and Walloon *linwe* come from lects that end a noun in e, so their
  glide is a consonant of the root.

Verbs:

- ``verb_stem`` keeps the theme vowel: the infinitive less its r, and the e
  or i after it (cantar > canta, comer > come, mangiare > manja; French
  *manger* [mɑ̃ʒe] has no r and is its own stem).
- A table's endings are one conjugation's, and its third person singular
  is that conjugation's vowel (Spanish a). An ending that begins with that
  vowel only repeats it, so a verb keeps its own there: come + a = come,
  come + as = comes, come + an = comen, as canta + a = canta.
- Any other ending joins by ``attach``: the same vowel merges (da + am =
  dam), and another vowel replaces the stem's last only if the stem keeps a
  vowel (come + o = como, but ve + o = veo). A consonant ending follows the
  theme vowel (come + mos, come + r).

Every word:

- Stress falls on the root (grammar.tex, Stress). An i or u of the ending
  beside a vowel is therefore a glide (xa + i = xaj, one syllable), while
  the root's own vowels stay vowels (vi + a = vi.a, two).
- A word is repaired before it is counted, as a root is. Where a consonant
  ending still leaves an illegal cluster on a consonant stem, the e of
  repair goes between the two (viv + nt = vivent).
"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable

from vulgultra.paradigms import NOUN_TEMPLATES
from vulgultra.phonology import count_violations, is_vowel, repair
from vulgultra.phonology_constants import RHOTICS

THEME_VOWELS = ("a", "e", "i")

# The vowel a final glide is the short form of (grammar.tex, axiom 7: a glide
# is an i or u said short). The w is o as well: the masculine o of one lect's
# table is the u of another's, and Portuguese says its own written o as [u].
GLIDE_VOWELS = {"w": ("u", "o"), "j": ("i",)}

# The four cells of a table: the masculine half, then the feminine. Each
# half is a singular and a plural. There is no case.
HALF = 2
SG, PL = 0, 1
# The grammar's own table (grammar.tex ch. 3), for a slot a caller leaves out.
SPEC_TABLE = [[*cell] for cell in ("o", "os", "a", "as")]


def _has_vowel(seq: list[str]) -> bool:
    return any(is_vowel(p) for p in seq)


def _said(stem: list[str], ending: list[str]) -> list[str]:
    """A word as it is said: stress on the stem, so only the ending's i or u glides."""
    rooted = len(stem)
    built = stem + ending
    return repair(built, stressed=frozenset(i for i in range(rooted) if is_vowel(built[i])))


# --- verbs, and any root with no theme vowel ------------------------------------

def _join(stem: list[str], ending: list[str]) -> tuple[list[str], list[str]]:
    """What stays of the stem and what stays of the ending where they meet."""
    stem, ending = list(stem), list(ending)
    if stem and ending and is_vowel(stem[-1]) and is_vowel(ending[0]):
        rest = stem[:-1]
        if stem[-1] == ending[0] or _has_vowel(rest):
            return rest, ending
    return stem, ending


def attach(stem: list[str], ending: list[str]) -> list[str]:
    """``realize.add_ending`` on sounds: the same vowel merges (da + am = dam);
    another vowel replaces the stem's last only if the stem keeps a vowel
    (kome + a = koma, but ve + o = veo)."""
    kept, rest = _join(stem, ending)
    return kept + rest


# Hissing sounds. Two of them do not meet where a word takes its ending: no
# daughter says nas + s as nass (Occitan nases, Spanish voces, Catalan nassos).
SIBILANTS = frozenset({"s", "z", "ʃ", "ʒ", "ɕ", "ʑ", "t͡s", "d͡z", "t͡ʃ", "d͡ʒ", "t͡ɕ", "d͡ʑ"})


def word(stem: list[str], ending: list[str]) -> list[str]:
    """One word as it is said: the ending attached, stress on the stem,
    repaired. An e links two consonants that cannot meet: a cluster no
    syllable allows (gat + s = gates), or two hissing sounds, which the
    syllable check lets through as a double consonant (gros + s = groses)."""
    kept, ending = _join(stem, ending)
    said = _said(kept, ending)
    if kept and ending and not is_vowel(kept[-1]) and not is_vowel(ending[0]):
        linked = _said(kept, ["e"] + ending)
        if kept[-1] in SIBILANTS and ending[0] in SIBILANTS:
            return linked
        if count_violations(linked) < count_violations(said):
            return linked
    return said


def verb_stem(infinitive: list[str]) -> list[str]:
    """The infinitive less its r, and less the e or i after it where a theme
    vowel comes before (mangiare > manja; but Romanian muri, French mordre
    [mɔʀdʀe] keep theirs). Never the stem's only vowel."""
    seq = list(infinitive)
    cut = 0
    if len(seq) >= 3 and seq[-3] in THEME_VOWELS and seq[-2] in RHOTICS and seq[-1] in ("e", "i"):
        cut = 2
    elif len(seq) > 1 and seq[-1] in RHOTICS:
        cut = 1
    stem = seq[:len(seq) - cut]
    return stem if _has_vowel(stem) else seq


def conjugation_vowel(third: list[str]) -> str:
    """The vowel a table's conjugation is built on: the one its third person
    singular present begins with ("" where that is a consonant or missing)."""
    return third[0] if third and is_vowel(third[0]) else ""


def verbal(infinitive: list[str], ending: list[str], table_vowel: str = "") -> list[str]:
    """One form of a verb, as it is said. ``table_vowel``: the table's
    ``conjugation_vowel``. An ending that begins with it only repeats the
    table's conjugation, so the verb's own theme vowel stands there (come + a
    = come, not coma)."""
    stem = verb_stem(infinitive)
    ending = list(ending)
    if table_vowel and ending[:1] == [table_vowel] and stem and is_vowel(stem[-1]):
        said = _said(stem, ending[1:])
        if not count_violations(said):
            return said
    return word(stem, ending)


# --- nouns and adjectives -----------------------------------------------------------

def own_ending(lang: str) -> list[str]:
    """The ending a lect's own table gives a masculine noun."""
    table = NOUN_TEMPLATES.get(lang)
    return list(table[SG]) if table else []


def glide_is_ending(root: list[str], lects: Iterable[str]) -> bool:
    """Whether a root's final glide is its own ending said short: a glide
    after a vowel, in a root from a lect that ends a noun in the vowel the
    glide stands for (Portuguese cão, Romanian nou; not French feuille)."""
    if len(root) < 2 or root[-1] not in GLIDE_VOWELS or not is_vowel(root[-2]):
        return False
    return any(own_ending(lang)[:1] and own_ending(lang)[0] in GLIDE_VOWELS[root[-1]] for lang in lects)


def theme(root: list[str], lects: Iterable[str] = ()) -> str:
    """The root's own theme vowel, or "" where it has none. ``lects``: the
    lects that attest the root, which settle what a final glide is."""
    if len(root) > 1 and is_vowel(root[-1]) and _has_vowel(root[:-1]):
        return root[-1]
    if glide_is_ending(root, lects):
        return GLIDE_VOWELS[root[-1]][0]
    return ""


def theme_class(vowel: str) -> str:
    """``a``: the feminine cells. ``o``: o or u, the masculine cells, and in
    an adjective a feminine a takes the vowel's place. ``e``: any other
    vowel, the masculine cells."""
    base = unicodedata.normalize("NFD", vowel)[:1]
    if base in ("a", "ɐ", "ɑ"):
        return "a"
    if base in ("o", "u", "ɔ", "ʊ"):
        return "o"
    return "e"


def _replace(stem: list[str], cell: list[str]) -> list[str]:
    """A cell with its own vowel on a stem that has lost its theme vowel. The
    same vowel twice is said once (ma + a = ma, fri + is = fris)."""
    stem, cell = list(stem), list(cell)
    if stem and cell and stem[-1] == cell[0] and is_vowel(cell[0]):
        stem = stem[:-1]
    return _said(stem, cell)


def _plural_tail(cells: list[list[str]]) -> list[str] | None:
    """What a half's plural adds after the theme vowel: s, where the plural is
    the singular plus s. None where the plural has a vowel of its own
    (Italian and Romanian i, e)."""
    if list(cells[PL]) == list(cells[SG]) + ["s"]:
        return ["s"]
    return None


def nominal(root: list[str], table: list[list[str]], slot: int, pos: str = "noun",
            lects: Iterable[str] = ()) -> list[str]:
    """One form of a noun or adjective, as it is said.

    ``table``: a table's four cells, the masculine half first. ``slot``: the
    cell wanted, 0 to 3. Its half is the gender: a noun's own, or for an
    adjective that of the noun it agrees with. ``lects``: the lects that
    attest the root.
    """
    root, lects = list(root), tuple(lects)
    half, cell = divmod(slot, HALF)
    base = root
    if pos == "adj" and half == 1:
        adds_vowel = bool(lects) and all(_adds_vowel(root, lang) for lang in lects)
        base = _feminine(root, list(table[HALF + SG]), adds_vowel, lects)
    if cell == SG:
        return base                       # the singular is the root itself
    own = theme(base, lects)
    if own:
        own_half = 1 if theme_class(own) == "a" else 0
    else:
        own_half = half
    cells = table[own_half * HALF:(own_half + 1) * HALF]
    tail = _plural_tail(cells)
    if not own:
        # no theme vowel, and none is given: only what the plural adds
        return word(base, tail if tail is not None else list(cells[PL]))
    if tail is not None:
        said = _said(base, tail)
        if not count_violations(said):
            return said
    return _replace(base[:-1], cells[PL])


def gender_from_theme(root: list[str], lects: Iterable[str] = ()) -> str:
    """The gender a root's own theme vowel shows: f for a, m for the rest."""
    own = theme(root, lects)
    return "f" if own and theme_class(own) == "a" else "m"


# --- what a daughter itself builds -------------------------------------------
#
# Number, and gender on an adjective, by the lect's own habit as far as its
# syllables go. A draft by family, to be corrected lect by lect:
#
#   plural    ES_PLURAL  + s after a vowel, + es after a consonant (Spanish
#                        soles, mujeres); Portuguese adds no syllable after l
#                        or a nasal (sóis, homens)
#             S_PLURAL   + s straight on (Catalan gats, Romansh gats); after a
#                        hissing sound a syllable more (Catalan nassos) or
#                        no change (Romansh nas), by SAME_AFTER_SIBILANT
#             the rest   as long as the singular: the final vowel changes
#                        (Italian gatti, Romanian lupi) or nothing is said
#                        (French chats)
#   feminine  of an adjective that ends in a consonant: + a in FEMININE_VOWEL
#             (Romansh grond, gronda; Catalan petit, petita); elsewhere as the
#             masculine (Spanish azul; French grand, grande [ɡʁɑ̃d], which adds
#             a consonant and no syllable)
ES_PLURAL = frozenset({"es", "pt", "gl", "ext", "lad", "mwl", "ast"})
S_PLURAL = frozenset({"ca", "oc", "gsc", "rm", "fur", "lld", "an", "sc"})
FEMININE_VOWEL = frozenset({"ca", "oc", "gsc", "rm", "fur", "lld", "lmo", "pms", "eml", "rgn", "vec", "ist",
                            "ro", "rup", "ruo", "ruq"})
# The same for an adjective that ends in a stressed vowel, usually because its
# masculine lost a consonant: Catalan bo, bona; Galician bo, boa; Portuguese nu,
# nua. The feminine is a syllable longer, so the lost consonant saves nothing.
CLIPPED_FEMININE_VOWEL = FEMININE_VOWEL | {"gl", "pt"}
# S_PLURAL lects where a noun in a hissing sound is as long in the plural as in
# the singular (Romansh nas, nas; Friulian nâs, nâs; Ladin changes the s itself).
# The others add a syllable (Catalan nassos, Occitan nases, Aragonese meses).
SAME_AFTER_SIBILANT = frozenset({"rm", "fur", "lld"})


def plural(singular: list[str], lang: str) -> list[str]:
    """The plural of a noun or adjective as ``lang`` forms it."""
    singular = list(singular)
    if not singular:
        return singular
    last = singular[-1]
    if lang in S_PLURAL:
        if last in SIBILANTS and lang in SAME_AFTER_SIBILANT:
            return singular
        return word(singular, ["s"])
    if lang in ES_PLURAL:
        if is_vowel(last) or last in GLIDE_VOWELS:
            return _said(singular, ["s"])
        if lang == "pt" and last in ("l", "m", "n"):
            return singular
        return _said(singular, ["e", "s"])
    return singular


def _adds_vowel(root: list[str], lang: str) -> bool:
    """Whether ``lang`` gives a root with no theme vowel a feminine vowel."""
    return lang in (CLIPPED_FEMININE_VOWEL if root and is_vowel(root[-1]) else FEMININE_VOWEL)


def _feminine(root: list[str], vowel: list[str], adds_vowel: bool, lects: Iterable[str] = ()) -> list[str]:
    """An adjective's feminine; the root is its masculine. ``vowel``: the
    feminine ending. ``adds_vowel``: whether a root that ends in a consonant
    or a stressed vowel takes it."""
    root = list(root)
    own = theme(root, lects)
    if own:
        return _replace(root[:-1], vowel) if theme_class(own) == "o" else root
    if adds_vowel and root:
        # a stressed vowel stays: bo, boa (CLIPPED_FEMININE_VOWEL)
        return root + list(vowel) if is_vowel(root[-1]) else _said(root, vowel)
    return root


def feminine(root: list[str], lang: str, lects: Iterable[str] = ()) -> list[str]:
    """An adjective's feminine as ``lang`` forms it; the root is its masculine.
    A root in o or u takes a (frio, fria); one in e or a is the same for both
    (grande); one that ends in a consonant or a stressed vowel, see
    FEMININE_VOWEL and CLIPPED_FEMININE_VOWEL."""
    return _feminine(root, ["a"], _adds_vowel(list(root), lang), lects)
