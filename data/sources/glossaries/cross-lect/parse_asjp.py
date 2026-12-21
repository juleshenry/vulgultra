#!/usr/bin/env python3
"""ASJP (Wichmann, Holman, Brown et al.; lexibank/asjp CLDF v21.1) → one table per lect.

Reads `raw/asjp/{forms,languages,parameters}.csv`, the CLDF files of
https://github.com/lexibank/asjp at tag v21.1 (September 2026), untouched.
Each Romance doculect has the 40-item ASJP list (some have up to 100 items),
each form in ASJPcode, the database's own coarse transcription (`kuoN`, `Zinuak`:
capitals and digits are sound classes, `N` = ŋ, `L` = ʎ, `Z` = ʒ, `3` = ə, `7` = ʔ).
The headword is the form as ASJP gives it (`Value`); it is neither a spelling nor
IPA, hence the `.asjpcode.tsv` name. The gloss is ASJP's English concept name
(without the `*` that marks the 40 core items); no part of speech.

Writes `../{lect}/asjp-2026.asjpcode.tsv` for each lect in `LECT`. Left out: Latin,
Fala, Nones (Val di Non), Neapolitan-Calabrese, Lingua Franca, the creoles.

    python3 data/sources/glossaries/cross-lect/parse_asjp.py
"""

from __future__ import annotations

import csv
import unicodedata
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "asjp"
OUT = HERE.parent
NAME = "asjp-2026.asjpcode.tsv"

# ASJP doculect → lect. Gallurese and Sassarese go with Corsican, as in Glottolog.
LECT = {
    "ARAGONESE": "an", "ARPITAN": "frp", "ASTURIAN": "ast",
    "BALEAR_CATALAN": "ca", "CATALAN": "ca", "CATALAN_2": "ca", "CATALAN_3": "ca", "VALENCIAN": "ca",
    "CORSICAN": "co", "GALLURESE_SARDINIAN": "co", "SASSARESE": "co",
    "DALMATIAN": "dlm", "ISTRIOT": "ist",
    "EMILIANO_CARPIGIANO": "eml", "EMILIANO_FERRARESE": "eml", "EMILIANO_REGGIANO": "eml",
    "FRENCH": "fr", "FRENCH_2": "fr", "FRENCH_CAJUN": "fr",
    "FRIULIAN": "fur", "GALICIAN": "gl",
    "GASCON": "gsc", "OCCITAN_ARANESE": "gsc", "LANGUEDOCIEN": "oc",
    "ITALIAN": "it", "ITALIAN_2": "it", "ITALIAN_GROSSETO_TUSCAN": "it",
    "JUDEO_ESPAGNOL": "lad",
    "LIGURIAN_GENOESE": "lij", "LIGURIAN_RAPALLO": "lij", "LIGURIAN_STELLA": "lij",
    "LOMBARD_BERGAMO": "lmo", "LOMBARD_PLESIO": "lmo",
    "MIRANDESE": "mwl",
    "NONES_FASSANO": "lld", "NONES_GARDENESE": "lld",
    "PIEMONTESE_1": "pms", "PIEMONTESE_2": "pms", "PIEMONTESE_BARBANIA": "pms",
    "PIEMONTESE_CARMAGNOLA": "pms", "PIEMONTESE_LANZO_TORINESE": "pms", "PIEMONTESE_VERCELLESE": "pms",
    "PORTUGUESE": "pt", "PORTUGUESE_2": "pt",
    "ROMAGNOL": "rgn", "ROMAGNOL_2": "rgn", "ROMAGNOL_RAVENNATE": "rgn",
    "ROMANIAN": "ro", "ROMANIAN_2": "ro", "ROMANIAN_3": "ro", "ROMANIAN_MEGLENO": "ruq",
    "ROMANSH_GRISHUN": "rm", "ROMANSH_SURMIRAN": "rm", "ROMANSH_SURSILVAN": "rm", "ROMANSH_VALLADER": "rm",
    "SARDINIAN": "sc", "SARDINIAN_CAMPIDANESE": "sc", "SARDINIAN_LOGUDARESE": "sc",
    "SICILIAN_UnnamedInSource": "scn", "SPANISH": "es", "SPANISH_2": "es",
    "TURIA_AROMANIAN": "rup", "VLACH": "rup",
    "WALLOON": "wa", "WALLOON_2": "wa",
}


def main() -> None:
    with (RAW / "parameters.csv").open(encoding="utf-8") as stream:
        concept = {row["ID"]: row["Name"].lstrip("*") for row in csv.DictReader(stream)}
    rows: dict[str, list] = defaultdict(list)
    doculects: dict[str, set] = defaultdict(set)
    with (RAW / "forms.csv").open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            lect = LECT.get(row["Language_ID"])
            value = unicodedata.normalize("NFC", (row["Value"] or "").strip())
            if not lect or not value or value in {"XXX", "?"} or "\t" in value:
                continue
            rows[lect].append((value, concept[row["Parameter_ID"]], "en", ""))
            doculects[lect].add(row["Language_ID"])
    for lect, found in sorted(rows.items()):
        out = sorted(set(found), key=lambda row: (row[1].lower(), row[0]))
        folder = OUT / lect
        folder.mkdir(exist_ok=True)
        with (folder / NAME).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
            writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
            writer.writerows(out)
        print(f"{lect}/{NAME}", len(out), "rows,", len({row[0] for row in out}), "headwords;",
              ", ".join(sorted(doculects[lect])))


if __name__ == "__main__":
    main()
