#!/usr/bin/env python3
"""Where each pick comes from: docs/word_origins.md, one entry per filled slot.

    .venv/bin/python3 scripts/build_word_origins.py            # write the page
    .venv/bin/python3 scripts/build_word_origins.py --open     # list the picks with no reason written yet

Reads the picks the picker pages hold (docs/tables/*.html and the verb
picker), finds each in the same cell of the daughters' harvest, and says which
daughters have it. Where none has it as written, the closest daughter word is
named with what was changed and why.

The reasons for words are written by hand in NOTES. Each names the pick it
explains, so when a pick changes its old reason is not shown: the row says the
reason is still to be written. Every daughter word a note cites is looked up in
the harvest, and a citation that is not there stops the build.

Verb forms are explained by RULES: a rule is a change such as -mos to -mo, and
a form counts as explained only when the rules, applied to the daughter's form,
give the pick letter for letter. The few left over are in VERB_NOTES.
"""

from __future__ import annotations

import argparse
import collections
import itertools
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import build_verb_forms as forms  # noqa: E402
import build_word_tables as tables  # noqa: E402
import verb_ending_candidates as vec  # noqa: E402
from vulgultra.romance_swadesh import LECT_NAMES, SOURCE_LANGS  # noqa: E402

OUT = ROOT / "docs" / "word_origins.md"
SAME, RESPELLED, BUILT = "same", "respelled", "built"

BAD: list[str] = []                          # citations the harvest does not have

