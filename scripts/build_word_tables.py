#!/usr/bin/env python3
"""The closed sets as picker pages: docs/tables/*.html, one page per set.

    .venv/bin/python3 scripts/build_word_tables.py            # build every page
    .venv/bin/python3 scripts/build_word_tables.py --picks    # print what the user picked
    .venv/bin/python3 scripts/build_word_tables.py --take articles ~/Downloads/articles.html

Made for the questions of docs/decision_order.html the user answered with "i'd
have to see a table". Each cell lists the forms the 36 lects attest, by sound
shape, with a box to pick in: the same form as the verb picker's
(verb_ending_candidates.py), whose script and style these pages share. Save
writes the page, picks included, as one file, so the pages hold the user's
picks: a build reads them out first and writes them back.

Words come from the dictionaries build_building_blocks.py reads (a headword
whose gloss names the meaning); infinitives and participles from the same
entries' forms and from the Verbix tables. An empty cell means no entry on
disk, not that no lect has the word.
"""

from __future__ import annotations

import argparse
import collections
import html
import json
import re
import sys
import unicodedata
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import build_building_blocks as bb  # noqa: E402
import verb_ending_candidates as vec  # noqa: E402
from vulgultra.romance_swadesh import LECT_NAMES, SOURCE_LANGS  # noqa: E402

OUT = ROOT / "docs" / "tables"
VERBIX = ROOT / "data" / "sources" / "verbix"
HARVEST = ROOT / "data" / "building_blocks" / "word_tables.json"   # what the lects have; --fresh reads it anew
SHOWN = 10                                   # sound shapes listed before "more"
SHAPES = ("m sg", "f sg", "m pl", "f pl")
SHAPE_HEAD = {"m sg": "masculine", "f sg": "feminine", "m pl": "masc. plural", "f pl": "fem. plural"}
DET = frozenset({"det", "pron", "adj", "article"})
ADV = frozenset({"adv", "particle", "conj", "prep", "det", "pron", "adj", "intj"})
PREP = frozenset({"prep", "postp", "conj", "adv", "particle"})
NUM = frozenset({"num", "adj", "noun", "det", "article"})
# French words for meanings build_building_blocks.py does not list
FRENCH = {**bb.FRENCH, "most": ("le plus",), "better": ("mieux", "meilleur"), "worse": ("pire", "pis"),
          "fourth": ("quatrième",), "fifth": ("cinquième",), "sixth": ("sixième",), "seventh": ("septième",),
          "eighth": ("huitième",), "ninth": ("neuvième",), "tenth": ("dixième",), "thirteen": ("treize",),
          "fourteen": ("quatorze",), "fifteen": ("quinze",), "sixteen": ("seize",), "seventeen": ("dix-sept",),
          "eighteen": ("dix-huit",), "nineteen": ("dix-neuf",), "sixty": ("soixante",),
          "seventy": ("soixante-dix",), "eighty": ("quatre-vingts",), "ninety": ("quatre-vingt-dix",),
          "million": ("million",), "double": ("double",), "dozen": ("douzaine",), "quarter": ("quart",)}


def words(*rows, pos=ADV):
    """Rows of one cell each: "now" or ("here", "here|hither")."""
    out = []
    for row in rows:
        label, gloss = row if isinstance(row, tuple) else (row, row)
        out.append((label, {"word": ("gloss", tuple(gloss.split("|")), pos)}))
    return out


STRICT = frozenset({"prep", "postp"})
PLACE = frozenset({"prep", "postp", "adv"})              # near, behind, before: adverbs in half the dictionaries


def leading_words(*rows):
    """Rows of one preposition each, read by what its entry says first: "of" or ("near", "near|close to", PLACE)."""
    out = []
    for row in rows:
        label, gloss, pos = (row + (STRICT,))[:3] if isinstance(row, tuple) else (row, row, STRICT)
        out.append((label, {"word": ("leading", tuple(gloss.split("|")), pos)}))
    return out


# What each English word is asked for, where it has several jobs
HINTS = {"prepositions": {
    "of": "the door of the house", "to": "I go to Rome, I give it to her", "in": "in the box, in May",
    "from": "I come from Rome", "on": "on the table", "for": "a gift for you", "by": "made by her",
    "at": "at home, at noon", "over-above": "the lamp over the table", "before": "before Monday",
    "after": "after Monday", "until": "until Monday", "through": "through the door", "towards": "towards the sea",
    "near": "near the sea", "about": "a book about war", "since": "since Monday", "between": "between us, among friends",
}}


def shaped(*rows):
    """Rows that change for gender and number: (label, singular glosses, plural glosses)."""
    return [(label, {s: ("shaped", tuple(sg.split("|")), tuple(pl.split("|")) if pl else (), s) for s in SHAPES})
            for label, sg, pl in rows]


PERSONS = (("I", ("1sg",)), ("you (one)", ("2sg", "2")), ("you, polite", ("polite",)), ("he", ("3sg m",)),
           ("she", ("3sg f",)), ("it", ("3sg n",)), ("we", ("1pl",)), ("you (several)", ("2pl", "2")),
           ("they (m)", ("3pl m", "3pl")), ("they (f)", ("3pl f", "3pl")), ("oneself", ("3 reflexive",)))
ROLE_HEAD = {"subject": "subject (I see)", "object": "object (sees me)", "indirect": "indirect (gives me)",
             "stressed": "stressed (with me)", "reflexive": "reflexive (myself)"}
CONTRACT = ("of", "from", "to", "in", "on", "by", "for", "with")
THEMES = (("a", "-are verbs"), ("e", "-ēre verbs"), ("re", "-ere verbs"), ("i", "-ire verbs"))

