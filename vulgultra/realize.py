"""Surface realization: gender, number, articles, verbs, copula.

Nouns have gender and number and no case: a noun is the same word as
subject and as object, as in every daughter. Adjectives agree in gender
and number. Definite articles o/a/os/as mark definiteness. Copula is
suppletive (é/e).
"""

from __future__ import annotations

import re

from vulgultra.optimizer import VERB_SLOTS
from vulgultra.paradigms import PERSONS, VERB_TEMPLATES
from vulgultra.inflection import SPEC_TABLE, attach, conjugation_vowel, gender_from_theme, nominal, verbal
from vulgultra.morphology_constants import NOUN_SLOT_NAMES
from vulgultra.paradigms import NOUN_TEMPLATES
from vulgultra.phonology import count_syllables, from_orthography, spelling, to_orthography
from vulgultra.romance_swadesh import GENDER_PAIRS, concepts as swadesh_concepts
from vulgultra.morphology_constants import ARTICLES, COPULA_PRS, PERSON_OF

_PAIR_GENDER = {}
for _m, _f in GENDER_PAIRS:
    _PAIR_GENDER[_m] = "m"
    _PAIR_GENDER[_f] = "f"

# Inherent gender for demo (and common) nouns. Romance majority, ES/PT-first.
INHERENT_GENDER: dict[str, str] = {
    **_PAIR_GENDER,
    "woman": "f", "wife": "f", "mother": "f",
    "man": "m", "husband": "m", "father": "m",
    "child": "m",
    "water": "f", "night": "f", "moon": "f", "earth": "f", "sea": "f",
    "sun": "m", "fire": "m", "wind": "m", "fish": "m", "dog": "m",
    "day": "m", "year": "m", "sky": "m", "river": "m", "stone": "m",
}

_POS = {row["id"]: row["pos"] for row in swadesh_concepts()}

def gender_of(concept_id: str) -> str:
    return INHERENT_GENDER.get(concept_id, "m")


def add_ending(stem: str, ending: str) -> str:
    """Attach a verb ending. Merge same vowels (da+am→dam); replace a theme
    vowel only if a nucleus remains (kome+a→koma, ve+o→veo). Nouns and
    adjectives go through ``inflect_noun`` and ``inflect_adj``, which keep a
    root's own final vowel (``inflection.nominal``)."""
    if not ending:
        return stem
    try:
        return to_orthography(attach(from_orthography(stem), from_orthography(ending)))
    except AttributeError:
        pass    # not sounds: join the letters
    if stem and stem[-1] in "aeiou" and ending[0] in "aeiou":
        chopped = stem[:-1]
        if stem[-1] == ending[0] or any(c in "aeiou" for c in chopped):
            stem = chopped
    return stem + ending


def verb_stem(infinitive: str) -> str:
    inf = infinitive.lower()
    for theme, suf in (
        ("a", "are"), ("e", "ere"), ("i", "ire"),
        ("a", "ari"), ("i", "iri"), ("e", "eri"),
    ):
        if inf.endswith(suf):
            left = inf[: -len(suf)]
            if any(c in "aeiou" for c in left):
                return left
            if left:
                return left + theme  # dare → da, not d
    for suf in ("ar", "er", "ir"):
        left = inf[: -len(suf)]
        if inf.endswith(suf) and any(c in "aeiou" for c in left):
            return left
    if inf.endswith("r") and len(inf) > 1:
        stem = inf[:-1]
        if any(c in "aeiou" for c in stem):
            return stem
    return inf


def endings_for_lang(lang: str) -> dict[str, str]:
    """Paradigm of that lect. Missing lang is a bug, not a sister fallback."""
    if lang not in VERB_TEMPLATES:
        raise KeyError(f"no conjugation table for {lang!r}")
    tmpl = VERB_TEMPLATES[lang]
    return {slot: to_orthography(seq) for slot, seq in zip(VERB_SLOTS, tmpl)}


def inflect_verb(
    infinitive: str,
    person: str,
    tense: str,
    verb_endings: dict[str, str],
    source_lang: str | None = None,
) -> str:
    endings = endings_for_lang(source_lang) if source_lang else verb_endings
    slot = f"{tense}_{person}"
    ending = endings.get(slot, "")
    try:
        # A verb keeps its own theme vowel where the table's ending only
        # repeats the table's conjugation (come + a = come): inflection.verbal.
        vowel = conjugation_vowel(from_orthography(endings.get("prs_3sg", "")))
        said = verbal(from_orthography(infinitive), from_orthography(ending), vowel)
    except AttributeError:
        # not sounds: join the letters
        stem = verb_stem(infinitive)
        if ending and stem.endswith(ending):
            return stem
        return add_ending(stem, ending)
    return _spell(said, infinitive, ending, *endings.values())


_CHUNK = re.compile(r"⟨[^⟩]*⟩|.", re.S)


def lects_of(source: str) -> tuple[str, ...]:
    """The lect codes in a root's source label ("pt", "es = pt", "it/fr")."""
    return tuple(code for code in re.findall(r"[a-z]+", source or "") if code in NOUN_TEMPLATES)


def _spell(said: list[str], *texts: str) -> str:
    """The word as it is written (a glide as u or i, by what stands beside it).
    A sound the orthography has no letter for is written as the caller wrote it."""
    written: dict[str, str] = {}
    for text in texts:
        for chunk in _CHUNK.findall(text):
            for sound in from_orthography(chunk):
                written.setdefault(sound, chunk)
    return "".join(written.get(sound, text) if text.startswith("⟨") else text
                   for sound, text in zip(said, spelling(said)))