# (page, slot) → (the pick explained, fit, [(daughter word, lects, other slot or None)], what changed and why)
# Fit None: the harvest decides (the pick is there as written) and the text is only a remark.
K = "*k* for the sound /k/"
ACCENT = "The accent is gone: an accent marks stress only, and only where stress is irregular."
NOTES: dict[tuple[str, str], tuple] = {
    ("articles", "the/m sg"): ("u", None, [], "Your form answer was *o*, said /u/; written *u*. Corsican and Sicilian write it so."),
    ("articles", "the/m pl"): ("us", RESPELLED, [("os", "pt gl an", None)],
        "Portuguese *os* is said /uʃ/: written by its sound, as *u* is. No daughter spells it *us*."),
    ("articles", "the-before-a-vowel/m pl"): ("gl", RESPELLED, [("gl'", "eml", None)], "The apostrophe is left out. *L'* in the singular keeps its own."),
    ("articles", "the-before-a-vowel/f pl"): ("gl", RESPELLED, [("gl'", "eml", None)], "As the masculine."),
    ("articles", "a-some/f sg"): ("une", None, [], "The feminine has *-e* here but *-a* in the article *a* and in *kesta, kela*."),
    ("demonstratives", "this-these/m sg"): ("kest", RESPELLED, [("chest", "lmo fur lld", None)], f"{K}, where these three write *ch*. Lombard and Friulian say exactly /kest/."),
    ("demonstratives", "this-these/f sg"): ("kesta", RESPELLED, [("chesta", "lmo lld", None)], f"{K}. Lombard says exactly /kesta/."),
    ("demonstratives", "this-these/m pl"): ("kestes", BUILT, [("aquestes", "pt gl oc", None)],
        "*Kest* with the plural *-es* (plural in *-s*, question 27). The closest whole word has one more syllable in front, *a-*; *kestes* is that word without it."),
    ("demonstratives", "this-these/f pl"): ("kestas", BUILT, [("aquestas", "pt gl oc", None)], "*Kesta* with *-s*. Again the closest whole word without its *a-*."),
    ("demonstratives", "that-those/m sg"): ("kel", RESPELLED, [("chel", "fur", None), ("quel", "rm", None)], f"{K}. Friulian says exactly /kel/; Romansh has /kwel/."),
    ("demonstratives", "that-those/f sg"): ("kela", BUILT, [("aquela", "pt gl", None), ("quella", "it rm", None)],
        "*Kel* with the feminine *-a*, to match *kesta*. It is *aquela* without its *a-*."),
    ("demonstratives", "that-those/m pl"): ("keles", BUILT, [("aqueles", "pt gl", None)], "*Kel* with the plural *-es*; *aqueles* without its *a-*."),
    ("demonstratives", "that-those/f pl"): ("kelas", BUILT, [("aquelas", "pt gl", None)], "*Kela* with *-s*; *aquelas* without its *a-*."),
    ("possessives", "my/f sg"): ("mia", None, [], "Was *meua* (Catalan), until you asked \"teuas? tuas, you mean\"."),
    ("possessives", "my/f pl"): ("mias", RESPELLED, [("mías", "es", None)], f"{ACCENT} It is also *mia* with a regular *-s*."),
    ("possessives", "your-one/f pl"): ("tuas", None, [], "Your correction of *teuas*, a form no daughter has."),
    ("possessives", "our/f pl"): ("nostras", None, [], "Catalan, the source of the other three, has *nostres* for both plurals."),
    ("possessives", "your-several/m sg"): ("vostre", RESPELLED, [("vostres", "ca", "possessives/your-several/m pl")],
        "Catalan's masculine singular is *vostre*, unchanged; the dictionary on disk files only its plural under this meaning."),
    ("possessives", "their/f sg"): ("lor", RESPELLED, [("lor", "ro", "possessives/their/m sg")], "No feminine of its own, which you said is fine. Romanian *lor* never changes either; the harvest files it under the masculine."),
    ("possessives", "their/f pl"): ("lors", RESPELLED, [("lors", "frp", "possessives/their/m pl"), ("lor", "frp rup", None)], "The masculine plural, used for both genders: no feminine of its own."),
    ("question_words", "who/word"): ("ki", RESPELLED, [("chi", "lmo eml it lld sc", None), ("qui", "an ca fr", None)],
        f"First picked as *chi*. {K}, so *who* and *whom* are one word. Walloon writes *kî*."),
    ("question_words", "whom/word"): ("ki", RESPELLED, [("qui", "an ca fr", None), ("chi", "eml it sc", None)], "First picked as *qui*. One word with *who*, by your decision on *ki* and *ke*."),
    ("question_words", "what/word"): ("ke", None, [("che", "lmo it rm", None), ("que", "pt gl ast fr", None)], f"First picked as *che*. {K}. Ladino's own spelling; in Italian *ke* is an informal one."),
    ("question_words", "which/word"): ("ke", RESPELLED, [("que", "es pt gl ast oc ca", None), ("che", "rgn it", None)],
        f"First picked as *que*. {K}. The only daughter with *ke* in this cell is Italian, where it is an informal spelling of *che*."),
    ("question_words", "the-relative-the-man-who-that/word"): ("ke", None, [], f"First picked as *que*. {K}; one relative for all uses."),
    ("question_words", "where/word"): ("on", None, [], "My suggestion, which you accepted."),
    ("question_words", "when/word"): ("quand", None, [], "My suggestion, which you accepted."),
    ("question_words", "why/word"): ("porque", None, [], "Galician has both senses, *why* and *because*. In Spanish and Portuguese *porque* is *because*, so a reader may take it so."),
    ("conjunctions", "because/word"): ("că", None, [("ca", "ast scn", None)],
        "The letter *ă* is the sound /ə/, which is outside the inventory; the draft table smooths Romanian /ə/ to *a*. That gives *ca*, which Asturian and Sicilian have for *because*, but *ca* is already *here*."),
    ("conjunctions", "that/word"): ("ke", None, [], "From your answer to question 70: one word introduces every clause."),
    ("conjunctions", "than/word"): ("ke", None, [], f"First picked as *que*. {K}."),
    ("conjunctions", "while/word"): ("dun", None, [], "One dictionary entry in one language stands behind this."),
    ("yes_no", "yes/word"): ("si", None, [("sì", "it co fur", None), ("sí", "es ast ca", None)], f"Picked as *sì*. {ACCENT} The French *si* only contradicts a *no*."),
    ("yes_no", "nobody/word"): ("nion", None, [], "One language stands behind this."),
    ("yes_no", "none-not-any/word"): ("nul", None, [], "Was *no*, which is only the answer *no* in the daughters. French *nul* is \"no, none\". It was your word for 0 until that became *zero*."),
    ("small_adverbs", "here/word"): ("ca", None, [("cá", "pt", None)], f"Picked as *cá*, so Portuguese. {ACCENT} Ladin *ca* means *to here*."),
    ("small_adverbs", "there/word"): ("la", None, [("là", "fr eml it rm", None)], f"Picked as *là*. {ACCENT}"),
    ("small_adverbs", "still-yet/word"): ("core", None, [], "One word for *still* and *again*, as in French *encore* and Italian *ancora*. Was *gia*, from Italian *già*, which is *already*."),
    ("small_adverbs", "again/word"): ("core", None, [], "The dictionary only points to French *encore*, which is both *again* and *still*."),
    ("small_adverbs", "only/word"): ("sò", RESPELLED, [("só", "pt gl", None)], "The accent tells it from *so*, *I know*; it is the grave, the one accent mark."),
    ("small_adverbs", "perhaps/word"): ("begna", RESPELLED, [("bègna", "ist", None)],
        f"{ACCENT} You kept it over *forse* \"just for fun\". The sound /ɲ/ is *gn* here but *ñ* in *teño, tiña*."),
    ("small_adverbs", "yesterday/word"): ("ier", None, [("ièr", "oc", None)], f"Picked as *ièr*, so Occitan. {ACCENT}"),
    ("small_adverbs", "tomorrow/word"): ("demàn", RESPELLED, [("deman", "oc", None)], "The accent is added: a word in *-n* is stressed on the last syllable but one, and this one is stressed on the last."),
    ("comparison", "least/word"): ("mìnim", RESPELLED, [("minim", "lld", None)], "The accent is added: a word in *-m* is stressed on the last syllable, and this one is stressed on the first."),
    ("comparison", "than/word"): ("ke", None, [], f"First picked as *che*. {K}; the same word as in the conjunctions."),
    ("comparison", "better/word"): ("mior", RESPELLED, [("miôr", "fur", None)], ACCENT),
    ("comparison", "enough/word"): ("basta", None, [], "In Portuguese, Galician and French it is a cry, *enough!*; Romanian also has it as an adverb."),
    ("infinitives_participles", "ere-verbs/inf"): ("-ere", RESPELLED, [("-ere", "it sc", "infinitives_participles/ēre-verbs/inf"), ("-re", "ca fr oc", None)],
        "Italian and Sardinian write *-ere* for both the *-ēre* and *-ere* verbs, and the harvest files it under the first. Most others have *-re*, a syllable shorter."),
    ("infinitives_participles", "ire-verbs/ger"): ("-ind", RESPELLED, [("-indo", "pt gl an mwl", None)],
        "The final *-o* dropped, to match *-and* and *-end*, which Piedmontese and Romansh have without a vowel. No daughter has *-ind* itself."),
    ("numbers", "0/word"): ("zero", None, [], "Was *nul*, which is the number in Romansh only, and is now *none*. Close variants of *zero* are in most other daughters on disk."),
    ("numbers", "1/word"): ("um", None, [], "The article is *un*, from other daughters, so *one* and *a* differ by one letter."),
    ("numbers", "5/word"): ("sinq", RESPELLED, [("cinq", "fr frp", None), ("sinch", "pms eml", None)], "Picked as *cinq*. Your respelling: the s-sound is written *s*. Piedmontese and Emilian *sinch* have the same sounds, /sink/."),
    ("numbers", "7/word"): ("set", None, [("sèt", "oc eml", None)], f"Picked as *sèt*. {ACCENT}"),
    ("numbers", "9/word"): ("nov", None, [("nóv", "eml", None)], f"Picked as *nóv*, so Emilian. {ACCENT}"),
    ("numbers", "10/word"): ("diz", RESPELLED, [("dix", "fr nrf", None), ("dîṡ", "eml", None)], "Picked as *dix*. Your respelling. The result has the sounds of Emilian *dîṡ*, /diz/."),
    ("numbers", "17/word"): ("dizet", BUILT, [("dix-sept", "fr", None), ("dissèt", "pms", None)], "*Diz* and *set* run together with one *s*. Picked as *dixet*, then *x* to *z* as in *diz*. The daughters say /s/ or /z/ here."),
    ("numbers", "18/word"): ("dizot", BUILT, [("dṡdòt", "eml", None), ("dix-huit", "fr nrf", None)], "*Diz* and *ot*. Picked as *dixòt*, then respelled with *diz*."),
    ("numbers", "19/word"): ("diznov", BUILT, [("dix-neuf", "fr nrf", None), ("dṡnôv", "eml", None)], "*Diz* and *nov*. Picked as *dixnov*, then respelled with *diz*. French says /diznœf/."),
    ("numbers", "50/word"): ("sinquante", RESPELLED, [("cinquante", "fr", None)], "Picked as *cinquante*. The s-sound is written *s*, following *sinq*."),
    ("numbers", "60/word"): ("seisante", BUILT, [("seissanta", "oc", None), ("sessante", "fur", None)], "*Seis* with the *-ante* of *quarante* and *sinquante*. Occitan has the stem, Friulian the ending."),
    ("numbers", "100/word"): ("cent", None, [], "Said /sent/. You kept the *c*: the one exception to writing the s-sound with *s*."),
    ("numbers", "1000/word"): ("mil", None, [], "From your form answer."),
    ("numbers", "million/word"): ("millòn", RESPELLED, [("millón", "es gl ast", None)], "The accent stays, as a grave: a word in *-n* stressed on the last syllable. *Ll* is unsettled (the recorded merge writes /lj/)."),
    ("numbers", "1st/word"): ("prim", None, [], "*[a]* adds the feminine, *prima*."),
    ("numbers", "4th/word"): ("quatrè", BUILT, [("quatrième", "fr nrf", None), ("quatren", "oc", None)],
        "The Catalan ordinal ending *-è* on *quatr-*. Catalan itself has *quart*. The cardinal is *quate*, without the *r*."),
    ("numbers", "5th/word"): ("sinquè", RESPELLED, [("cinquè", "ca", None)], "The s-sound is written *s*, as in *sinq*."),
    ("numbers", "6th/word"): ("seisè", BUILT, [("sisè", "ca", None)], "The Catalan ending on the cardinal *seis*: ordinals are built from cardinals (question 61)."),
    ("numbers", "8th/word"): ("otè", BUILT, [("vuitè", "ca", None), ("utèv", "eml", None)], "The Catalan ending on the cardinal *ot*."),
    ("numbers", "10th/word"): ("dizè", BUILT, [("desè", "ca", None), ("dixième", "fr", None)], "The Catalan ending on the cardinal *diz*. Picked as *dixième*, then put in the *-è* series."),
    ("numbers", "dozen/word"): ("douzia", RESPELLED, [("dúzia", "pt", None)], "*Ou* for /u/, as in *douze*, and no accent, since stress is regular."),
}

