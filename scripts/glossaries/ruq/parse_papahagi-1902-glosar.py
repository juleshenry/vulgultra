#!/usr/bin/env python3
"""P. N. Papahagi, *Megleno-Românii*, partea II (Analele Academiei Române, 1902), "Glosar": PDF pages
52–134 (the book's pp. 51–133; the entries run from PDF p. 53 to p. 134), Megleno-Romanian -> Romanian,
from readings of the page images:

    raw/papahagi_1902_megleno-romanii.pdf   archive.org pericle-papahagi-megleno-romanii-1902 (digibuc.ro scan)
    readings/papahagi-1902-glosar.tsv       every entry read by eye from the page images (300 dpi, pages
        straightened; each column cut in two and enlarged, then the first line of every entry cut out
        and enlarged again): id (PDF page, column, entry number), head, part of speech, Romanian
        meaning, the Aromanian form (Arom.), pointer (vedi), latin (the Latin source, where the book
        names one), note, unsure, second, checked. Every head was read twice, by two readers working
        apart from the two kinds of image; where they differed, or where one of them was unsure of a
        letter, a third reader looked at the head enlarged again, letter by letter. `second` is the second
        reading where it differs from the first; `checked` the settled head where it differs from the
        first reading; `unsure` is 1 for heads the third look could not settle, and for heads printed with
        a letter the entry itself contradicts (a turned u/n: "Căpestru" is printed right, "Sncală" with
        a turned u).

->  papahagi-1902-glosar.tsv             headword  gloss  gloss_lang  pos  latin_etymon
    papahagi-1902-glosar.doubtful.tsv    the same for the heads marked unsure
    ../rup/papahagi-1902-cognates.tsv    the Aromanian words Papahagi names in an entry ("Arom. țir"), with
                                         the entry's meaning

The book names a Latin source twice ("Cărcĭùn ... vine din lt. calationem"; "Mastic ... [lat. mesticare
kaulen]", after Weigand); latin_etymon is empty elsewhere.

Heads keep Papahagi's letters as printed (p. 52: "a, ă, b, c, d, ḑ (dz), e, ę, f, g, h, i, î, j, l, ļ,
m, m̃, n, ñ, o, ǫ, p, r, s, ș, t, ț, u, v, ṽ, x, z"): ę ǫ ḑ ļ have a hook below; the stress accent
(grave, "Bisę̀rică") and the breve of ĭ ŭ ("Biļĭùc") are kept; his ş ţ are written ș ț, his apostrophe
’. Some heads come from Weigand's *Vlacho-Meglen* in Weigand's spelling ("Dao̯spretsi", o with an arc
below; "Zăcłumburès", Weigand's ł); they are kept as printed. Every head is capitalised in the print;
it goes out with a small first letter. Left out: heads that are names (part of speech "n. pr.", or the
meaning is "n. de câne", "n. de loc", "nume de vacă" ...), heads still holding a capital (names:
"Săm-Todre", "Zǫna-Ghĭulizara"; but "vaca-Dòmnuluĭ", "the Lord's cow", is kept), heads printed with a
space, and the letters heading a section ("Ḑ se pronunță dz").

The meanings are in the Romanian spelling of 1902, which the gloss column writes in today's: ó é for
oa ea ("mórte", "unéltă"), ě ĕ for ă ("pěr"), sc before e i for șt ("scire"), ḑ for z ("Dumneḑeŭ"),
ĭ ŭ for i u ("ochĭ", "rěŭ"; ŭ after a diphthong's i is dropped: "obiceiŭ" -> obicei), the grave of a
verb's last vowel ("a lovì") dropped. An entry gives a row per meaning, the meanings being what stands
between ";" and ",": a piece with a page number, an example ("~", "="), a definition of more than four
words, or a clause ("care ...", "când ...") is left out, and so are the category meanings "nume de
plantă", "fel de arbore", "termin de joc" (they would match the wrong word). A meaning Papahagi gives
in French ("fr. chiquenaude", "pěrul subțire, fr. poil") goes out as French, one in German ("întunec,
germ. blende") as German, and so do the German meanings he copies from Weigand without a label
("Șongie Steigbügel", marked so by the readers); meanings labelled in other languages are left out. A
pointer ("Căciulă, vedi căciuă") takes the meanings of the entry it points to. Verbs are glossed, as
they are headed, in the first person present.

The Aromanian table takes the single-word forms after "Arom." ("Arom. cĭulescu", "covă și cuvă"), not
"idem" nor phrases nor the places named with them ("căloare Avela, căroare Vlaho-Clisura, Bitolia"),
with the entry's meanings: Papahagi names the Aromanian word for the same thing, which is the cognate
more often than not but not always ("Bręg = suiș. Arom. gĭug").

    python3 parse_papahagi-1902-glosar.py
"""
import csv
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE if (HERE / "readings").is_dir() else HERE.parents[2] / "data" / "sources" / "glossaries" / "ruq"
READINGS = ROOT / "readings" / "papahagi-1902-glosar.tsv"
TARGET = ROOT / "papahagi-1902-glosar.tsv"
DOUBTFUL = ROOT / "papahagi-1902-glosar.doubtful.tsv"
COGNATES = ROOT.parent / "rup" / "papahagi-1902-cognates.tsv"
HEADER = ["headword", "gloss", "gloss_lang", "pos", "latin_etymon"]
LETTERS = str.maketrans({"ş": "ș", "Ş": "Ș", "ţ": "ț", "Ţ": "Ț", "'": "’"})


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", unicodedata.normalize("NFC", (text or "").strip()).translate(LETTERS))


