#!/usr/bin/env python3
"""A. and G. Pellizzer, *Vocabolario del dialetto di Rovigno d'Istria*, Centro di Ricerche Storiche
Rovigno (Collana degli Atti 10), Trieste–Rovigno 1992, 2 vols., 1,140 pp.

    raw/RovignoAtti-10-1992_djvu.txt   archive.org's OCR text of https://archive.org/details/RovignoAtti-10-1992
    raw/crsrv_pellizzer_1992_vocabolario.pdf   the same scan with Adobe's OCR layer, as the Centro gives it
                                       away: https://crsrv.org/PDF/Collana-degli-Atti/
                                       Antonio-Pellizzer-Giovanni-Pellizzer-Vocabolario-del-dialetto-di-Rovigno-d-Istria.pdf

Entry grammar (the source's own):
    headword pos [(forms)] - 1. Gloss, gloss: example, translation. Anche variant. 2. Gloss ...
        * etymology.
    headword pos - V. other.   /   headword pos - Lo stesso che other.
Rows: the headword with the first sentence of each numbered sense (the Italian meaning; examples and
notes come after it). "V. X" and "Lo stesso che X" entries take X's meanings when X is a headword.
Spelling repairs to the headwords. Both OCRs read the print's ʃ (voiced s) as f, now and then as j,
J or a capital S. The headwords are set in bold roman, where ʃ descends below the line and f does not,
so crs_vocab.scan_headwords() looks under each headword line of the PDF's page images and puts ʃ where
there is ink below the baseline at an f/s/S/j/J; the text's headword takes those ʃ by lining the two
OCRs up. A headword the PDF's OCR does not give recognisably falls back to crs_vocab.f_to_esh (an f
that lines up with an s, z, g or c of the Italian gloss is ʃ). The text OCR also reads the print's
oû (Pellizzer's diphthong, as in oûn 'one') as "où" every time; headwords get oû back, and lose the
OCR's other slips (clean_head: "]" for final l, "/" or "fS" for ʃ, "@" for û, a closing "!").
Optional letters in brackets, fidièl(e), are left out.

    .venv/bin/python3 parse_pellizzer-1992-rovigno.py      (needs PyMuPDF, for the page images)
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crs_vocab as cv  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "raw", "RovignoAtti-10-1992_djvu.txt")
SCAN = os.path.join(HERE, "raw", "crsrv_pellizzer_1992_vocabolario.pdf")
OUT = os.path.join(HERE, "pellizzer-1992-rovigno.tsv")
FIRST_LINE = 1560            # the entries start at "abà s.m." (line 1563 of the OCR text)

POS = (r"(?:s\.\s?[mf]\.?(?:\s?(?:e|o)\s?[mf]\.)?(?:\s?pl\.)?|agg\.(?:\s?(?:e|o)\s?s\.\s?[mf]\.)?|"
       r"v\.\s?(?:tr|intr|rifl|impers)\.(?:\s?(?:e|o)\s?(?:tr|intr|rifl)\.)?|avv\.|prep\.|cong\.|"
       r"inter\.|escl\.|pron\.(?:\s?\w+\.)?|num\.(?:\s?\w+\.)?|art\.(?:\s?\w+\.)?|loc\.\s?\w+\.|"
       r"s\.\s?m\.\s?pl\.|s\.\s?f\.\s?pl\.|part\.\s?pass\.)")
ENTRY = re.compile(r"^(?P<hw>[^\W\d][^\s,;:.]*(?:\s[^\W\d][^\s,;:.]*){0,3}?)\s(?P<pos>" + POS +
                   r"(?:\s?e\s?" + POS + r")?)\s*(?:\((?P<forms>[^)]*)\))?\s*[-–—]\s*(?P<rest>.+)")
POS_OF = [("v.", "verb"), ("s.", "noun"), ("agg", "adj"), ("avv", "adv"), ("prep", "prep"),
          ("cong", "conj"), ("pron", "pron"), ("num", "num"), ("inter", "other"), ("escl", "other"),
          ("art", "other"), ("loc", "other"), ("part", "adj")]


def clean_head(hw):
    """The text OCR's misreadings inside headwords (each checked against the scan)."""
    hw = hw.replace("où", "oû").replace("o@", "oû").replace("@", "û").replace("oU", "oû")
    hw = re.sub(r"fS|SJ|S/|/ʃ|ʃ/|jʃ|ʃj|/", "ʃ", hw)        # one ʃ read as two signs
    hw = re.sub(r"[jJ]", "ʃ", hw)                           # Rovigno writes no j
    hw = re.sub(r"\]$", "l", hw)                            # dantiè] = dantièl
    hw = hw.replace("Qu", "qu").replace("gQ", "gq").replace("(0)", "(o)")
    hw = re.sub(r"\([^)]*\)", "", hw)                       # optional letters: fidièl(e) -> fidièl
    return hw.strip(" !®")


def main():
    entries = []
    for p in cv.paragraphs(SRC, FIRST_LINE):
        m = ENTRY.match(p)
        if not m:
            continue
        hw = m.group("hw").strip()
        if len(hw) > 40 or (hw[0].isupper() and hw[0] != "S"):
            continue                    # lower-case headwords only; an initial S is the OCR's ʃ
        pos = next((v for k, v in POS_OF if m.group("pos").replace(" ", "").startswith(k)), "")
        rest = re.sub(r"^\([^)]*\)\s*[-–—]\s*", "", m.group("rest"))     # "s.m. - (pl. -di) - Gloss"
        mv = re.match(r"(?:V\.|Lo stesso che|Vedi)\s+([^\s.,;]+)", rest)
        entries.append({"hw": hw, "pos": pos, "vezi": mv.group(1) if mv else None,
                        "glosses": [] if mv else cv.senses(rest)})
    first = {}
    for e in entries:
        if e["glosses"] and e["hw"] not in first:
            first[e["hw"]] = e
    scan = cv.ScanIndex(cv.scan_headwords(SCAN))
    rows, via, by_scan, by_gloss = [], 0, 0, 0
    for e in entries:
        gl = e["glosses"]
        if e["vezi"]:
            t = first.get(e["vezi"])
            if not t:
                continue
            gl = t["glosses"]
            via += 1
        hw = clean_head(e["hw"])
        head = scan.apply(hw)
        if head is None:
            head = cv.f_to_esh(hw, gl)
            by_gloss += head != hw
        else:
            by_scan += head != hw
        if re.match(r"S[a-zàèìòùʃ]", head):  # both OCRs gave S: ʃ if it stands for an Italian z or g
            alt = cv.f_to_esh("f" + head[1:], gl, letters="zg")
            if alt.startswith("ʃ"):
                head = "ʃ" + head[1:]
        for g in gl:
            rows.append((cv.norm(head), cv.norm(g), "it", e["pos"]))
    rows = cv.write(OUT, rows)
    print(f"{len(entries)} entries ({via} 'V.'/'Lo stesso che' resolved); {len(rows)} rows, "
          f"{len({r[0] for r in rows})} headwords, {sum('ʃ' in r[0] for r in rows)} rows with ʃ "
          f"(entries mended by the scan {by_scan}, by the gloss {by_gloss}) "
          f"-> {os.path.basename(OUT)}", file=sys.stderr)


if __name__ == "__main__":
    main()
