"""What a dictionary parser does to its rows when it reads a voted text (vote_ocr.py) in place of archive.org's OCR.

    import voted_tables
    rows = voted_tables.finish(rows, raw_dir, scans, readings=..., lower=True, capitalized=True, split=True)

rows are (headword, gloss, gloss_lang, pos) tuples as the parser made them.

- readings (a TSV of `ocr  leaf  box  read`: headwords cut from the page images and read by eye,
  headword_tiles.py): each row takes the reading of its headword; a headword read `?` (no headword
  in the cut, or none that can be read), one read as several words, or one the book could not print
  as a headword (with `capitalized`: one not starting with a capital, or all in capitals, a running
  head) drops its rows. Rows whose headword was not read are kept as voted.
- without readings for a headword, the rows of a headword on the unsure lists of the scans
  (SCAN_unsure.txt: no two readings of the page agreed on it) are dropped.
- line_indents(raw, scan): how far each line of the voted text starts from its column's margin,
  for a book whose entries stick out to the left (a hanging indent).
- italian(word): whether a word is Italian, for a parser that checks its equivalents.
- split: a gloss with a capital inside ("Calpestio Scalpicio") is two equivalents whose separator
  the OCR lost (a "|" or a note in brackets): it is cut before each capital, except after San, Santo, Santa.
"""

from __future__ import annotations

import csv
import functools
import re
import unicodedata
from pathlib import Path

SOURCES_DIR = Path(__file__).resolve().parents[2]
ITALIAN_LISTS = (SOURCES_DIR / "frequency" / "it_50k.txt", SOURCES_DIR / "kaikki_full" / "it_forms.tsv")

SAINTS = {"san", "santo", "santa", "sant'", "sant’"}


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


@functools.cache
def italian_words() -> frozenset[str]:
    """Italian word forms: the 50,000 most frequent words and every form of Wiktionary's Italian
    entries (kaikki_full/it_forms.tsv: form, lemma), in lower case. (data/words/it_words.json, which
    the parsers name, holds only 25,000 page titles of the Italian Wiktionary dump, English words
    among them, under "entries"; the Mattioli and Sant'Albino parsers read its two keys instead.)"""
    words: set[str] = set()
    for path in ITALIAN_LISTS:
        if path.is_file():
            for line in path.read_text(encoding="utf-8").splitlines():
                for word in line.split("\t")[:2] if "\t" in line else line.split()[:1]:
                    words.add(nfc(word).lower())
    return frozenset(words)


def italian(word: str) -> bool:
    """A word of italian_words(), also in the spelling of the 19th century: j for i between vowels and
    at the end ("bucatajo", "principj")."""
    word = nfc(word).lower().strip("'’")
    known = italian_words()
    return word in known or word.replace("j", "i") in known


SHORT_WORDS = frozenset("a ad ai al da de di e ed i il in la le lo ne o od re si su un".split())
ELIDED = frozenset("d l s c n un dell all dall nell sull coll quell quest bell sant buon grand mezz tutt de co ne pe ca".split())
STRESS_INSIDE = str.maketrans("àèéìíòóù", "aeeiioou")
_UNSTRESS = str.maketrans("àèéìíòóùú", "aeeiioouu")


def unstress(text: str) -> str:
    """The stress marks a dictionary puts inside an Italian word taken out ("Ronzìo", "Amàlgama",
    "Tócco": Ronzio, Amalgama, Tocco); a final accent (città, perché) stays."""
    return re.sub(r"[àèéìíòóùú](?=[a-zà-ÿ])", lambda m: m.group().translate(_UNSTRESS), text)


def italian_phrase(words: list[str]) -> bool:
    """An equivalent of several words (each already taken by the parser's own check): every word of
    one or two letters a preposition, article or conjunction ("d'oro", "d' appello": d' + oro), and
    the first word one of italian_words(), a stress mark inside it left out ("Mèta di bue"), or an
    infinitive without its last e ("Dar busse"). A gloss run across a hole in the text seldom is:
    "Ri to" for Riguardato, "Bi roccio" for Biroccio, "Angelucci ciulletto morto". Nor does one end
    in such a short word ("Minuto o Di")."""
    plain = []
    for word in words:
        word = nfc(word).lower().replace("’", "'")
        if "'" in word.rstrip("'"):
            head, word = word.split("'", 1)
            if head not in ELIDED:
                return False
        elif word.endswith("'"):
            if word.rstrip("'") not in ELIDED:
                return False
            continue
        word = word.strip("'")
        if len(word) <= 2 and word not in SHORT_WORDS:
            return False
        plain.append(word)
    if not plain or plain[-1] in SHORT_WORDS:
        return False          # "Minuto o Di": a phrase cut off after its preposition
    first = plain[0]
    return italian(first) or italian(first[:-1].translate(STRESS_INSIDE) + first[-1:]) \
        or (first[-2:] in ("ar", "er", "ir") and italian(first + "e"))