# code → (the change, in words, why)
RULE_TEXT = {
    "-mo": ("*-mos* (Aragonese *-nos*) becomes *-mo*", "The ending of your *tamo*, and of *fuimo*, where you wrote \"no -s\". It is Italian's *-mo*."),
    "-tz": ("whatever \"you all\" ends in becomes *-tz*", "You asked to \"normalize\" to one ending, and chose to keep this one. It is the daughters' own: Latin *-tis* (*cantatis*) without its *i* is Occitan and Gascon *cantatz*. Aragonese has it in some tenses. Your first *stare* notes (17 October) had it beside *-is* and *-z*."),
    "es-": ("the *es-* or *s-* of *stare* is dropped", "Your notes on *stare*: \"dropping 'es' fixes\" the length. It saves a syllable wherever the daughter has *es-*."),
    "ss": ("a double consonant becomes single", "Your words on *stare*: \"might as well remove 'ss' and 'mm'\". *Fuses* in *esse* follows."),
    "-am": ("*-amos* becomes *-am*", "As in your *tem* (Gascon) and in Occitan *siam*. One syllable less."),
    "hub-": ("*hubie-, houb-* become *hubi-, hub-*", "One past stem through every row, to go with *tub-* in *stare*."),
    "fu-": ("*fue-, fo-* become *fu-*", "One past stem through every row."),
    "ser-": ("*sar-* becomes *ser-*", "One future stem through every row, that of Spanish and Portuguese."),
    "-ie": ("*-ia* becomes *-ie*", "The conditional follows Mirandese, a syllable shorter than *-ía*."),
    "v": ("*-ib-* becomes *-iv-*", "The *v* of the *-ar* and *-er* imperfects."),
    "subj": ("the form is the subjunctive's", "The daughters use the subjunctive for these persons of the imperative."),
    "-er": ("the form is that of the *-er* verbs", "At your request *-ere* verbs take the *-er* endings. Only the infinitive differs."),
}