# page → title, the questions it serves, what to know, column heads, rows
PAGES: dict[str, dict] = {
    "articles": dict(
        title="Articles: the, a", ask=(20, 21, 23), heads=SHAPE_HEAD,
        note="Filled in from your answers: <i>u, a, us, as</i>, and <i>l'</i> before a vowel.",
        rows=[("the", {s: ("article", "definite", s) for s in SHAPES}),
              ("the, before a vowel", {s: ("elided", "definite", s) for s in SHAPES}),
              ("a, some", {s: ("article", "indefinite", s) for s in SHAPES})]),
    "pronouns": dict(
        title="Personal pronouns", ask=(39, 40, 41, 42, 43, 45), heads=ROLE_HEAD,
        note="Where a dictionary says only <i>you</i>, the form stands under both <i>you (one)</i> and "
             "<i>you (several)</i>. <i>Lei</i> is filled in as your polite <i>you</i>.",
        rows=[(label, {role: ("pronoun", persons, role) for role in bb.ROLES}) for label, persons in PERSONS]),
    "possessives": dict(
        title="Possessives: my, your, his", ask=(46,), heads=SHAPE_HEAD,
        note="The shape is that of the thing owned: <i>my house</i> is feminine, whoever speaks.",
        rows=shaped(("my", "my", "my"), ("your (one)", "your", "your"), ("his, her, its", "his|her|its", "his|her|its"),
                    ("our", "our", "our"), ("your (several)", "your", "your"), ("their", "their", "their"))),
    "demonstratives": dict(
        title="This and that", ask=(47,), heads=SHAPE_HEAD,
        note="<i>That</i> holds near and far together: the dictionaries seldom say which. Write a third set in the notes if you want one.",
        rows=shaped(("this, these", "this", "these|this"), ("that, those", "that", "those|that"))),
    "question_words": dict(
        title="Question words and relatives", ask=(48, 49, 69), heads={"word": "word"}, note="",
        rows=words("who", "whom", "what", "which", "whose", "where", "when", "how", "why", "how much", "how many",
                   ("the relative (the man who, that)", "who|which|that"), pos=ADV)),
    "prepositions": dict(
        title="Prepositions", ask=(28, 64), heads={"word": "word"},
        note="How <i>of, to, in</i> join the article is the <a href=\"contractions.html\">contractions table</a>.",
        rows=leading_words("of", "to", "in", "from", "with", "on", "for", "by", "without", "at", "between", "under",
                           ("over, above", "over|above"), ("before", "before", PLACE), ("after", "after", PLACE),
                           ("until", "until|till|up to"), "against", "through", ("towards", "towards|toward"),
                           ("near", "near|close to|next to", PLACE), ("behind", "behind", PLACE), "during",
                           ("about", "about|concerning"), "since")),
    "contractions": dict(
        title="Preposition and article in one: of the, in the", ask=(22, 28), heads=SHAPE_HEAD,
        note="You said <i>hell yea</i> to these, and that <i>of</i> varies by gender and number. "
             "Your articles are <i>u, a, us, as</i>, so Portuguese (<i>do, da, dos, das</i>) is the closest model. "
             "You want them joined as tightly as they go: the preposition keeps its first consonant and takes the article.",
        rows=[(f"{p} the", {s: ("contraction", p, s) for s in SHAPES}) for p in CONTRACT]),
    "conjunctions": dict(
        title="Conjunctions: and, or, but", ask=(65, 70), heads={"word": "word"},
        note="<i>That</i> is filled in with <i>que</i>, from your answer to question 70.",
        rows=words("and", "or", "but", "if", "because", "that", "while", "as", "than", "nor", "although", "so",
                   "then", "therefore", pos=PREP)),
    "yes_no": dict(
        title="Yes, no, not", ask=(66, 68), heads={"word": "word"}, note="",
        rows=words("yes", "no", "not", "nothing", ("nobody", "nobody|no one"), ("none, not any", "none|no"), "never")),
    "small_adverbs": dict(
        title="Small adverbs: now, here, always", ask=(38,), heads={"word": "word"}, note="",
        rows=words("now", "here", "there", ("also", "also|too"), "already", ("still, yet", "still|yet"), "never", "always",
                   "again", "only", "very", "well", "almost", ("perhaps", "perhaps|maybe"), "today", "yesterday", "tomorrow")),
    "comparison": dict(
        title="More, most, less, as", ask=(35,), heads={"word": "word"},
        note="Most daughters say <i>most</i> as <i>the more</i> (French <i>le plus</i>), so it has few words of its own.",
        rows=words("more", "most", "less", "least", ("as (as big as)", "as"), ("than", "than"), "better", "worse",
                   "much", "too much", "enough")),
    "adverb_endings": dict(
        title="Adverbs from adjectives: the -ment ending", ask=(37,), heads={"word": "ending"},
        note="The number is how many of that language's dictionary adverbs end that way.",
        rows=[("-ly", {"word": ("adverb",)})]),
    "infinitives_participles": dict(
        title="Infinitives and participles", ask=(53, 54, 56, 57, 58),
        heads={"inf": "infinitive (to sing)", "pp": "past participle (sung)", "ger": "-ing form (singing)"},
        note="The number is how many of that language's verbs on disk take the ending; each language's commonest "
             "are shown. Masculine singular. You gave <i>-ar, -er, -ere, -ir</i> for the infinitives, filled in.",
        rows=[(label, {c: ("nonfinite", theme, c) for c in ("inf", "pp", "ger")}) for theme, label in THEMES]),
    "numbers": dict(
        title="Numbers", ask=(59, 60, 61, 62), heads={"word": "word"},
        note="<i>Mil</i> is filled in from your answer. You want the ordinals built from the cardinals; "
             "the daughters' own are here to compare.",
        rows=words(("0", "zero"), ("1", "one"), ("2", "two"), ("3", "three"), ("4", "four"), ("5", "five"), ("6", "six"),
                   ("7", "seven"), ("8", "eight"), ("9", "nine"), ("10", "ten"), ("11", "eleven"), ("12", "twelve"),
                   ("13", "thirteen"), ("14", "fourteen"), ("15", "fifteen"), ("16", "sixteen"), ("17", "seventeen"),
                   ("18", "eighteen"), ("19", "nineteen"), ("20", "twenty"), ("30", "thirty"), ("40", "forty"),
                   ("50", "fifty"), ("60", "sixty"), ("70", "seventy"), ("80", "eighty"), ("90", "ninety"),
                   ("100", "hundred|one hundred"), ("1000", "thousand|one thousand"), ("million", "million"),
                   ("1st", "first"), ("2nd", "second"), ("3rd", "third"), ("4th", "fourth"), ("5th", "fifth"),
                   ("6th", "sixth"), ("7th", "seventh"), ("8th", "eighth"), ("9th", "ninth"), ("10th", "tenth"),
                   "half", ("quarter", "quarter"), "double", "dozen", pos=NUM)),
}
# What the user's own answers in the form already give; (?) where they called it open
SEEDS = {
    "articles": {"the/m sg": "u (?)", "the/f sg": "a (?)", "the/m pl": "us (?)", "the/f pl": "as (?)",
                 "the-before-a-vowel/m sg": "l' (?)", "the-before-a-vowel/f sg": "l' (?)"},
    "pronouns": {"you-polite/subject": "lei (?)", "oneself/reflexive": "se (?)"},
    "conjunctions": {"that/word": "que"},
    "numbers": {"1000/word": "mil"},
    "infinitives_participles": {"are-verbs/inf": "-ar", "ēre-verbs/inf": "-er", "ere-verbs/inf": "-ere", "ire-verbs/inf": "-ir"},
}