# letters 19th-century italic is misread as: l for t ("Odoralo"), u for a ("Culoroso"), c for e
# ("Gridarc"), long s for f
CONFUSED = ("lt", "it", "ua", "ec", "eo", "nu", "rt", "fs", "hb", "li", "ce")
_SWAPS: dict[str, set[str]] = {}
for _a, _b in CONFUSED:
    _SWAPS.setdefault(_a, set()).add(_b)
    _SWAPS.setdefault(_b, set()).add(_a)


@functools.lru_cache(maxsize=None)
def witness_words(raw: Path, scans: tuple[str, ...]) -> frozenset[str]:
    """The words of archive.org's own OCR of the scans (raw/{scan}_djvu.txt, ABBYY FineReader), in
    lower case: a third reading of the same print."""
    words: set[str] = set()
    for scan in scans:
        path = raw / f"{scan}_djvu.txt"
        if path.is_file():
            words.update(word.lower() for word in re.findall(r"[^\W\d_]+", nfc(path.read_text(encoding="utf-8", errors="replace"))))
    return frozenset(words)


def mend_italian(word: str, raw: Path | None = None, scans=None) -> str | None:
    """An Italian equivalent the OCR misread, put right: the one word of italian_words() that a swap
    of one letter italic type is misread as gives, or of a doubled one, or the i or l of a lost fi or
    fl ligature ("Odoralo" -> Odorato, "Ciltadino" -> Cittadino, "Ridollo" -> Ridotto, "Smorfe" ->
    Smorfie), ending in a vowel; a word that ends in a
    consonant only for a c read for its last e ("Gridarc" -> Gridare). Where archive.org's OCR of
    the book is at hand (witness_words), a word it also read is left as it is ("Crambo" is not made
    Crambe) and the mend must be a word it read. None for a known word, one of under five letters,
    or one with no such mend or more than one."""
    plain = nfc(word).lower()
    if len(plain) < 5 or not plain.isalpha() or italian(plain):
        return None
    witness = witness_words(raw, tuple(scans)) if raw is not None and scans else frozenset()
    if plain in witness:
        return None
    vowel = "aeiouàèéìòóù"
    if plain[-1] in vowel:
        found = {plain[:i] + b + plain[i + 1:] for i in range(len(plain)) for b in _SWAPS.get(plain[i], ())}
        found |= {plain[:i] + b + b + plain[i + 2:] for i in range(len(plain) - 1) if plain[i] == plain[i + 1]
                  for b in _SWAPS.get(plain[i], ())}
        found |= {plain[:i + 1] + b + plain[i + 1:] for i in range(len(plain) - 1) if plain[i] == "f" for b in "il"}   # the fi, fl ligature
    else:
        found = {plain[:-1] + "e"} if plain[-1] == "c" else set()
    found = {c for c in found if c[-1] in vowel and italian(c) and (not witness or c in witness)}
    if len(found) != 1:
        return None
    mended = found.pop()
    return mended[0].upper() + mended[1:] if word[:1].isupper() else mended


# labels and abbreviations of the dictionaries, never an equivalent ("T. di B. Art.", "add. En." for add. m.)
ABBREVIATIONS = frozenset("""art ecc ec sim fig en lat gr fr ted ingl sp prov tosc ital dim accr pegg vezz
    avv agg add att part prep cong pron sost plur sing masc femm neut rifl intr tr pl ant volg dial""".split())


def trim_piece(piece: str) -> str:
    """An equivalent without what closes a list ("Palettata ecc."; "e sim.") or the words that
    introduce it ("Vale anche Fondamento": Fondamento), or "" for a label."""
    piece = re.sub(r"\s+(?:ecc|ec|e\s+sim|e\s+simili)\.?$", "", piece.strip(" ."))
    piece = re.sub(r"\s+(?:o|e|od|ed)$", "", piece)          # "Contraddittore o": the variant after it lost
    piece = re.sub(r"^[Vv]ale(?:\s+anche)?\s+(?=[A-ZÀ-Ý])", "", piece)
    return "" if piece.lower().strip(" .") in ABBREVIATIONS else piece


def line_indents(raw: Path, scan: str, window: int = 6, share: float = 0.75) -> dict[int, int]:
    """Line of the voted text -> how far right of its column's text margin it starts, in pixels
    (negative: it sticks out to the left, as the first line of an entry does in a book set with a
    hanging indent). The margin is taken around each line (the 75th percentile of the starts of the
    six lines above and below it in its column), since a photographed page is seldom straight."""
    path = raw / f"{scan}_lines.tsv"
    if not path.is_file():
        return {}
    columns: dict[tuple[str, str], list[tuple[int, int]]] = {}
    with path.open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
            if row["kind"] != "page end" and row["line_box"]:
                columns.setdefault((row["leaf"], row["column"]), []).append((int(row["line"]), int(row["line_box"].split(",")[0])))
    found: dict[int, int] = {}
    for rows in columns.values():
        lefts = [left for _, left in rows]
        for i, (line, left) in enumerate(rows):
            near = sorted(lefts[max(0, i - window):i + window + 1])
            found[line] = left - near[int(len(near) * share)]
    return found