NAMED = ("esse", "stare", "tenere", "habere")
# (section/tam/slot) → (the pick, the closest daughter form, its lects, what changed and why)
VERB_NOTES: dict[str, tuple[str, str, str, str]] = {
    "stare/indicative.preterite/3sg": ("teit", "estèt", "gsc", "*Es-* dropped, and *i* added to keep \"he stood\" apart from *tetz*. No daughter has the *i*."),
    "stare/subjunctive.imperfect/3pl": ("tesen", "estèsson", "gsc", "The row's stem *tes-* with *-en*, the ending of Aragonese *estasen*."),
    "stare/conditional/1sg": ("tarbei", "estarba", "an", "Aragonese stem *-arb-* with the *-ei* of Italian *starei*: two daughters in one word, as your note (it/an) says."),
    "stare/conditional/1pl": ("tarbemo", "estárbanos", "an", "Aragonese stem with the *-emo* of Italian *staremmo*, one *m*."),
    "tenere/indicative.future/1sg": ("tendrò", "tendré", "es an ast lad", "The row's stem with the *-ò* of Italian *terrò*, as in every future."),
    "tenere/conditional/1sg": ("tendrei", "terrei", "it", "Italian *-ei* on the row's stem *tendr-*."),
    "habere/indicative.future/1sg": ("habrò", "habré", "es an ast", "The row's stem with the *-ò* of Italian *avrò*, as in every future."),
    "habere/conditional/1sg": ("habrei", "avrei", "it", "Italian *-ei* on the row's stem *habr-*."),
    "habere/subjunctive.present/3sg": ("aij", "ait", "fr nrf", "Your pick, marked (fr/gallo). Neither has it: French has *ait*, Gallo *eje*. Occitan *aja* has the *j*."),
    "habere/subjunctive.present/1pl": ("ajamo", "ajam", "oc gsc", "*-o* added, since *ajam* is already \"they\" in this row."),
    "habere/subjunctive.present/3pl": ("ajam", "hajam", "pt", "The silent *h* dropped. In Occitan and Gascon *ajam* is \"we\" and *ajan* is \"they\"."),
    "a/conditional/1sg": ("-arei", "-erei", "it", "Italian *canterei* with *a* for *e*, so the whole row keeps the *a* of *-ar*."),
}


