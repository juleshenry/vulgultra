#!/usr/bin/env python3
"""Modern Picard word lists, as the PicardIA project gathered them on Hugging Face
(https://huggingface.co/PicardIA, each dataset a PDF or CSV and a README naming where it came from;
downloaded 28 December 2026 to raw/picardia/{dataset}/). One table per work, glosses in French:

  lecointe-1988-cultivateur.tsv    Arthur Lecointe, *Lexique du cultivateur picard*, Eklitra 49, Amiens 1988
                                   (Santerre, Somme). "HEAD : pos." then the meaning, up to its first example
                                   (": -") or cross-reference ("V. ..."); ";" and "," separate senses.
  estaires-2026-patois.tsv         Le patois d'Estaires (Nord), estaires.com/patois.htm: "PICARD,,français".
  agence-picard-2025-informatique.tsv  *Dictionnaire du vocabulaire de l'informatique en picard* (2025):
                                   French, Picard, [part of speech].
  vermandois-2002-glossaire.tsv    *Glossaire des mots picards, termes et expressions encore en usage dans le
                                   Vermandois* (Saint-Quentin; PDF of 2002): "Head, meaning."
  chesdiseux-2026-argot.tsv        *Ech picard il ergote-ti?* (ches.diseux.free.fr/vrac/pic_arg.htm): Picard
                                   words of argot, "Head pos. : meaning. [source]".
  chesdiseux-2026-viux-francais.tsv  *Viux français ou viux picard?* (ches.diseux.free.fr/vrac/anc_fr.htm):
                                   Old French, French, Picard, French; the Picard word and its French meaning.
Left out: the school vocabulary (ecole() reads it; the same book is arlp-2018-ecole.tsv already), the proverbs (In passant pa Auno), the phrase book (La voix du ch'ti), Nicot's 1606 Picard words
(Ech Thresor), the textbook Je parle picard (prose), the bird names (two columns the text layer
interleaves), the Ch'ti dictionaries (Tiot diqchionnaire: three columns run together; Petit lexique: no
text layer) and the old books already read from archive.org.

    .venv/bin/python3 -I parse_picardia-2026.py
"""
from __future__ import annotations

import csv
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "picardia"
POS = {"v": "verb", "v.a": "verb", "v.n": "verb", "v.r": "verb", "v.pr": "verb", "vv": "verb", "vt": "verb", "vi": "verb",
       "s.m": "noun", "s.f": "noun", "n.m": "noun", "n.f": "noun", "m": "noun", "f": "noun", "n": "noun", "nm": "noun",
       "nf": "noun", "s.m.p": "noun", "s.f.p": "noun", "s.m.pl": "noun", "s.f.pl": "noun", "adj": "adj", "a": "adj",
       "adv": "adv", "loc": "", "exp": "", "int": "intj", "interj": "intj", "prép": "prep", "prep": "prep", "conj": "conj",
       "pron": "pron", "n/adj": "noun"}


def pos_of(label: str) -> str:
    label = label.strip(" .[]").lower().replace(" ", "")
    return POS.get(label, POS.get(label.split(".")[0], ""))


def text_of(pdf: Path, layout: bool = False) -> str:
    return subprocess.run(["pdftotext", "-enc", "UTF-8"] + (["-layout"] if layout else []) + [str(pdf), "-"],
                          capture_output=True, text=True, check=True).stdout


ARTICLES = r"^(?:in|inne|ine|eune|un|ech|el|l'|ches|chés|des|du|eul|em|min|s'|ed)\s+"


def head_of(text: str) -> str:
    text = re.sub(r"\s+", " ", text.replace("’", "'")).strip(" .,;:")
    capitals = re.search(r"[A-ZÀ-ÝŒ][A-ZÀ-ÝŒ'’\-]+(?: [A-ZÀ-ÝŒ][A-ZÀ-ÝŒ'’\-]+)*", text)
    if capitals and not text.isupper() and len(capitals.group(0)) > 1:   # in ATTIGOT, ARNOUV'LER ches lits
        text = capitals.group(0)
    text = re.sub(ARTICLES, "", text, flags=re.I) if len(text.split()) > 1 else text
    return text.lower() if text.isupper() or (text[:1].isupper() and text[1:].islower()) else text