def bare(head: str) -> str:
    """A head without its accents and closing marks, to find the entry a pointer names."""
    head = unicodedata.normalize("NFD", nfc(head).lower())
    head = re.sub("[\u0300\u0301]", "", head)
    return unicodedata.normalize("NFC", head).strip(" .,;:!?")


def spellings(head: str) -> list[str]:
    """The forms a printed head stands for."""
    head = nfc(head).split(",")[0].strip(" .,;:!?")
    if not head or head == "-" or " " in head or "?" in head or not re.search(r"\w", head):
        return []
    optional = re.fullmatch(r"(.*)\(([^()]+)\)(.*)", head)
    found = [optional.group(1) + optional.group(3), optional.group(1) + optional.group(2) + optional.group(3)] if optional else [head]
    out = []
    for form in found:
        form = form[:1].lower() + form[1:]
        rest = re.sub(r"-D[oò]mnulu[ĭi]$", "", form)              # "vaca-Dòmnuluĭ": the Lord's, not a name
        if form and not any(ch.isupper() for ch in rest) and len(form.strip("-’")) > 1:
            out.append(nfc(form))
    return out


def part_of_speech(pos: str) -> str:
    pos = nfc(pos).lower()
    for pattern, name in ((r"vb", "verb"), (r"(?:s|sm|sf|sn|spl|sb|m|f)\b", "noun"), (r"adj", "adj"),
                          (r"(?:adv|loc\.\s*adv)", "adv"), (r"pr(?:on)?\b", "pron"), (r"num", "num"),
                          (r"prep", "prep"), (r"conj", "conj"), (r"(?:interj|prefix)", "other")):
        if re.match(pattern, pos):
            return name
    return ""


NAME_POS = re.compile(r"^n\.\s*pr", re.IGNORECASE)
NAME = re.compile(r"^(?:n\.|nume)\s*(?:de\s+)?(?:pr|propr|prop|câ|că|ca[lt]|capr|cățe|vac|oi|oaie|bo|ta|loc|pers|"
                  r"fnt|fântân|munte|sat|om|bărbat|fem|băiat|fat|izvor|rîu|râu|dealu|deal)", re.IGNORECASE)
CATEGORY = re.compile(r"^(?:n\.\s|nume\b|fel\b|un fel\b|termin\b|cuv\.|cuvînt\b|cuvânt\b|formul|joc\b|numirea\b|numele\b|"
                      r"(?:nom|gen|dat|acus|ac|voc)\.\s)", re.IGNORECASE)   # "Dat. de la io": a case, not a meaning