def slug(label: str) -> str:
    return re.sub(r"[^\w]+", "-", label.lower()).strip("-")


def fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c))


# ---- what one lect has -------------------------------------------------------

def glossed(lect: str, glosses: tuple[str, ...], pos: frozenset) -> list[str]:
    french = bb.gloss_language(lect) == "fr"
    wanted = {k.lower() for g in glosses for k in (FRENCH.get(g, ()) if french else (g,))}
    return list(dict.fromkeys(form for form, p, _, parts, _, _ in bb.senses(lect) if p in pos and wanted & parts))


def shapes_of(lect: str, singular: tuple[str, ...], plural: tuple[str, ...]) -> dict[str, list[str]]:
    """Forms by gender and number, with those an entry lists for its headword."""
    french = bb.gloss_language(lect) == "fr"
    one, many = ({k.lower() for g in gs for k in (FRENCH.get(g, ()) if french else (g,))} for gs in (singular, plural))
    table: dict[str, list[str]] = collections.defaultdict(list)
    for form, pos, _, parts, text, entry in bb.senses(lect):
        if pos not in DET or not (one | many) & parts:
            continue
        cell = bb.shape(text, "")
        if not cell:                                     # a bare headword is the masculine singular
            cell = "m sg" if one & parts else "pl"
        table[cell].append(form)
        for other in entry.get("forms") or []:
            tags = " ".join(other.get("tags") or [])
            new = unicodedata.normalize("NFC", other.get("form") or "")
            if new and " " not in new and new != "-" and ("plural" in tags or "feminine" in tags):
                gendered = any(g in tags for g in bb.GENDERS)
                at = bb.shape(tags if gendered else f"{'feminine' if cell.startswith('f') else 'masculine'} {tags}", "")
                table[at].append(new)
    for plain in table.pop("pl", []):
        table["m pl"].append(plain)
        table["f pl"].append(plain)
    return table


FRENCH_LEAD = {"near": ("près", "près de", "proche de"), "behind": ("derrière",), "during": ("pendant", "durant"),
               "about": ("au sujet de", "à propos de", "sur"), "concerning": ("concernant",), "since": ("depuis",),
               "before": ("avant",), "after": ("après",), "towards": ("vers",), "toward": ("vers",), "above": ("au-dessus de",),
               "until": ("jusque", "jusqu’à", "jusqu'à", "jusqu’à ce que"), "on": ("sur",), "over": ("par-dessus", "au-dessus de")}


def head_terms(gloss: str) -> list[str]:
    """What a gloss leads with: "for, to (expressing a recipient)" gives for, to."""
    bare = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", gloss.lower())
    return [re.sub(r"\s+", " ", t).strip(" .:!?'’\"“”") for t in re.split(r"[,;/.]|\bor\b", bare)][:4]


def leading(lect: str, glosses: tuple[str, ...], pos: frozenset) -> list[str]:
    """Words whose entry gives the meaning among its first senses, not somewhere down the list.

    Spanish *a* has "with" nowhere near the top, and *con* has it first: only *con* is a word for "with".
    A dictionary that files its prepositions under another part of speech is read more widely."""
    french = bb.gloss_language(lect) == "fr"
    wanted = {k.lower() for g in glosses
              for k in ((FRENCH_LEAD.get(g, ()) + tuple(FRENCH.get(g, ()))) if french else (g,))}
    for allowed in (pos, PREP):
        best: dict[str, int] = {}
        for entry in bb.entries(lect):
            form = unicodedata.normalize("NFC", entry.get("word", ""))
            if entry.get("pos") not in allowed or not form or " " in form or form[:1].isupper():
                continue
            rank = 0
            for sense in entry.get("senses") or []:
                tags = set(sense.get("tags") or []) | set(entry.get("tags") or [])
                if bb.SKIPPED & tags or {"form-of", "alt-of"} & tags:
                    continue
                for gloss in sense.get("glosses") or []:
                    for at, term in enumerate(head_terms(gloss)):
                        if term in wanted:
                            best[form] = min(best.get(form, 99), rank + at)
                rank += 1
        if best:
            low = min(best.values())
            return [f for f, score in sorted(best.items(), key=lambda b: b[1]) if score <= 1 or score == low <= 3]
    return []


