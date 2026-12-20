#!/usr/bin/env python3
"""Fetch and tabulate the dictionary sources for step 6's modern words (TODO.md, "Then modern words").

The Bible's word list has no car or computer. These sources give modern words a list of meanings
and forms in the daughters, keyed by English sense rather than by a Latin word. Every URL is pinned
to a revision, so a second run fetches the same bytes.

  gatitos     GATITOS (Google, CC BY 4.0): about 4,000 common English words and phrases, translated
              by hand. Five more lects beside the four already read (fur, lij, lmo, vec): Spanish,
              French, Occitan, Portuguese (European) and Sicilian. Raw files and the table go in
              data/sources/glossaries/{lect}/, as for the first four, so the Bible pool reads them
              too.
  lexibank    The Intercontinental Dictionary Series (IDS, about 1,300 concepts) and NorthEuraLex
              (about 1,000), CLDF from lexibank, CC BY 4.0. Both have the six large lects and no
              other daughter. Writes data/sources/{ids,northeuralex}/romance.tsv: one row per form,
              with the concept and its Concepticon id. forms.csv is a [[file]] in sources.toml.
  frequency   Word counts of the OpenSubtitles 2018 corpus (hermitdave/FrequencyWords, CC BY-SA 4.0),
              the 50,000 commonest words of English and the six large lects and Galician, to rank
              meanings by present-day use. data/sources/frequency/.
  panlex      PanLex (CC0, the 2024-03-01 dump on Hugging Face, cointegrated/panlex-meanings): every
              daughter's words joined to English on the meaning, never through a third language.
              Reads data/sources/panlex/raw/{iso}.tsv, which sources.toml lists; writes
              data/sources/panlex/words/{lect}.tsv: headword, gloss, meanings (how many PanLex
              meanings join the two), ten glosses a headword at most. A capitalised word that is
              its own English gloss is a name (Lombard's PanLex is 88% places: "Strathclair
              Airport") and is left out: names are step 5's.

    .venv/bin/python3 scripts/fetch_modern_sources.py [gatitos lexibank frequency panlex]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from gather_glottosphere import ISO3  # noqa: E402  ISO 639-3 code -> lect (nrm is Narom, not Norman)

SOURCES = ROOT / "data" / "sources"
GLOSSARIES = SOURCES / "glossaries"
USER_AGENT = "vulgultra-research/0.1 (noncommercial lexical sourcing)"

GATITOS = "https://huggingface.co/datasets/google/smol/resolve/fdaff3a1a019f89fa30a562a85d7c1d3e9150444/gatitos/{name}.jsonl"
GATITOS_LECTS = {"es": "es", "fr": "fr", "oc": "oc", "pt": "pt-PT", "scn": "scn"}   # lect -> GATITOS code
GATITOS_PARSER = GLOSSARIES / "lmo" / "parse_gatitos.py"   # the same parser serves every lect

LEXIBANK = {   # dataset -> commit of its release (ids v4.4, northeuralex v4.1)
    "ids": "ef486e1656bf623e3f767b26b27c546a0a24efb4",
    "northeuralex": "e9a8119f25cf6078299132d8c4e7db338d46ff23",
}
LEXIBANK_URL = "https://raw.githubusercontent.com/lexibank/{dataset}/{commit}/cldf/{name}"

FREQUENCY = "https://raw.githubusercontent.com/hermitdave/FrequencyWords/525f9b560de45753a5ea01069454e72e9aa541c6/content/2018/{lang}/{lang}_50k.txt"
FREQUENCY_LANGS = ["en", "es", "fr", "it", "pt", "ro", "ca", "gl"]

PANLEX_GLOSSES = 10   # glosses kept a headword, the most-joined first


def download(url: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response, target.with_suffix(".part").open("wb") as out:
        shutil.copyfileobj(response, out)
    target.with_suffix(".part").replace(target)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()[:12]
    print(f"  {target.relative_to(ROOT)}  {target.stat().st_size:,} bytes  sha256 {digest}")


def gatitos() -> None:
    for lect, code in GATITOS_LECTS.items():
        folder = GLOSSARIES / lect
        for name, local in ((f"en_{code}", f"gatitos_en_{lect}"), (f"{code}_en", f"gatitos_{lect}_en")):
            download(GATITOS.format(name=name), folder / "raw" / f"{local}.jsonl")
        for parser_dir in (folder, ROOT / "scripts" / "glossaries" / lect):
            parser_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(GATITOS_PARSER, parser_dir / "parse_gatitos.py")
        subprocess.run([sys.executable, str(folder / "parse_gatitos.py")], check=True)


def lexibank() -> None:
    for dataset, commit in LEXIBANK.items():
        folder = SOURCES / dataset
        for name in ("languages.csv", "parameters.csv", "sources.bib", "forms.csv"):
            if name != "forms.csv" or not (folder / name).exists():   # forms.csv: sources.toml's copy
                download(LEXIBANK_URL.format(dataset=dataset, commit=commit, name=name), folder / name)
        with (folder / "languages.csv").open(encoding="utf-8") as stream:
            lects = {row["ID"]: ISO3.get(row["ISO639P3code"]) for row in csv.DictReader(stream)}
        lects = {key: lect for key, lect in lects.items() if lect and lect != "la"}
        with (folder / "parameters.csv").open(encoding="utf-8") as stream:
            concepts = {row["ID"]: row for row in csv.DictReader(stream)}
        rows = []
        with (folder / "forms.csv").open(encoding="utf-8") as stream:
            for row in csv.DictReader(stream):
                lect = lects.get(row["Language_ID"])
                if lect is None:
                    continue
                concept = concepts[row["Parameter_ID"]]
                # NorthEuraLex's Value is the spelling and its Form the IPA; IDS's Form is one item of Value.
                form, ipa = (row["Value"], row["Form"]) if dataset == "northeuralex" else (row["Form"], "")
                rows.append((lect, row["Parameter_ID"], concept["Name"], concept.get("Concepticon_ID", ""),
                             concept.get("Concepticon_Gloss", ""), " ".join(form.split()), ipa, row["Value"]))
        rows.sort(key=lambda row: (row[1], row[0]))
        with (folder / "romance.tsv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
            writer.writerow(["lect", "concept_id", "concept", "concepticon_id", "concepticon_gloss", "form", "ipa", "value"])
            writer.writerows(rows)
        per_lect = defaultdict(set)
        for row in rows:
            per_lect[row[0]].add(row[1])
        counts = ", ".join(f"{lect} {len(ids):,}" for lect, ids in sorted(per_lect.items()))
        print(f"{dataset}/romance.tsv: {len(rows):,} forms of {len({r[1] for r in rows}):,} concepts ({counts})")


def frequency() -> None:
    for lang in FREQUENCY_LANGS:
        download(FREQUENCY.format(lang=lang), SOURCES / "frequency" / f"{lang}_50k.txt")


def panlex() -> None:
    """Join each daughter's PanLex words to English on the meaning, with sort and join on disk."""
    raw, out = SOURCES / "panlex" / "raw", SOURCES / "panlex" / "words"
    if not (raw / "eng.tsv").exists():
        sys.exit("data/sources/panlex/raw/eng.tsv is missing: scripts/fetch_sources.py fetch data/sources/panlex/raw")
    out.mkdir(parents=True, exist_ok=True)
    files = defaultdict(list)
    for path in sorted(raw.glob("*.tsv")):
        lect = ISO3.get(path.stem)
        if lect and lect != "la":
            files[lect].append(path)
    env = {**os.environ, "LC_ALL": "C"}
    pairs = "awk -F'\\t' 'NR > 1 && $3 != \"\" {print $5 \"\\t\" $3}'"   # meaning, text
    with tempfile.TemporaryDirectory(dir=SOURCES / "panlex") as tmp:
        english = Path(tmp) / "eng.sorted"
        subprocess.run(f"{pairs} {raw / 'eng.tsv'} | sort -t$'\\t' -k1,1 -u -S 1G > {english}",
                       shell=True, check=True, env=env, executable="/bin/bash")
        for lect, paths in sorted(files.items()):
            joined = Path(tmp) / f"{lect}.counts"
            sources = " ".join(str(path) for path in paths)
            subprocess.run(
                f"for f in {sources}; do {pairs} \"$f\"; done | sort -t$'\\t' -k1,1 -u"
                f" | join -t$'\\t' - {english} | cut -f2,3 | sort | uniq -c > {joined}",
                shell=True, check=True, env=env, executable="/bin/bash")
            glosses = defaultdict(list)
            with joined.open(encoding="utf-8", errors="replace") as stream:
                for line in stream:
                    count, _, pair = line.lstrip().partition(" ")
                    head, _, gloss = pair.rstrip("\n").partition("\t")
                    head, gloss = " ".join(head.split()), " ".join(gloss.split())
                    if head and gloss and not (head == gloss and head[:1].isupper()):
                        glosses[head].append((int(count), gloss))
            rows = 0
            with (out / f"{lect}.tsv").open("w", encoding="utf-8") as stream:
                stream.write("headword\tgloss\tmeanings\n")
                for head in sorted(glosses):
                    for count, gloss in sorted(glosses[head], key=lambda pair: (-pair[0], pair[1]))[:PANLEX_GLOSSES]:
                        stream.write(f"{head}\t{gloss}\t{count}\n")
                        rows += 1
            names = "+".join(path.stem for path in paths)
            print(f"panlex/words/{lect}.tsv ({names}): {len(glosses):,} headwords, {rows:,} rows")


def main() -> None:
    steps = {"gatitos": gatitos, "lexibank": lexibank, "frequency": frequency, "panlex": panlex}
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("steps", nargs="*", help=f"some of {', '.join(steps)}; all by default")
    chosen = parser.parse_args().steps or list(steps)
    if unknown := set(chosen) - set(steps):
        parser.error(f"unknown step: {', '.join(sorted(unknown))}")
    for step in chosen:
        print(f"== {step}")
        steps[step]()


if __name__ == "__main__":
    main()