def plain(text: str) -> str:
    """Lowercase without stress accents; ñ, ă, ț and the like are other letters and stay."""
    drop = {"\u0300", "\u0301", "\u0302", "\u0308"}
    return unicodedata.normalize("NFC", "".join(c for c in unicodedata.normalize("NFD", text.lower()) if c not in drop))


def bare_pick(text: str) -> str:
    return re.sub(r"\s*[(\[].*$", "", text).strip()


def names(lects, limit: int = 4) -> str:
    """Spanish, Galician, Ladino and 14 more."""
    got = [LECT_NAMES[l] for l in SOURCE_LANGS if l in set(lects)]
    if len(got) > limit + 1:
        return f"{', '.join(got[:limit])} and {len(got) - limit} more"
    return " and ".join(filter(None, (", ".join(got[:-1]), got[-1])))


# ---- the word tables ---------------------------------------------------------

def harvest() -> dict:
    cells: dict = collections.defaultdict(lambda: collections.defaultdict(list))
    for lect, rows in json.loads(tables.HARVEST.read_text(encoding="utf-8")).items():
        for page, key, form, *_ in rows:
            if "{" not in form and lect not in cells[f"{page}/{key}"][form]:
                cells[f"{page}/{key}"][form].append(lect)
    return cells


def word_rows(page: str, cells: dict):
    """(label, pick as written, fit, daughters, remark) for each filled slot of a page."""
    data = tables.PAGES[page]
    picks = vec.read_picks(tables.OUT / f"{page}.html")["picks"]
    seeds = tables.SEEDS.get(page, {})
    for label, cols in data["rows"]:
        for col in cols:
            key = f"{tables.slug(label)}/{col}"
            full = f"{page}/{key}"
            text = (picks[full]["text"] if full in picks else seeds.get(key, "")).strip()
            pick = bare_pick(text)
            if not pick:
                continue
            here = cells.get(full, {})
            exact = list(dict.fromkeys(l for f, ls in here.items() if f.lower() == pick.lower() for l in ls))
            note = NOTES.get((page, key))
            if note and note[0] != pick:
                note = None                              # written for an older pick
            cited = []
            for form, lects, other in note[2] if note else ():
                where = cells.get(other or full, {})
                absent = [l for l in lects.split() if l not in where.get(form, ())]
                if absent:
                    BAD.append(f"{full}: the harvest has no {form} in {', '.join(absent)}, only in {' '.join(where.get(form, ())) or 'none'}")
                    continue
                cited.append(f"*{form}* ({names(where[form])})")
            fit = (note and note[1]) or (SAME if exact else None)
            own = f"*{pick}* ({names(exact)})" if exact and fit == SAME else ""
            head = label if len(cols) == 1 else f"{label}, {data['heads'][col].split(' (')[0]}"
            yield full, head, text, fit, "; ".join(filter(None, (own, *cited))), note[3] if note else ""


# ---- verbs -------------------------------------------------------------------

def rules(section: str, tam: str, slot: str) -> dict:
    """The changes that may apply in this slot: code → function on a plain form."""
    def sub(pattern, new):
        return lambda f: re.sub(pattern, new, f)
    out = {}
    if section == "stare":
        out["es-"] = sub(r"^e?s(?=t)", "")
    if section == "esse":
        out["fu-"] = sub(r"^(fue|fo)", "fu")
        out["ser-"] = sub(r"^sar", "ser")
    if section == "habere":
        out["hub-"] = lambda f: re.sub(r"^hubie", "hubi", re.sub(r"^houb", "hub", f))
    if section in NAMED:
        out["ss"] = lambda f: f.replace("ss", "s").replace("mm", "m")
    else:
        out["ss"] = lambda f: f.replace("ss", "s")
    if section == "i" and tam.endswith("imperfect"):
        out["v"] = sub(r"^ib", "iv")
    if tam == "conditional":
        out["-ie"] = sub(r"ia(?=$|[^a]*$)", "ie")
    if slot == "1pl":
        if tam in ("subjunctive.present", "imperative"):
            out["-am"] = sub(r"amos$", "am")
        out["-mo"] = sub(r"(mos|nos)$", "mo")
    if slot == "2pl":
        out["-tz"] = lambda f: re.sub(r"(?<=r)des$", "etz", f) if re.search(r"rdes$", f) else re.sub(r"(des|ds|de|is|te|ti|ți|s|z)$", "tz", f)
    return out