POLITE = re.compile(r"\b(polite|formal|respect|courtesy|politesse|courteous)", re.I)
THE = re.compile(r"\b(of|from|to|in|on|by|for|with)(?:/(of|from|to|in|on|by|for|with))? the\b(?=\s*(?:$|[,;.:()/“”\"\]]))")     # "of the", not "in the direction"


def contractions(lect: str) -> dict[tuple[str, str], list[str]]:
    table: dict[tuple[str, str], list[str]] = collections.defaultdict(list)
    for form, pos, gloss, _, text, _ in bb.senses(lect):
        if pos not in ("contraction", "prep"):
            continue
        found = {p for m in THE.finditer(gloss.lower()) for p in m.groups() if p}
        # "de + os" and the like say the shape only by the article they name
        cell = bb.shape(text, "")
        if not cell:
            tail = fold(form)
            cell = ("f pl" if re.search(r"(as|les)$", tail) else "f sg" if re.search(r"(a|ä)$", tail)
                    else "m pl" if re.search(r"(s|i|x)$", tail) else "m sg")
        for p in found:
            for at in ("m pl", "f pl") if cell == "pl" else (cell,):
                table[(p, at)].append(form)
    return table


def theme_split(lect: str, lemma: str) -> tuple[str, str, str] | None:
    """(theme, stem, infinitive ending) by the longest ending the lect is known to have."""
    endings = {e.lstrip("-") for e in (*vec.LECT_THEME.get(lect, {}), *vec.GENERIC_THEME) if re.fullmatch(r"-\D{1,4}", e)}
    # -e, -r, -ro, -te close an -ere verb only in the lects listed for it, else any odd word would be one
    own = {e.lstrip("-") for e in vec.LECT_THEME.get(lect, {})}
    endings -= {"e", "r", "ro", "te", "rr", "i"} - own - ({"te"} if lect == "pms" else set()) - ({"i"} if lect in ("ist", "wa", "nrf", "pcd", "sc") else set())
    best = max((e for e in endings if lemma.endswith(e) and len(lemma) > len(e) + 1), key=len, default=None)
    theme = best and vec.theme_of(lect, f"-{best}")
    return (theme, lemma[: -len(best)], best) if theme else None


def verbs(lect: str):
    """(infinitive, past participle, gerund) for each verb on disk."""
    seen = set()
    entries = list(bb.entries(lect))
    more = bb.WORDS / f"kaikki-{bb.EXTRACT.get(lect, lect)}.jsonl"    # the verb harvest's own extract
    if more.is_file() and more != bb.extract_of(lect):
        with more.open(encoding="utf-8") as stream:
            entries += [json.loads(line) for line in stream if '"verb"' in line]
    for entry in entries:
        if entry.get("word") in seen or lect == "it" and entry.get("word", "").endswith("si"):
            continue
        if entry.get("pos") != "verb" or " " in entry.get("word", " "):
            continue
        pp = ger = None
        for f in entry.get("forms") or []:
            tags, form = set(f.get("tags") or []), f.get("form") or ""
            if not form or " " in form or form == "-" or tags & {"feminine", "plural", "table-tags"}:
                continue
            if "participle" in tags and "past" in tags:
                pp = pp or form
            elif "gerund" in tags or {"participle", "present"} <= tags:
                ger = ger or form
        if pp or ger:
            seen.add(entry["word"])
            yield entry["word"], pp, ger
    for path in sorted((VERBIX / lect).glob("*.json")) if (VERBIX / lect).is_dir() else []:
        data = json.loads(path.read_text(encoding="utf-8"))
        lemma = data.get("lemma") or ""
        if not lemma or lemma in seen or " " in lemma or lemma[:1].isupper():
            continue
        got = {}
        for tense in ((data.get("raw") or {}).get("tenses") or {}).values():
            forms = [f.get("form") or "" for f in tense.get("forms") or []]
            first = next((f.strip() for f in forms if f and " " not in f.strip()), None)
            got.setdefault((tense.get("name") or "").lower(), first)
        pp, ger = got.get("past participle"), got.get("gerund") or got.get("present participle")
        if pp or ger:
            yield lemma, pp, ger


def nonfinite(lect: str) -> dict[tuple[str, str], list[tuple[str, int]]]:
    counts: dict[tuple[str, str], collections.Counter] = collections.defaultdict(collections.Counter)
    if lect in ("rup", "ruo", "ruq"):                    # their headwords are not infinitives
        return {}
    for lemma, pp, ger in verbs(lect):
        split = theme_split(lect, unicodedata.normalize("NFC", lemma))
        if split is None:
            continue
        theme, stem, ending = split
        counts[(theme, "inf")][ending] += 1
        for cell, form in (("pp", pp), ("ger", ger)):
            form = unicodedata.normalize("NFC", form or "")
            if len(fold(form)) == len(form) and fold(form).startswith(fold(stem)) and len(form) > len(stem):
                rest = form[len(stem):]
                # Italian dictionaries mark the stress of every word (dàto); it is written only at the end
                counts[(theme, cell)][fold(rest[:-1]) + rest[-1] if lect == "it" else rest] += 1
    return {cell: [(e, n) for e, n in c.most_common(3) if n >= max(1, c.most_common(1)[0][1] * 0.25)]
            for cell, c in counts.items()}


