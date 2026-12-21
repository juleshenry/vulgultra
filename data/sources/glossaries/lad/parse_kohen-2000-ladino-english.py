#!/usr/bin/env python3
"""Elli Kohen and Dahlia Kohen-Gordon, Ladino-English, English-Ladino: Concise Encyclopedic
Dictionary (Judeo-Spanish), New York, Hippocrene Books, 2000 -> kohen-2000-ladino-english.tsv.

Source: raw/archive-org/kohen-2000-ladino-english_djvu.txt, archive.org's OCR of the item
ladino-english-english-ladino-concise-encyclopedic-dictionary-judeo-spanish-pdfdrive. Only the
Ladino-English half is read (from "LADINO-ENGLISH DICTIONARY" to "ENGLISH-LADINO
DICTIONARY"). Entries are separated by blank lines; the headword and the English run on
with nothing between them:

    abafar suffocate; extinguish (v, Port)
    a caso in case
    abarabar to become too familiar with a subordinate; bring oneself
    down to the level of an inferior (T beraber together)

Headword: the first word, and as many more as are not English, until a word of the English
word list (/usr/share/dict/words, or an inflection of one of its words) that is not also a Ladino function word (a, de, la, el,
en, no, ...); an entry where no English is found within six words is not read, nor one with
a capital inside a headword of several words. "¢" (the OCR's ç) is written ç. Gloss: each
";"-separated sense, with the origin and part-of-speech brackets ("(v, Port)", "(T)",
"(from T baca chimney)") taken out; a sense with a Ladino example in it ("(el) abashan
(he) descends", "(avlar com un) papagayo to speak nonstop", one with the headword in it, or
one that starts with a Ladino word such as "el fablan a ella") is not read; gloss_lang en. Part of speech: "(v)" verb, "(n)" noun,
"(adj)" adj, "(adv)" adv, when the entry has one.

    python3 parse_kohen-2000-ladino-english.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "raw" / "archive-org" / "kohen-2000-ladino-english_djvu.txt"
ENGLISH = {w.strip().lower() for w in Path("/usr/share/dict/words").read_text().split("\n") if w.strip()}
ENGLISH |= {"to", "someone", "someone's", "one's", "oneself", "be", "make", "get", "give", "kind", "person"}
LADINO = {"a", "al", "de", "del", "el", "en", "es", "i", "la", "las", "le", "les", "lo", "los", "me", "mi", "mos",
          "no", "o", "por", "para", "se", "si", "su", "sus", "te", "tu", "un", "una", "uno", "vos", "ya", "ke",
          "kon", "con", "sin", "mas", "muy", "ni", "ande", "kada", "este", "esta", "eso", "esto", "ama", "ma",
          "nada", "kual", "dar", "ser", "estar", "tener", "azer", "mal", "bien", "kaza", "pan", "son", "va",
          "ay", "dos", "tres", "mil", "kuando", "komo", "como", "aki", "ayi", "deve", "kere", "sea", "seya"}
POS = {"v": "verb", "n": "noun", "adj": "adj", "adv": "adv", "pron": "pron", "prep": "prep", "conj": "conj",
       "interj": "intj"}
ORIGIN = re.compile(r"\s*\((?:(?:v|n|adj|adv|pron|prep|conj|interj|T|H|A|Ar|Gr|Fr|It|Port|Heb|Sp|Lat|Pers|"
                    r"Eng|Arm|Bulg|Rom|from|I|F|Ital|Fer|Ferrara|lit|from T|var)\b[^)]*)\)")
EXAMPLE = re.compile(r"\((?:el|eya|yo|tu|mos|eyos|eyas|vos|el/eya|ustedes)\)")


def english(word: str) -> bool:
    """In the word list, or an inflection of a word in it (devastated, snakes, having, honored)."""
    if word in ENGLISH:
        return True
    stems = []
    for ending, adds in (("s", ("",)), ("es", ("",)), ("ies", ("y",)), ("ed", ("", "e")), ("ied", ("y",)),
                         ("ing", ("", "e")), ("ly", ("",)), ("ily", ("y",)), ("er", ("", "e")), ("est", ("", "e"))):
        if word.endswith(ending) and len(word) > len(ending) + 2:
            base = word[:-len(ending)]
            stems += [base + add for add in adds]
            if ending in ("ed", "ing", "er", "est") and len(base) > 2 and base[-1] == base[-2]:
                stems.append(base[:-1])
    return any(stem in ENGLISH for stem in stems)


def gloss_start(words: list[str]) -> int:
    for i, word in enumerate(words[1:7], 1):
        bare = word.strip("()[],.;:’'\"").lower()
        nxt = words[i + 1].strip("()[],.;:’'\"").lower() if i + 1 < len(words) else ""
        if word.startswith("("):
            return i
        if bare == "a" and english(nxt) and nxt not in LADINO:
            return i
        if bare and english(bare) and bare not in LADINO:
            return i
    return 0


def main() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    end = text.rindex("ENGLISH-LADINO DICTIONARY")
    text = text[text.rindex("LADINO-ENGLISH DICTIONARY", 0, end):end]
    text = unicodedata.normalize("NFC", text.replace("¢", "ç"))
    rows, seen = [], set()
    for block in re.split(r"\n\s*\n", text):
        lines = [line.strip() for line in block.split("\n")
                 if line.strip() and not re.fullmatch(r"\d+|[A-Z]|Ladino-English/?\s*\|?|LADINO-ENGLISH.*", line.strip())]
        if not lines:
            continue
        entry = " ".join(lines)
        entry = re.sub(r"(\w)- (\w)", r"\1\2", entry)
        words = entry.split()
        cut = gloss_start(words)
        if not cut:
            continue
        head_words = words[:cut]
        if len(head_words) > 1 and any(re.search(r"[A-Z]", w) for w in head_words):
            continue
        head = " ".join(head_words)
        if len(head_words) == 1 and head[:1].isupper() and head[1:].islower():
            head = head.lower()
        if not re.fullmatch(r"[a-zñçáéíóúü’' ()\-]+", head) or head.startswith("-"):
            continue
        head = re.sub(r"\s*\(se\)$", "", head)
        body = " ".join(words[cut:])
        tags = re.findall(r"\((v|n|adj|adv|pron|prep|conj|interj)\b", body)
        pos = POS[tags[0]] if tags and len(set(tags)) == 1 else ""
        for sense in body.split(";"):
            if EXAMPLE.search(sense) or re.search(r"(?<!\w)" + re.escape(head) + r"(?!\w)", sense, re.I):
                continue
            first = re.findall(r"[^\W\d_]+", sense.lower())[:2]
            if len(first) == 2 and first[0] in LADINO and not english(first[1]):
                continue
            sense = ORIGIN.sub("", sense)
            sense = re.sub(r"\s+", " ", sense).strip(" .,:-")
            if sense and (head, sense) not in seen:
                seen.add((head, sense))
                rows.append((head, sense, "en", pos))
    with (HERE / "kohen-2000-ladino-english.tsv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            stream.write("\t".join(row) + "\n")
    print(len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