def split_capitals(gloss: str) -> list[str]:
    words = gloss.split()
    pieces: list[list[str]] = []
    for word in words:
        if pieces and word[:1].isupper() and pieces[-1][-1].lower() not in SAINTS:
            pieces.append([word])
        elif pieces:
            pieces[-1].append(word)
        else:
            pieces.append([word])
    return [" ".join(piece) for piece in pieces]


def readings(path: Path) -> dict[str, str]:
    """OCR headword -> headword as printed."""
    found: dict[str, str] = {}
    with path.open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
            found.setdefault(row["ocr"], nfc(row["read"]))
    return found


def finish(rows: list[tuple], raw: Path, scans: list[str], readings_path: Path | None = None,
           lower: bool = True, capitalized: bool = False, split: bool = False) -> list[tuple]:
    read = readings(readings_path) if readings_path and readings_path.is_file() else {}
    unsure: set[str] = set()
    for scan in scans:
        path = raw / f"{scan}_unsure.txt"
        if path.is_file():
            unsure |= {line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}
    out, seen = [], set()
    for head, gloss, language, pos in rows:
        if head in read:
            word = read[head]
            if word == "?" or " " in word or not word or (capitalized and (not word[:1].isupper() or (word.isupper() and len(word) > 1))):
                continue
            head = word.lower() if lower else word
        elif nfc(head).casefold() in unsure:
            continue
        for piece in (split_capitals(gloss) if split else [gloss]):
            row = (head, piece, language, pos)
            if row not in seen:
                seen.add(row)
                out.append(row)
    return out

class LineHeads:
    """The headword to take for an entry line of a voted text, line by line: the reading of the
    headword cut from that very line (readings rows name their page and box, which lines.tsv ties to
    a line), so that two entries the OCR read alike ("Set." for both Set and Màmel) each get their own.

        heads = voted_tables.LineHeads(raw, [scan], readings_path, capitalized=True)
        head = heads(line_number, ocr_head)     # None: leave the line out

    A line whose headword was read `?`, as several words, as no more than the first of the OCR's two
    words (the tile is cut from the box of the first), or (capitalized) without a capital or in
    capitals is left out; so is a line whose OCR headword was read on another line but not on this
    one (no one has looked at it), and an unread one on the unsure lists of the scans. Other lines
    keep the OCR headword. Line numbers count the lines of the voted text from 1; with several
    scans, `scan` picks the text the line is in (heads(number, ocr, scan))."""

    def __init__(self, raw: Path, scans: list[str], readings_path: Path | None, capitalized: bool = False):
        self.capitalized = capitalized
        self.by_line: dict[tuple[str, int], str] = {}
        self.read_ocr: set[str] = set()
        self.unsure: set[str] = set()
        boxes: dict[tuple[str, str, str], tuple[str, int]] = {}
        for scan in scans:
            path = raw / f"{scan}_lines.tsv"
            if path.is_file():
                with path.open(encoding="utf-8") as stream:
                    for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
                        if row["head_box"]:
                            boxes.setdefault((scan, row["leaf"], row["head_box"]), (scan, int(row["line"])))
            path = raw / f"{scan}_unsure.txt"
            if path.is_file():
                self.unsure |= {line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}
        if readings_path and readings_path.is_file():
            with readings_path.open(encoding="utf-8") as stream:
                for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
                    self.read_ocr.add(row["ocr"])
                    for scan in scans:
                        where = boxes.get((scan, row["leaf"], row["box"]))
                        if where:
                            self.by_line[where] = nfc(row["read"])
                            break
        self.scans = scans

    def __call__(self, number: int, ocr: str, scan: str | None = None) -> str | None:
        word = self.by_line.get((scan or self.scans[0], number))
        if word is not None:
            if word == "?" or not word or (" " in word.strip() and " " not in ocr) or \
                    (" " in ocr and " " not in word and len(word) <= len(ocr.split()[0]) + 1) or \
                    (self.capitalized and (not word[:1].isupper() or (word.isupper() and len(word) > 1))):
                return None  # the tile held the OCR's first word only: "Strà" of "Strà mb"
            return word
        if ocr in self.read_ocr or nfc(ocr).casefold() in self.unsure:
            return None
        return ocr

_ENGINE_WORDS: dict[tuple, frozenset] = {}


def engine_words(raw: Path, scans: list[str]) -> frozenset:
    """Every word (lower case, stripped of the punctuation around it) that both Apple Vision and
    Tesseract read somewhere in the scans: a word one engine made up from a blot is seldom read
    the same by the other, a rare word of the book is. For gloss words no word list knows."""
    key = (str(raw), tuple(scans))
    if key not in _ENGINE_WORDS:
        sets = []
        for engine in ("vision", "tesseract"):
            found = set()
            for scan in scans:
                for path in sorted((raw / f"{scan}_{engine}").glob("*.tsv")):
                    with path.open(encoding="utf-8") as stream:
                        for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
                            word = nfc(row.get("text") or "").strip(".,;:()[]!?«»\"").replace("’", "'").lower()
                            if word:
                                found.add(word)
            sets.append(found)
        _ENGINE_WORDS[key] = frozenset(sets[0] & sets[1])
    return _ENGINE_WORDS[key]

