"""Draft: smooth every sound outside the daughters' norm onto a sound inside it.

Vulgultra's inventory should be as realistic as any real language's
(the user, 2026-12-19): the sounds more than half the daughters use
(scripts/sound_norms.py; 26 of them for the 36 lects), plus the nasal vowels
below and the sounds the user chose to keep (KEPT). A sound outside that set is smoothed onto one inside it, on a
philological ground where there is one. This overturns grammar.tex §2.4's
"a segment that some daughter uses to tell two words apart is kept, however
rare it is".

DRAFT, to be combed through by hand: applied only by scripts/rank_features.py
--norms; vulgultra/phonology_constants.py is unchanged until it is approved.
docs/eval/smoothing.md (written by scripts/sound_norms.py) lists every rule
with the lects and words it changes.

Each rule lists alternatives in order of preference. The first whose sounds
are all in the active norm is used; failing that, the first alternative is
taken and its own sounds smoothed in turn. A rule with a ``check`` note is an
assumption still in question: the note says why, and what the alternative is.
"Reverse VL": the sound arose in Vulgar Latin or later from a Latin sound,
which is restored.
"""

from __future__ import annotations

import unicodedata
from typing import NamedTuple


class Rule(NamedTuple):
    alts: tuple[tuple[str, ...], ...]
    ground: str
    check: str = ""  # non-empty: an assumption in question, with the alternative


def _nfd(s: str) -> str:
    return unicodedata.normalize("NFD", s)


# The user, 2026-12-19: a tilde as in Portuguese, and only where Portuguese
# writes one (cão, mãe); a nasal written with n or m is that consonant (grande,
# bom). These are the vowels a tilde can sit on; NASAL_AS_SPELLED decides.
NASAL_VOWELS: frozenset[str] = frozenset(_nfd(v) for v in ("ã", "ẽ", "ĩ", "õ", "ũ"))

# The user, 1 January 2027 (docs/tables/lexicon_rules.html and the chat after
# it): three r sounds, "tapped, rolled, throat" (Spanish pero / perro, French r),
# all written r. They stay sounds of their own although fewer than half the
# daughters use them. Every nasal vowel is kept too, written with a tilde
# (French vin is vẽ); NASAL_AS_SPELLED no longer applies.
KEPT: frozenset[str] = frozenset(("ɾ", "ʀ"))

# What a listener takes for one sound although the language keeps them apart:
# a tapped or throat r is still an r to a daughter that rolls it. Recognition
# compares words through this (scripts/shared_words.py); the user, 1 January
# 2027, on counting the three r's as one there: "yea".
HEARD_AS_ONE: dict[str, str] = {"ɾ": "r", "ʀ": "r"}
# A sound the table has no rule for is read as the sound it is a variant or a spelling of, before it could be kept
# as it stands: Spanish and Occitan ɣ and β are g and b between vowels (ba⟨ɣ⟩a was a root of 1 January), and a
# mark comes off: palatal ʲ, aspirated ʰ, labial ʷ, and every combining mark (voiceless, breve, dental, a source's
# diaeresis: Piedmontese esu\u0308rdi) but the nasal tilde and the tie of an affricate.
VARIANT_OF: dict[str, str] = {"ɣ": "ɡ", "β": "b", "ü": "y", "ʏ": "y"}
MARKS = ("ʲ", "ʰ", "ʷ")
KEPT_MARKS = ("\u0303", "\u0361")


def plain_sound(p: str) -> str:
    """The sound without its marks (``MARKS``, and combining marks but ``KEPT_MARKS``)."""
    return "".join(ch for ch in p if ch not in MARKS and (ch in KEPT_MARKS or not unicodedata.combining(ch)))


