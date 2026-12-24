#!/usr/bin/env python3
"""Pallioppi 1895, *Dizionari dels idioms romauntschs d'Engiadin' ota e bassa*
raw/dizionaridelsid00pallgoog_voted.txt + readings/pallioppi-1895-headwords.tsv  ->  pallioppi-1895-dizionari.tsv

Zaccaria and Emil Pallioppi, Dizionari dels idioms romauntschs d'Engiadin' ota e bassa, della Val
Müstair, da Bravuogn e Filisur, con particulara consideraziun del idiom d'Engiadin' ota, Samedan,
Fritz Tanner, 1895 (Romansh-German). archive.org `dizionaridelsid00pallgoog` (Google scan).
Variety: Engadine Romansh, chiefly Upper Engadine (Puter), in the spelling of 1895. An entry:

    contramina f. Gegenmine; fig. Gegenlist.
    contrafer oder cuntrafer v. entgegen handeln, zuwider handeln; nachmachen, ...; mlt. contrafacere ...
    contrahent s. contraent.                               (a cross-reference: left out)

the headword in bold lower case (the feminine ending after a hyphen: "obligatori-a",
"melmiaivel-vla"), a variant after "oder", "auch" or a comma, the part of speech (m. f. adj. v. adv.
...), the German equivalents, senses parted by ";", then the etymology (mlt., lat., it. ...) and
phrases. Rows: the headword (and its variant), each German equivalent of one to three words up to the
etymology or the first phrase, gloss_lang de.

Text: the page images read again by Apple Vision (de-DE, it-IT; north-italy-tools/vision_ocr.swift with
VISION_LANGS) and Tesseract (deu+ita) column by column, and the two voted line by line with the
archive's ABBYY text as witness (north-italy-tools/vote_ocr.py). Headwords: the bold headword of every
entry line that gives rows was cut from the page and read by eye (north-italy-tools/line_tiles.py;
11,068 readings, 270 of them "?", which leave their line out); a variant after "oder" is the OCR's, one
after "auch" or a comma is kept only when the modern tables or this book's read headwords know it.
Readings that differ from a form the book prints elsewhere only by i for l (the bold face makes the two
alike: "sbanderier" for sbanderler, "spedia" for spedla) were put right by those prints (18).

German: the scan's German type makes the OCR read h as b, ch as cb and ß as b ("bandeln" for handeln,
"Schlub" for Schluß). A German word that is not in the German vocabulary of this folder's modern tables
(the German glosses of pledarigrond-2026.*.tsv, dicziunaris-ladins-2026.*.tsv and drg-2026.tsv) is
tried with b -> h or ß at each place, "cb" -> "ch", "ii" -> "ü", a final "m" -> "rn", "uug" -> "ung",
and in the spelling of 1895 (ß for ss, kept: groß, läßt; th for t: thun -> tun; -iren for -ieren); a
gloss with a word still not in the vocabulary is dropped. "auf eine künstliche, kunstvolle Weise" (an
adverb's gloss) gives the adjectives: künstlich, kunstvoll. The equivalents end at a phrase: a period
before a Romansh word ("Art. S'examiner doverusamaing, sich gehörig prüfen"), a piece with the
headword in it ("metter in chamutschina, einsperren"), a tag in capitals (UE. bual), a clause ("um
Ziegen, Schafe ... anzubinden"), or a numbered homograph ("1) leiv-a adj."), which ends the entry
before it and gives no rows itself (its headword was not read by eye). A gloss left half (ending in a
declined adjective, an article or a preposition) is dropped.

Headwords drop the feminine ending ("obligatori-a" -> "obligatori", "infantil-e" -> "infantil") but keep
the hyphen of s-ch (bes-cha, frus-cher, muos-chin).

Samples (2026-12-23, 50 random rows each, read against the page images): seed 103, 48 of 50 right
(exeguimaint took the next entry's glosses; frus for frus-cher); seed 107, 48 of 50 (vascia for vascla,
read by eye; "sinnreiche" from "auf eine ... sinnreiche ... Weise"); seed 109, 48 of 50 (sbanderier for
sbanderler; chanva = Schafe, from a definition). Each fault was put right after its sample. Earlier
(ABBYY text, OCR headwords): about 40 of 50, hence .doubtful then.

    python3 parse_pallioppi-1895-dizionari.py
"""
from __future__ import annotations