def senses(text: str) -> list[str]:
    text = re.sub(r"\([^()]*\)|\[[^\[\]]*\]", " ", text)
    return [s.strip(" .;:,") for s in re.split(r"\s*;\s*", text) if s.strip(" .;:,")]


def word_like(head: str) -> bool:
    letters = re.sub(r"[^a-zà-ÿœ]", "", head.lower())
    return (len(letters) >= 2 and len(head.split()) <= 3 and not re.search(r"[\d=/@]", head)
            and not head.endswith(("'", "’")))


def lecointe() -> list[tuple[str, str, str]]:
    rows, head, pos, meaning = [], None, "", []
    lines = text_of(RAW / "Lexique_du_cultivateur_picard" / "pdf.pdf").splitlines()

    def flush():
        if head and meaning:
            text = " ".join(meaning)
            text = re.split(r"\s:\s*-|\s-\s|^-\s|\sV\.\s|\.\s+[A-ZÉ]", text)[0]
            for sense in senses(text):
                if len(sense.split()) <= 8:
                    rows.append((head, sense, pos))

    for line in lines:
        line = line.strip()
        match = re.match(r"^([A-ZÀÂÄÇÉÈÊËÎÏÔÖÙÛÜŒ'’ \-]{2,40}?)\s*:\s*((?:[a-zé]+\.\s*){1,3}|loc\..*|int\.?)?\s*$", line)
        if match and not re.match(r"^-\s*\d", line):
            flush()
            head, pos, meaning = head_of(match.group(1)), pos_of(match.group(2) or ""), []
            continue
        if head is None or not line or re.match(r"^-\s*\d+\s*-$", line):
            continue
        if line.startswith("-") or line.startswith("Dicton"):
            flush()
            meaning, head = [], None   # the examples and their translations follow: nothing more till the next head
            continue
        if not meaning or not re.search(r"[.:]$", meaning[-1]):
            meaning.append(line)
    flush()
    return rows


def estaires() -> list[tuple[str, str, str]]:
    rows = []
    with (RAW / "patois_Estaires" / "csv.csv").open(encoding="utf-8") as stream:
        for fields in csv.reader(stream):
            if len(fields) >= 3 and fields[0].strip() and fields[2].strip():
                printed = re.sub(r"\s+", " ", fields[0].replace("’", "'")).strip(" !?.")
                capitals = re.search(r"[A-ZÀ-ÝŒ][A-ZÀ-ÝŒ'\-]+(?: [A-ZÀ-ÝŒ][A-ZÀ-ÝŒ'\-]+)*", printed)
                before = printed[:capitals.start()].split() if capitals else []
                after = printed[capitals.end():].strip() if capitals else ""
                if after or len(before) > 2 or any(len(word) > 4 for word in before):
                    continue   # a phrase: QUÉQU'UN de bien comm' i faut, ARNOUV'LER ches lits
                head = head_of(printed)
                if word_like(head):
                    for sense in re.split(r"\s*[,;]\s*", fields[2].split(":")[0].strip()):
                        sense = re.sub(r"\([^()]*\)", "", sense)
                        sense = re.split(r"\s+(?:ch'est\s+)?[A-ZÀ-Ý]{2,}", sense)[0].strip(" .")   # a broken line runs on
                        if sense and not sense.isupper():
                            rows.append((head, sense, ""))
    return rows


