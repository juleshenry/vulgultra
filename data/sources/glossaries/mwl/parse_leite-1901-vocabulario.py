#!/usr/bin/env python3
"""J. Leite de Vasconcellos, *Estudos de philologia mirandesa* II (Lisboa 1901), Parte V, "Vocabulario
etymologico", printed pp. 149–225 (Mirandese -> Portuguese, with the history of each word), from readings of
the page images:

    raw/leite-1901-vol2-vocabulary-pages/n158.jpg ... n234.jpg   archive.org estudosdephilolo02vascuoft
        (University of Toronto copy), https://archive.org/download/estudosdephilolo02vascuoft/page/nNNN.jpg;
        n158 = p. 149 (section A) ... n234 = p. 225 (ends with yöu)
    readings/leite-1901-vocabulario.tsv   every entry read by eye from the scans (each page cut in four
        strips at full resolution, doubtful spots enlarged further): page, head, the transcription Leite
        gives in "(= ...)", the Portuguese meaning, a part-of-speech label where he prints one, remarks,
        the opening of the "Hist." paragraph, the Latin source as printed, unsure, disagreed. Every entry
        was read twice, by two readers who did not see each other's work; where they differed on the head
        or the Latin source a third look at the print settled it, and column `disagreed` keeps the two
        readings ("head: A | B") and what the third look saw. unsure is 1 where it could not be settled.
        826 entries (29 December 2026): the readers' heads differed on 81, 66 of them only in how they
        wrote the marks under e and o (settled on the print, see below), the Latin on 10; one reader
        passed over 2 entries. A blind fourth reading of 50 random rows (seed 41) matched every head
        letter for letter and every gloss; the Latin differed on 4, all by the rule below, none misread.

->  leite-1901-vocabulario.tsv            headword  gloss  gloss_lang  pos  latin_etymon
    leite-1901-vocabulario.doubtful.tsv   the same for the heads that stayed unsure

The head goes out as printed, with all of Leite's marks, except that his long s (ſ: "abiſo" = aviso) is
written s. His marked e and o carry one small mark under the letter: a ring (be̥ncir, U+0325), a v
(bie̬lho, bo̬no, U+032C) or an arch (bìe̯, U+032F); the i of "ie" sometimes has a ring for its dot (i̊).
Pixel printouts show no dot between the letter and that mark, and the ball at the foot of the italic ſ,
which sits under the letter before it, is not a dot below either (abiſo, not abịſo).
An entry printing two heads ("dixe, dixo", "cumo e cume", "bo̬no, em proclise bõ̬") gives a row for
each; a variant ending ("xordo, -a") is not spelt out into a form of its own, and a form Leite only
queries ("deſarranjo (e deſarrãijo?)") is left out. The meaning goes out as printed, without its
bracketed notes ("trouxe (1.ª pess.)" -> trouxe); several equivalents are separated by ", ". pos comes
from a label Leite prints ("(subst.)", "(conj. e adv.)": the first), or is verb where he sends the head to
the conjugation of a verb (Grammar §§ 258–290: "De traier (284)", "Flexão do verbo ir"); otherwise empty.

latin_etymon is the Latin word the "Hist." paragraph names as the source of the head itself, also through
Portuguese or Spanish ("Do port. verso, que tem origem litteraria: lat. versu-"), and the verb's Latin for
a participle ("bestido", "squecido"); lower case, without length marks. Leite cites nouns and
adjectives by their oblique stem ("t e m p u -"), which goes out without the hyphen (tempu); letters he
puts in brackets are spelt out ("su(b)" -> sub, "vĭr(i)de-" -> viride), the hyphens and apostrophes he
puts inside a word are dropped ("de-pendēre" -> dependere, "*vĕ'clu-" -> *veclu), a reconstructed form
keeps its asterisk (*exquintiare), and of two forms of one word ("mense-, menses") the first is kept. It
is empty when the history names no single Latin word for the head: a phrase ("eccu'hac", "su(b) (il)la
umbra"), only a Portuguese, Spanish, Germanic or Arabic source, a derivation from another Mirandese or
Portuguese word ("Do thema de quedo < lat. *quetu-": the Latin is quedo's, not quedar's), a Latin word for
one element only, or only a pointer to the Grammar.

    python3 parse_leite-1901-vocabulario.py
"""
import csv
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
READINGS = HERE / "readings" / "leite-1901-vocabulario.tsv"
TARGET = HERE / "leite-1901-vocabulario.tsv"
DOUBTFUL = HERE / "leite-1901-vocabulario.doubtful.tsv"
HEADER = ["headword", "gloss", "gloss_lang", "pos", "latin_etymon"]
POS = (("subst", "noun"), ("s. m", "noun"), ("s. f", "noun"), ("masc", "noun"), ("fem", "noun"),
       ("adj", "adj"), ("adv", "adv"), ("conj", "conj"), ("prep", "prep"), ("pron", "pron"), ("num", "num"),
       ("art", "other"), ("interj", "other"), ("verbo", "verb"), ("v.", "verb"))