SMOOTH: dict[str, Rule] = {
    # --- Oral vowels. With all 36 lects, ɛ and ɔ are in the norm and stay. ---
    "ɛ": Rule((("e",),), "Latin ĕ gave ɛ, ē/ĭ gave e; where the norm has one front mid vowel "
              "(es+pt: Spanish has one), they are one again"),
    "ɔ": Rule((("o",),), "Latin ŏ gave ɔ, ō/ŭ gave o; one back mid vowel where the norm has one"),
    "ɑ": Rule((("a",),), "a back variant of a (< Latin a)"),
    "ɒ": Rule((("a",),), "a rounded back a (< Latin a)",
              "which lects and words: see the examples; if any come from Latin o, o is the better target"),
    "ɐ": Rule((("a",),), "central a: Portuguese, Galician and Mirandese unstressed a, a before a nasal "
              "(< Latin a)"),
    "æ": Rule((("a",),), "a front a (< Latin a, as Emilian ä)",
              "if some words come from Latin e, e is the better target for them"),
    "ʌ": Rule((("ɔ",), ("o",)), "an unrounded back vowel; the nearest back vowel",
              "origin not checked: a (if < Latin a) or ɔ/o (if < Latin o); three forms to look at by hand"),
    "y": Rule((("u",),), "reverse VL: u [y] < Latin ū (luna > French lune, Lombard lüna)"),
    "ø": Rule((("o",),), "reverse VL: eu [ø] < Latin ō/ŏ in an open syllable (focu > feu)",
              "some ø come from Latin e (French deux < duos is o, but peu < paucu is au): o is right for most"),
    "œ": Rule((("ɔ",), ("o",)), "reverse VL: open eu [œ] < Latin ŏ (cor > cœur, novu > neuf)"),
    "ə": Rule((("e",),), "schwa < an unstressed e or a (French e muet, Catalan unstressed a/e, "
              "Occitan and northern Italo-Romance final vowels)",
              "Catalan ə is also unstressed a (casa [ˈkazə]); e restores e-words, a would restore a-words. "
              "One target for both, or by word"),
    "ɨ": Rule((("i",),), "the nearest high vowel",
              "Romanian î/â [ɨ] mostly comes from Latin a before a nasal (cane > câine, manu > mână): "
              "a is the reverse-VL target for those; i (here) is only the nearest sound"),
    # --- Nasal vowels: onto ã ẽ ĩ õ ũ, written with a tilde (NASAL_VOWELS). ---
    _nfd("ɛ̃"): Rule(((_nfd("ẽ"),),), "French, Walloon, Picard, Norman nasal e/i (vin [vɛ̃]); the nearest "
                    "Portuguese-style nasal",
                    "French in [ɛ̃] comes from Latin ī/ĭ + n (vinu): ĩ would follow Latin, ẽ follows the sound"),
    _nfd("ɑ̃"): Rule(((_nfd("ã"),),), "French an/en [ɑ̃] < Latin a + n and e + n (campu > champ)"),
    _nfd("ɐ̃"): Rule(((_nfd("ã"),),), "Portuguese ã (mão, cão), the same vowel"),
    _nfd("ɔ̃"): Rule(((_nfd("õ"),),), "French on [ɔ̃] < Latin o + n (bonu > bon)"),
    _nfd("œ̃"): Rule(((_nfd("ũ"),),), "French un [œ̃] < Latin ūnu (Portuguese um [ũ])",
                    "most French speakers now say ɛ̃ for un: ẽ would follow today's sound"),
    _nfd("ə̃"): Rule(((_nfd("ẽ"),),), "a nasal schwa; the nearest nasal mid vowel",
                    "which lects and words: see the examples"),
    # --- Rhotics: ɾ and ʀ are KEPT (the user, 1 January 2027), so only ʁ and an r outside the norm move. ---
    "ɾ": Rule((("r",),), "one r: tap and trill are one Latin r",
              "Spanish, Portuguese and Catalan tell tap from trill (pero / perro, caro / carro): "
              "merging makes such pairs homophones"),
    "ʀ": Rule((("r",), ("ɾ",)), "uvular r (French, some Occitan and Portuguese) < Latin r"),
    "ʁ": Rule((("r",), ("ɾ",)), "uvular r < Latin r (rr and initial r in Portuguese)"),
    "r": Rule((("ɾ",),), "one r (only where r is outside the norm)"),
    # --- Sibilants and affricates. ---
    "θ": Rule((("s",),), "Castilian θ < Old Spanish ts (c + e/i, z); Andalusian, Canarian, American "
              "Spanish and every other Iberian lect say s"),
    "t͡s": Rule((("s",),), "ts < Latin c + e/i or t + i (Italian z, Romanian ț); s as in French and "
                "seseo Spanish",
                "t͡ʃ (Italian c + e/i) is in the norm and nearer in sound; s follows the western outcome"),
    "t͡sʲ": Rule((("s",),), "as t͡s"),
    "d͡z": Rule((("z",), ("s",)), "voiced as t͡s: Italian z, Aromanian and Venetian dz < Latin d + i, g + e/i",
                "d͡ʒ is in the norm and nearer in sound; z follows the western outcome"),
    "ʒ": Rule((("d͡ʒ",), ("j",)), "French, Portuguese and Catalan j, g + e/i [ʒ] were d͡ʒ in Old French and "
              "Old Portuguese (< Latin consonantal i and g + e/i: iocu > jeu, gente > gent)",
              "j restores Latin consonantal i itself (iocu); ʃ would merge it with x/ch. d͡ʒ is one step back, "
              "and the sound Italian has"),
    "d͡ʒ": Rule((("j",),), "Latin consonantal i, g + e/i (only where d͡ʒ is outside the norm)"),
    "x": Rule((("ʃ",), ("j",)), "Spanish jota [x] < Old Spanish ʃ (x: dixo) and ʒ (j, g + e/i: mujer, "
              "ojo < oculu)",
              "ʃ restores Old Spanish x-words and matches Portuguese (baixo); it does not restore ojo/mujer "
              "(Latin cl, li: Portuguese olho, mulher with ʎ > l j). With es+pt, where ʃ is outside the norm, "
              "the second choice j applies. Since 2 January 2027 only between vowels: elsewhere ``jota`` "
              "gives d͡ʒ"),
    "ʃ": Rule((("s",),), "the nearest sibilant (only where ʃ is outside the norm: Portuguese final s [ʃ] "
              "is s in Spanish)"),
    "z": Rule((("s",),), "the voiceless partner (only where z is outside the norm)"),
    "t͡ʃ": Rule((("ʃ",), ("t",)), "Old Portuguese ch [t͡ʃ] became ʃ; Spanish ch < Latin ct (nocte > noche) "
                "is t in reverse (only where t͡ʃ is outside the norm)",
                "with es+pt the second choice t applies: noche > note (Portuguese noite)"),
    "v": Rule((("b",),), "Spanish merges b and v (only where v is outside the norm)"),
    # --- Palatalised velars: reverse VL to k, g. ---
    "t͡ɕ": Rule((("k",),), "reverse VL: Romansh tg < Latin c + a, ct (cane > tgaun, nocte > notg)",
                "t͡ʃ is in the norm and nearer in sound (French chien, Italian cane keeps k); k follows Latin"),
    "c": Rule((("k",),), "reverse VL: Friulian cj < Latin c + a (cane > cjan)",
              "t͡ʃ is nearer in sound; k follows Latin and Italian"),
    "ɟ": Rule((("ɡ",),), "reverse VL: Friulian gj < Latin g + a (gattu > gjat)",
              "d͡ʒ is nearer in sound; ɡ follows Latin"),
    "kʲ": Rule((("k",),), "reverse VL: Romanian ochi [okʲ] < oculi (the palatal is the plural ending)"),
    # --- Glides and non-syllabic vowels. ---
    "ɥ": Rule((("w",),), "the glide of French u [y] (huit, lui); w as y becomes u"),
    _nfd("i̯"): Rule((("j",),), "a non-syllabic i is the glide j"),
    _nfd("u̯"): Rule((("w",),), "a non-syllabic u is the glide w"),
    _nfd("e̯"): Rule((("j",),), "Romanian ea [e̯a] < Latin ē, e: the rising diphthong ja",
                    "e is the other choice (ea > e, monophthong)"),
    _nfd("o̯"): Rule((("w",),), "Romanian oa [o̯a] < Latin ŏ: the rising diphthong wa",
                    "o is the other choice (oa > o, monophthong)"),
    # --- Others. ---
    "ð": Rule((("d",),), "Latin d (lenited between vowels)"),
    "ŋ": Rule((("n",),), "velar n: n before k, g, or word-final in a few lects"),
    "h": Rule(((),), "Latin h was lost in every daughter; a later h is dropped",
              "where h comes from Latin f (Gascon, Extremaduran and Andalusian jacer < facere), f restores "
              "it: done for Gascon only; Romanian and Aromanian h comes from Slavic or Greek loans"),
}