MENT = re.compile(r"m[eaiéèêë]{1,2}n?[nt]{1,2}(?:r?[ei]|s|z|tr[ei])?$|m[eai]ng$")


def adverb_endings(lect: str) -> list[tuple[str, int]]:
    count: collections.Counter = collections.Counter()
    for entry in bb.entries(lect):
        word = entry.get("word") or ""
        m = MENT.search(word) if entry.get("pos") == "adv" and " " not in word and len(word) > 6 else None
        if m:
            count[m.group(0)] += 1
    return [(e, n) for e, n in count.most_common(2) if n >= max(2, count.most_common(1)[0][1] * 0.1)]


def one_lect(lect: str) -> list[tuple[str, str, str, str, int, int]]:
    """(page, cell key, form, sounds, σ, how many words back an ending) for everything this lect has."""
    out = []
    if not bb.entries(lect):
        return out
    pron, art, joined, ends = bb.pronouns(lect), bb.articles(lect), contractions(lect), nonfinite(lect)
    shaped_cache: dict = {}

    def forms(spec) -> list:
        kind = spec[0]
        if kind == "gloss":
            return glossed(lect, spec[1], spec[2])
        if kind == "leading":
            return leading(lect, spec[1], spec[2])
        if kind == "shaped":
            key = spec[1:3]
            if key not in shaped_cache:
                shaped_cache[key] = shapes_of(lect, *key)
            return shaped_cache[key].get(spec[3], [])
        if kind in ("article", "elided"):
            got = art.get((spec[1], spec[2]), []) + (art.get((spec[1], "pl"), []) if spec[2].endswith("pl") else [])
            return [f for f in got if (f[-1] in "'’") == (kind == "elided")]
        if kind == "pronoun":
            if "polite" in spec[1]:
                if spec[2] != "subject":
                    return []
                return [form for form, pos, gloss, parts, text, _ in bb.senses(lect)
                        if pos == "pron" and POLITE.search(text) and ({"you", "vous"} & parts or re.search(r"\byou\b", gloss))
                        and not re.search(r"accusative|dative|object|possessive|disjunctive|reflexive|your\b", text)]
            return [f for person in spec[1] for f in pron.get((person, spec[2]), [])]
        if kind == "contraction":
            return joined.get(spec[1:], [])
        if kind == "nonfinite":
            return ends.get(spec[1:], [])
        return adverb_endings(lect)

    for page, data in PAGES.items():
        for label, cells in data["rows"]:
            for col, spec in cells.items():
                for form in dict.fromkeys(forms(spec)):
                    key = f"{slug(label)}/{col}"
                    if isinstance(form, tuple):
                        ending, n = form
                        out.append((page, key, f"-{ending}", "", vec.ending_sigma(ending, lect), n))
                    elif form[-1:] in "'’":              # an elided word is part of the next one's syllable
                        out.append((page, key, form.replace("’", "'"), form[:-1], 0, 0))
                    else:
                        read = form.strip("-") and bb.reading(form, lect, "det" if page in ("articles", "possessives") else "pron")
                        if read:
                            out.append((page, key, form, read[0], read[1], 0))
    return out


# ---- the pages ---------------------------------------------------------------

def cell_html(rows: list) -> tuple[str, int]:
    """Candidates by sound shape: fewest syllables first, then most languages."""
    groups: dict = collections.defaultdict(lambda: collections.defaultdict(list))
    for lect, form, sounds, sigma, n in rows:
        groups[(sigma, sounds or form)][form].append((lect, n))
    lects = {r[0] for r in rows}

    def backing(spelled):
        return len({l for ls in spelled.values() for l, _ in ls})

    ranked = sorted(groups.items(), key=lambda g: (g[0][0], -backing(g[1]), g[0][1]))
    out = []
    for (sigma, sounds), spelled in ranked:
        buttons = "".join(
            f'<span class="sp"><button type="button" class="form">{html.escape(form)}</button>'
            + "".join(vec._lect(l, n or None) for l, n in sorted(ls, key=lambda x: SOURCE_LANGS.index(x[0]))) + "</span>"
            for form, ls in sorted(spelled.items(), key=lambda s: -len(s[1])))
        codes = " ".join(sorted({l for ls in spelled.values() for l, _ in ls}))
        ipa = "" if sounds.startswith("-") else f'<span class="ipa">/{html.escape(sounds)}/</span>'
        out.append(f'<div class="cand" data-lects="{codes}" data-s="{sigma}" data-n="{backing(spelled)}">'
                   f'<span class="sig s{min(sigma, 3)}">{sigma}σ</span>{ipa}<span class="lects">{buttons}</span></div>')
    body = "".join(out[:SHOWN])
    if len(out) > SHOWN:
        body += f'<details><summary>{len(out) - SHOWN} more</summary>{"".join(out[SHOWN:])}</details>'
    return body or '<p class="none">No form on disk.</p>', len(lects)


def asked(numbers: tuple[int, ...]) -> str:
    """The questions of the decision form this page serves, with the user's answers."""
    import build_grammar_page as gp
    asks = gp.ask_keys(gp.parse_clauses())
    given = gp.read_answers()["answers"]
    out = []
    for key, (n, _c, question, _today) in sorted(asks.items(), key=lambda a: a[1][0]):
        if n in numbers and gp.answered(given.get(key)):
            out.append(f'<li>{gp.inline(question)}<br><q>{html.escape(given[key]["text"].strip())}</q></li>')
    return f'<details class="terms"><summary>What you answered in the form</summary><ul>{"".join(out)}</ul></details>' if out else ""