def _table(endings: dict[str, str]) -> list[list[str]]:
    """The four cells as sounds; the grammar's own cell where one is left out."""
    return [from_orthography(endings[slot]) if endings.get(slot) else list(spec)
            for slot, spec in zip(NOUN_SLOT_NAMES, SPEC_TABLE)]


def _nominal(stem: str, gender: str, number: str, endings: dict[str, str],
             pos: str, lects: tuple[str, ...]) -> str:
    name = f"{gender}_{number}"
    if name not in endings:
        # A cell the caller's table leaves out: the singular of its gender.
        name = f"{gender}_sg"
    slot = NOUN_SLOT_NAMES.index(name)
    table = _table(endings)
    try:
        said = nominal(from_orthography(stem), table, slot, pos, lects)
    except AttributeError:
        # not sounds (a meaning with no root is spelled by its id): the word as it is
        return stem
    return _spell(said, stem, *endings.values())


def inflect_noun(
    stem: str,
    gender: str,
    number: str,
    noun_endings: dict[str, str],
    lects: tuple[str, ...] = (),
) -> str:
    """A noun's singular or plural. The singular is the root itself; the
    plural keeps a root's own final vowel (gato, gatos). There is no case.
    ``lects``: the lects that attest the root."""
    return _nominal(stem, gender, number, noun_endings, "noun", lects)


def inflect_adj(
    stem: str,
    gender: str,
    number: str,
    adj_endings: dict[str, str],
    lects: tuple[str, ...] = (),
) -> str:
    """An adjective agreeing with a noun of ``gender`` and ``number``. A root
    in o or u takes a for the feminine; a root in e has one form; a root that
    ends in a consonant changes only where every lect in ``lects`` does."""
    return _nominal(stem, gender, number, adj_endings, "adj", lects)


def noun_gender(concept_id: str, stem: str, lects: tuple[str, ...] = ()) -> str:
    """A noun's gender: the listed one, else what its own final vowel shows."""
    return INHERENT_GENDER.get(concept_id) or gender_from_theme(from_orthography(stem), lects)


def article(gender: str, number: str = "sg") -> str:
    return ARTICLES[f"{gender}_{number}"]


def copula(person: str) -> str:
    return COPULA_PRS.get(person, COPULA_PRS["3sg"])


def is_proper_pos(pos: str) -> bool:
    """Proper names stay invariant and retain initial capitalization."""
    return pos.casefold() in {"proper", "proper_noun", "proper-name", "name", "character"}


def _subject_person(tokens: list[str]) -> str:
    for tok in tokens:
        if tok in PERSON_OF:
            return PERSON_OF[tok]
    return "3sg"


def realize_sentence(
    tokens: list[str],
    roots: dict[str, dict],
    verb_endings: dict[str, str],
    adj_endings: dict[str, str],
    candidates: dict | None = None,
    noun_endings: dict[str, str] | None = None,
) -> list[dict[str, str]]:
    """
    tokens → list of {form, src, concept, role}.
    def_art is not a word: it triggers o/a on the following noun.
    """
    person = _subject_person(tokens)
    out: list[dict[str, str]] = []
    pending_art = False
    np_gender = "m"

    for i, tok in enumerate(tokens):
        if tok == "def_art":
            pending_art = True
            continue

        pos = _POS.get(tok, "")
        root = roots.get(tok, {})
        pos = str(root.get("pos") or pos)
        stem = root.get("orthography", tok)
        src = root.get("source_lang", "?")

        if is_proper_pos(pos):
            out.append({
                "form": stem[:1].upper() + stem[1:] if stem else stem,
                "src": src,
                "concept": tok,
                "role": "proper_noun",
            })
            continue

        lects = lects_of(src)

        if pos == "noun":
            closed = set(ARTICLES.values()) | set(COPULA_PRS.values())
            if stem in closed and candidates and tok in candidates:
                alts = [
                    c for c in candidates[tok]
                    if c.orthography not in closed and c.violations == 0
                ]
                if alts:
                    alt = min(alts, key=lambda c: (c.syllables, c.source_lang, c.source_word))
                    stem = alt.orthography
                    src = alt.source_lang
            lects = lects_of(src)
            np_gender = noun_gender(tok, stem, lects)
            if pending_art:
                out.append({
                    "form": article(np_gender),
                    "src": "pt",
                    "concept": "def_art",
                    "role": "art",
                })
                pending_art = False
            if noun_endings:
                stem = inflect_noun(stem, np_gender, "sg", noun_endings, lects=lects)
            out.append({"form": stem, "src": src, "concept": tok, "role": "noun"})
            continue

        if pos == "adj":
            form = inflect_adj(stem, np_gender, "sg", adj_endings, lects=lects)
            out.append({"form": form, "src": src, "concept": tok, "role": "adj"})
            continue

        if tok == "copula":
            out.append({
                "form": copula(person),
                "src": "pt",
                "concept": "copula",
                "role": "cop",
            })
            continue

        if pos == "verb":
            # Lexicon paradigm (one present row), not the root's source lect.
            form = inflect_verb(stem, person, "prs", verb_endings)
            out.append({"form": form, "src": src, "concept": tok, "role": "verb"})
            continue

        out.append({"form": stem, "src": src, "concept": tok, "role": pos or "x"})

    return out


def form_syllables(form: str) -> int:
    return count_syllables(from_orthography(form))