SMOOTH_BY_LECT: dict[str, dict[str, Rule]] = {
    **{lect: {"ə": Rule((("a",),), "Eastern ă < mostly unstressed Latin a (casa > casă)",
                        "some ă come from e or i after labials (Romanian păr < pilu): e for those")}
       for lect in ("ro", "rup", "ruo", "ruq")},
    **{lect: {"ɨ": Rule((("e",),), "Portuguese/Mirandese reduced unstressed e [ɨ], spelled e (noite)")}
       for lect in ("pt", "mwl")},
    "gsc": {"h": Rule((("f",),), "reverse VL: Gascon h < Latin f (filiu > hilh, farina > haria)")},
}


# The transcriber writes nasal vowels decomposed (vowel + U+0303); so does this table.
assert all(_nfd(k) == k for k in SMOOTH), "keys must be NFD"
assert all(_nfd(k) == k for rules in SMOOTH_BY_LECT.values() for k in rules), "keys must be NFD"


def rule_for(p: str, lang: str) -> Rule | None:
    return SMOOTH_BY_LECT.get(lang, {}).get(p) or SMOOTH.get(p)


# Lects whose reader leaves a nasal vowel only where the spelling writes a
# tilde (vulgultra/phonology_constants.py, pt-pt notation).
TILDE_LECTS = frozenset({"pt", "mwl"})