CLAUSE = re.compile(r"^(?:care|cari|carĭ|când|cînd|unde|ca să|pentru|adecă|adică|numit|numită|cu care|în care|"
                    r"de care|pe care|din care|ce se|ce |după|se dice|se zice|v\.|vedi|vezi|cf\.)\b", re.IGNORECASE)
LABEL = re.compile(r"^(?:fig|pl|sing|dim|arom|wgd|pap|lit|neol|neologism|tc|tk|gr|bg|bulg|turc)\.\s*", re.IGNORECASE)


def modern(text: str) -> str:
    """Romanian of 1902 in today's spelling."""
    text = unicodedata.normalize("NFD", nfc(text))
    text = text.replace("\u0300", "")                           # "a lovì", "cafeà"
    text = unicodedata.normalize("NFC", text)
    text = text.replace("ó", "oa").replace("Ó", "Oa").replace("é", "ea").replace("É", "Ea")
    text = re.sub("[ěĕ]", "ă", text).replace("Ě", "Ă").replace("ḑ", "z").replace("Ḑ", "Z")
    text = re.sub(r"(?<=[aeiouăâî]i)ŭ\b", "", text)          # "obiceiŭ", "usturoiŭ", "pipăiŭ"
    text = re.sub(r"(?<=[bcdfghjklmnprstvzșț])ŭ\b", "", text)   # "turnŭ"
    text = text.replace("ŭ", "u").replace("ĭ", "i").replace("Ĭ", "I")
    text = re.sub(r"(?<!\bo)sc(?=[ei])", "șt", text).replace("’", "-")   # but "osciorul" (os + -cior) stays
    return text


FOREIGN = re.compile(r"^(fr|germ|gr|tc|tk|it|lat)\.\s*")
LANGUAGES = {"fr": "fr", "germ": "de"}                          # other labelled meanings are left out
GERMAN = re.compile(r"german gloss|given in german|gloss is (?:\w+’s )?german", re.IGNORECASE)


def meanings(text: str, language: str = "ro") -> list[tuple[str, str]]:
    """(meaning, language) pieces of the gloss column; `language` is the gloss's own, "de" for Weigand's."""
    text = nfc(text)
    if not text or text.strip(" .") == "?":
        return []
    m = FOREIGN.match(text)
    if m:
        if m.group(1) not in LANGUAGES:
            return []
        text, language = text[m.end():], LANGUAGES[m.group(1)]
    text = re.sub(r"\([^()]*\)|\[[^\[\]]*\]", "", text)
    if NAME.match(text.strip()):
        return []
    found = []
    for sense in re.split(r";", text):
        dropped = False                                         # "n. de plantă, de capre": the rest qualifies it
        for index, piece in enumerate(sense.split(",")):
            piece, label = piece.strip(), FOREIGN.match(piece.strip())
            if label:                                           # "pěrul subțire, fr. poil"; "întunec, germ. blende"
                if label.group(1) not in LANGUAGES:
                    continue
                piece = piece[label.end():].strip(" «»\"")
            piece_language = LANGUAGES[label.group(1)] if label else language
            piece = LABEL.sub("", piece.strip(" .:!?"))
            piece = re.sub(r"^(?:\d+\.|[a-z]\))\s*", "", piece).strip(" .:!?")
            piece = re.sub(r"\s+etc$", "", piece)
            if not piece or piece == "etc" or re.search(r"[\d=~∾|]", piece) or "?" in piece:
                continue
            if (dropped and re.match(r"(?:de|din|cu|la|pe|în|pentru|ce|și)\s", piece)) or (index and piece.startswith("de ")):
                continue                                        # "plata pentru încununare, de încununare"
            if len(piece.split()) > 4 or CLAUSE.match(piece) or CATEGORY.match(piece) or piece.endswith("-") or piece.startswith("-"):
                dropped = True
                continue
            if any(ch.isupper() for ch in piece[1:]) and piece_language == "ro":   # "Maica Domnuluĭ" is kept; "Vardar" not
                if not re.fullmatch(r"[A-ZĂÎÂȘȚ][^A-Z]*(?: [A-ZĂÎÂȘȚ][^A-Z]*)*", piece):
                    continue
            if piece[:1].isupper() and len(piece.split()) == 1 and piece_language == "ro" and piece.lower() != piece:
                piece = piece[:1].lower() + piece[1:] if not re.match(r"^[A-ZĂÎÂȘȚ][a-zăîâșț]+ [A-Z]", piece) else piece
            found.append((modern(piece) if piece_language == "ro" else piece, piece_language))
    return list(dict.fromkeys(found))