import csv
import functools
import itertools
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "north-italy-tools"))
import voted_tables  # noqa: E402
SCANS = ["dizionaridelsid00pallgoog"]
SOURCES = [HERE / "raw" / f"{scan}_voted.txt" for scan in SCANS]   # vote_ocr.py: Vision and Tesseract, voted
SOURCE = SOURCES[0]
READINGS = HERE / "readings" / "pallioppi-1895-headwords.tsv"   # headwords read by eye (line_tiles.py)
TARGET = HERE / "pallioppi-1895-dizionari.tsv"
VOCABULARY_TABLES = sorted(HERE.glob("pledarigrond-2026.*.tsv")) + sorted(HERE.glob("dicziunaris-ladins-2026.*.tsv")) \
    + [HERE / "drg-2026.tsv"]
L = "a-zà-öø-ÿ"
START = re.compile(r"^(?P<head>[" + L + r"][" + L + r"'’-]*[" + L + r"])"
                   r"(?:(?P<joint>\s+oder\s+|\s+auch\s+|\s*,\s*)(?P<var>[" + L + r"][" + L + r"'’-]*))?"
                   r"\s+(?P<label>m|f|adj|y|v|adv|pl|prep|conj|interj|pron|num|part|n)\.\s*(?P<rest>.*)$")
# "1) leiv-a adj. leicht", "2) am UE. m. Angel": a numbered homograph opens an entry of its own; its
# headword follows the number and was not read by eye, so it gives no rows, but it ends the entry before
NUMBERED = r"\d\)\s*[" + L + r"][" + L + r"'’-]*\s+(?:(?:UE|UL|LE|L'E|OE)\.\s*)?(?:m|f|n|adj|v|y|adv|Nbf|num|pron|conj|prep|interj)\."
POS = {"m": "noun", "f": "noun", "n": "noun", "pl": "noun", "adj": "adj", "y": "verb", "v": "verb", "adv": "adv",
       "prep": "prep", "conj": "conj", "interj": "interj", "pron": "pron", "num": "num", "part": "adj"}
HALF = re.compile(r"(?:^|\s)(?:[a-zäöü]+es|eine?|einen|einem|der|die|das|den|dem|des|auf|zu|mit|von|in|an|für|und|oder)$")
BAD_HEAD = re.compile(r"^(?:tc|fc|fch|ff|zl|ii|rr|ll|lr)|lng$|ìi|iì|[0-9]")
STOP = re.compile(r"^(?:mlt|lat|it|ital|frz|fr|ahd|mhd|nhd|altfr|prov|span|kelt|germ|ags|vgl|cfr|s|i\.\s*q|"
                  r"D\.\s*C|Tsch|Id|v|gr)\b\.?")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def vocabulary() -> set[str]:
    words = set()
    for path in VOCABULARY_TABLES:
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines()[1:]:
                for word in re.findall(r"[^\W\d_]+", line.split("\t")[1]):
                    words.add(word)
    return words


