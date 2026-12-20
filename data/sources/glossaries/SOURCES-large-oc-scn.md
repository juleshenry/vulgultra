# Glossary sources: es Spanish, fr French, pt Portuguese, oc Occitan, scn Sicilian

Written 2026-12-20, for step 6's modern words (`TODO.md`, "Then modern words"). Until then these
five lects had no folder here: the large lects take their forms from Wiktionary and the Bible
texts, and Occitan and Sicilian from Wiktionary and Apertium. Each folder holds `raw/`
(downloads, untouched), the table and the `parse_gatitos.py` that made it, the same parser as
the four lects of [`SOURCES-north-italy.md`](SOURCES-north-italy.md). `bible_coverage.py` and the
Bible pool read these tables as they read every glossary here.

`scripts/fetch_modern_sources.py gatitos` downloads the raw files and runs the parsers.

## Tables on disk

| lect | variety | file | rows | headwords | source | licence basis, as stated | sample |
|---|---|---|---|---|---|---|---|
| es | not named | `es/gatitos.tsv` | 3,991 | 3,415 | GATITOS | CC BY 4.0 | 50/50 pairs; 49/50 senses |
| fr | not named (not the Canadian file, `fr-CA`, which is left out) | `fr/gatitos.tsv` | 3,998 | 3,431 | GATITOS | CC BY 4.0 | 50/50 pairs; 49/50 senses |
| pt | European (the source's `pt-PT`) | `pt/gatitos.tsv` | 4,217 | 3,587 | GATITOS | CC BY 4.0 | 50/50 pairs; 48/50 senses |
| oc | not named | `oc/gatitos.tsv` | 6,144 | 4,939 | GATITOS | CC BY 4.0 | 50/50 pairs; 49/50 senses |
| scn | not named | `scn/gatitos.tsv` | 4,349 | 3,520 | GATITOS | CC BY 4.0 | 50/50 pairs; 50/50 senses |

## GATITOS

- Source, licence and what it is: as in [`SOURCES-north-italy.md`](SOURCES-north-italy.md), *GATITOS*.
  Revision `fdaff3a1a019f89fa30a562a85d7c1d3e9150444` of `google/smol` on Hugging Face; its
  Lombard file is byte for byte the copy already in `lmo/raw/`.
- Of the 36 daughters the dataset has nine: these five and fur, lij, lmo, vec. It has no Italian,
  Romanian, Catalan or Galician.
- Sample: 50 random rows of each table. Every row reproduces a pair of the source (the parser
  only unites the two directions). The second count is of rows whose gloss is a fair English
  sense of the headword. The misses are a prompt translated inside a phrase, or a loose sense:
  fr `train` = "going" (from *en train de*), es `generar` = "trigger", pt `poder` = "afford",
  pt `vínculo` = "bind", oc `dever` = "paper".