def senses_of(entry: dict) -> list[tuple[str, str]]:
    """An entry's meanings; a gloss the readers marked as Weigand's German ("Steigbügel") goes out as German."""
    return meanings(entry["gloss"], "de" if GERMAN.search(entry["note"]) else "ro")


def aromanian(text: str) -> list[str]:
    """The single-word Aromanian forms an entry names."""
    forms = []
    for note in nfc(text).split("|"):
        note = re.sub(r"\[[^\]]*\]|\([^)]*\)", "", note).strip(" .;:")
        if re.search(r"[\s,]", note):                           # "căloare Avela, căroare Vlaho-Clisura, Bitolia"
            note = re.sub(r"(?<![\w’-])[A-ZĂÎÂȘȚ][\w’-]*", "", note)
        for form in re.split(r",\s*|\s+și\s+|\s+saŭ\s+|\s+sau\s+", note):
            form = form.strip(" .;:!")
            if (form and form.lower() not in {"idem", "id", "la fel"} and " " not in form and not form.startswith("-")
                    and re.fullmatch(r"[^\W\d_][^\W\d_'’-]*", form) and re.search(r"[aeiouăâîåęǫ]", form, re.IGNORECASE)):
                forms.append(form[:1].lower() + form[1:])
    return forms


def write(path: Path, found: list[tuple[str, ...]]) -> None:
    unique = list(dict.fromkeys(found))
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", quoting=csv.QUOTE_NONE, lineterminator="\n")
        writer.writerow(HEADER)
        writer.writerows(unique)
    print(f"{path.relative_to(ROOT.parent)}: {len(unique)} rows, {len({row[0] for row in unique})} headwords")


def main() -> None:
    with READINGS.open(encoding="utf-8") as stream:
        entries = list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
    by_head: dict[str, list[dict]] = {}
    for entry in entries:
        by_head.setdefault(bare(entry["checked"] or entry["head"]), []).append(entry)
    rows: dict[bool, list[tuple[str, ...]]] = {False: [], True: []}
    cognates: list[tuple[str, ...]] = []
    for entry in entries:
        head = entry["checked"] or entry["head"]
        if re.match(r"^(?:se pronun|la începutul)", nfc(entry["gloss"]), re.IGNORECASE) or NAME_POS.match(nfc(entry["pos"])):
            continue                                            # "Ḑ se pronunță dz"; "n. pr."
        senses = senses_of(entry)
        if not senses and entry["see"] and not NAME.match(nfc(entry["gloss"])):
            for target in by_head.get(bare(entry["see"]), []):
                if target is not entry:
                    senses += senses_of(target)
        pos = part_of_speech(entry["pos"])
        latin = nfc(entry.get("latin", ""))
        for form in spellings(head):
            for gloss, language in dict.fromkeys(senses):
                rows[entry["unsure"] == "1"].append((form, gloss, language, pos, latin))
        if spellings(head) and entry["unsure"] != "1":
            for form in aromanian(entry["arom"]):
                for gloss, language in dict.fromkeys(senses):
                    cognates.append((nfc(form), gloss, language, pos, ""))
    write(TARGET, rows[False])
    write(DOUBTFUL, rows[True])
    write(COGNATES, cognates)


if __name__ == "__main__":
    main()
