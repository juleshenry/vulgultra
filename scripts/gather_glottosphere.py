#!/usr/bin/env python3
"""Gather the Romance rows of the glottosphere project's corpus into data/sources/glottosphere/.

glottosphere (the owner's sibling dictionary project) keeps in its git-ignored native-cache/
what it extracted from public dumps. This copies what bears on the daughters, keyed by
vulgultra's lect codes, so that nothing here depends on that checkout staying on disk:

  translations/{edition}.tsv  Wiktionary translation tables, read by Kaikki, from 20 editions,
                              and Wikidata's lexemes: headword, pos, sense, code, form. Only rows
                              for the 36 daughters and Latin. The English edition's tables keep
                              the six large lects too (data/sources/wikt_translations/en.tsv
                              does not), so each English sense has its forms in one place:
                              the key for modern words (TODO.md, step 6, "Then modern words").
  lexemes.tsv                 Wikidata lexemes of the daughters and Latin: code, lemma, the
                              English gloss or item label, and which of the two it is.
  panlex/{code}.tsv           PanLex words with English glosses (Extremaduran, Franco-Provençal,
                              Istro- and Megleno-Romanian): headword, gloss.
  sentences/{code}.txt.gz     Wikipedia sentences in 16 small daughters, one a line: present-day
                              running text, for frequencies and for whether a form is in use.
  wiktionary/{code}.jsonl.gz  The small daughters' own Wiktionaries: each headword and its
                              definitions in the lect itself.

Neapolitan, which glottosphere also has, is not one of the 36 and is left out.

    .venv/bin/python3 scripts/gather_glottosphere.py [--root ~/Desktop/glottosphere]
"""
import argparse
import gzip
import json
import os
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from extract_wikt_translations import CODES  # noqa: E402  the lects' codes in every edition
from vulgultra.romance_swadesh import SOURCE_LANGS  # noqa: E402

OUT = ROOT / "data" / "sources" / "glottosphere"
# The six large lects, which CODES leaves out, and ISO 639-3 codes glottosphere names files by.
CODES = CODES | {
    "fr": "fr", "fra": "fr", "es": "es", "spa": "es", "pt": "pt", "por": "pt", "it": "it", "ita": "it",
    "ro": "ro", "ron": "ro", "mo": "ro", "ca": "ca", "cat": "ca", "cos": "co", "roh": "rm",
    "lad": "lad", "lld": "lld", "lij": "lij", "fur": "fur", "frp": "frp", "pcd": "pcd", "pms": "pms",
    "mwl": "mwl", "ext": "ext", "rup": "rup", "ruo": "ruo", "ruq": "ruq", "lmo": "lmo", "scn": "scn",
    "vec": "vec", "wln": "wa", "nrf": "nrf", "oci": "oc", "glg": "gl", "arg": "an", "srd": "sc",
}
KEEP = set(SOURCE_LANGS) | {"la"}
LARGE = {"fr", "es", "pt", "it", "ro", "ca"}
# Files glottosphere names by ISO 639-3, and Wikidata's lexemes, take this stricter table: there
# nrm is Narom, a language of Sarawak, though the Wiktionary editions write Norman nrm.
ISO3 = {
    "arg": "an", "ast": "ast", "cat": "ca", "cos": "co", "dlm": "dlm", "egl": "eml", "spa": "es",
    "ext": "ext", "fra": "fr", "frp": "frp", "fur": "fur", "glg": "gl", "ist": "ist", "ita": "it",
    "lad": "lad", "lij": "lij", "lld": "lld", "lmo": "lmo", "mwl": "mwl", "nrf": "nrf", "oci": "oc",
    "pcd": "pcd", "pms": "pms", "por": "pt", "rgn": "rgn", "roh": "rm", "ron": "ro", "ruo": "ruo",
    "rup": "rup", "ruq": "ruq", "srd": "sc", "sro": "sc", "src": "sc", "scn": "scn", "vec": "vec",
    "wln": "wa", "lat": "la",
}


