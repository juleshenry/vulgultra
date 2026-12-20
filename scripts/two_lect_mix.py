#!/usr/bin/env python3
"""Two-lect mixtures: Vulgultra's root method run on any two lects.

Portugespanhol (scripts/portugespanhol.py) was the first, on Spanish and
Portuguese. This script builds any pair, with three corrections that the
first three pairs showed were needed, and draws their sample sentences.

    build a,b           the whole pipeline for the pair, into data/mix/<ab>/
                        (--measure word: the shortlist counts the words the
                        endings build on a root, not the bare root; that
                        build goes to data/mix/<ab>.word/ and the report sets
                        it beside the other)
    report a,b          docs/eval/mix_<ab>.md: the rules applied, numbers,
                        measures, sample sentences, every root
    samples a,b c,d ... docs/eval/two_lect_samples.html: each mixture's sample
                        sentences, every word coloured by the lect it comes
                        from, rewritten sounds underlined

What a pair does differently from the 36-lect pipeline:

1. Its sound set (pair_sound_set). It starts from the sounds both lects have
   (scripts/sound_norms.py). A sound outside it is rewritten by the draft
   table of scripts/smoothing.py, except that
   - a nasal vowel is handled by the table's own rule (a tilde only where
     the source writes one, as Portuguese cão; elsewhere vowel + n);
   - a rewrite may land on a sound only one of the two lects has, provided
     that sound itself stays: French ʒ goes to Italian d͡ʒ, where the shared
     set alone would send it on to j;
   - no sound is rewritten onto one that is too far from it (PanPhon distance
     over FAR), unless that is the first choice of a rule the table labels
     "reverse VL". Such a sound is kept and gets a letter of its own: French ʀ
     beside Italian r is written ř.
2. Its small words. The masculine article is the pair's own ``def_art`` root,
   and the feminine article and the copula are picked by the same rule from
   the two lects' forms (SMALL_WORDS), where the spec's placeholders o/a and e
   were printed before for every pair. They are also the forms the anneal's
   homophone tier reserves.
3. Its tie-break. Between the form closer to the other language and the
   form with fewer sounds comes a tier of its own: the form attested as it
   stands, that is, with the fewest rewritten sounds. With "fewer sounds"
   alone, Portugespanhol was 71 Spanish roots to 107 Portuguese and 68 roots
   had a rewritten sound; with this tier it is 91 to 87, and 37. Without
   "fewer sounds" at all, the sound-share tier decides over a hundred roots
   and the anneal no longer finds the same lexicon twice. The tier is folded
   into the support number (ATTESTED), so the Rust anneal is unchanged.
4. Its letters. Sounds the orthography has no letter for yet (decision 0.1)
   are written with the letters of LETTERS on these pages only. A glide is
   written u or i, as the lects write it (agua, not agwa; y between two
   vowels, oyes), and an i or u that is a syllable of its own beside another
   vowel takes an acute (fría).
5. Its sentences. Every word is whole: a root as it stands, or the word as
   the root's own lect inflects it (INFLECTED). No ending is added for a
   noun's role, since Vulgultra has no case, and the shared sentence printer
   with its one verb table is not used.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import smoothing as _smoothing  # noqa: E402
from smoothing import NASAL_VOWELS, norm_inventory, rule_for, smooth  # noqa: E402
from vulgultra.g2p import transcribe_and_repair  # noqa: E402
from syllable_units import is_glide, is_vowel  # noqa: E402
from vulgultra.phonology import (  # noqa: E402
    count_syllables, from_orthography, phonemic_edit_distance, to_orthography,
)
from vulgultra.realize import INHERENT_GENDER  # noqa: E402
from vulgultra.romance_swadesh import SENTENCES, concepts as swadesh_concepts  # noqa: E402

NAMES = {"es": "Spanish", "pt": "Portuguese", "it": "Italian", "fr": "French",
         "ro": "Romanian", "rm": "Romansh", "ca": "Catalan", "oc": "Occitan"}
# The mixture's own name, where it has one.
MIX_NAMES = {("es", "pt"): "Portugespanhol"}
# One colour per lect, the same in every pair.
COLOURS = {"es": "#c0392b", "pt": "#1e8449", "it": "#1f6fb2", "fr": "#8e44ad",
           "ro": "#c27c0e", "rm": "#0f8a7a", "ca": "#b03a6f", "oc": "#5d6d7e"}

# "Differing too much": PanPhon's weighted feature distance between a sound and
# what it would be rewritten as. The table's rewrites fall in two groups, with
# nothing between: y→u, ø→o, θ→s, ə→e, ɥ→w at 0.9 or less, affricate to
# fricative (ʒ→d͡ʒ, t͡ʃ→ʃ) at 1.5 and t͡ɕ→k, x→ʃ at 1.9; then ʀ→r at 2.1, ʁ→r at
# 4.6, x→j at 4.8, ʒ→j at 5.4.
FAR = 2.0
# "Attested as it stands", as a tier right under support: an option's support
# is written support × ATTESTED + (ATTESTED − 1 − its rewritten sounds).
ATTESTED = 100
# A variant by position, not a sound of its own: never kept apart.
POSITIONAL = {"ŋ"}
TILDE_LETTERS = "ãẽĩõũ"

# Letters, for these pages only, for sounds the orthography has none for yet.
# The first two groups are the rules of this script (tilde: a nasal vowel;
# ř: an r too far from the pair's other r). The last group is provisional.
LETTERS = {
    "ɑ̃": "ã", "ɐ̃": "ã", "ã": "ã", "ɛ̃": "ẽ", "ẽ": "ẽ", "ə̃": "ẽ", "ĩ": "ĩ",
    "ɔ̃": "õ", "õ": "õ", "œ̃": "ũ", "ũ": "ũ",
    "ʀ": "ř", "ʁ": "ř", "ɾ": "r",
    "ɛ": "è", "ɔ": "ò", "d͡ʒ": "j", "ʒ": "ž", "t͡s": "ț", "x": "h",
}
LETTERS = {unicodedata.normalize("NFD", k): v for k, v in LETTERS.items()}
PROVISIONAL = ("ɛ", "ɔ", "d͡ʒ", "ʒ", "t͡s", "x")

# The feminine article and the 3sg copula of each lect, as written. The grid
# has a row for the masculine article (def_art) but none for these. Romanian's
# article is a suffix (-ul, -a), so it gives no word here.
SMALL_WORDS: dict[str, dict[str, list[str]]] = {
    "es": {"f_sg": ["la"], "cop_3sg": ["es"]},
    "pt": {"f_sg": ["a"], "cop_3sg": ["é"]},
    "it": {"f_sg": ["la"], "cop_3sg": ["è"]},
    "fr": {"f_sg": ["la"], "cop_3sg": ["est"]},
    "ro": {"f_sg": [], "cop_3sg": ["e", "este"]},
    "rm": {"f_sg": ["la"], "cop_3sg": ["è"]},
}
SMALL_LABEL = {"f_sg": "article f_sg", "cop_3sg": "copula 3sg"}
SMALL_MEANING = {"f_sg": "def_art", "cop_3sg": "copula"}

DECIDED = {
    "only shortest form": "shorter, or the same in both",
    "hom": "avoids a homophone",
    "support": "closer to the other language",
    "attested": "attested as it stands",
    "phones": "fewer sounds",
    "inv": "closer to the average sound shares",
    "last": "alphabet (free choice)",
    "exact tie": "tie",
    "pin": "pinned",
}

# The demo sentences in the four lects SENTENCES does not carry (it has es and
# pt). Written for this report, for comparison only, with the grid's own words
# where a lect has several (Romanian bărbat 'man', Romansh smilegiar 'smile').
# The Romansh lines are to be checked by a speaker: the grid's rm column mixes
# Rumantsch Grischun and Sursilvan spellings (chaun, gat).
REFERENCE: dict[str, dict[str, str]] = {
    "it": {
        "red_cat_smiles": "Il gatto rosso sorride.", "dog_is_big": "Il cane è grande.",
        "water_is_cold": "L'acqua è fredda.", "i_see_sun": "Io vedo il sole.",
        "woman_eats_fish": "La donna mangia pesce.", "fire_is_red": "Il fuoco è rosso.",
        "we_give_water": "Noi diamo acqua.", "man_is_good": "L'uomo è buono.",
        "night_is_black": "La notte è nera.", "you_hear_wind": "Tu senti il vento.",
    },
    "fr": {
        "red_cat_smiles": "Le chat rouge sourit.", "dog_is_big": "Le chien est grand.",
        "water_is_cold": "L'eau est froide.", "i_see_sun": "Je vois le soleil.",
        "woman_eats_fish": "La femme mange du poisson.", "fire_is_red": "Le feu est rouge.",
        "we_give_water": "Nous donnons de l'eau.", "man_is_good": "L'homme est bon.",
        "night_is_black": "La nuit est noire.", "you_hear_wind": "Tu entends le vent.",
    },
    "ro": {
        "red_cat_smiles": "Pisica roșie zâmbește.", "dog_is_big": "Câinele este mare.",
        "water_is_cold": "Apa este rece.", "i_see_sun": "Eu văd soarele.",
        "woman_eats_fish": "Femeia mănâncă pește.", "fire_is_red": "Focul este roșu.",
        "we_give_water": "Noi dăm apă.", "man_is_good": "Bărbatul este bun.",
        "night_is_black": "Noaptea este neagră.", "you_hear_wind": "Tu auzi vântul.",
    },
    "rm": {
        "red_cat_smiles": "Il gat cotschen smilegia.", "dog_is_big": "Il chaun è grond.",
        "water_is_cold": "L'aua è freida.", "i_see_sun": "Jau ves il sulegl.",
        "woman_eats_fish": "La dunna maglia pesch.", "fire_is_red": "Il fieu è cotschen.",
        "we_give_water": "Nus dain aua.", "man_is_good": "L'um è bun.",
        "night_is_black": "La notg è naira.", "you_hear_wind": "Ti audas il vent.",
    },
}
UNCHECKED_REFERENCE = {"rm"}

# Where a lect's own sentence uses a word the 213-meaning list does not hold.
# The list has one meaning *fish*, and Spanish *pez* is its word; fish as food
# is Spanish *pescado*, so the Spanish line and the root differ there.
REFERENCE_NOTES: dict[str, dict[str, str]] = {
    "woman_eats_fish": {"es": "Spanish says pescado for fish as food. The word list has the one meaning "
                              "fish, and its Spanish word is pez, which is where pes comes from."},
}


def reference_note(pair_langs: tuple[str, str], sent: dict) -> str:
    notes = REFERENCE_NOTES.get(str(sent["id"]), {})
    return " ".join(notes[x] for x in pair_langs if x in notes)

# How each lect itself inflects its grid word in the sample sentences: the verb
# persons they use, and each adjective's feminine singular. A noun and a
# masculine adjective stand in their dictionary form, which is the root. No
# ending is added anywhere (the user, 19 December 2026: grammar comes from
# the sources; 20 December: "i dont want to restore cases"). The Romansh forms are to be checked
# with the reference lines.
INFLECTED: dict[str, dict[str, dict[str, str]]] = {
    "es": {"sonreír": {"3sg": "sonríe"}, "ver": {"1sg": "veo"}, "comer": {"3sg": "come"},
           "dar": {"1pl": "damos"}, "oír": {"2sg": "oyes"},
           "frío": {"f": "fría"}, "negro": {"f": "negra"}, "rojo": {"f": "roja"},
           "grande": {"f": "grande"}, "bueno": {"f": "buena"}},
    "pt": {"sorrir": {"3sg": "sorri"}, "ver": {"1sg": "vejo"}, "comer": {"3sg": "come"},
           "dar": {"1pl": "damos"}, "ouvir": {"2sg": "ouves"},
           "frio": {"f": "fria"}, "preto": {"f": "preta"}, "vermelho": {"f": "vermelha"},
           "grande": {"f": "grande"}, "bom": {"f": "boa"}},
    "it": {"sorridere": {"3sg": "sorride"}, "vedere": {"1sg": "vedo"}, "mangiare": {"3sg": "mangia"},
           "dare": {"1pl": "diamo"}, "sentire": {"2sg": "senti"},
           "freddo": {"f": "fredda"}, "nero": {"f": "nera"}, "rosso": {"f": "rossa"},
           "grande": {"f": "grande"}, "buono": {"f": "buona"}},
    "fr": {"sourire": {"3sg": "sourit"}, "voir": {"1sg": "vois"}, "manger": {"3sg": "mange"},
           "donner": {"1pl": "donnons"}, "entendre": {"2sg": "entends"},
           "froid": {"f": "froide"}, "noir": {"f": "noire"}, "rouge": {"f": "rouge"},
           "grand": {"f": "grande"}, "bon": {"f": "bonne"}},
    "ro": {"zâmbi": {"3sg": "zâmbește"}, "vedea": {"1sg": "văd"}, "mânca": {"3sg": "mănâncă"},
           "da": {"1pl": "dăm"}, "auzi": {"2sg": "auzi"},
           "rece": {"f": "rece"}, "negru": {"f": "neagră"}, "roșu": {"f": "roșie"},
           "mare": {"f": "mare"}, "bun": {"f": "bună"}},
    "rm": {"smilegiar": {"3sg": "smilegia"}, "vesair": {"1sg": "ves"}, "magliar": {"3sg": "maglia"},
           "dar": {"1pl": "dain"}, "udir": {"2sg": "audas"},
           "freid": {"f": "freida"}, "nair": {"f": "naira"}, "cotschen": {"f": "cotschna"},
           "grond": {"f": "gronda"}, "bun": {"f": "buna"}},
}
# The person a subject pronoun asks of its verb; any other subject, the third.
SUBJECTS = {"i": "1sg", "we": "1pl", "you_sg": "2sg"}
# A grid word whose gender is not its meaning's usual one (realize.INHERENT_GENDER).
LECT_GENDER = {("ro", "pisică"): "f"}


def reference(lang: str, sent: dict) -> str:
    return str(sent.get(lang) or REFERENCE.get(lang, {}).get(str(sent["id"]), ""))


def nfd(text: str) -> str:
    return unicodedata.normalize("NFD", text)


# A glide is written with its vowel's letter, as each of these lects writes it
# (agua, eu; chien > xien; Romansh aua): the user, 19 December 2026, "agua
# should not be agwa". After a tilde vowel it is Portuguese's o or e (cão, mãe).
# Between two vowels [j] stays y, as Spanish and French write it (oyes, essuyer).
GLIDE_LETTERS = {"w": "u", "j": "i"}
NASAL_GLIDE_LETTERS = {"w": "o", "j": "e"}
# So that a word's syllables can still be read off the page, an i or u that is
# a vowel of its own beside another vowel takes an acute, as in Spanish (fría,
# oír, against agua). This script's rule, for these pages.
HIATUS_LETTERS = {"i": "í", "u": "ú"}


def _vowel(p: str | None) -> bool:
    if p is None or is_glide(p):
        return False
    try:
        return is_vowel(p)
    except AttributeError:      # not a sound
        return False


def letters(seq: list[str]) -> list[str]:
    """A word's letters on these pages, one text for each sound."""
    seq = list(seq)
    out: list[str] = []
    for k, p in enumerate(seq):
        prev = seq[k - 1] if k else None
        nxt = seq[k + 1] if k + 1 < len(seq) else None
        between = p == "j" and _vowel(prev) and _vowel(nxt)
        if between:
            out.append("y")
        elif p in GLIDE_LETTERS:
            nasal = prev is not None and chr(0x303) in nfd(prev)
            out.append((NASAL_GLIDE_LETTERS if nasal else GLIDE_LETTERS)[p])
        elif p in HIATUS_LETTERS and (
                _vowel(nxt) or (nxt in GLIDE_LETTERS and not (nxt == "j" and k + 2 < len(seq) and _vowel(seq[k + 2])))
                or (_vowel(prev) and prev not in HIATUS_LETTERS)):
            out.append(HIATUS_LETTERS[p])
        else:
            out.append(LETTERS.get(nfd(p)) or to_orthography([p]))
    return out


