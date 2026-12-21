#!/usr/bin/env python3
"""Sound Comparisons, Romance study (Heggarty et al., soundcomparisons.com) → one table per lect.

Reads `raw/scrape-soundcomparisons/romance.json`, the JSON the site itself loads
(https://soundcomparisons.com/query/data?study=Romance, fetched 20 December 2026):
126 varieties, 128 elicited words, each word with an English gloss and its Latin
etymon (`FullRfcProtoLg01`, cited in the accusative: *annum*, *pedem*). Each
variety's form is a narrow IPA transcription (`Phonetic`); for some varieties the
site also gives the spelling (`SpellingAltv1`). A form the site holds several of
comes as parallel lists (alternative pronunciations, alternative words).

Writes, per lect, into `../{lect}/`:
- `soundcomparisons-2026.tsv`: the forms with a spelling, headword = the spelling.
- `soundcomparisons-2026.ipa.tsv`: every form, headword = the IPA transcription as
  the site gives it (stress marks, length, diacritics kept). These are phonetic
  records, not spellings.
Columns `headword gloss gloss_lang pos latin_etymon`. The gloss is the site's
English gloss (the longer one where it has one: "his (fem. sg.)"), or, where the
site says the word has another meaning in that variety, that meaning. The Latin
etymon is left empty where the site marks the form as not cognate with the
family's main word or as a loan. A second word the site notes for the meaning
(`OtherLexemeInLanguageForMeaning`, IPA) is a row of the .ipa table too, with no
etymon. Which varieties go to which lect is `LECT` below; the varieties of no
daughter lect (Latin, Chabacano, Lorrain Welche, central and southern Italian,
Gallo-Italic of Basilicata and Sicily) are left out.

    python3 data/sources/glossaries/cross-lect/parse_soundcomparisons.py
"""

from __future__ import annotations

import csv
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-soundcomparisons" / "romance.json"
OUT = HERE.parent
NAME = "soundcomparisons-2026"