def derive(pick: str, cells: dict, allowed: dict, wish: list[str] = ()):
    """(codes, daughter form, lects) by the fewest rules, then the lect your note names, then the most
    lects; None if no daughter form gives the pick."""
    def rank(hit):
        return bool(set(wish) & set(hit[2])), len(hit[2])
    goal = plain(pick.lstrip("-"))
    for n in range(4):
        hits = []
        for codes in itertools.combinations(allowed, n):
            for form, lects in cells.items():
                was = plain(form.lstrip("-"))
                steps = []
                for code in codes:
                    steps.append(allowed[code](was))
                    if steps[-1] == was:
                        break                            # a rule that changes nothing explains nothing
                    was = steps[-1]
                else:
                    if was == goal:
                        hits.append((codes, form, lects))
        if hits:
            if n == 0:                                   # the same form under several accents
                best = max(hits, key=rank)
                return (), best[1], [l for h in hits for l in h[2]]
            return max(hits, key=rank)
    return None


def lects_of(backers) -> list[str]:
    return list(dict.fromkeys(b[0] if isinstance(b, tuple) else b for b in backers))


def verb_slots():
    """(section, tam, slot, pick as written, (codes, form, lects) | None) for every form picked."""
    named, _ = vec.load_named()
    regular, _ = vec.load_regular()
    held = forms.slots()

    def cell(section, tam, slot):
        tree = named if section in named else regular
        return {f: lects_of(b) for f, b in ((tree.get(section) or {}).get(tam) or {}).get(slot, {}).items()}

    for section in (*NAMED, "a", "e", "re", "i"):
        for tam in vec.TAMS:
            for slot in vec.PERSON_SLOTS:
                text = held.get(f"{section}/{tam}/{slot}", {}).get("text", "").strip()
                pick = bare_pick(text)
                if not pick or pick == "n/a":
                    continue
                allowed = rules(section, tam, slot)
                tries = [((), section, tam)]
                if tam == "imperative":
                    tries.append((("subj",), section, "subjunctive.present"))
                if section == "re":                      # its own ending if it is there whole, else the -er verbs'
                    tries += [((*extra, "-er"), "e", t) for extra, _s, t in list(tries)]
                    tries.insert(0, ((), section, None))
                wish = [l for l in re.findall(r"[a-z]+", text[len(pick):]) if l in LECT_NAMES]
                found = None
                for at, (extra, s, t) in enumerate(tries):
                    if section == "re" and s == "re" and at:
                        continue
                    got = derive(pick, cell(s, t or tam, slot), {} if t is None else allowed, wish)
                    if got:
                        found = (*extra, *got[0]), got[1], got[2]
                        break
                yield section, tam, slot, text, found


# ---- the page ----------------------------------------------------------------

TITLES = {"esse": "esse, to be", "stare": "stare, to stand, to be", "tenere": "tenere, to have, to hold", "habere": "havere, to have",
          "a": "Verbs in -ar", "e": "Verbs in -er", "re": "Verbs in -ere", "i": "Verbs in -ir"}