NASAL_AS_SPELLED = Rule(
    ((),),
    "a nasal is written with a tilde only where the source writes one (Portuguese cão, mãe, irmã, põe). "
    "Everywhere else the word is written with n or m, and keeps it as a consonant after the plain vowel: "
    "n, or m before p and b (French bon > bon, vin > ven, monde > mond, chambre > chamber; un > un). "
    "Portuguese needs no smoothing for this: its reader keeps the n and m the voice says "
    "(grande, bom, um, homem > omem)",
    "the user's call (19 December): grande is \"grahn-djee\" and bom is \"bohm\", not grãde and bõ. "
    "For French, Walloon, Picard and the other northern lects the n is no longer said: restoring it "
    "follows their spelling and Latin, not their pronunciation",
)


def denasalize(seq: list[str], lang: str) -> list[str]:
    """Apply NASAL_AS_SPELLED: in a tilde lect only before a consonant, elsewhere everywhere."""
    from syllable_units import is_glide, is_vowel

    out: list[str] = []
    for i, p in enumerate(seq):
        nxt = seq[i + 1] if i + 1 < len(seq) else None
        before_consonant = nxt is not None and not is_vowel(nxt) and not is_glide(nxt)
        if p in NASAL_VOWELS and (before_consonant or lang not in TILDE_LECTS):
            out.append(_nfd(p)[0])
            if nxt not in ("m", "n", "ɲ"):
                out.append("m" if nxt in ("p", "b") else "n")
        else:
            out.append(p)
    return out


def smooth(seq: list[str], lang: str, norm: set[str], _depth: int = 0) -> list[str]:
    """Replace every sound outside ``norm``; a sound with no rule is kept. A nasal
    vowel stays nasal (the user, 1 January 2027: "every nasal vowel kept as ã, ẽ,
    õ"); ``denasalize`` was the rule of 19 December."""
    return _smooth_segments(seq, lang, norm, _depth)


def jota(seq: list[str], i: int, norm: set[str]) -> str | None:
    """Spanish jota [x] by its place (the user, 2 January 2027: "spanish 'j' -> 'dj' as in portuges ... if it is
    a leading 'j'", and "reloj -> relogio in portuguese, so that tracks"): between vowels ʃ, as Portuguese has
    x there (faja, faixa; quejar, queixar); at the start of a word, after a consonant and at the end d͡ʒ,
    written j, where Portuguese has j or g (juvenil; franja; objeción, objeção; reloj, relógio)."""
    from syllable_units import is_vowel
    if seq[i] != "x" or "x" in norm or "d͡ʒ" not in norm:
        return None
    between = 0 < i < len(seq) - 1 and is_vowel(seq[i - 1]) and is_vowel(seq[i + 1])
    return "ʃ" if between else "d͡ʒ"


def _smooth_segments(seq: list[str], lang: str, norm: set[str], _depth: int) -> list[str]:
    out: list[str] = []
    for i, p in enumerate(seq):
        placed = jota(seq, i, norm)
        if placed:
            out.append(placed)
            continue
        rule = None if (p in norm or p in NASAL_VOWELS) else rule_for(p, lang)
        if rule is None and p not in norm and p not in NASAL_VOWELS and _depth <= 3:
            plain = VARIANT_OF.get(p) or plain_sound(p)
            if plain and plain != p:
                out.extend(_smooth_segments([plain], lang, norm, _depth + 1))
                continue
        if rule is None or _depth > 3:
            out.append(p)
            continue
        norm_plus = norm | NASAL_VOWELS
        pick = next((a for a in rule.alts if all(x in norm_plus for x in a)), None)
        out.extend(pick if pick is not None else _smooth_segments(list(rule.alts[0]), lang, norm, _depth + 1))
    return out


def spell(seq: list[str], extra: dict[str, str] | None = None) -> str:
    """A word as Vulgultra writes it (phonology.written, the user's letters of
    1 January 2027). ``extra`` spells further sounds letter for letter. Sounds
    with no letter stay in brackets."""
    from vulgultra.phonology import spelling, written

    if not extra:
        return written(list(seq))
    out: list[str] = []
    for p, text in zip(seq, spelling(list(seq))):    # the whole word: a glide's letter depends on its neighbours
        out.append(extra[p] if p in extra else written([p]) if p in NASAL_VOWELS else text)
    return "".join(out)


def norm_inventory(consensus: list[str] | set[str]) -> set[str]:
    """The sounds Vulgultra keeps: the consensus, the nasal vowels and KEPT."""
    return set(consensus) | NASAL_VOWELS | KEPT