def page_html(name: str, data: dict, harvest: dict, found: dict) -> str:
    seeds = SEEDS.get(name, {})
    cols = list(data["heads"])
    sections, overview = [], []
    for label, cells in data["rows"]:
        rid = slug(label)
        tds = []
        for col in cols:
            key = f"{rid}/{col}"
            full = f"{name}/{key}"
            body, lects = cell_html(harvest.get((name, key), []))
            box_id = "p-" + slug(full)
            tds.append(
                f'<td><div class="ch">{html.escape(data["heads"][col]) if len(cols) > 1 else ""}'
                f'<span>{lects} of {len(SOURCE_LANGS)} languages</span></div>'
                f'<input class="pick" id="{box_id}" data-key="{full}" value="{html.escape(seeds.get(key, ""))}"'
                f' aria-label="{html.escape(label)}, {html.escape(data["heads"][col])}" placeholder="your pick"'
                f' autocomplete="off" autocapitalize="off" spellcheck="false">{body}</td>')
        hint = HINTS.get(name, {}).get(rid)
        hint = f' <small style="font-weight:400;opacity:.7">{html.escape(hint)}</small>' if hint else ""
        sections.append(f'<section class="tam" id="{rid}"><h2>{html.escape(label)}{hint}</h2><div class="wide">'
                        f'<table class="grid c{len(cols)}"><tbody><tr>{"".join(tds)}</tr></tbody></table></div></section>')
        overview.append((label, rid, "".join(f'<td data-show="{name}/{rid}/{c}"></td>' for c in cols)))
    if len(cols) == 1:                                   # one word a row: a compact list, not a tall table
        chosen = '<div class="chosen one">' + "".join(
            f'<div><a href="#{rid}">{html.escape(label)}</a>{tds.replace("<td", "<span").replace("</td", "</span")}</div>'
            for label, rid, tds in overview) + "</div>"
    else:
        chosen = ('<div class="chosen"><table><thead><tr><th>Your picks</th>'
                  + "".join(f"<th>{html.escape(data['heads'][c])}</th>" for c in cols) + "</tr></thead><tbody>"
                  + "".join(f'<tr><th scope="row"><a href="#{rid}">{html.escape(label)}</a></th>{tds}</tr>'
                            for label, rid, tds in overview) + "</tbody></table></div>")
    nav = '<a href="index.html">all pickers</a>' + "".join(
        f'<a href="{other}.html"{" aria-current=page" if other == name else ""}>{html.escape(d["title"].split(":")[0])}</a>'
        for other, d in PAGES.items())
    chips = "".join(f'<button type="button" class="chip b-{vec.BRANCH_OF.get(l, "x")}" data-lect="{l}"'
                    f' title="{html.escape(LECT_NAMES.get(l, l))}">{l}</button>' for l in SOURCE_LANGS)
    script = (vec.FORM_SCRIPT.replace("verb_ending_candidates.html", f"{name}.html")
              .replace("vulgultra.verb_picker.picks", f"vulgultra.tables.{name}"))
    return (PAGE.replace("@STYLE@", vec_style() + STYLE).replace("@TITLE@", html.escape(data["title"]))
            .replace("@NOTE@", data["note"]).replace("@ASKED@", asked(data["ask"])).replace("@NAV@", nav)
            .replace("@CHIPS@", chips).replace("@CHOSEN@", chosen).replace("@NAME@", name)
            .replace("@BODY@", "".join(sections))
            .replace("@PICKS@", json.dumps(found, ensure_ascii=False, indent=1).replace("<", "\\u003c"))
            .replace("@SCRIPT@", script))


def vec_style() -> str:
    """The verb picker's own style, so the two look and work alike."""
    css = vec.PAGE.split("<style>")[1].split("{form_style}")[0]
    return css.replace("{{", "{").replace("}}", "}") + vec.FORM_STYLE


STYLE = """
h2 { text-transform: none; margin: 30px 0 8px; }
.bar nav a[aria-current] { border-color: var(--accent); color: var(--accent); font-weight: 600; }
.wide { overflow-x: auto; }
table.grid td { padding: 8px; border-bottom: 0; }
table.grid.c4 { min-width: 860px; } table.grid.c5 { min-width: 1060px; } table.grid.c3 { min-width: 700px; }
.ch { display: flex; justify-content: space-between; gap: 8px; font-size: .8rem; font-weight: 600; margin-bottom: 4px; }
.ch span { font-weight: 400; color: var(--muted); }
.ipa { color: var(--muted); font-size: .8rem; }
.sp { display: inline-flex; flex-wrap: wrap; gap: 3px; align-items: baseline; margin-right: 8px; }
.cand + details, .cand + .cand { border-top: 1px dashed var(--line); }
td details summary { cursor: pointer; font-size: .8rem; color: var(--muted); padding: 4px; }
.chosen.one { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 0 16px; padding: 8px 12px; }
.chosen.one div { display: flex; justify-content: space-between; gap: 8px; padding: 2px 0; font-size: .9rem; }
.chosen.one a { color: var(--ink); } .chosen.one span a { font: 600 1rem "Iowan Old Style", Georgia, serif; color: var(--accent); text-decoration: none; }
.chosen.one span a.open { color: var(--muted); font-weight: 400; }
#alike { color: var(--built, #b9770e); font-size: .85rem; }
.terms q { color: var(--ink); } .terms li { margin: 6px 0; color: var(--muted); }
"""

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<!-- Written by scripts/build_word_tables.py. Your picks live in this file, in the block called "picks". -->
<title>@TITLE@</title>
<style>@STYLE@</style>
</head>
<body>
<header>
  <h1>@TITLE@</h1>
  <p class="lede"><b>Press a form to pick it</b>, or type your own. Press it again to clear; ⌘Z undoes. <b>Save</b>
  (or ⌘S) writes this page with your picks: save it over this one. σ counts syllables. @NOTE@</p>
  @ASKED@