def spell(seq: list[str]) -> str:
    return "".join(letters(seq))


def show(text: str) -> str:
    """A spelling in the lexicon's notation (a letter a sound, other sounds in
    brackets), in these pages' letters."""
    return spell(from_orthography(bracket(text)))


def letter(p: str) -> str:
    """The letter a sound is written with on these pages."""
    return spell([p])


def cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def bracket(text: str) -> str:
    """The lexicon's spelling in the realizer's notation: a tilde vowel, which
    the present spelling map has no letter for, goes in brackets as a sound."""
    return re.sub(r"⟨[^⟩]+⟩|[" + TILDE_LETTERS + "]",
                  lambda m: "⟨" + nfd(m.group(0).strip("⟨⟩")) + "⟩", unicodedata.normalize("NFC", text))


# --- one pair -----------------------------------------------------------------

def mix_dir(tag: str, measure: str = "root") -> Path:
    """A build that counts words (build --measure word) lies beside the one
    that counts bare roots, in data/mix/<ab>.word/. MIX_VARIANT (say ".fixed")
    puts a build beside the real one, to compare a build made with an
    experimental transcriber."""
    return ROOT / "data" / "mix" / (tag + os.environ.get("MIX_VARIANT", "")
                                    + ("" if measure == "root" else "." + measure))


@dataclass
class Pair:
    a: str
    b: str
    ranked: dict
    lex: dict
    raw: dict        # candidates.json: the shortlisted rows before any rewrite
    norms: dict
    measures: dict = field(default_factory=dict)
    measure: str = "root"   # what stage 1 counted: the bare root, or the words built on it

    @property
    def tag(self) -> str:
        return self.a + self.b

    @property
    def name(self) -> str:
        return MIX_NAMES.get((self.a, self.b)) or f"{NAMES.get(self.a, self.a)} + {NAMES.get(self.b, self.b)}"

    @property
    def roots(self) -> dict:
        return self.lex["roots"]

    @property
    def sound_set(self) -> set[str]:
        return norm_inventory(self.norms["consensus"])

    @property
    def small(self) -> dict:
        return self.ranked.get("small_words", {})