def ecole() -> list[tuple[str, str, str]]:
    rows = []
    for line in text_of(RAW / "vocabulaire_ecole_picard" / "pdf.pdf", layout=True).splitlines():
        cells = [cell.strip() for cell in re.split(r"\s{2,}", line.strip()) if cell.strip()]
        if len(cells) == 3 and re.fullmatch(r"[a-z/]{1,6}", cells[1]):
            french, pos, picard = cells
        elif len(cells) == 2 and not re.fullmatch(r"[a-z/]{1,6}", cells[1]):
            (french, picard), pos = cells, ""
        else:
            continue
        for form in re.split(r"\s*,\s*", picard):
            form = re.sub(r"\([^()]*\)", "", form).strip(" ,")
            if word_like(form) and word_like(french):
                rows.append((form, french, pos_of(pos)))
    return rows


def informatique() -> list[tuple[str, str, str]]:
    rows = []
    for line in text_of(RAW / "Vocabulaire_informatique_en_picard" / "pdf.pdf", layout=True).splitlines():
        cells = [cell.strip() for cell in re.split(r"\s{2,}", line.strip()) if cell.strip()]
        if len(cells) == 3 and cells[2].startswith("["):
            french, picard, pos = cells
            for form in re.split(r"\s*[,/]\s*", picard):
                if word_like(form):
                    for sense in re.split(r"\s*,\s*", french):
                        rows.append((form.strip(), sense.strip(), pos_of(pos)))
    return rows


def vermandois() -> list[tuple[str, str, str]]:
    rows = []
    for line in text_of(RAW / "Glossaire_des_mots_picards_termes_et_expressions" / "pdf.pdf").splitlines():
        match = re.match(r"^([A-ZÀ-Ý][^,]{0,30}?),\s+(.+?)\.?$", line.strip())
        if match and not match.group(2).isupper():
            for head in re.split(r"\s+ou\s+", re.sub(r"\([^()]*\)", "", match.group(1))):
                head = head_of(head)
                if word_like(head):
                    for sense in senses(match.group(2)):
                        if len(sense.split()) <= 8:
                            rows.append((head, sense, ""))
    return rows


def argot() -> list[tuple[str, str, str]]:
    rows = []
    for line in (RAW / "Ech_picard_il_ergote-ti" / "text.txt").read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\s*([^:]{1,40}?)\s*((?:[a-z]+\.){1,3})?\s*:\s*(.+)$", line)
        if match:
            head = head_of(match.group(1))
            if word_like(head):
                for sense in senses(match.group(3).split(". ")[0]):
                    if len(sense.split()) <= 8:
                        rows.append((head, sense, pos_of(match.group(2) or "")))
    return rows


def viux_francais() -> list[tuple[str, str, str]]:
    rows = []
    text = (RAW / "Viux_francais_ou_viux_picard" / "csv.csv").read_bytes().decode("utf-16")
    for fields in csv.reader(text.splitlines()):
        if len(fields) >= 4 and fields[2].strip() and fields[3].strip():
            for head in re.split(r"\s*,\s*", fields[2].strip()):
                head = re.sub(r"\s*\d+$", "", head).strip()
                if word_like(head) and head != "picard":
                    for sense in re.split(r"\s*[,;]\s*", fields[3].strip()):
                        sense = re.sub(r"\([^()]*\)", "", sense).strip()
                        if sense and sense != "français":
                            rows.append((head, sense, ""))
    return rows


def main() -> None:
    for name, build in (("lecointe-1988-cultivateur", lecointe), ("estaires-2026-patois", estaires),
                        ("agence-picard-2025-informatique", informatique),
                        ("vermandois-2002-glossaire", vermandois), ("chesdiseux-2026-argot", argot),
                        ("chesdiseux-2026-viux-francais", viux_francais)):
        rows = list(dict.fromkeys((h, g, p) for h, g, p in build() if h and g and h.lower() != g.lower()))
        with (HERE / f"{name}.tsv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
            writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
            for head, gloss, pos in rows:
                writer.writerow([head, gloss, "fr", pos])
        print(f"pcd/{name}.tsv: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
