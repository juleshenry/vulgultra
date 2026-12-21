#!/usr/bin/env python3
"""Mattioli 1879, *Vocabolario romagnolo-italiano*
raw/vocabolarioroma0{0,1,2}mattgoog_djvu.txt  ->  mattioli-1879-romagnolo.doubtful.tsv

Antonio Mattioli, Vocabolario romagnolo-italiano, Imola, Galeati, 1879. Three Google scans of the
book on archive.org (`vocabolarioroma00mattgoog`, `...01...`, `...02...`), each OCR'd by ABBYY
FineReader 8. Variety: Romagnol of Imola and its plain. The printed entry:

    Bufét. BUFFETTO, sm. Colpo di un dito che ...
    Disertòr. DISERTORE, sm. Soldato che abbandona ...

a bold headword, a stop, the Italian equivalent in small capitals, its part of speech (sm. sf.
va. vn. ...), a definition. The small capitals and the label read well; the bold headwords do not
(the region note: about two of eight exact on one page), and the misreadings differ from scan to
scan ("Disuguagliansa" in one, "Disugaagliansa" in another).

Method: the entry lines of each scan are read (a headword of one or two words, the Italian in
capitals, a comma, the label); the three lists are aligned on their Italian equivalents
(difflib, in order); a row is written only when at least two scans read the same headword for
the same entry, so a misreading of one scan is outvoted. Marks that all three scans lose alike
(the circumflex of Arbaltê comes out as è or nothing) are not repaired by the vote. The headword
gets a lower-case first letter; the Italian equivalent is put in lower case. Rows: headword,
Italian equivalent, gloss_lang it, pos (sm sf -> noun, va vn vr -> verb, ag -> adj, av -> adv).
Only the first equivalent of an entry is taken (a second one, "PENDÌO, sm.", is rare). Two shared misreadings are mended (see repair()). An
Italian equivalent with a word that is in neither data/sources/frequency/it_50k.txt nor
data/words/it_words.json is left out.

Sample (2026-12-20, 50 random rows; headwords judged against the book's spelling as the three
scans and the Italian show it, no page image read for this table): about 35 of 50 right. Wrong
rows: shared OCR misreadings ("arscdder", "anmènn"), lost circumflexes ("falsite" for falsitê,
"mete" for mitê), and a few rows where the alignment paired an equivalent with the wrong
headword ("pintura" = serra). Hence .doubtful. Yield is low (about 2,100 of some 11,000 entries):
most headwords are read differently by every scan.

    python3 parse_mattioli-1879-romagnolo.py
"""
from __future__ import annotations

import collections
import csv
import difflib
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = [HERE / "raw" / f"vocabolarioroma0{n}mattgoog_djvu.txt" for n in range(3)]
TARGET = HERE / "mattioli-1879-romagnolo.doubtful.tsv"
FREQUENCY = HERE.parents[1] / "frequency" / "it_50k.txt"
WORDS = HERE.parents[2] / "words" / "it_words.json"
ENTRY = re.compile(r"^(?P<head>[^\W\d_][^\s.\\|}]*?(?:\s[^\W\d_][^\s.\\|}]*)?)\s*[.\\|})\]]?\s*"
                   r"(?P<it>[A-ZÀ-Ý][A-ZÀ-Ý'’ ]*[A-ZÀ-Ý])\s*,\s*"
                   r"(?P<pos>sm|sf|smf|ag|av|va|vn|vr|vrec|prep|cong|int|pron|num|art)\b")
POS = {"sm": "noun", "sf": "noun", "smf": "noun", "ag": "adj", "av": "adv", "va": "verb", "vn": "verb", "vr": "verb",
       "vrec": "verb", "prep": "prep", "cong": "conj", "int": "interj", "pron": "pron", "num": "num", "art": "det"}
HEAD = re.compile(r"[A-ZÀ-Ý]?[a-zà-öø-ÿ'’]+(?: [a-zà-öø-ÿ'’]{2,})?")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def italian_words() -> set[str]:
    words = {line.split()[0].lower() for line in FREQUENCY.read_text(encoding="utf-8").splitlines() if line.strip()}
    data = json.loads(WORDS.read_text(encoding="utf-8"))
    words |= {word.lower() for word in (data if isinstance(data, list) else data.keys())}
    return words


def scan_entries(path: Path) -> list[tuple[str, str, str]]:
    found = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = ENTRY.match(re.sub(r"\s+", " ", nfc(raw)).strip())
        if match:
            found.append((match["head"], match["it"].replace("’", "'"), match["pos"]))
    return found


def vote(heads: list[str]) -> str | None:
    """The reading at least two scans share. (A letter-by-letter vote was tried and gave blends such
    as "congregaàidn": left out.)"""
    head, count = collections.Counter(heads).most_common(1)[0]
    if count >= 2:
        return head
    return None


def plain(letter: str) -> str:
    return unicodedata.normalize("NFD", letter)[0]


def repair(head: str, italian: str, pos: str) -> str:
    """Misreadings the three scans share. (1) A bold initial C or R read as o, b or d
    ("oarabéna" for carabéna, "bitràt" for ritràt): when the second letter agrees with the second
    letter of the Italian, the first letter is taken from the Italian. (2) The final é of a verb
    in -are (Romagnol -é) read as e, è, a or ò ("onore" for onoré)."""
    if len(head) > 2 and head[0] in "obd" and italian[0] in "cr" and plain(head[1]) == plain(italian[1]):
        head = italian[0] + head[1:]
    if pos == "verb" and italian.endswith("are") and head[-1] in "eèaò" and not head.endswith(("ar", "er")):
        head = head[:-1] + "é"
    return head


def main() -> None:
    known = italian_words()
    scans = [scan_entries(path) for path in SOURCES]
    parent: dict[tuple[int, int], tuple[int, int]] = {}

    def find(node):
        while parent.get(node, node) != node:
            node = parent[node]
        return node

    for a in range(3):
        for b in range(a + 1, 3):
            matcher = difflib.SequenceMatcher(None, [e[1] for e in scans[a]], [e[1] for e in scans[b]], autojunk=False)
            for block in matcher.get_matching_blocks():
                for k in range(block.size):
                    x, y = find((a, block.a + k)), find((b, block.b + k))
                    if x != y:
                        parent[y] = x
    groups = collections.defaultdict(list)
    for s, entries in enumerate(scans):
        for i in range(len(entries)):
            groups[find((s, i))].append(entries[i])
    rows, seen = [], set()
    for root in sorted(groups):
        members = groups[root]
        head = vote([head for head, _, _ in members])
        if not head or not HEAD.fullmatch(head):
            continue
        italian = members[0][1].lower()
        if not all(word.strip("'") in known for word in italian.replace("'", "' ").split()):
            continue
        pos = POS.get(members[0][2], "")
        headword = repair(head[0].lower() + head[1:], italian, pos)
        row = (headword, italian, "it", pos)
        if row not in seen:
            seen.add(row)
            rows.append(row)
    with TARGET.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
        writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
        writer.writerows(rows)
    print(TARGET.name, len(rows), "rows,", len({row[0] for row in rows}), "headwords;",
          "entry lines per scan:", [len(entries) for entries in scans])


if __name__ == "__main__":
    main()