VERB_FORM = re.compile(r"\b(?:Flex[aã]o|F[oó]rma|[Ff][oó]rmas|Flex[oõ]es|Do|De|do) (?:do )?verbo\b")
VERB_SECTION = re.compile(r"(?:\(|§\s*)(\d{3})\b")      # "(284)", "§ 272": the conjugations are §§ 258-290
PHRASES = re.compile(r"^(?:e|ou)\s+|\bem proclise\s+|\ba par de\s+")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", (text or "").strip())


def heads(head: str) -> list[str]:
    """The words an entry's head prints: "dixe, dixo" -> both; "xordo, -a" -> xordo; ſ -> s."""
    head = nfc(head).replace("ſ", "s")
    head = re.sub(r"\s*\([^()]*\)", "", head)                  # "no̬bamente (de)", "(e deſarrãijo?)"
    pieces = [PHRASES.sub("", piece).strip(" .;:") for piece in re.split(r",\s*|\s+(?:e|ou)\s+", head)]
    found = []
    for piece in pieces:
        if not piece or piece.startswith("-") or not re.search(r"\w", piece):
            continue
        if found and piece in ("a", "as"):                       # "anci̊e̬rto, a": the feminine ending
            continue
        found.append(piece)
    return found


def gloss(text: str) -> str:
    text = nfc(text)
    text = re.sub(r"\s*\([^()]*\)|\s*\[[^\[\]]*\]", "", text)   # "trouxe (1.ª pess.)", "(284)"
    text = text.replace("«", "").replace("»", "")
    parts = [part.strip(" .;:") for part in re.split(r",\s*|;\s*", text)]
    return ", ".join(part for part in parts if part and not part.startswith("-"))


def pos(label: str, note: str, source: str) -> str:
    label = nfc(label).lower()
    for mark, tag in POS:
        if label.startswith(mark):
            return tag
    if VERB_FORM.search(nfc(note)):
        return "verb"
    sections = [int(n) for n in VERB_SECTION.findall(nfc(note) + " " + nfc(source))]
    return "verb" if sections and all(258 <= n <= 290 for n in sections) else ""


def latin(form: str) -> str:
    form = nfc(form).lower()
    form = re.split(r",\s*", form)[0]                 # "mense-, menses" -> mense-
    form = re.sub(r"[()\[\]]", "", form)              # su(b) -> sub
    form = re.sub(r"(?<=\w)['’-](?=\w)", "", form)    # de-pendēre, *vĕ'clu- -> one word
    form = form.rstrip("-").strip()
    plain = "".join(c for c in unicodedata.normalize("NFD", form) if not unicodedata.combining(c))
    return plain if re.fullmatch(r"\*?[a-z]+", plain) else ""   # one word, Latin letters only


def main() -> None:
    with READINGS.open(encoding="utf-8") as stream:
        entries = list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
    rows: dict[bool, list[tuple[str, ...]]] = {False: [], True: []}
    for entry in entries:
        meaning, source = gloss(entry["gloss"]), latin(entry["latin"])
        tag = pos(entry["pos"], entry["note"], entry["source"])
        for form in heads(entry["head"]):
            rows[entry["unsure"] == "1"].append((form, meaning, "pt" if meaning else "", tag, source))
    for path, found in ((TARGET, rows[False]), (DOUBTFUL, rows[True])):
        unique = list(dict.fromkeys(found))
        with path.open("w", encoding="utf-8", newline="") as out:
            writer = csv.writer(out, delimiter="\t", quoting=csv.QUOTE_NONE, quotechar=None, lineterminator="\n")
            writer.writerow(HEADER)
            writer.writerows(unique)
        print(f"{path.name}: {len(unique)} rows, {len({row[0] for row in unique})} headwords, "
              f"{sum(1 for row in unique if row[4])} with a Latin source")


if __name__ == "__main__":
    main()