# Site ShortName → lect. Trentino (Albiano) and Trieste are Venetian in Glottolog; the site's
# "lmo" on Belluno is a slip for Bellunese Venetian. Gallurese (Luogo Santo) and Sassarese (Sorso)
# are Corsican in Glottolog. Galician-Asturian (Eonavian) is Galician in the site and in Glottolog.
LECT = {
    "Port.: Portugal N. acc.": "pt", "Port.: Std Lisbon acc.": "pt", "Port.: Mozambique acc.": "pt",
    "Port.: Brazil: Natal": "pt", "Port.: Brazil: Pará": "pt", "Port.: Brazil: Goiânia": "pt",
    "Port.: Brazil: Brasilia": "pt",
    "Galician: Foz": "gl", "Galician-Asturian": "gl",
    "Asturian: Normative": "ast", "Mirandese": "mwl",
    "Spanish Std: Burgos": "es", "Spanish: Stgo del Estero": "es", "Spanish: Buenos Aires": "es",
    "Ladino: Haketia": "lad", "Ladino: Sofia  [spkr 1]": "lad", "Ladino: Sofia  [spkr 2]": "lad",
    "Ladino: Monastir": "lad", "Ladino: Thessaloniki": "lad", "Ladino: Izmir": "lad",
    "Ladino: Rhodes  [spkr 1]": "lad", "Ladino: Rhodes  [spkr 2]": "lad",
    "Catalan Trans: Morella": "ca", "Catalan NW: Vall de Boí": "ca", "Catalan NW: Andorra": "ca",
    "Catalan Ctl: Valls": "ca", "Catalan Ctl: Granollers": "ca", "Catalan N: Perpignan": "ca",
    "Catalan Std: Palma acc.": "ca", "Catalan Isl: Palma": "ca",
    "Gallo: Janzé": "gallo",
    "Norman: St-Vaast": "nrf", "Norman: Les Pieux": "nrf", "Norman: Sénoville": "nrf",
    "Norman: Orglandes": "nrf", "Norman: Carteret": "nrf",
    "Picard: Montreuil": "pcd", "Walloon: Clavier": "wa",
    "French Std: Paris Acc.": "fr", "French Std: Perpignan Acc.": "fr", "French: Quebec: Abitibi": "fr",
    "Gascon: Béarn": "gsc", "Gascon: Val d’Aran": "gsc",
    "Languedoc: Montpellier": "oc", "Limousin: Hautefort": "oc", "Auvergne: Neschers": "oc",
    "Provençal Alpine: Valdese": "oc", "Provençal: Lagnes": "oc",
    "FrPrv: Valaisan": "frp", "FrPrv: Savoy: Chablaisien": "frp", "FrPrv: Aosta: Roisan": "frp",
    "FrPrv: Aosta: Ayas": "frp",
    "‘Rumansh Grischun’": "rm", "Romansh: Tuatschin": "rm", "Romansh: Sursilvan": "rm",
    "Romansh: Surmiran": "rm", "Romansh: Vallader": "rm",
    "Ladin: Dolomites": "lld",
    "Piedmont: Pianezza": "pms",
    "Lombardy: Barlassina": "lmo", "Lombardy: Bregaglia": "lmo", "Lombardy: Gardone": "lmo",
    "Lombardy: Lumezzane": "lmo",
    "Trentino: Albiano": "vec", "Veneto: Belluno": "vec", "Venice (city)": "vec", "Trieste (city)": "vec",
    "Liguria: Cicagna": "lij", "Bologna (city)": "eml",
    "Italian Std: Romagna acc.": "it", "Italian Std: Tuscany acc.": "it", "Italian Std: Naples acc.": "it",
    "Florence (city)": "it",
    "Sicily: Palermo": "scn", "Sicily W.: Sciacca": "scn", "Sicily C.: Mussomeli": "scn",
    "Sicily E.: Catania": "scn",
    "Corsica: Bastia": "co", "Corsica: Corte": "co", "Corsica: Bastelica": "co", "Corsica: Conca": "co",
    "North Sard.: Luogo Santo": "co", "North Sard.: Sorso": "co",
    "Sardinian N.: Monti": "sc", "Sardinian C.: Ghilarza": "sc", "Sardinian NW.: Nuoro": "sc",
    "Sardinian CR: Selargius": "sc", "Sardinian CS: Gonnesa": "sc",
    "Romanian: N.: Maramureș": "ro", "Romanian: N.: Moldovenesc": "ro", "Romanian: Itm: Hunedoara": "ro",
    "Istro-Romanian:  Žejane": "ruo",
}

NUM = {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "twenty", "hundred",
       "thousand"}
DET = {"my", "your", "his", "all"}
ADJ = {"raw", "green", "straight", "fast", "broad", "young", "sad", "strong", "alive", "good", "full", "hot",
       "cold", "sweet", "new", "dead", "few"}
VERB = {"rains", "it is", "come!", "you (pl.) carry", "let's go in", "to taste", "he sleeps", "he believes",
        "we hope", "to see", "listen!", "I do", "done", "serve!", "to sell", "it lasts", "he holds", "he says",
        "said", "we sing"}
OTHER = {"not": "adv", "when?": "adv", "which?": "pron", "in": "prep", "-ly": "suffix"}


def pos_of(gloss: str) -> str:
    if gloss in NUM:
        return "num"
    if gloss in DET:
        return "det"
    if gloss in ADJ:
        return "adj"
    if gloss in VERB:
        return "verb"
    return OTHER.get(gloss, "noun")


def clean(text) -> str:
    return unicodedata.normalize("NFC", " ".join(str(text or "").split()))