def entries():
    """(entry, text after the label) for each line that opens an entry; entry["head"] is the
    reading of the headword cut from that line (voted_tables.LineHeads), None to leave it out."""
    heads = voted_tables.LineHeads(HERE / "raw", SCANS, READINGS, capitalized=False)
    head = None
    for scan, source in zip(SCANS, SOURCES):
        for number, raw in enumerate(source.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = re.sub(r"\s+", " ", nfc(raw).replace("\u00ad", "")).strip()
            if not line or re.fullmatch(r"[—\-\s\d\[\]a-zA-Z]{0,25}", line) and not START.match(line):
                continue
            if re.match(NUMBERED, line):
                if head:
                    yield head, head["rest"]
                head = {"head": None, "var": None, "joint": None, "label": "", "rest": ""}
                continue
            match = START.match(line)
            if match:
                if head:
                    yield head, head["rest"]
                head = dict(match.groupdict())
                head["head"] = heads(number, match.group("head"), scan)
            elif head:
                if head["rest"].endswith("-"):
                    head["rest"] = head["rest"][:-1] + line
                else:
                    head["rest"] += " " + line
    if head:
        yield head, head["rest"]


def spelled(word: str, known: set[str]) -> str | None:
    """The word as the vocabulary knows it, allowing the spelling of 1895: ß where the Swiss tables
    write ss (groß, läßt: kept as printed), th for t (thun, Theil: put as tun, Teil), -iren for
    -ieren (regiren)."""
    if word in known or word.lower() in known:
        return word
    if "ß" in word and (word.replace("ß", "ss") in known or word.replace("ß", "ss").lower() in known):
        return word
    for old, new in (("th", "t"), ("Th", "T"), ("iren", "ieren"), ("irt", "iert"), ("niß", "nis")):
        if old in word:
            modern = word.replace(old, new)
            if modern in known or modern.lower() in known or modern.replace("ß", "ss") in known:
                return modern
    return None


def repair(word: str, known: set[str]) -> str | None:
    if spelled(word, known):
        return spelled(word, known)
    candidates = [word.replace("cb", "ch"), word.replace("ii", "ü"), word.replace("uug", "ung"),
                  re.sub(r"m$", "rn", word), word.replace("ii", "ü").replace("cb", "ch")]
    places = [i for i, char in enumerate(word) if char == "b"]
    for count in range(1, min(len(places), 3) + 1):
        for chosen in itertools.combinations(places, count):
            letters = list(word)
            for i in chosen:
                letters[i] = "h"
            candidates.append("".join(letters))
            candidates.append("".join(letters).replace("cb", "ch"))
    candidates += [word[:i] + "ß" + word[i + 1:] for i in places]          # "Schlub": Schluß
    for candidate in candidates:
        if spelled(candidate, known):
            return spelled(candidate, known)
    return None                      # not in the vocabulary, even repaired: an OCR blot or a rare word


@functools.cache
def known_words() -> frozenset[str]:
    return frozenset(vocabulary())


def glosses(rest: str, known: set[str] | None = None) -> tuple[list[str], str]:
    """(German equivalents, "") of an entry's text."""
    return german(rest, known if known is not None else known_words()), ""


MANNER = re.compile(r"\b(?:auf|in)\s+(?:(?:eine|einer|die)\s+)?(?P<words>[^;:()=]*?)\s+(?:Art\s+und\s+Weise|Weise|Art)\b")


def manner(match: re.Match) -> str:
    """"auf eine künstliche, kunstvolle Weise" (the gloss of an adverb): the adjectives themselves,
    without the ending of "eine ...e Weise": "künstlich, kunstvoll"."""
    pieces = re.split(r"\s*,\s*|\s+oder\s+|\s+und\s+", match.group("words"))
    if any(re.fullmatch(r"(?:welch|dies|jen|solch|jed|ander|kein|all|mein|dein|sein|ihr|unser|eur)er?", piece.lower())
           for piece in pieces):
        return match.group(0)                       # "auf welche Art", "auf diese Weise": no adjective
    return ", ".join(re.sub(r"(?<=\w{3})er?$", "", piece) if " " not in piece else piece for piece in pieces if piece)


# a piece that opens a clause is a definition ("hölzernes Halsband, um Ziegen, Schafe ... anzubinden"):
# the list ends there; "um Rat fragen", "um sich fressend" end in their verb and stay
CLAUSE = re.compile(r"um\s(?:.*\s)?[A-ZÄÖÜ][^\s]*$|(?:womit|wodurch|worin|daß|dass|indem)\s")
ABBREVIATIONS = {"eigtl", "insbes", "gew", "vgl", "bes", "spec", "fig", "übertr", "uneig", "eig", "dtsch", "ital",
                 "lat", "mlt", "frz", "nbf", "sprw", "collect", "dim", "part", "praes", "refl", "adj", "adv", "abgel",
                 "zsgs", "urspr", "gegenw", "ahd", "mhd", "nhd", "altfr", "prov", "span", "kelt", "germ", "ags", "cfr",
                 "etc", "trop", "gebr", "gebräuchl", "gewöhnl", "verst", "volksm", "pers", "sing", "plur", "subst"}


def german(rest: str, known: set[str], head: str | None = None) -> list[str]:
    """The German equivalents of an entry's text. A piece of two words or more with the headword in it
    (not as a German word: Religion for religiun stays) is a phrase ("metter in chamutschina,
    einsperren"): it and what follows (its translation) are left out, and so is what follows a tag in
    capitals (UE., UL.: the form of Lower Engadine) or a clause (CLAUSE)."""
    stem = re.sub(r"-.*$", "", head or "").lower()
    stem = stem[:max(4, len(stem) - 2)] if len(stem) >= 4 else None
    rest = re.split(r"\s" + NUMBERED, rest)[0]      # "Doppelehe (gr.). 1) biglia Nbf. v. bila"
    rest = re.sub(r"\([^()]*\)", "", rest)
    rest = re.sub(r"^[" + L + r"][" + L + r"'’-]*\s+(?:m|f|n|adj)\.(?:\s*(?:m|f)\.)?\s*", "", rest)   # "errur pl. erruors m. Irrtum"
    rest = MANNER.sub(manner, rest)
    if re.match(r"s\.\s+[" + L + "]", rest):
        return []                                   # "s. contraent": see elsewhere
    found = []
    for sense in re.split(r";", rest):
        # a period followed by a Romansh word (not German, and a headword of the modern tables or of this
        # book) ends the equivalents: what follows is a phrase and its translation ("auf gehörige Art.
        # S'examiner doverusamaing, sich gehörig prüfen"); the OCR reads many commas as periods
        # ("Niedergeschlagenheit. Mutlosigkeit", "Ackerbauer. Landınann, Landwirt"), so the rest goes on
        after = None
        for stop_at in re.finditer(r"(?<![^\W\d_])(?P<before>[^\W\d_]{3,})\.\s+(?P<next>[^\s,;.:]+)", sense):
            following = re.sub(r"^[^\W\d_]{1,3}['’]", "", stop_at.group("next")).lower()
            if stop_at.group("before").lower() not in ABBREVIATIONS and repair(stop_at.group("next"), known) is None \
                    and following in known_heads():
                sense, after = sense[:stop_at.end("before")], sense[stop_at.end("before"):]
                break
        sense = sense.strip()
        sense = re.sub(r"^(?:(?:fig|übertr|uneig|bes|eig|spec)\.|auch|überhaupt|bes\.)\s*", "", sense)
        if STOP.match(sense):
            break
        stop = False
        for piece in sense.split(","):
            piece = piece.strip(" .:")
            words = piece.split()
            if "(" in piece or ")" in piece:
                continue                            # a bracket the OCR broke ("vg). spendreda)")
            if re.fullmatch(r"[A-ZÄÖÜ]{1,4}", piece) or re.match(CLAUSE, piece) or stem and len(words) > 1 and any(
                    word.lower().startswith(stem) and repair(word.strip(".:"), known) is None for word in words):
                stop = True
                break
            if not words or len(words) > 3 or any(re.search(r"\d|=", word) for word in words):
                stop = True
                break
            repaired = [repair(word, known) for word in words]
            if None in repaired or HALF.search(" ".join(repaired)) or len(piece) < 2 \
                    or re.search(r"\b(?:etc|mail)\b", piece):           # "mail": the OCR's "mal"
                continue
            found.append(" ".join(repaired))
        if stop or after or len(found) >= 8:
            break
    return found


def masculine(head: str) -> str:
    """"obligatori-a", "melmiaivel-vla", "infantil-e": the masculine, without the feminine ending; ì is
    an OCR i. The hyphen of s-ch (bes-cha, frus-cher, muos-chin) is the spelling of s + ch, not an ending."""
    head = head.replace("ì", "i").replace("ii", "ü")
    return re.sub(r"(?<=[^\W\d_]{2})(?<!s)-[^\W\d_]{0,3}[ae]$|(?<=[^\W\d_]{3})(?<=s)-(?!ch)[^\W\d_]{0,3}[ae]$", "", head)


@functools.cache
def known_heads() -> set[str]:
    """Headwords of the modern tables and the heads of this book read by eye: a second form printed
    after a comma or "auch" (exeguir, eseguir; brav-a auch brev-a) was never read by eye, so it is kept
    only when one of these knows it."""
    words = set()
    for path in VOCABULARY_TABLES:
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines()[1:]:
                words.add(nfc(line.split("\t")[0]).lower())
    if READINGS.exists():
        for line in READINGS.read_text(encoding="utf-8").splitlines()[1:]:
            words.add(masculine(nfc(line.split("\t")[-1])).lower())
    return words


def main() -> None:
    known = known_words()
    rows, seen = [], set()
    for entry, rest in entries():
        if not entry["head"]:
            continue                                # a headword read "?" or not yet read
        pos = POS.get(entry["label"], "")
        variant = masculine(entry["var"]) if entry["var"] else None
        if variant and entry["joint"].strip() != "oder" and variant.lower() not in known_heads():
            variant = None
        heads = [masculine(entry["head"])] + ([variant] if variant else [])
        heads = [head for head in heads if not BAD_HEAD.search(head)]
        for gloss in german(rest, known, entry["head"]):
            for head in heads:
                row = (head, gloss, "de", pos)
                if row not in seen:
                    seen.add(row)
                    rows.append(row)
    with TARGET.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
        writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
        writer.writerows(rows)
    print(TARGET.name, len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
