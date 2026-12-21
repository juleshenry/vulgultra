#!/usr/bin/env python3
"""dicod'Òc (Lo Congrès permanent de la lenga occitana) → the gsc tables:

    gsc/dicodoc-2026-gascon.tsv   oc-fr rows of Per Noste and Rei Bèthvéder
    gsc/dicodoc-2026-aranes.tsv   Spanish–Aranese (Vergés) and Catalan–Aranese, reversed
    gsc/dicodoc-2026-palay.tsv    Palay, Dictionnaire du béarnais et du gascon modernes

The crawl of the site mixes varieties in one search (the oc-fr pages hold Gascon, Lengadocian,
Provençal and Vivaro-Alpine rows), so its raw pages sit in one place,
`../oc/raw/scrape-dicodoc/`, and one parser reads them: `../oc/parse_dicodoc-2026.py`, which this
runs with the argument `gsc`. See that file for the reading rules.

    python3 data/sources/glossaries/gsc/parse_dicodoc-2026.py
"""

import runpy
import sys
from pathlib import Path

sys.argv = [sys.argv[0], "gsc"]
runpy.run_path(str(Path(__file__).resolve().parent.parent / "oc" / "parse_dicodoc-2026.py"), run_name="__main__")