</header>
<div class="bar"><div class="bar-inner">
  <div class="saving"><button type="button" id="save">Save</button><span id="tally"></span><span id="state" role="status"></span></div>
  <nav>@NAV@</nav>
  <div class="chips"><span class="label">Highlight:</span>@CHIPS@</div>
  <div class="tools"><label><input type="checkbox" id="only"> hide the rest</label>
    <label><input type="checkbox" id="most"> most languages first</label><button type="button" id="clear">clear</button></div>
</div></div>
<main>
@CHOSEN@
<p id="alike" role="status"></p>
<textarea class="pick" data-key="@NAME@/_note" rows="3" aria-label="Notes" placeholder="Notes"></textarea>
@BODY@
</main>
<script type="application/json" id="picks">
@PICKS@
</script>
<script>
(() => {
  const sel = new Set(), $ = id => document.getElementById(id);
  const apply = () => {
    document.body.classList.toggle("filtering", sel.size > 0);
    document.body.classList.toggle("only", $("only").checked);
    document.querySelectorAll(".chip").forEach(c => c.classList.toggle("on", sel.has(c.dataset.lect)));
    document.querySelectorAll(".cand").forEach(c => c.classList.toggle("hit", c.dataset.lects.split(" ").some(l => sel.has(l))));
    document.querySelectorAll(".lect").forEach(l => l.classList.toggle("sel", sel.has(l.dataset.lect)));
  };
  document.querySelectorAll(".chip").forEach(c => c.addEventListener("click", () => {
    sel.has(c.dataset.lect) ? sel.delete(c.dataset.lect) : sel.add(c.dataset.lect); apply(); }));
  $("only").addEventListener("change", apply);
  $("clear").addEventListener("click", () => { sel.clear(); apply(); });
  $("most").addEventListener("change", e => {
    const by = e.target.checked ? (a, b) => b.dataset.n - a.dataset.n || a.dataset.s - b.dataset.s
                                : (a, b) => a.dataset.s - b.dataset.s || b.dataset.n - a.dataset.n;
    document.querySelectorAll("table.grid td").forEach(td => {
      const more = td.querySelector("details"), all = [...td.querySelectorAll(".cand")].sort(by);
      const top = more ? all.length - more.querySelectorAll(".cand").length : all.length;
      all.forEach((c, i) => i < top ? td.insertBefore(c, more) : more.appendChild(c));
    });
  });
  // two different words picked alike are a homophone: say so as it happens
  const alike = () => {
    const by = {};
    document.querySelectorAll("input.pick").forEach(b => {
      const w = b.value.trim().replace(/\\s*[(\\[].*$/, "").toLowerCase();
      if (w && w !== "n/a") (by[w] = by[w] || []).push(b.getAttribute("aria-label"));
    });
    const twice = Object.entries(by).filter(([, where]) => where.length > 1);
    $("alike").textContent = twice.length ? "Picked more than once: " + twice.map(([w, at]) => w + " (" + at.join("; ") + ")").join(", ") + "." : "";
  };
  document.addEventListener("input", alike);
  window.addEventListener("load", alike);
})();
</script>
<script>
@SCRIPT@</script>
</body>
</html>
"""


# the homepage's groups, in the order to work through them
GROUPS = (
    ("Before the lexicon", "The rules every new word passes through.", ("RULES",)),
    ("Start here", "Everything else leans on these.", ("articles", "pronouns", "contractions")),
    ("Verbs", "", ("VERBS", "infinitives_participles")),
    ("Words that point and own", "", ("possessives", "demonstratives", "question_words")),
    ("Words that join", "", ("prepositions", "conjunctions")),
    ("Small words and numbers", "", ("yes_no", "small_adverbs", "comparison", "adverb_endings", "numbers")),
)
# scripts/build_lexicon_rules.py writes it
RULES_PAGE = ("lexicon_rules.html", "Sounds, letters, loans: what each outside sound becomes", (7, 8, 9, 71, 72),
              "vulgultra.tables.lexicon_rules")
VERB_PAGE = ("../eval/verb_ending_candidates.html", "Verb endings: -are, -ere, -ire, stare, esse, habere, tenere",
             (50, 51, 52, 55), "vulgultra.verb_picker.picks")


def index_html() -> str:
    """The homepage: every picker with how far it is. The counts are read from
    the pages themselves when it opens, so a save shows without a build."""
    groups = []
    for title, line, names in GROUPS:
        rows = []
        for name in names:
            if name == "VERBS":
                href, label, ask, local = VERB_PAGE
            elif name == "RULES":
                href, label, ask, local = RULES_PAGE
            else:
                href, label, ask, local = f"{name}.html", PAGES[name]["title"], PAGES[name]["ask"], f"vulgultra.tables.{name}"
            rows.append(f'<a class="row" href="{href}" data-local="{local}"><span class="t">{html.escape(label)}</span>'
                        f'<span class="q">question{"s" if len(ask) > 1 else ""} {", ".join(map(str, ask))}</span>'
                        '<progress max="1" value="0" aria-hidden="true"></progress><span class="n"></span></a>')
        groups.append(f'<section><h2>{title}</h2>{f"<p class=note>{line}</p>" if line else ""}<div class="list">{"".join(rows)}</div></section>')
    return HOME.replace("@STYLE@", vec_style()).replace("@GROUPS@", "".join(groups))


HOME = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vulgultra pickers</title>
<style>@STYLE@
main { max-width: 860px; padding-top: 28px; }
h2 { margin: 30px 0 8px; }
.list { border: 1px solid var(--line); border-radius: 10px; background: var(--panel); overflow: hidden; }
.row { display: grid; grid-template-columns: minmax(0, 1fr) 150px 110px 150px; gap: 14px; align-items: center;
  padding: 10px 14px; color: var(--ink); text-decoration: none; }
.row + .row { border-top: 1px solid var(--line); }
.row:hover .t, .row:focus-visible .t { color: var(--accent); text-decoration: underline; }
.t { font-weight: 600; } .q, .n { color: var(--muted); font-size: .85rem; } .n { text-align: right; }
.n b { display: block; color: var(--accent); font-weight: 600; }
progress { width: 100%; height: 8px; accent-color: var(--accent); }
.also { display: flex; flex-wrap: wrap; gap: 6px 20px; } .also a { color: var(--accent); }
@media (max-width: 640px) { .row { grid-template-columns: minmax(0, 1fr) auto; } .q, progress { display: none; } }
</style>
</head>
<body>
<main>
<h1>Vulgultra pickers</h1>
<p class="lede">Every set of words and endings still to pick. <span id="total"></span></p>
@GROUPS@
<section><h2>Also</h2><p class="also"><a href="../decision_order.html">The 72 questions, with your answers</a>
<a href="../decision_flow.html">Decision flow</a><a href="../grammar/index.html">Grammar</a><a href="../eval/verb_picks.html">Verb picks as tables</a></p></section>
</main>
<script>
(async () => {
  let all = 0, done = 0;
  await Promise.all([...document.querySelectorAll(".row")].map(async row => {
    const out = row.querySelector(".n");
    try {
      const doc = new DOMParser().parseFromString(await (await fetch(row.getAttribute("href"), { cache: "no-store" })).text(), "text/html");
      const saved = JSON.parse(doc.getElementById("picks").textContent).picks;
      let local = {};
      try { local = JSON.parse(localStorage.getItem(row.dataset.local) || "{}") || {}; } catch (e) {}
      let n = 0, unsaved = 0;
      const boxes = [...doc.querySelectorAll("input.pick")];
      for (const el of doc.querySelectorAll(".pick[data-key]")) {
        const key = el.dataset.key, a = saved[key], b = local[key];
        const mine = b && (!a || (b.at || "") > (a.at || ""));
        if (mine) unsaved++;
        const text = mine ? b.text : a ? a.text : el.getAttribute("value") || "";
        if (el.tagName === "INPUT" && text.trim()) n++;
      }
      all += boxes.length; done += n;
      row.querySelector("progress").value = n / boxes.length;
      out.textContent = n + " of " + boxes.length;
      if (unsaved) { const w = document.createElement("b"); w.textContent = unsaved + " not saved"; out.append(w); }
    } catch (e) { out.textContent = "open to see"; }
  }));
  document.getElementById("total").textContent = all ? done + " of " + all + " slots filled so far." : "";
})();
</script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--picks", action="store_true", help="print the picks the pages hold, and build nothing")
    parser.add_argument("--take", nargs=2, metavar=("PAGE", "FILE"), help="take in a copy of a page saved elsewhere")
    parser.add_argument("--fresh", action="store_true", help="read the dictionaries again (after PAGES or a source changed)")
    args = parser.parse_args()
    found = {name: vec.read_picks(OUT / f"{name}.html") for name in PAGES}
    if args.picks:
        for name, got in found.items():
            print(f"{name}: {len(got['picks'])} slots changed (saved {got['saved'] or 'never'})")
            for key, pick in got["picks"].items():
                print(f"  {key.partition('/')[2]}: {pick['text'] or '(cleared)'}")
        return
    if args.take:
        name, file = args.take
        if name not in PAGES or not Path(file).exists():
            raise SystemExit(f"no such page or file: {name} {file}")
        found[name] = vec.newer_picks(found[name], vec.read_picks(Path(file)))
    if args.fresh or not HARVEST.exists():               # a minute or two: every dictionary is read
        by_size = sorted(SOURCE_LANGS, key=lambda l: -bb.extract_of(l).stat().st_size if bb.extract_of(l).is_file() else 0)
        with Pool(6) as pool:                            # the big dictionaries first, so none is left to the end
            read = dict(zip(by_size, pool.imap(one_lect, by_size, chunksize=1)))
        got = {lect: read[lect] for lect in SOURCE_LANGS}
        HARVEST.parent.mkdir(parents=True, exist_ok=True)
        HARVEST.write_text(json.dumps(got, ensure_ascii=False), encoding="utf-8")
    harvest: dict = collections.defaultdict(list)
    for lect, rows in json.loads(HARVEST.read_text(encoding="utf-8")).items():
        for page, key, form, sounds, sigma, n in rows:
            if "{" in form:                              # a template the dictionary dump left unfilled
                continue
            harvest[(page, key)].append((lect, form, sounds, sigma, n))
    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in PAGES.items():
        part = OUT / f"{name}.html.part"
        part.write_text(page_html(name, data, harvest, found[name]), encoding="utf-8")
        part.replace(OUT / f"{name}.html")
    (OUT / "index.html").write_text(index_html(), encoding="utf-8")
    for name, data in PAGES.items():
        cells = [f"{slug(l)}/{c}" for l, cs in data["rows"] for c in cs]
        print(f"{name}: {len(cells)} slots; languages per slot:",
              " ".join(f"{k}={len({r[0] for r in harvest.get((name, k), [])})}" for k in cells))


if __name__ == "__main__":
    main()