# (the picks a point depends on, the point): shown only while every pick is still the one named
CHECKS = (
    ({"esse/indicative.present/1pl": "sommes"},
     "*Esse*, \"we are\": the page has French *sommes*; `decisions.md` records *somo*. *Sommes* is the only \"we\" form picked with a double *m* and an *-s*."),
    ({"tenere/indicative.present/2sg": "tens"},
     "*Tenere*, \"you have\": the page has *tens* (Portuguese, Catalan); `decisions.md` and the page's own note say *tiens*, chosen to go with *tien*."),
    ({"habere/subjunctive.present/3pl": "ajam", "habere/imperative/1pl": "hajam"},
     "*Havere* is written with and without its silent *h*: *ajam, ajamo, ajatz* in the subjunctive, *haja, hajam, hajan* in the imperative. So *ajam* \"they\" and *hajam* \"let us\" sound the same."),
    ({"conjunctions/because/word": "că"},
     "*Că* (because) keeps a letter and a sound outside the inventory. Smoothed, it is *ca*, already *here*."),
    ({"small_adverbs/perhaps/word": "begna", "tenere/indicative.present/1sg": "teño"},
     "The sound /ɲ/ has two spellings: *gn* in *begna*, *ñ* in *teño, teña, tiña*. The merge recorded on 5 October would write neither, but /nj/."),
    ({"question_words/what/word": "ke", "question_words/why/word": "porque"},
     "The sound /k/ is *k* in *ke, ki, kest, kel* and *qu* or *c* elsewhere: *porque, quand, quasi, quoique, sinq*. `decisions.md` leaves this to the spelling rules."),
    ({"articles/a-some/f sg": "une", "articles/the/f sg": "a", "demonstratives/this-these/f sg": "kesta"},
     "The feminine is *-e* in *une, unes* and *-a, -as* everywhere else (*a, as, kesta, kestas, mia, mias*). Eight daughters have *una*, three have *une*."),
    ({"yes_no/none-not-any/word": "no"},
     "*No* for *none, not any*: no dictionary on disk gives *no* that meaning in any daughter."),
)


def few(lects, limit: int = 4) -> str:
    got = [l for l in SOURCE_LANGS if l in set(lects)]
    return " ".join(got[:limit]) + (f" +{len(got) - limit}" if len(got) > limit else "")


def check_verb_notes() -> None:
    """Every daughter form VERB_NOTES cites must be in the harvest."""
    named, _ = vec.load_named()
    regular, _ = vec.load_regular()
    for key, (_p, form, lects, _w) in VERB_NOTES.items():
        section, tam, slot = key.split("/")
        tree = named if section in named else regular
        have = {f.lstrip("-"): lects_of(b) for f, b in tree[section][tam][slot].items()}.get(form.lstrip("-"), [])
        if set(lects.split()) - set(have):
            BAD.append(f"{key}: the harvest has {form} in {' '.join(have) or 'none'}, not {lects}")


def verb_section(section: str, rows: list) -> str:
    table, notes = {}, []
    for _s, tam, slot, text, found in rows:
        pick = bare_pick(text)
        shown = f"*{pick}*" if re.search(r"\(\s*\?", text) else f"**{pick}**"
        note = VERB_NOTES.get(f"{section}/{tam}/{slot}")
        if found:
            codes, form, lects = found
            if codes:
                shown += f"<br>← {form.lstrip('-') if section in NAMED else '-' + form.lstrip('-')} <small>{few(lects)}</small><br><small>{', '.join(codes)}</small>"
            else:
                shown += f"<br><small>{few(lects)}</small>"
        elif note and note[0] == pick:
            notes.append(f"{len(notes) + 1}. *{pick}* ({forms.LABEL[tam]}, {dict(zip(vec.PERSON_SLOTS, forms.PERSONS))[slot]}), closest *{note[1]}* ({names(note[2].split())}). {note[3]}")
            shown += f"<br>← {note[1]} <small>{few(note[2].split())}</small><br><small>note {len(notes)}</small>"
        else:
            shown += "<br>no reason written yet"
        table[(tam, slot)] = shown
    lines = [f"### {TITLES[section]}", "", "| | " + " | ".join(forms.PERSONS) + " |", "|---" * 7 + "|"]
    for tam in vec.TAMS:
        cells = [table.get((tam, slot), "") for slot in vec.PERSON_SLOTS]
        if any(cells):
            lines.append(f"| {forms.LABEL[tam]} | " + " | ".join(cells) + " |")
    return "\n".join(lines + ["", *notes, ""])