def load_pair(spec: str, measure: str = "root") -> Pair:
    a, b = spec.split(",")
    d = mix_dir(a + b, measure)
    need = {k: d / f"{k}.json" for k in ("ranked", "lexicon", "candidates", "norms")}
    missing = [str(p.relative_to(ROOT)) for p in need.values() if not p.is_file()]
    if missing:
        raise SystemExit(f"{a}+{b} is not built yet ({', '.join(missing)}): "
                         f"scripts/two_lect_mix.py build {a},{b}"
                         + ("" if measure == "root" else f" --measure {measure}"))
    read = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
    ranked = read(need["ranked"])
    if ranked["source"]["langs"] != [a, b]:
        raise SystemExit(f"{need['ranked']} is a {ranked['source']['langs']} grid, not {a},{b}")
    measures = d / "measures.json"
    lex = read(need["lexicon"])
    for root in lex["roots"].values():
        root["orthography"] = bracket(root["orthography"])
    return Pair(a, b, ranked, lex, read(need["candidates"]), read(need["norms"]),
                read(measures) if measures.is_file() else {}, measure)


def settled_by(root: dict) -> str:
    """The tier that settled a root, telling the attested tier from support."""
    sel = root["selection"]
    if sel["decided_by"] == "support" and abs((sel.get("runner_up_delta") or {}).get("support", ATTESTED)) < ATTESTED:
        return "attested"
    return sel["decided_by"]


def origin_of(pair: Pair, langs: list[str]) -> str:
    if {pair.a, pair.b} <= set(langs):
        return f"{pair.a} = {pair.b}"
    return "/".join(dict.fromkeys(langs))


def origin(pair: Pair, root: dict) -> str:
    return origin_of(pair, [s["lang"] for s in root["sources"]])


# --- the pair's sound set ---------------------------------------------------------

_DISTANCE = None


def far_apart(p: str, q: str) -> float:
    global _DISTANCE
    if _DISTANCE is None:
        import panphon.distance
        _DISTANCE = panphon.distance.Distance()
    return float(_DISTANCE.weighted_feature_edit_distance(p, q))


def grounded(why: str) -> bool:
    """The table labels the rule as restoring the Latin sound."""
    return why.startswith("reverse VL")


def pair_sound_set(a: str, b: str, shared: set[str], count: dict[str, Counter]) -> dict:
    """Which sounds outside the shared set are kept and which are rewritten:
    see the module docstring. ``count[lect][sound]`` is how often the lect's
    grid forms use the sound. The outcome does not depend on the order the
    sounds are taken in: a rewrite may land only on a sound that itself stays."""
    lects = (a, b)
    total = Counter()
    for lect in lects:
        total.update(count[lect])
    base = norm_inventory(shared)
    kept: dict[str, str] = {}
    refused: dict[str, list[str]] = {}  # a kept sound's rewrite, had it been allowed: its base letter
    rewritten: dict[str, str] = {}
    landed_on: dict[str, list[str]] = {}
    fate: dict[str, str] = {}

    def native(q: str, p: str) -> bool:
        """q is a sound one of the two really says, and not a rarer variant of p."""
        return any(count[lect][q] >= 2 and (count[lect][p] == 0 or count[lect][q] > count[lect][p])
                   for lect in lects)

    def stays(x: str, p: str) -> bool:
        if x in base:
            return True
        return native(x, p) and decide(x) == "kept"

    def keep(p: str, why: str) -> str:
        kept[p] = why
        fate[p] = "kept"
        return "kept"

    def decide(p: str) -> str:
        if p in fate:
            return fate[p]
        fate[p] = "open"  # a sound being decided is not a landing place: no circles
        owner = max(lects, key=lambda lect: count[lect][p])
        rule = rule_for(p, owner)
        if rule is None:
            return keep(p, "the draft table has no rule for it")
        landing = next((alt for alt in rule.alts if all(stays(x, p) for x in alt)), None)
        if landing is None:
            return keep(p, "no rewrite lands on a sound that stays")
        first = landing == rule.alts[0]
        d = far_apart(p, landing[0]) if len(landing) == 1 else None
        if d is not None and d > FAR and p not in POSITIONAL and not (first and grounded(rule.ground)):
            refused[p] = list(landing)
            return keep(p, f"{p} → {''.join(landing)} is {d:.1f} apart"
                        + ("" if first else f", and not the rule's first choice ({''.join(rule.alts[0])})"))
        rewritten[p] = "".join(landing) or "∅"
        for x in landing:
            if x not in base:
                landed_on.setdefault(x, []).append(p)
        fate[p] = "rewritten"
        return "rewritten"

    for p in sorted((p for p in total if p not in base), key=lambda p: (-total[p], p)):
        decide(p)
    for x, froms in landed_on.items():
        kept[x] += f"; {', '.join(froms)} {'land' if len(froms) > 1 else 'lands'} on it"
    current = base | set(kept)
    return {"shared": sorted(shared), "kept": kept, "refused": refused, "admitted": {},
            "rewritten": rewritten, "set": sorted(current - NASAL_VOWELS), "far": FAR}


# --- build ----------------------------------------------------------------------------

def run(cmd: list[str], cwd: Path = ROOT) -> None:
    done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if done.returncode != 0:
        raise SystemExit(f"{' '.join(cmd)}\n{done.stdout[-2000:]}\n{done.stderr[-2000:]}")


# The shared table's rule for a nasal vowel, whatever it is called this week.
_NASAL_RULE = getattr(_smoothing, "NASAL_AS_SPELLED", getattr(_smoothing, "NASAL_BEFORE_CONSONANT", None))


def in_context(seq: list[str], lang: str, sounds: set[str]) -> list[list[str]]:
    """What the pair's rules make of each sound of a word, one list per sound,
    so that the lists joined are ``smooth(seq, lang, sounds)``.

    smooth() is used as a black box, since the shared table changes. A rule
    may look at the next sound (a nasal vowel before p is am, before t an), so
    each sound is smoothed together with the one after it, and what that next
    sound gives on its own is taken off the end. If the result does not add up
    to the whole word smoothed, the table has a rule this does not follow, and
    the whole word is given as one change on its first sound: a rewrite is
    never missed."""
    seq = list(seq)
    alone = [smooth([p], lang, sounds) for p in seq]
    out: list[list[str]] = []
    for k, p in enumerate(seq):
        if k + 1 == len(seq):
            out.append(alone[k])
            continue
        both, tail = smooth([p, seq[k + 1]], lang, sounds), alone[k + 1]
        if tail and both[len(both) - len(tail):] != tail:
            out = []
            break
        out.append(both[:len(both) - len(tail)])
    whole = smooth(seq, lang, sounds)
    if [x for after in out for x in after] != whole:
        return [whole] + [[] for _ in seq[1:]]
    return out


def pick_small_word(kind: str, a: str, b: str, sounds: set[str]) -> dict | None:
    """The pair's own feminine article or copula, by the rule for roots:
    fewest syllables, then the form closer to the other lect's, then the form
    attested as it stands, then fewer sounds, then the alphabet."""
    rows = []
    for lect in (a, b):
        for word in SMALL_WORDS.get(lect, {}).get(kind, []):
            ipa, seq = transcribe_and_repair(word, lect, "det" if kind == "f_sg" else "verb")
            after = in_context(seq, lect, sounds)
            rows.append({"lang": lect, "word": word, "ipa": ipa, "pieces": [[p, x] for p, x in zip(seq, after)],
                         "phonemes": [x for xs in after for x in xs]})
    if not rows:
        return None
    for r in rows:
        r["syllables"] = count_syllables(r["phonemes"])
        r["support"] = len({o["lang"] for o in rows
                            if phonemic_edit_distance(r["phonemes"], o["phonemes"]) <= 1})
        r["form"] = to_orthography(r["phonemes"])
        r["rewrites"] = sum(Piece("", before, after, r["lang"]).rewritten for before, after in r["pieces"])
    key = lambda r: (r["syllables"], -r["support"], r["rewrites"], len(r["phonemes"]), show(r["form"]))  # noqa: E731
    best = min(rows, key=key)
    tiers = ("fewer syllables", "closer to the other language", "attested as it stands", "fewer sounds",
             "alphabet")
    rivals = [r for r in rows if r["phonemes"] != best["phonemes"]]
    decided = "the only form" if not rivals else next(
        (tiers[i] for i in range(5) if any(key(r)[i] != key(best)[i] for r in rivals)
         and all(key(r)[:i] == key(best)[:i] for r in rivals if key(r)[i] != key(best)[i])), "alphabet")
    return {"form": best["form"], "phonemes": best["phonemes"], "decided_by": decided,
            "sources": [r for r in rows if r["phonemes"] == best["phonemes"]],
            "candidates": [{k: r[k] for k in ("lang", "word", "form", "syllables", "support")} for r in rows]}


def reference_syllables(lang: str, sentence: str) -> int | None:
    """The reference sentence's syllables as the project's transcriber reads it."""
    total = 0
    for token in re.findall(r"[^\s.,;!?]+", sentence.lower()):
        try:
            _ipa, seq = transcribe_and_repair(token, lang)
        except Exception:
            try:
                _ipa, seq = transcribe_and_repair(token.replace("'", "").replace("’", ""), lang)
            except Exception:
                return None
        total += count_syllables(seq)
    return total