def variants(text: str) -> list[str]:
    """The words a cell spells. `[…]` holds the context said with the word (an article: `[ɛl]ˈpiːɛ̝`) and
    is dropped; `a, b` and `a / b` are two words; a letter group in brackets is optional (`color(e)`,
    `(so)portad`: both forms); any other bracket is a note (`(*)`, `(Bal. -am)`, `(f. quéle?)`) and is
    dropped, as are `*`, `?`, `!`, `¿`, `¡` and placeholders without a letter (`--`)."""
    text = re.sub(r"\[[^\]]*\]", "", text)
    found = []
    for part in re.split(r"\s*[,/]\s*", text):
        part = re.sub(r"\((?![^)]*\w)[^)]*\)|\((?=[^)]*[\s.*!?-])[^)]*\)", "", part)
        part = re.sub(r"[*?!¿¡]", "", part).strip()
        optional = re.search(r"\(([^\s().*!?-]+)\)", part)
        forms = ([part[:optional.start()] + part[optional.end():], part[:optional.start()] + optional.group(1)
                  + part[optional.end():]] if optional else [part])
        for form in forms:
            form = " ".join(form.split())
            if any(unicodedata.category(char).startswith("L") for char in form) and form not in found:
                found.append(form)
    return found


def explode(record: dict):
    """A record whose fields are parallel lists holds several forms: one dict per form."""
    lists = [len(value) for key, value in record.items() if isinstance(value, list) and key != "soundPaths"]
    for i in range(max(lists, default=1)):
        yield {key: value[i] if isinstance(value, list) and key != "soundPaths" else value
               for key, value in record.items()}


def main() -> None:
    data = json.loads(RAW.read_text(encoding="utf-8"))
    names = {language["LanguageIx"]: language["ShortName"] for language in data["languages"]}
    words = {(w["IxElicitation"], w["IxMorphologicalInstance"]): w for w in data["words"]}
    spelled: dict[str, list] = defaultdict(list)
    phonetic: dict[str, list] = defaultdict(list)
    varieties: dict[str, set] = defaultdict(set)
    for record in data["transcriptions"].values():
        if record.get("isDummy"):
            continue
        lect = LECT.get(names[record["LanguageIx"]])
        if not lect:
            continue
        word = words[(record["IxElicitation"], record["IxMorphologicalInstance"])]
        concept = clean(word["FullRfcModernLg01"])
        for form in explode(record):
            gloss = clean(word["LongerRfcModernLg01"]) or concept
            if form.get("DifferentMeaningToUsualForCognate") == "1" and clean(form.get("ActualMeaningInThisLanguage")):
                gloss = clean(form["ActualMeaningInThisLanguage"])
            cognate = form.get("NotCognateWithMainWordInThisFamily") != "1" and form.get("RootIsLoanWordFromKnownDonor") != "1"
            etymon = clean(word["FullRfcProtoLg01"]) if cognate else ""
            pos = pos_of(concept)
            ipa, spelling = clean(form.get("Phonetic")), clean(form.get("SpellingAltv1"))
            for head in variants(ipa):
                phonetic[lect].append((head, gloss, "en", pos, etymon))
                varieties[lect].add(names[record["LanguageIx"]])
            for head in variants(spelling):
                spelled[lect].append((head, gloss, "en", pos, etymon))
            other = clean(form.get("OtherLexemeInLanguageForMeaning"))
            if other and other != ipa:
                for head in variants(other):
                    phonetic[lect].append((head, concept, "en", pos, ""))
    for tables, suffix in ((spelled, ".tsv"), (phonetic, ".ipa.tsv")):
        for lect, rows in sorted(tables.items()):
            seen, out = set(), []
            for row in rows:
                if "\t" in "".join(row) or row in seen:
                    continue
                seen.add(row)
                out.append(row)
            out.sort(key=lambda row: (row[1].lower(), row[0]))
            folder = OUT / lect
            folder.mkdir(exist_ok=True)
            with (folder / f"{NAME}{suffix}").open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
                writer.writerow(["headword", "gloss", "gloss_lang", "pos", "latin_etymon"])
                writer.writerows(out)
            print(f"{lect}/{NAME}{suffix}", len(out), "rows,", len({row[0] for row in out}), "headwords")
    for lect in sorted(varieties):
        print(lect, "; ".join(sorted(varieties[lect])))


if __name__ == "__main__":
    main()