def page_text(words: dict, verbs: list) -> str:
    rows = [r for page in words.values() for r in page]
    fit = collections.Counter(r[3] for r in rows)
    held = {full: bare_pick(text) for full, _h, text, *_ in rows}
    held.update({f"{s}/{t}/{p}": bare_pick(text) for s, t, p, text, _f in verbs})
    noted = {k for k, n in VERB_NOTES.items() if held.get(k) == n[0]}
    whole = sum(1 for *_, f in verbs if f and not f[0])
    ruled = sum(1 for *_, f in verbs if f and f[0])
    byhand = sum(1 for s, t, p, _x, f in verbs if not f and f"{s}/{t}/{p}" in noted)
    unexplained = fit[None] + len(verbs) - whole - ruled - byhand
    built = [f"*{bare_pick(r[2])}*" for r in rows if r[3] == BUILT]
    out = [
        "<!-- GENERATED by scripts/build_word_origins.py from the picker pages; the reasons are written in that script. -->",
        "# Where each word comes from", "",
        "Every pick on the [picker pages](tables/index.html), with the daughter word it comes from. Where no daughter has it "
        "as written, the closest one is named, with what was changed and why.", "",
        f"- **Words: {len(rows)} picks.** {fit[SAME]} are a daughter's word as written, {fit[RESPELLED]} are one daughter's word "
        f"respelled, {fit[BUILT]} are built from parts.",
        f"- **Verb forms and endings: {len(verbs)}.** {whole} are in a daughter whole, {ruled} are a daughter's form changed by "
        f"[a rule](#rules), {byhand} are blends or one-off changes, each with a note.",
    ]
    if unexplained:
        out.append(f"- **{unexplained} have no reason written yet**, because the pick changed or is new.")
    out += ["", "## To check {#check}", "", "Found while tracing the picks. Nothing was changed."
            , "",
            f"- The grammar says [nothing is invented](grammar/index.html#attested): a word is a source's word, whole. These {len(built)} are not: "
            f"{', '.join(built)}. Nor are the verb forms with a rule or a note. Either the clause gets an exception for the closed sets, or they change."]
    out += [f"- {text}" for need, text in CHECKS if all(held.get(k) == v for k, v in need.items())]
    out += ["", "## How to read it {#read}", "",
            "- **Same**: a daughter writes it so, for this meaning. If several do, all are its source: the pages do not record which one you had in mind, except where a note says *picked as*.",
            "- **Respelled**: one daughter's word with its letters or accent changed, or moved from the next cell (a masculine used as a feminine).",
            "- **Built**: no daughter has it. It joins parts that daughters do have.",
            "- *(?)* and, in the verbs, italics mark a tentative pick.",
            "- A daughter is named only if the dictionaries and verb tables on disk have the word in that cell. One that is not named may still have it.",
            "", "Why one daughter's word was chosen over another's is mostly not written down yet. Where you said why, it is here.", "",
            "## Words", ""]
    for page, got in words.items():
        if not got:
            continue
        out += [f"### {tables.PAGES[page]['title']} {{#{page}}}", "", "| Meaning | Pick | Fit | Daughter word | What changed, and why |", "|---|---|---|---|---|"]
        for _f, head, text, f, daughters, why in got:
            pick, rest = bare_pick(text), text[len(bare_pick(text)):].strip()
            out.append(f"| {head} | **{pick}**{' ' + rest if rest else ''} | {f or '?'} | {daughters} | {why or ('' if f else 'No reason written yet.')} |")
        out.append("")
    empty = [f"[{tables.PAGES[p]['title'].split(':')[0].lower()}](tables/{p}.html)" for p, got in words.items() if not got]
    if empty:
        out += [f"Nothing is picked yet in: {', '.join(empty)}.", ""]
    used = collections.Counter(c for *_, f in verbs if f for c in f[0])
    out += ["## Verbs", "", "Under each form is the daughter that has it, accents aside, or *←* and the closest form, with the rules that turn it into the pick. "
            "Each derivation was checked letter for letter by the script.", "",
            "### The rules {#rules}", "", "| Rule | Change | Why | Forms |", "|---|---|---|---|"]
    out += [f"| {code} | {change} | {why} | {used[code]} |" for code, (change, why) in RULE_TEXT.items() if used[code]]
    out.append("")
    for section in (*NAMED, "a", "e", "re", "i"):
        got = [v for v in verbs if v[0] == section]
        if got:
            out.append(verb_section(section, got))
    out += ["## Language codes {#codes}", "", ", ".join(f"{l} {LECT_NAMES[l]}" for l in SOURCE_LANGS) + ".", ""]
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--open", action="store_true", help="list the picks with no reason written yet, and write nothing")
    args = parser.parse_args()
    cells = harvest()
    words = {page: list(word_rows(page, cells)) for page in tables.PAGES}
    check_verb_notes()
    if BAD:
        raise SystemExit("\n".join(BAD))
    verbs = list(verb_slots())
    if args.open:
        for rows in words.values():
            for full, _h, text, fit, _d, why in rows:
                if not fit:
                    print(f"{full}: {text}")
        for section, tam, slot, text, found in verbs:
            if not found and VERB_NOTES.get(f"{section}/{tam}/{slot}", ("",))[0] != bare_pick(text):
                print(f"{section}/{tam}/{slot}: {text}")
        return
    OUT.write_text(page_text(words, verbs), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {sum(map(len, words.values()))} words, {len(verbs)} verb forms")


if __name__ == "__main__":
    main()