def lect(code: str, table: dict[str, str] = CODES) -> str | None:
    repo = table.get(code)
    return repo if repo in KEEP else None


def clean(text: str) -> str:
    return " ".join(str(text).split())


def translations(cache: Path) -> None:
    out = OUT / "translations"
    out.mkdir(parents=True, exist_ok=True)
    for path in sorted((cache / "translations").glob("*.jsonl.gz")):
        if path.name == "wikidata-lexemes.jsonl.gz":
            continue
        edition = path.name.removesuffix(".jsonl.gz")
        counts = Counter()
        with gzip.open(path, "rt", encoding="utf-8") as src, (out / f"{edition}.tsv").open("w", encoding="utf-8") as dst:
            dst.write("headword\tpos\tsense\tcode\tform\n")
            for line in src:
                entry = json.loads(line)
                senses = entry.get("s") or []
                for code, form, index in entry["t"]:
                    repo = lect(code)
                    if repo is None or not clean(form):
                        continue
                    sense = senses[index] if isinstance(index, int) and index < len(senses) else ""
                    dst.write(f"{clean(entry['w'])}\t{entry.get('p', '')}\t{clean(sense)}\t{repo}\t{clean(form)}\n")
                    counts[repo] += 1
        print(f"translations/{edition}.tsv: {sum(counts.values()):,} rows, {len(counts)} lects")


def lexemes(cache: Path) -> None:
    counts = Counter()
    with gzip.open(cache / "translations" / "wikidata-lexemes.jsonl.gz", "rt", encoding="utf-8") as src, \
            (OUT / "lexemes.tsv").open("w", encoding="utf-8") as dst:
        dst.write("code\tlemma\tkey\tkind\n")
        for line in src:
            entry = json.loads(line)
            repo = lect(entry["l"], ISO3)
            if repo is None:
                continue
            for key, kind in entry["e"]:
                dst.write(f"{repo}\t{clean(entry['w'])}\t{clean(key)}\t{kind}\n")
            counts[repo] += 1
    print(f"lexemes.tsv: {sum(counts.values()):,} lexemes in {len(counts)} lects")


def panlex(cache: Path) -> None:
    out = OUT / "panlex"
    out.mkdir(parents=True, exist_ok=True)
    for path in sorted((cache / "panlex" / "words").glob("*.tsv")):
        repo = lect(path.stem, ISO3)
        if repo is None:
            continue
        rows = [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()]
        with (out / f"{repo}.tsv").open("w", encoding="utf-8") as dst:
            dst.write("headword\tgloss\n")
            for cells in rows:
                if len(cells) >= 2 and clean(cells[0]):
                    dst.write(f"{clean(cells[0])}\t{clean(cells[1])}\n")
        print(f"panlex/{repo}.tsv: {len(rows):,} words")


def copies(source: Path, folder: str, suffix: str, skip: set[str]) -> None:
    """Copy each {code}{suffix} file in source whose code is a daughter not in skip."""
    out = OUT / folder
    out.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.glob(f"*{suffix}")):
        repo = lect(path.name.removesuffix(suffix), ISO3)
        if repo is None or repo in skip:
            continue
        shutil.copyfile(path, out / f"{repo}{suffix}")
        with gzip.open(path, "rt", encoding="utf-8") as src:
            lines = sum(1 for _ in src)
        print(f"{folder}/{repo}{suffix}: {lines:,} lines")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", type=Path,
                        default=Path(os.environ.get("GLOTTOSPHERE", Path.home() / "Desktop" / "glottosphere")))
    cache = parser.parse_args().root.expanduser() / "native-cache"
    if not (cache / "translations").is_dir():
        sys.exit(f"{cache} has no translations/: restore glottosphere's native-cache first")
    OUT.mkdir(parents=True, exist_ok=True)
    translations(cache)
    lexemes(cache)
    panlex(cache)
    copies(cache / "sentences", "sentences", ".txt.gz", skip=set())
    copies(cache, "wiktionary", ".jsonl.gz", skip=LARGE | {"la"})


if __name__ == "__main__":
    main()