def build(spec: str, measure: str = "root") -> None:
    from rank_features import transcribe_grid  # heavy imports, and a file still in flux
    from vulgultra.pipeline import gold_concepts

    a, b = spec.split(",")
    tag = a + b
    d = mix_dir(tag, measure)
    d.mkdir(parents=True, exist_ok=True)
    py = sys.executable
    rel = lambda p: str(p.relative_to(ROOT))  # noqa: E731
    print(f"[{tag}] candidates…", flush=True)
    how = [] if measure == "root" else ["--measure", measure]
    run([py, "-m", "vulgultra.pipeline", "prep", "--langs", spec,
         "--output", rel(d / "candidates.json"), "--grid-output", rel(d / "grid.json"), *how])
    run([py, "scripts/sound_norms.py", "--langs", spec, "--json", rel(d / "norms_shared.json"),
         "--report", "/dev/null", "--smoothing-report", "/dev/null"])
    base = json.loads((d / "norms_shared.json").read_text(encoding="utf-8"))

    print(f"[{tag}] sound set…", flush=True)
    grid, _rejected = transcribe_grid(gold_concepts([a, b]), [a, b])
    count = {lect: Counter(p for cells in grid.values() for seq in cells.get(lect, []) for p in seq)
             for lect in (a, b)}
    sounds = pair_sound_set(a, b, set(base["consensus"]), count)
    current = norm_inventory(sounds["set"])
    smoothed = {cid: {lect: [smooth(seq, lect, current) for seq in seqs] for lect, seqs in cells.items()}
                for cid, cells in grid.items()}
    share = {}
    for lect in (a, b):
        c = Counter(p for cells in smoothed.values() for seq in cells.get(lect, []) for p in seq)
        n = sum(c.values())
        share[lect] = {p: v / n for p, v in c.items()}
    mean = {p: (share[a].get(p, 0) + share[b].get(p, 0)) / 2 for p in set(share[a]) | set(share[b])}
    tv = lambda x, y: 0.5 * sum(abs(x.get(p, 0) - y.get(p, 0)) for p in set(x) | set(y))  # noqa: E731
    sounds["left_outside"] = sorted(p for p in mean if p not in current)
    norms = {**base, "consensus": sounds["set"], "target_share": mean, "smoothed_mean_share": mean,
             "smoothed_distance_from_mean": {lect: tv(share[lect], mean) for lect in (a, b)},
             "two_lect": sounds}
    (d / "norms.json").write_text(json.dumps(norms, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"[{tag}] ranking…", flush=True)
    run([py, "scripts/rank_features.py", "--langs", spec, "--catalog-langs", spec,
         "--norms", rel(d / "norms.json"), "--candidates", rel(d / "candidates.json"),
         "--output", rel(d / "ranked.json"), *how])
    ranked = json.loads((d / "ranked.json").read_text(encoding="utf-8"))
    shortlisted = json.loads((d / "candidates.json").read_text(encoding="utf-8"))["concepts"]
    for cid, concept in ranked["concepts"].items():
        for opt in concept["options"]:
            counts = []
            for src in opt["sources"]:
                for row in shortlisted.get(cid, []):
                    if (row["source_lang"], row["source_word"]) != (src["lang"], src["word"]):
                        continue
                    pieces = [Piece("", p, after, src["lang"])
                              for p, after in zip(row["vulgultra_phonemes"],
                                                  in_context(row["vulgultra_phonemes"], src["lang"], current))]
                    if [x for pc in pieces for x in pc.after] == opt["phonemes"]:
                        counts.append(sum(pc.rewritten for pc in pieces))
            if not counts:
                raise SystemExit(f"{cid}: no shortlisted row gives {''.join(opt['phonemes'])}; "
                                 "the attested tier cannot count its rewrites")
            opt["rewrites"] = min(counts)
            opt["lects_in_support"] = opt["support"]
            opt["support"] = opt["support"] * ATTESTED + (ATTESTED - 1 - min(opt["rewrites"], ATTESTED - 1))
    small = {kind: sw for kind in SMALL_LABEL if (sw := pick_small_word(kind, a, b, current))}
    ranked["small_words"] = small
    ranked["reserved_before"] = ranked.get("reserved", [])
    ranked["reserved"] = [{"form": sw["form"], "phonemes": sw["phonemes"], "what": SMALL_LABEL[kind],
                           "meaning": SMALL_MEANING[kind]} for kind, sw in small.items()]
    (d / "ranked.json").write_text(json.dumps(ranked, ensure_ascii=False), encoding="utf-8")

    print(f"[{tag}] anneal…", flush=True)
    run(["cargo", "run", "-q", "--release", "--example", "anneal_ranked", "--", "--inventory", "average",
         "-i", str(d / "ranked.json"), "-o", str(d / "lexicon.json")], cwd=ROOT / "vulgultra-cli")

    pair = load_pair(spec, measure)
    roots = pair.roots

    def plain(seq: list[str], lect: str) -> list[str]:
        """The form as a reader without the marked sounds says it: a tilde
        vowel as vowel + n, a kept sound as the base its letter is built on."""
        out: list[str] = []
        for p in seq:
            out.extend([nfd(p)[0], "n"] if p in NASAL_VOWELS else sounds["refused"].get(p, [p]))
        return smooth(out, lect, current)

    near: Counter[str] = Counter()
    near_plain: Counter[str] = Counter()
    dist: Counter[str] = Counter()
    have: Counter[str] = Counter()
    for cid, root in roots.items():
        ok, ok_plain = {}, {}
        home = root["sources"][0]["lang"]
        for lect in (a, b):
            seqs = smoothed.get(cid, {}).get(lect, [])
            if not seqs:
                continue
            dmin, best = min((phonemic_edit_distance(list(root["ipa"]), s), s) for s in seqs)
            have[lect] += 1
            near[lect] += dmin <= 1
            dist[lect] += dmin / max(len(root["ipa"]), len(best), 1)
            ok[lect] = dmin <= 1
            ok_plain[lect] = min(phonemic_edit_distance(plain(list(root["ipa"]), home), plain(s, lect))
                                 for s in seqs) <= 1
            near_plain[lect] += ok_plain[lect]
        near["both"] += len(ok) == 2 and all(ok.values())
        near_plain["both"] += len(ok_plain) == 2 and all(ok_plain.values())
    changed = sum(any(pc.rewritten for pc in e.pieces) for cid in roots if (e := etymology(pair, cid)))
    sent_mix = sum(sum(x["syllables"] for x in words) for s in SENTENCES if (words := realize(pair, s)))
    # The same sentences with every verb and adjective left in its dictionary form.
    sent_bare = sum(sum(roots[x["concept"]]["syllables"] if x["kind"] == "word" else x["syllables"]
                        for x in words)
                    for s in SENTENCES if (words := realize(pair, s)))
    sent_ref = {}
    for lect in (a, b):
        counts = [reference_syllables(lect, reference(lect, s)) for s in SENTENCES]
        sent_ref[lect] = None if any(c is None for c in counts) else sum(counts)
    measures = {
        "within_one_sound": {a: near[a], b: near[b], "both": near["both"]},
        "within_one_sound_plain": {a: near_plain[a], b: near_plain[b], "both": near_plain["both"]},
        "have_a_form": {a: have[a], b: have[b]},
        "mean_distance": {lect: dist[lect] / max(have[lect], 1) for lect in (a, b)},
        "roots_rewritten": changed,
        "monosyllables": sum(r["syllables"] == 1 for r in roots.values()),
        "sentence_syllables": {"mixture": sent_mix, **sent_ref},
        "sentence_syllables_bare_roots": sent_bare,
    }
    (d / "measures.json").write_text(json.dumps(measures, ensure_ascii=False, indent=1), encoding="utf-8")
    homs = pair.lex["ranked_selection"]["homophones"]
    print(f"[{tag}] kept {' '.join(sounds['kept']) or '-'}; admitted {' '.join(sounds['admitted']) or '-'}; "
          f"article {show(roots['def_art']['orthography']) if 'def_art' in roots else '?'}/"
          f"{show(small['f_sg']['form']) if 'f_sg' in small else '?'}, copula "
          f"{show(small['cop_3sg']['form']) if 'cop_3sg' in small else '?'}; {len(homs)} homophone groups")


# --- rewrites, sound by sound --------------------------------------------------------

@dataclass
class Piece:
    text: str          # the spelling of what this sound became, unknown sounds in brackets
    before: str        # the sound in the source word
    after: list[str]   # what the pair's rules made of it (several sounds, or none)
    lang: str

    @property
    def rewritten(self) -> bool:
        """A nasal vowel read as one of ã ẽ ĩ õ ũ is the same vowel, respelled."""
        if len(self.after) == 1 and self.after[0] in NASAL_VOWELS and chr(0x303) in nfd(self.before):
            return False
        return self.after != [self.before]

    @property
    def note(self) -> str:
        return f"{self.before} → {''.join(self.after) or '∅'}"

    @property
    def why(self) -> str:
        rule = rule_for(self.before, self.lang)
        if _NASAL_RULE is not None and chr(0x303) in nfd(self.before) \
                and not (len(self.after) == 1 and self.after[0] in NASAL_VOWELS):
            rule = _NASAL_RULE
        return self.note + (f" ({rule.ground})" if rule else "")


@dataclass
class Etym:
    pieces: list[Piece]
    lang: str
    word: str
    ipa: str


def etymology(pair: Pair, cid: str) -> Etym | None:
    """Align a root with the shortlisted row(s) it came from, one sound at a
    time (in_context). A root that some source gives unchanged is not marked
    as rewritten."""
    root = pair.roots[cid]
    rows = pair.raw["concepts"].get(cid, [])
    sounds = pair.sound_set
    found: list[Etym] = []
    for src in root["sources"]:
        for row in rows:
            if row["source_lang"] != src["lang"] or row["source_word"] != src["word"]:
                continue
            pieces = [Piece(to_orthography(after), p, after, src["lang"])
                      for p, after in zip(row["vulgultra_phonemes"],
                                          in_context(row["vulgultra_phonemes"], src["lang"], sounds))]
            if [x for pc in pieces for x in pc.after] == list(root["ipa"]):
                found.append(Etym(pieces, src["lang"], src["word"], row.get("ipa", "")))
    if not found:
        return None
    return min(found, key=lambda e: sum(pc.rewritten for pc in e.pieces))


def small_etymology(sw: dict) -> Etym:
    src = min(sw["sources"], key=lambda s: sum(after != [before] for before, after in s["pieces"]))
    return Etym([Piece(to_orthography(after), before, after, src["lang"]) for before, after in src["pieces"]],
                src["lang"], src["word"], src.get("ipa", ""))


def rewrite_counts(pair: Pair) -> Counter[str]:
    out: Counter[str] = Counter()
    for cid in pair.roots:
        e = etymology(pair, cid)
        if e:
            out.update(pc.note for pc in e.pieces if pc.rewritten)
    return out


# --- sentences --------------------------------------------------------------------

def gender_of(pair: Pair, cid: str) -> str:
    """A noun's gender in the lect its root comes from."""
    for src in pair.roots[cid]["sources"]:
        if (src["lang"], src["word"]) in LECT_GENDER:
            return LECT_GENDER[(src["lang"], src["word"])]
    return INHERENT_GENDER.get(cid, "m")


def root_word(pair: Pair, cid: str) -> dict:
    """A root as a word: it is one."""
    root = pair.roots[cid]
    e = etymology(pair, cid)
    return {"concept": cid, "kind": "root", "seq": list(root["ipa"]),
            "pieces": list(e.pieces) if e else [Piece("", x, [x], "") for x in root["ipa"]],
            "src": origin(pair, root), "ipa": e.ipa if e else "",
            "sources": [{"lang": x["lang"], "word": x["word"]} for x in root["sources"]]}


def small_word(pair: Pair, kind: str) -> dict:
    sw = pair.small[kind]
    e = small_etymology(sw)
    return {"concept": "def_art" if kind == "f_sg" else "copula", "kind": "small", "small": kind,
            "seq": list(sw["phonemes"]), "pieces": list(e.pieces), "ipa": e.ipa,
            "src": origin_of(pair, [x["lang"] for x in sw["sources"]]),
            "sources": [{"lang": x["lang"], "word": x["word"]} for x in sw["sources"]]}


def inflected_word(pair: Pair, cid: str, slot: str) -> dict:
    """A root's word in the form a sentence asks for (INFLECTED), whole, as the
    lect the root comes from says it, rewritten by the pair's rules as the
    roots are. Where both lects give the root and their forms differ: fewer
    syllables, then the form attested as it stands, then fewer sounds, then
    the alphabet. A form not listed leaves the root as it is, and is marked."""
    root = pair.roots[cid]
    rows = []
    for src in root["sources"]:
        form = INFLECTED.get(src["lang"], {}).get(src["word"], {}).get(slot)
        if form is None:
            continue
        if form == src["word"]:      # the lect does not change the word here (grande)
            return root_word(pair, cid)
        ipa, seq = transcribe_and_repair(form, src["lang"], root.get("pos", ""))
        after = in_context(seq, src["lang"], pair.sound_set)
        rows.append({"lang": src["lang"], "word": form, "ipa": ipa, "seq": [x for xs in after for x in xs],
                     "pieces": [Piece("", x, xs, src["lang"]) for x, xs in zip(seq, after)]})
    if not rows:
        return {**root_word(pair, cid), "unlisted": slot}
    best = min(rows, key=lambda r: (count_syllables(r["seq"]), sum(pc.rewritten for pc in r["pieces"]),
                                    len(r["seq"]), spell(r["seq"])))
    same = [r for r in rows if r["seq"] == best["seq"]]
    return {"concept": cid, "kind": "word", "slot": slot, "seq": best["seq"], "pieces": best["pieces"],
            "ipa": best["ipa"], "src": origin_of(pair, [r["lang"] for r in same]),
            "sources": [{"lang": r["lang"], "word": r["word"]} for r in same]}


def realize(pair: Pair, sent: dict) -> list[dict] | None:
    """The sentence, each word whole. A noun, a pronoun and a masculine
    adjective are their roots; a verb and a feminine adjective are the word as
    the root's own lect inflects it (inflected_word); the article and the
    copula are the pair's own (SMALL_WORDS). Nothing is added to any of them."""
    roots = pair.roots
    toks = list(sent["tokens"])
    if any(t not in roots for t in toks if t != "copula"):
        return None
    if "copula" in toks and "cop_3sg" not in pair.small:
        return None
    person = next((SUBJECTS[t] for t in toks if t in SUBJECTS), "3sg")
    gender = "m"
    out = []
    for k, t in enumerate(toks):
        pos = roots[t].get("pos", "") if t in roots else ""
        if t == "def_art":
            noun = next((x for x in toks[k + 1:] if roots.get(x, {}).get("pos") == "noun"), None)
            feminine = noun is not None and gender_of(pair, noun) == "f" and "f_sg" in pair.small
            word = small_word(pair, "f_sg") if feminine else root_word(pair, t)
        elif t == "copula":
            word = small_word(pair, "cop_3sg")
        elif pos == "verb":
            word = inflected_word(pair, t, person)
        elif pos == "adj" and gender == "f":
            word = inflected_word(pair, t, "f")
        else:
            if pos == "noun":
                gender = gender_of(pair, t)
            word = root_word(pair, t)
        word["form"] = spell(word["seq"])
        word["syllables"] = count_syllables(word["seq"])
        out.append(word)
    return out


def piece_texts(pieces: list[Piece]) -> list[str]:
    """Each piece's letters, spelled in its word (letters)."""
    spelled = letters([x for pc in pieces for x in pc.after])
    out, k = [], 0
    for pc in pieces:
        out.append("".join(spelled[k:k + len(pc.after)]))
        k += len(pc.after)
    return out


def sentence_text(words: list[dict]) -> str:
    return cap(" ".join(x["form"] for x in words))


# --- counted as words -------------------------------------------------------------

def counted_as_words(pair: Pair, w) -> None:
    """The same pair with stage 1 counting words (build --measure word), set
    beside this build, which counts bare roots. Nothing if it is not built."""
    if pair.measure != "root" or not (mix_dir(pair.tag, "word") / "lexicon.json").is_file():
        return
    from vulgultra.word_length import word_syllables

    other = load_pair(f"{pair.a},{pair.b}", "word")
    a, b = pair.a, pair.b
    na, nb = NAMES.get(a, a), NAMES.get(b, b)
    rc, wc = pair.ranked["concepts"], other.ranked["concepts"]
    ids = sorted(set(pair.roots) & set(other.roots))
    both = [c for c in ids if {a, b} <= set(wc[c]["lect_word_syllables"])]

    def per_word(length: dict[str, int]) -> float:
        """Syllables per word, every meaning counted once, whatever its number of cells."""
        return sum(length[c] / wc[c]["words_built"] for c in both) / len(both)

    def as_words(p: Pair) -> dict[str, int]:
        return {c: word_syllables(p.roots[c]["ipa"], wc[c]["pos"], c, (a, b),
                                  [src["lang"] for src in p.roots[c]["sources"]]) for c in both}

    def row(p: Pair) -> dict:
        org = Counter(origin(p, p.roots[c]) for c in ids)
        cs = p.ranked["concepts"]
        return {
            "from": f"{org[a]} / {org[b]} / {org[f'{a} = {b}']}",
            "choice": sum(len(cs[c]["options"]) > 1 for c in ids),
            "homs": len(p.lex["ranked_selection"]["homophones"]),
            "rewritten": p.measures.get("roots_rewritten", "?"),
            "per_word": per_word(as_words(p)),
        }

    old, new = row(pair), row(other)
    def shorter(cs: dict, key: str) -> str:
        """In how many meanings each lect's shortest form is the shorter, and where they are level.
        Counted as words, level is within the tolerance."""
        def side(c: str) -> int:
            gap = cs[c][key][a] - cs[c][key][b]
            slack = cs[c].get("slack", 0) if key == "lect_word_syllables" else 0
            return 0 if abs(gap) <= slack else (gap > 0) - (gap < 0)
        n = Counter(side(c) for c in both)
        return f"{n[-1]} / {n[1]} / {n[0]}"

    lect = {x: per_word({c: wc[c]["lect_word_syllables"][x] for c in both}) for x in (a, b)}
    built = sum(wc[c]["words_built"] for c in both)
    changed = [c for c in ids if pair.roots[c]["ipa"] != other.roots[c]["ipa"]]
    # the meanings the two lects differ in, by no more than the tolerance
    tolerance = other.ranked["source"].get("tolerance", 0)
    close = [c for c in both
             if 0 < abs(wc[c]["lect_word_syllables"][a] - wc[c]["lect_word_syllables"][b]) <= wc[c].get("slack", 0)]

    w("")
    w("## Counted as words, not as bare roots")
    w("")
    w("A root is a word as it stands: the singular of a noun, the masculine of an adjective, the "
      "infinitive of a verb. It is not the only word it gives. Spanish *sol* is one syllable and *soles* "
      "two, where French *soleil* and *soleils* are said alike; Romansh *grond* takes a syllable for the "
      "feminine *gronda*, where Spanish *grande* takes none. The build below counts, for each form, the "
      "words a daughter builds on it, by each of the two lects' own habit: a noun's singular and plural, "
      "an adjective's two genders in both numbers, a verb's 41 forms; other words as they stand. It keeps "
      f"the forms whose words are shortest (`build {a},{b} --measure word`, `vulgultra/word_length.py`, "
      "`vulgultra/inflection.py`). No sentence and no frequency enters, and there is no case form to "
      "count: Vulgultra restores no case. "
      + (f"A form stays while its words are on average no more than {tolerance:g} of a syllable longer "
         "than the shortest form's. "
         if tolerance else "")
      + f"Over the {len(both)} meanings both lects have, that is {built} words.")
    w("")
    w("| | shortest bare root (this report) | shortest words |")
    w("|---|---:|---:|")
    w(f"| roots from {na} / {nb} / the same in both | {old['from']} | {new['from']} |")
    w(f"| meanings where {na} is shorter / {nb} is shorter / level | {shorter(rc, 'lect_syllables')} | "
      f"{shorter(wc, 'lect_word_syllables')} |")
    w(f"| meanings left with a choice between forms | {old['choice']} | {new['choice']} |")
    w(f"| homophone groups | {old['homs']} | {new['homs']} |")
    w(f"| roots with a rewritten sound | {old['rewritten']} | {new['rewritten']} |")
    w(f"| syllables per word built | {old['per_word']:.3f} | {new['per_word']:.3f} |")
    w("")
    w(f"Syllables per word count every meaning once. With always the {na} form they are "
      f"{lect[a]:.3f}, with always the {nb} form {lect[b]:.3f}.")
    if changed:
        w("")
        w(f"{len(changed)} roots differ: " + "; ".join(
            f"{c.replace('_', ' ')} *{show(pair.roots[c]['orthography'])}* → "
            f"*{show(other.roots[c]['orthography'])}* ({origin(other, other.roots[c])})"
            for c in changed) + ".")
    if close:
        w("")
        w(f"Level within the tolerance, {len(close)} meanings whose forms differ by less than it: " + "; ".join(
            f"{c.replace('_', ' ')} ({na} {wc[c]['lect_word_syllables'][a]}, {nb} "
            f"{wc[c]['lect_word_syllables'][b]} syllables over {wc[c]['words_built']} words)"
            for c in close[:12]) + ("; …" if len(close) > 12 else "") + ".")
    shown = [s for s in SENTENCES if realize(other, s)][:4]
    if shown:
        w("")
        w("The first sample sentences in that build: "
          + " ".join(f"**{sentence_text(realize(other, s))}.**" for s in shown))


# --- markdown report ---------------------------------------------------------------

def report(pair: Pair, output: Path) -> None:
    a, b = pair.a, pair.b
    roots, ranked = pair.roots, pair.ranked
    ids = sorted(roots)
    n = len(ids)
    gold = {row["id"]: row for row in swadesh_concepts()}
    both = [c for c in ids if {a, b} <= set(ranked["concepts"][c]["lect_syllables"])]
    sig = {lang: sum(ranked["concepts"][c]["lect_syllables"][lang] for c in both) for lang in (a, b)}
    mix_both = sum(roots[c]["syllables"] for c in both)
    org = Counter(origin(pair, roots[c]) for c in ids)
    decided = Counter(settled_by(roots[c]) for c in ids)
    homs = pair.lex["ranked_selection"]["homophones"]
    sounds = pair.norms["two_lect"]
    na, nb = NAMES.get(a, a), NAMES.get(b, b)
    pct = lambda x, of=n: f"{x} ({round(100 * x / of)}%)"  # noqa: E731

    L: list[str] = []
    w = L.append
    w("<!-- GENERATED by scripts/two_lect_mix.py; do not edit by hand. -->")
    lex_path = mix_dir(pair.tag, pair.measure) / "lexicon.json"
    w(f"<!-- lexicon data/mix/{pair.tag}/lexicon.json sha256 "
      f"{hashlib.sha256(lex_path.read_bytes()).hexdigest()[:16]} -->")
    w(f"# {pair.name}")
    w("")
    w(f"Vulgultra's root method run on two lects only, {na} and {nb}. For each of the {n} Swadesh "
      "meanings, the shorter of the two forms in phonemic syllables; where both are equally short and "
      "differ, the ranked tie-break of decision 0.2 with one tier added (no homophones, then the form "
      "closer to the other language, then the form attested as it stands, that is, with the fewest "
      "rewritten sounds, then fewer sounds, then the sound shares closest to the average of the two "
      "languages, then the alphabet). The article and the copula are the pair's own, picked by the same "
      "rule.")
    w("")
    w("## The pair's sounds")
    w("")
    w(f"- Both lects have {len(sounds['shared'])}: {' '.join(sounds['shared'])}.")
    if sounds["kept"]:
        w("- Kept, with a letter of their own: " + "; ".join(
            f"**{p}** ⟨{letter(p)}⟩ ({why})" for p, why in sounds["kept"].items()) + ".")
    if sounds["admitted"]:
        w("- Admitted, because one lect has the sound and the other's rewrite lands on it by first choice: "
          + "; ".join(f"**{q}** ({why})" for q, why in sounds["admitted"].items()) + ".")
    if sounds["rewritten"]:
        w("- Rewritten: " + ", ".join(f"{p} → {q}" for p, q in sounds["rewritten"].items()) + ".")
    if sounds.get("left_outside"):
        w(f"- Still outside the set: {' '.join(sounds['left_outside'])}.")
    w(f"- A sound is kept apart when its rewrite would land more than {sounds['far']:g} away (PanPhon "
      "weighted feature distance), unless that is the first choice of a rule the table labels *reverse VL*. "
      "A nasal vowel follows the shared table's rule: ã ẽ ĩ õ ũ only where the source writes a tilde "
      "(Portuguese *cão*), vowel + n or m everywhere else (French *bon* → *bon*).")
    w("")
    w("## The pair's small words")
    w("")
    if "def_art" in roots:
        r = roots["def_art"]
        w(f"- Article, masculine: **{show(r['orthography'])}** "
          f"({', '.join(s['lang'] + ' *' + s['word'] + '*' for s in r['sources'])}; the `def_art` root, "
          f"{DECIDED.get(settled_by(r), settled_by(r))}).")
    for kind, label in (("f_sg", "Article, feminine"), ("cop_3sg", "Copula, 3sg")):
        sw = pair.small.get(kind)
        if sw:
            w(f"- {label}: **{show(sw['form'])}** "
              f"({', '.join(s['lang'] + ' *' + s['word'] + '*' for s in sw['sources'])}; {sw['decided_by']}; "
              f"from {', '.join(c['lang'] + ' *' + c['word'] + '* ' + show(c['form']) for c in sw['candidates'])}).")
    missing = [NAMES[x] for x in (a, b) if not SMALL_WORDS.get(x, {}).get("f_sg")]
    if missing:
        w(f"- {' and '.join(missing)} gives no article of its own: its definite article is a suffix.")
    w("- The spec's placeholders *o/a* and *e* (grammar.tex §3) are not used; the other persons of the "
      "copula and the plural articles are not picked yet.")
    w("")
    w("## The mixture in numbers")
    w("")
    w(f"- From {na} only: **{org[a]}** roots; from {nb} only: **{org[b]}**; "
      f"the same in both: **{org[f'{a} = {b}']}**.")
    scope = f"all {n} meanings" if len(both) == n else f"the {len(both)} meanings both languages have"
    w(f"- Syllables over {scope}: {pair.name} **{mix_both}**, always-{na} {sig[a]}, always-{nb} {sig[b]}.")
    longer = [c for c in ids if roots[c]["syllables"] > min(ranked["concepts"][c]["lect_syllables"].values())]
    if longer:
        w("- The always-one-lect counts take each lect's shortest form, legal or not. In "
          f"{len(longer)} meaning{'s' if len(longer) != 1 else ''} the shorter form breaks the syllable "
          "template and cannot be repaired, so the mixture takes the longer one: " + "; ".join(
              f"{c.replace('_', ' ')} *{gold.get(c, {}).get(roots[c]['sources'][0]['lang'], '')}* "
              f"({roots[c]['syllables']}σ) over "
              + ", ".join(f"{x} *{gold.get(c, {}).get(x, '')}* ({k}σ)"
                          for x, k in ranked["concepts"][c]["lect_syllables"].items()
                          if k < roots[c]["syllables"])
              for c in longer) + ".")
    tok = Counter(ph for c in ids for ph in roots[c]["ipa"])
    n_tok = sum(tok.values())
    ms = pair.norms["smoothed_mean_share"]
    tv = 0.5 * sum(abs(tok.get(x, 0) / n_tok - ms.get(x, 0)) for x in set(tok) | set(ms))
    dm = pair.norms["smoothed_distance_from_mean"]
    w(f"- Sound shares: {tv:.3f} from the average of the two languages, both read with the pair's sounds "
      f"({na} itself is {dm[a]:.3f} from it, {nb} {dm[b]:.3f}; total variation distance).")
    w("- What settled each root: " + ", ".join(
        f"{DECIDED.get(k, k)} {v}" for k, v in decided.most_common()) + ".")
    if homs:
        w(f"- Homophones left ({len(homs)}): " + "; ".join(
            f"*{show(bracket(h['form']))}* ({', '.join(h['meanings'])}"
            f"{'; ' + ', '.join(h['small_words']) if h['small_words'] else ''})" for h in homs) + ".")
    else:
        w("- Homophones left: none.")
    rw = rewrite_counts(pair)
    if rw:
        w("- Rewrites in the chosen roots: " + ", ".join(f"{k} ×{v}" for k, v in rw.most_common()) + ".")
    m = pair.measures
    if m:
        w("")
        w("## Does it read as either language?")
        w("")
        near, have = m["within_one_sound"], m["have_a_form"]
        w(f"- Roots within one sound of the {na} word: **{pct(near[a], have[a])}**; of the {nb} word: "
          f"**{pct(near[b], have[b])}**; of both: **{pct(near['both'])}**. Mean distance, as a share of the "
          f"longer form's sounds: {m['mean_distance'][a]:.2f} from {na}, {m['mean_distance'][b]:.2f} from {nb}.")
        if "within_one_sound_plain" in m:
            pl = m["within_one_sound_plain"]
            w(f"- The same, with each marked letter read as its base (a tilde vowel as vowel + n, a kept "
              f"sound as the sound its letter is built on): {na} **{pct(pl[a], have[a])}**, {nb} "
              f"**{pct(pl[b], have[b])}**, both **{pct(pl['both'])}**.")
        w(f"- Roots with a rewritten sound, so said by neither lect exactly so: {pct(m['roots_rewritten'])}.")
        w(f"- One-syllable roots: {pct(m['monosyllables'])}.")
        s = m["sentence_syllables"]
        refs = ", ".join(f"{NAMES[x]} {s[x]}" for x in (a, b) if s.get(x) is not None)
        w(f"- The ten sample sentences below: {pair.name} **{s['mixture']}** syllables"
          + (f"; the reference sentences, read by the same transcriber: {refs}" if refs else "")
          + ". Every word is whole: a root as it stands, or the word as its own lect inflects it"
          + (f"; with every verb and adjective in its dictionary form the same sentences are "
             f"**{m['sentence_syllables_bare_roots']}** syllables."
             if m.get("sentence_syllables_bare_roots") is not None else "."))
    w("- Grammar: none is invented. The article and the copula are the pair's own, a verb takes its "
      "person and an adjective its feminine as the lect its root comes from says them, and nothing "
      "else is added. There is no case, so a noun is the same word as subject and as object.")
    counted_as_words(pair, w)
    w("")
    w("## Sample translations")
    w("")
    w("Each word is tagged with where it comes from. Coloured, with the rewrites marked: "
      "[two_lect_samples.html](two_lect_samples.html). Letters for sounds the orthography has none for "
      f"yet are this script's: tilde for a nasal vowel, ř for the kept r, and provisionally "
      f"{', '.join(LETTERS[nfd(p)] + ' for ' + p for p in PROVISIONAL)}. A glide is written *u* or *i* "
      "(*agua*, *eu*); an *i* or *u* that is a syllable of its own beside another vowel takes an acute "
      "(*fría*).")
    if UNCHECKED_REFERENCE & {a, b}:
        w(f"The {' and '.join(NAMES[x] for x in sorted(UNCHECKED_REFERENCE & {a, b}))} reference lines "
          "were written for this report and are still to be checked.")
    w("")
    for sent in SENTENCES:
        words = realize(pair, sent)
        if words is None:
            w(f"- *{sent['es']}*: meanings missing")
            continue
        tags = " ".join(f"{x['form']}[{x['src']}{', form not listed' if x.get('unlisted') else ''}]"
                        for x in words)
        w(f"**{sentence_text(words)}.**  ")
        w(f"{a} *{reference(a, sent)}* · {b} *{reference(b, sent)}*  ")
        note = reference_note((a, b), sent)
        w(f"<small>{tags} · {sum(x['syllables'] for x in words)}σ{'. ' + note if note else ''}</small>")
        w("")
    w("## Every root")
    w("")
    w(f"| meaning | {na} | {nb} | {pair.name} | σ | from | settled by | runner-up |")
    w("|---|---|---|---|---:|---|---|---|")
    for c in ids:
        r = roots[c]
        g = gold.get(c, {})
        s = r["selection"]
        w(f"| {c.replace('_', ' ')} | {g.get(a) or '—'} | {g.get(b) or '—'} | **{show(r['orthography'])}** | "
          f"{r['syllables']} | {origin(pair, r)} | {DECIDED.get(settled_by(r), settled_by(r))} | "
          f"{show(bracket(s['runner_up'])) if s['runner_up'] else '—'} |")
    w("")
    w("A sound still in brackets has no letter yet (decision 0.1).")
    w("")
    output.write_text("\n".join(L), encoding="utf-8")
    print(f"wrote {os.path.relpath(output, ROOT)}: {a} {org[a]}, {b} {org[b]}, both {org[f'{a} = {b}']}; "
          f"σ {mix_both} vs {a} {sig[a]} / {b} {sig[b]}; {len(homs)} homophone groups")


# --- coloured samples --------------------------------------------------------------

CSS = """
:root { --ink:#1d2329; --muted:#6b7580; --rule:#e3e6ea; --spec:#8a939c; --bg:#fbfbfa; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink);
       font:16px/1.5 "Charis SIL","Gentium Plus","Iowan Old Style","Palatino Linotype",Georgia,serif; }
main { max-width:1080px; margin:0 auto; padding:40px 28px 80px; }
h1 { font-size:30px; margin:0 0 6px; letter-spacing:-.01em; }
h2 { font-size:22px; margin:48px 0 4px; padding-top:20px; border-top:2px solid var(--ink); }
.lede, .meta { color:var(--muted); max-width:780px; }
.meta { font-size:14px; margin:4px 0 8px; }
.meta b { color:var(--ink); font-weight:600; }
.legend { display:flex; flex-wrap:wrap; gap:6px 18px; font-size:14px; margin:12px 0 20px;
          font-family:-apple-system,"Segoe UI",sans-serif; }
.legend span { display:inline-flex; align-items:center; gap:6px; }
.sw { display:inline-block; width:14px; height:14px; border-radius:3px; }
.sent { padding:18px 0 20px; border-bottom:1px solid var(--rule); }
.line { font-size:27px; line-height:1.25; margin:0 0 10px; }
.line .w { margin-right:.28em; }
.root { font-weight:600; }
.both { color:var(--ink); padding-bottom:3px; background-repeat:no-repeat; background-position:0 100%;
        background-size:100% 4px; background-image:linear-gradient(90deg,var(--c1) 0 50%,var(--c2) 50% 100%); }
.end, .spec { color:var(--spec); font-weight:400; }
.sm { text-decoration:underline wavy #222; text-decoration-thickness:1.5px; text-underline-offset:5px;
      cursor:help; }
.gloss { display:flex; flex-wrap:wrap; gap:6px 22px; font-family:-apple-system,"Segoe UI",sans-serif;
         font-size:13px; color:var(--muted); margin-bottom:10px; }
.gloss .g { display:flex; flex-direction:column; min-width:60px; }
.gloss .g b { color:var(--ink); font-weight:600; font-size:14px; }
.gloss .src { font-weight:600; }
.gloss .smn { color:#222; }
.refs { font-size:15px; color:var(--muted); }
.refs i { color:var(--ink); }
.tag { font-family:-apple-system,"Segoe UI",sans-serif; font-size:11px; font-weight:700; letter-spacing:.04em;
       text-transform:uppercase; padding:1px 5px; border-radius:3px; color:#fff; margin-right:4px; }
.syl { font-family:-apple-system,"Segoe UI",sans-serif; font-size:13px; color:var(--muted); margin-left:8px; }
"""


def lect_style(pair: Pair, src: str) -> tuple[str, str]:
    """(class, inline style) for a word from ``src``."""
    if src == f"{pair.a} = {pair.b}":
        return "root both", f"--c1:{COLOURS.get(pair.a, '#333')};--c2:{COLOURS.get(pair.b, '#333')}"
    return "root", f"color:{COLOURS.get(src.split('/')[0], '#333')}"


def word_html(pair: Pair, word: dict, first: bool) -> tuple[str, str]:
    """(the word in the sentence line, its gloss column)."""
    esc = html.escape
    pieces = word["pieces"]
    cls, style = lect_style(pair, word["src"])
    parts: list[str] = []
    for i, (pc, text) in enumerate(zip(pieces, piece_texts(pieces))):
        text = cap(text) if first and i == 0 else text
        parts.append(f'<span class="sm" title="{esc(pc.why)}">{esc(text)}</span>' if pc.rewritten else esc(text))
    line = f'<span class="w"><span class="{cls}" style="{style}">{"".join(parts)}</span></span>'
    src_bits = [f'<span class="src" style="color:{COLOURS.get(x["lang"], "#333")}">{esc(x["lang"])}</span> '
                f'{esc(x["word"])}' for x in word["sources"]]
    notes = [pc.note for pc in pieces if pc.rewritten]
    role = {"f_sg": "article", "cop_3sg": "copula"}.get(word.get("small", ""),
                                                        "article" if word["concept"] == "def_art" else "")
    gloss = (f'<span class="g"><b>{esc(word["form"])}</b>'
             f'<span>{" · ".join(src_bits)}</span>'
             + (f'<span>/{esc(word["ipa"])}/</span>' if word["ipa"] else "")
             + (f'<span class="smn">rewritten: {esc(", ".join(notes))}</span>' if notes else "")
             + (f'<span class="smn">form not listed: left as the root</span>' if word.get("unlisted") else "")
             + (f'<span>{role}</span>' if role else "")
             + "</span>")
    return line, gloss


def samples(pairs: list[Pair], output: Path, ids: list[str] | None) -> None:
    esc = html.escape
    sents = [s for s in SENTENCES if not ids or s["id"] in ids]
    out: list[str] = []
    w = out.append
    w("<!DOCTYPE html>")
    w('<html lang="en"><head><meta charset="utf-8">')
    w('<meta name="viewport" content="width=device-width,initial-scale=1">')
    w("<title>Two-lect mixtures: sample sentences</title>")
    w(f"<style>{CSS}</style></head><body><main>")
    w("<!-- GENERATED by scripts/two_lect_mix.py samples; do not edit by hand. -->")
    w("<h1>Two-lect mixtures: sample sentences</h1>")
    w('<p class="lede">Vulgultra\'s root method run on two lects at a time. Each word is coloured by the lect '
      "it is taken from; a word both lects give alike is black over a bar in both colours. The article and "
      "the copula are the pair's own. Every word is whole, as its own lect says it: a verb in its "
      "person, an adjective in its gender, and no ending added. A wavy underline marks a sound that was rewritten: hover for the rule, or read it in the gloss "
      "below the line. A nasal vowel takes a tilde only where the source writes one (Portuguese cão); elsewhere it is vowel + n. An r too far from the pair's other r is kept "
      "as ř. A glide is written u or i (agua, eu); an i or u that is a syllable of its own beside another "
      f"vowel takes an acute (fría). Provisional letters: "
      f"{esc(', '.join(LETTERS[nfd(p)] + ' for ' + p.replace(chr(0x361), '') for p in PROVISIONAL))}.</p>")
    for pair in pairs:
        roots = pair.roots
        org = Counter(origin(pair, r) for r in roots.values())
        both_ids = [c for c in roots if {pair.a, pair.b} <= set(pair.ranked["concepts"][c]["lect_syllables"])]
        sig = {x: sum(pair.ranked["concepts"][c]["lect_syllables"][x] for c in both_ids) for x in (pair.a, pair.b)}
        mix = sum(roots[c]["syllables"] for c in both_ids)
        homs = pair.lex["ranked_selection"]["homophones"]
        sounds = pair.norms["two_lect"]
        ca, cb = COLOURS.get(pair.a, "#333"), COLOURS.get(pair.b, "#333")
        na, nb = NAMES.get(pair.a, pair.a), NAMES.get(pair.b, pair.b)
        plain = lambda xs: esc(" ".join(x.replace(chr(0x361), "") for x in xs))  # noqa: E731
        w(f'<h2 id="{pair.tag}">{esc(pair.name)}</h2>')
        w(f'<p class="meta">{len(roots)} Swadesh meanings: <b>{org[pair.a]}</b> roots from {na}, '
          f"<b>{org[pair.b]}</b> from {nb}, <b>{org[f'{pair.a} = {pair.b}']}</b> the same in both. "
          f"<b>{mix}</b> syllables, against {sig[pair.a]} always-{na} and {sig[pair.b]} always-{nb}. "
          f"{len(homs)} homophone group{'' if len(homs) == 1 else 's'} left.</p>")
        bits = [f"shared {plain(sounds['shared'])}"]
        if sounds["kept"]:
            bits.append("kept " + ", ".join(f"{esc(p)} ⟨{esc(letter(p))}⟩" for p in sounds["kept"]))
        if sounds["admitted"]:
            bits.append("admitted " + plain(sounds["admitted"]))
        w(f'<p class="meta">Sounds: {"; ".join(bits)}.</p>')
        if pair.measures:
            m = pair.measures
            near, have = m["within_one_sound"], m["have_a_form"]
            pl = m.get("within_one_sound_plain", near)
            w(f'<p class="meta">Roots within one sound of the {na} word: '
              f"<b>{round(100 * near[pair.a] / have[pair.a])}%</b>; of the {nb} word: "
              f"<b>{round(100 * near[pair.b] / have[pair.b])}%</b>; of both: "
              f"<b>{round(100 * near['both'] / len(roots))}%</b>. Reading each marked letter as its base "
              f"(ã as an, ř as r): {round(100 * pl[pair.a] / have[pair.a])}%, "
              f"{round(100 * pl[pair.b] / have[pair.b])}%, both {round(100 * pl['both'] / len(roots))}%. "
              f"Ten sentences: {m['sentence_syllables']['mixture']} syllables, against "
              + ", ".join(f"{NAMES[x]} {m['sentence_syllables'][x]}" for x in (pair.a, pair.b)
                          if m["sentence_syllables"].get(x) is not None)
              + (f"; {m['sentence_syllables_bare_roots']} with every verb and adjective in its dictionary form"
                 if m.get("sentence_syllables_bare_roots") is not None else "") + ".</p>")
        w('<div class="legend">'
          f'<span><i class="sw" style="background:{ca}"></i>{na}</span>'
          f'<span><i class="sw" style="background:{cb}"></i>{nb}</span>'
          f'<span><span class="root both" style="--c1:{ca};--c2:{cb}">ab</span>&nbsp;same in both</span>'
          '<span><span class="sm">x</span>&nbsp;rewritten sound</span></div>')
        for sent in sents:
            words = realize(pair, sent)
            if words is None:
                continue
            lines, glosses = zip(*(word_html(pair, x, i == 0) for i, x in enumerate(words)))
            sig_line = sum(x["syllables"] for x in words)
            last = lines[-1].removesuffix("</span>") + '<span class="spec">.</span></span>'
            w('<div class="sent">')
            w(f'<p class="line">{"".join(lines[:-1]) + last}<span class="syl">{sig_line}σ</span></p>')
            w(f'<div class="gloss">{"".join(glosses)}</div>')
            refs = []
            for x, c in ((pair.a, ca), (pair.b, cb)):
                flag = " (to check)" if x in UNCHECKED_REFERENCE else ""
                refs.append(f'<span class="tag" style="background:{c}">{x}</span>'
                            f'<i>{esc(reference(x, sent))}</i>{flag}')
            w(f'<p class="refs">{" &nbsp; ".join(refs)}</p>')
            note = reference_note((pair.a, pair.b), sent)
            if note:
                w(f'<p class="refs">{esc(note)}</p>')
            w("</div>")
    hashes = ", ".join(
        f"{p.tag} {hashlib.sha256((mix_dir(p.tag) / 'lexicon.json').read_bytes()).hexdigest()[:16]}"
        for p in pairs)
    w(f'<p class="meta">Lexicons (sha256 prefix): {esc(hashes)}. Reference lines in Italian, French, Romanian '
      "and Romansh were written for this page; the Romansh ones are to be checked.</p>")
    w("</main></body></html>")
    output.write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {output.relative_to(ROOT)}: {len(pairs)} mixtures × {len(sents)} sentences")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    bl = sub.add_parser("build", help="run the pipeline for one pair into data/mix/<ab>/")
    bl.add_argument("pair", help="two lect codes, e.g. it,fr")
    bl.add_argument("--measure", choices=("root", "word"), default="root",
                    help="what the shortlist counts as shortest: the bare root (default), or the "
                         "words the two lects themselves build on it (vulgultra/word_length.py)")
    r = sub.add_parser("report", help="the Markdown report of one pair")
    r.add_argument("pair", help="two lect codes, e.g. it,fr")
    r.add_argument("--output", default=None, help="default docs/eval/mix_<ab>.md")
    s = sub.add_parser("samples", help="coloured sample sentences of several pairs")
    s.add_argument("pairs", nargs="+", help="pairs of lect codes, e.g. es,pt it,fr ro,rm")
    s.add_argument("--sentences", default=None, help="comma-separated sentence ids; default all")
    s.add_argument("--output", default="docs/eval/two_lect_samples.html")
    args = ap.parse_args()
    if args.cmd == "build":
        build(args.pair, args.measure)
    elif args.cmd == "report":
        pair = load_pair(args.pair)
        report(pair, ROOT / (args.output or f"docs/eval/mix_{pair.tag}.md"))
    else:
        samples([load_pair(p) for p in args.pairs], ROOT / args.output,
                args.sentences.split(",") if args.sentences else None)


if __name__ == "__main__":
    main()
