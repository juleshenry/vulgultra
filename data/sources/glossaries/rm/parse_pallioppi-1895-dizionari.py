#!/usr/bin/env python3
"""Pallioppi 1895, *Dizionari dels idioms romauntschs d'Engiadin' ota e bassa*
raw/dizionaridelsid00pallgoog_djvu.txt  ->  pallioppi-1895-dizionari.doubtful.tsv

Zaccaria and Emil Pallioppi, Dizionari dels idioms romauntschs d'Engiadin' ota e bassa, della Val
Müstair, da Bravuogn e Filisur, con particulara consideraziun del idiom d'Engiadin' ota, Samedan,
Fritz Tanner, 1895 (Romansh-German). archive.org `dizionaridelsid00pallgoog` (Google scan), OCR
by ABBYY. Variety: Engadine Romansh, chiefly Upper Engadine (Puter), in the spelling of 1895.
An entry:

    contramina f. Gegenmine; fig. Gegenlist.
    contrafer oder cuntrafer v. entgegen handeln, zuwider handeln; nachmachen, ...; mlt. contrafacere ...
    contrahent s. contraent.                               (a cross-reference: left out)

the headword in lower case, a variant after "oder", the part of speech (m. f. adj. v. adv. ...;
the OCR often reads v. as "y."), the German equivalents, senses parted by ";", then the
etymology (mlt., lat., it. ...) and phrases. Rows: the headword (and its "oder" variant), each
German equivalent of one to three words up to the etymology or the first phrase, gloss_lang de.

OCR repair, mechanical: the scan's German type makes the OCR read h as b and ch as cb
("bandeln" for handeln, "Gegenzeicben" for Gegenzeichen). A German word that is not in the
German vocabulary of this folder's modern tables (the German glosses of pledarigrond-2026.*.tsv,
dicziunaris-ladins-2026.*.tsv and drg-2026.tsv) is tried with b -> h at each place, and with
"cb" -> "ch", "ii" -> "ü", a final "m" -> "rn", "uug" -> "ung"; the first spelling found in that
vocabulary is taken. A gloss with a word that is still not in the vocabulary is dropped (this
costs rare German words but keeps OCR blots out). Headwords: the feminine ending printed after
a hyphen is dropped ("obligatori-a" -> "obligatori", "melmiaivel-vla" -> "melmiaivel"), and ì,
which Engadine spelling does not use, is read as i (an OCR fault: "demolizìun") and "ii" as ü ("chiisch"); headwords with
letter sequences the language does not have at their start or end ("tcrivfatter", "fchasella")
are dropped. A gloss left half (ending in a declined adjective, an article or a preposition:
"altes", "auf eine barmherzige") is dropped.

Sample (2026-12-20, 50 random rows read against the OCR text, after the repairs above): about 40
of 50 right; the rest are misread headwords ("contiderer" for considerer, "indeolinabel") and a
few half glosses. Hence .doubtful.

    python3 parse_pallioppi-1895-dizionari.py
"""
from __future__ import annotations

import csv
import itertools
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "raw" / "dizionaridelsid00pallgoog_djvu.txt"
TARGET = HERE / "pallioppi-1895-dizionari.doubtful.tsv"
VOCABULARY_TABLES = sorted(HERE.glob("pledarigrond-2026.*.tsv")) + sorted(HERE.glob("dicziunaris-ladins-2026.*.tsv")) \
    + [HERE / "drg-2026.tsv"]
L = "a-zà-öø-ÿ"
START = re.compile(r"^(?P<head>[" + L + r"][" + L + r"'’-]*[" + L + r"])(?:\s+oder\s+(?P<var>[" + L + r"][" + L + r"'’-]*))?"
                   r"\s+(?P<label>m|f|adj|y|v|adv|pl|prep|conj|interj|pron|num|part|n)\.\s*(?P<rest>.*)$")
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
    head = None
    for raw in SOURCE.read_text(encoding="utf-8", errors="replace").splitlines():
        line = re.sub(r"\s+", " ", nfc(raw)).strip()
        if not line or re.fullmatch(r"[—\-\s\d\[\]a-zA-Z]{0,25}", line) and not START.match(line):
            continue
        match = START.match(line)
        if match:
            if head:
                yield head
            head = dict(match.groupdict())
        elif head:
            if head["rest"].endswith("-"):
                head["rest"] = head["rest"][:-1] + line
            else:
                head["rest"] += " " + line
    if head:
        yield head


def repair(word: str, known: set[str]) -> str | None:
    if word in known or word.lower() in known:
        return word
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
    for candidate in candidates:
        if candidate in known or candidate.lower() in known:
            return candidate
    return None                      # not in the vocabulary, even repaired: an OCR blot or a rare word


def glosses(rest: str, known: set[str]) -> list[str]:
    rest = re.sub(r"\([^()]*\)", "", rest)
    if re.match(r"s\.\s+[" + L + "]", rest):
        return []                                   # "s. contraent": see elsewhere
    found = []
    for sense in re.split(r";", rest):
        sense = sense.strip()
        sense = re.sub(r"^(?:(?:fig|übertr|uneig|bes|eig|spec)\.|auch|überhaupt|bes\.)\s*", "", sense)
        if STOP.match(sense):
            break
        stop = False
        for piece in sense.split(","):
            piece = piece.strip(" .:")
            words = piece.split()
            if not words or len(words) > 3 or any(re.search(r"\d|=", word) for word in words):
                stop = True
                break
            repaired = [repair(word, known) for word in words]
            if None in repaired or HALF.search(" ".join(repaired)):
                continue
            found.append(" ".join(repaired))
        if stop or len(found) >= 8:
            break
    return found


def masculine(head: str) -> str:
    """"obligatori-a", "melmiaivel-vla": the masculine, without the feminine ending; ì is an OCR i."""
    head = head.replace("ì", "i").replace("ii", "ü")
    return re.sub(r"(?<=[^\W\d_]{3})-[^\W\d_]{1,4}$", "", head)


def main() -> None:
    known = vocabulary()
    rows, seen = [], set()
    for entry in entries():
        pos = POS.get(entry["label"], "")
        heads = [masculine(entry["head"])] + ([masculine(entry["var"])] if entry["var"] else [])
        heads = [head for head in heads if not BAD_HEAD.search(head)]
        for gloss in glosses(entry["rest"], known):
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
