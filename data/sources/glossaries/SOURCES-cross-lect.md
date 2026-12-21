# Acquisition agent `cross`: cross-lect sources (20 December 2026)

Every table below is written by a parser in `data/sources/glossaries/cross-lect/` from the
raw files in `data/sources/glossaries/cross-lect/raw/` (or, for REW 1935, the OCR already in
`data/sources/etym/raw/`), into the lect folders. Header `headword gloss gloss_lang pos`;
most of these tables carry a fifth column, `latin_etymon` (the Latin or Proto-Romance
word the source files the form under), as `ruq/capidan-1935.tsv` already does.
Transcription tables are `*.ipa.tsv` / `*.asjpcode.tsv`; forms the source marks as old
(Old French, Old Provençal …) are in `*-old.tsv`.

Samples: these are cross-lect sources, one parser per source writing up to 40 tables, so
each source was sampled once, 50 random rows pooled over all its tables, each row read
against the raw record it came from (a script finds the record; I read both).

Files of mine in `data/sources/glossaries/cross-lect/` (all to commit): parsers
`parse_soundcomparisons.py`, `parse_asjp.py`, `parse_derom.py` + `fetch_derom.py`,
`parse_rewonline.py` + `fetch_rewonline.py`, `parse_meyer-luebke-1935-rew.py`, `parse_lei.py`;
derived lists `rewonline-languages.tsv` (REW abbreviation → language → lect, read by the REW
OCR parser) and `rewonline-unmapped.tsv` (REW language names left out, with counts); raw
folders `raw/asjp/`, `raw/scrape-soundcomparisons/`, `raw/scrape-derom/`,
`raw/scrape-rewonline/`, `raw/lei/` (see cross.toml for which stay out of git). Order to
rebuild: `parse_rewonline.py` before `parse_meyer-luebke-1935-rew.py`.


## Sound Comparisons, Romance study

Heggarty, Paul, et al. *Sound Comparisons: Romance*. Max Planck Institute for Evolutionary
Anthropology. https://soundcomparisons.com/ — the JSON the site itself loads,
https://soundcomparisons.com/query/data?study=Romance (and `?global`), fetched 20 December 2026
into `cross-lect/raw/scrape-soundcomparisons/`. 126 varieties x 128 elicited words; English
gloss and Latin etymon per word. Parser `parse_soundcomparisons.py`. Variety → lect map in
`LECT` (Trentino and Trieste → vec, Gallurese and Sassarese → co; Latin, Chabacano, Lorrain,
central and southern Italian left out).
- `soundcomparisons-2026.tsv`: headword = the site's spelling (only where it gives one).
- `soundcomparisons-2026.ipa.tsv`: headword = the narrow IPA transcription.

**Sample: 50/50 right** (pooled over the .tsv and .ipa.tsv tables, seed 7): every headword
and gloss is the site's for that variety. One looked wrong and was not: `pms ani 'year'`
is the site's own second spelling ("ann, ani") for Pianezza.


| lect | file | rows | distinct headwords |
|---|---|---|---|
| ca | `data/sources/glossaries/ca/soundcomparisons-2026.tsv` | 131 | 128 |
| es | `data/sources/glossaries/es/soundcomparisons-2026.tsv` | 130 | 130 |
| fr | `data/sources/glossaries/fr/soundcomparisons-2026.tsv` | 128 | 127 |
| gl | `data/sources/glossaries/gl/soundcomparisons-2026.tsv` | 131 | 131 |
| gsc | `data/sources/glossaries/gsc/soundcomparisons-2026.tsv` | 130 | 127 |
| it | `data/sources/glossaries/it/soundcomparisons-2026.tsv` | 128 | 128 |
| mwl | `data/sources/glossaries/mwl/soundcomparisons-2026.tsv` | 142 | 142 |
| oc | `data/sources/glossaries/oc/soundcomparisons-2026.tsv` | 126 | 124 |
| pms | `data/sources/glossaries/pms/soundcomparisons-2026.tsv` | 137 | 134 |
| pt | `data/sources/glossaries/pt/soundcomparisons-2026.tsv` | 130 | 130 |
| rm | `data/sources/glossaries/rm/soundcomparisons-2026.tsv` | 130 | 127 |
| ro | `data/sources/glossaries/ro/soundcomparisons-2026.tsv` | 132 | 132 |
| wa | `data/sources/glossaries/wa/soundcomparisons-2026.tsv` | 128 | 128 |
| ast | `data/sources/glossaries/ast/soundcomparisons-2026.ipa.tsv` | 128 | 128 |
| ca | `data/sources/glossaries/ca/soundcomparisons-2026.ipa.tsv` | 927 | 922 |
| co | `data/sources/glossaries/co/soundcomparisons-2026.ipa.tsv` | 779 | 776 |
| eml | `data/sources/glossaries/eml/soundcomparisons-2026.ipa.tsv` | 132 | 132 |
| es | `data/sources/glossaries/es/soundcomparisons-2026.ipa.tsv` | 367 | 367 |
| fr | `data/sources/glossaries/fr/soundcomparisons-2026.ipa.tsv` | 375 | 368 |
| frp | `data/sources/glossaries/frp/soundcomparisons-2026.ipa.tsv` | 520 | 518 |
| gallo | `data/sources/glossaries/gallo/soundcomparisons-2026.ipa.tsv` | 152 | 147 |
| gl | `data/sources/glossaries/gl/soundcomparisons-2026.ipa.tsv` | 254 | 253 |
| gsc | `data/sources/glossaries/gsc/soundcomparisons-2026.ipa.tsv` | 270 | 270 |
| it | `data/sources/glossaries/it/soundcomparisons-2026.ipa.tsv` | 503 | 503 |
| lad | `data/sources/glossaries/lad/soundcomparisons-2026.ipa.tsv` | 2 | 2 |
| lij | `data/sources/glossaries/lij/soundcomparisons-2026.ipa.tsv` | 141 | 141 |
| lld | `data/sources/glossaries/lld/soundcomparisons-2026.ipa.tsv` | 127 | 126 |
| lmo | `data/sources/glossaries/lmo/soundcomparisons-2026.ipa.tsv` | 474 | 470 |
| mwl | `data/sources/glossaries/mwl/soundcomparisons-2026.ipa.tsv` | 129 | 129 |
| nrf | `data/sources/glossaries/nrf/soundcomparisons-2026.ipa.tsv` | 609 | 594 |
| oc | `data/sources/glossaries/oc/soundcomparisons-2026.ipa.tsv` | 649 | 642 |
| pcd | `data/sources/glossaries/pcd/soundcomparisons-2026.ipa.tsv` | 129 | 126 |
| pms | `data/sources/glossaries/pms/soundcomparisons-2026.ipa.tsv` | 137 | 136 |
| pt | `data/sources/glossaries/pt/soundcomparisons-2026.ipa.tsv` | 862 | 862 |
| rm | `data/sources/glossaries/rm/soundcomparisons-2026.ipa.tsv` | 508 | 502 |
| ro | `data/sources/glossaries/ro/soundcomparisons-2026.ipa.tsv` | 389 | 389 |
| ruo | `data/sources/glossaries/ruo/soundcomparisons-2026.ipa.tsv` | 129 | 129 |
| sc | `data/sources/glossaries/sc/soundcomparisons-2026.ipa.tsv` | 648 | 648 |
| scn | `data/sources/glossaries/scn/soundcomparisons-2026.ipa.tsv` | 528 | 525 |
| vec | `data/sources/glossaries/vec/soundcomparisons-2026.ipa.tsv` | 531 | 530 |
| wa | `data/sources/glossaries/wa/soundcomparisons-2026.ipa.tsv` | 128 | 127 |

Total rows: 12230

## ASJP

Wichmann, Søren, Eric W. Holman, and Cecil H. Brown (eds.). *The ASJP Database*, version
21.1 (lexibank/asjp CLDF), https://github.com/lexibank/asjp/tree/v21.1 —
`cldf/forms.csv` (51 MB, a `[[file]]` in cross.toml), `languages.csv`, `parameters.csv` in
`cross-lect/raw/asjp/`. Parser `parse_asjp.py`. 40 to 100 concepts per doculect; the
headword is ASJPcode (a coarse transcription, `.asjpcode.tsv`), gloss = ASJP's English concept.

**Sample: 50/50 right** (seed 11): every row's form is in `forms.csv` for that concept and
for a doculect of that lect.


| lect | file | rows | distinct headwords |
|---|---|---|---|
| an | `data/sources/glossaries/an/asjp-2026.asjpcode.tsv` | 52 | 52 |
| ast | `data/sources/glossaries/ast/asjp-2026.asjpcode.tsv` | 46 | 46 |
| ca | `data/sources/glossaries/ca/asjp-2026.asjpcode.tsv` | 164 | 162 |
| co | `data/sources/glossaries/co/asjp-2026.asjpcode.tsv` | 85 | 85 |
| dlm | `data/sources/glossaries/dlm/asjp-2026.asjpcode.tsv` | 52 | 52 |
| eml | `data/sources/glossaries/eml/asjp-2026.asjpcode.tsv` | 76 | 76 |
| es | `data/sources/glossaries/es/asjp-2026.asjpcode.tsv` | 197 | 195 |
| fr | `data/sources/glossaries/fr/asjp-2026.asjpcode.tsv` | 341 | 333 |
| frp | `data/sources/glossaries/frp/asjp-2026.asjpcode.tsv` | 54 | 52 |
| fur | `data/sources/glossaries/fur/asjp-2026.asjpcode.tsv` | 48 | 48 |
| gl | `data/sources/glossaries/gl/asjp-2026.asjpcode.tsv` | 39 | 39 |
| gsc | `data/sources/glossaries/gsc/asjp-2026.asjpcode.tsv` | 82 | 82 |
| ist | `data/sources/glossaries/ist/asjp-2026.asjpcode.tsv` | 13 | 13 |
| it | `data/sources/glossaries/it/asjp-2026.asjpcode.tsv` | 153 | 151 |
| lad | `data/sources/glossaries/lad/asjp-2026.asjpcode.tsv` | 57 | 57 |
| lij | `data/sources/glossaries/lij/asjp-2026.asjpcode.tsv` | 68 | 68 |
| lld | `data/sources/glossaries/lld/asjp-2026.asjpcode.tsv` | 62 | 62 |
| lmo | `data/sources/glossaries/lmo/asjp-2026.asjpcode.tsv` | 65 | 65 |
| mwl | `data/sources/glossaries/mwl/asjp-2026.asjpcode.tsv` | 39 | 39 |
| oc | `data/sources/glossaries/oc/asjp-2026.asjpcode.tsv` | 40 | 40 |
| pms | `data/sources/glossaries/pms/asjp-2026.asjpcode.tsv` | 116 | 116 |
| pt | `data/sources/glossaries/pt/asjp-2026.asjpcode.tsv` | 137 | 135 |
| rgn | `data/sources/glossaries/rgn/asjp-2026.asjpcode.tsv` | 84 | 82 |
| rm | `data/sources/glossaries/rm/asjp-2026.asjpcode.tsv` | 120 | 120 |
| ro | `data/sources/glossaries/ro/asjp-2026.asjpcode.tsv` | 140 | 139 |
| rup | `data/sources/glossaries/rup/asjp-2026.asjpcode.tsv` | 70 | 69 |
| ruq | `data/sources/glossaries/ruq/asjp-2026.asjpcode.tsv` | 44 | 44 |
| sc | `data/sources/glossaries/sc/asjp-2026.asjpcode.tsv` | 89 | 88 |
| scn | `data/sources/glossaries/scn/asjp-2026.asjpcode.tsv` | 50 | 50 |
| wa | `data/sources/glossaries/wa/asjp-2026.asjpcode.tsv` | 19 | 19 |

Total rows: 2602

## DÉRom

Buchi, Éva, and Wolfgang Schweickard (dir.). *Dictionnaire Étymologique Roman (DÉRom)*.
Nancy: ATILF (CNRS & Université de Lorraine), 2008–. http://stella.atilf.fr/scripts/DERom.exe
— all 272 HTML articles the site lists (letter pages `LISTE_EXHAUSTIVE`, articles
`ADMBASE_ENTRY;ENTRY=…`), fetched 20 December 2026 into `cross-lect/raw/scrape-derom/`
by `fetch_derom.py`. Parser `parse_derom.py` (second run: language labels with a region
after them, `{b}fod.{/b}/{b}gherd.{/b}` pairs, Logudorese/Campidanese/Provençal/Fodom/
Marebbe/Jauer/… labels; a form without its own gloss takes the meaning of the heading
right before its section, so a form glossed with a deviating sense no longer passes it on;
brackets inside glosses kept; "id." resolved). Gloss in French, `latin_etymon` = the
written-Latin correlate the commentary names. `-old` = forms labelled afr., aesp., aoccit. …

**Sample: 49/50 right** (seed 9, pooled; rows read against their article section). The
wrong one, `rm most « id. ; vin doux »`, had DÉRom's "id." as gloss; the parser now resolves
"id." to the gloss before (`most  moût; vin doux`).


| lect | file | rows | distinct headwords |
|---|---|---|---|
| an | `data/sources/glossaries/an/derom-2026.tsv` | 74 | 65 |
| ast | `data/sources/glossaries/ast/derom-2026.tsv` | 245 | 204 |
| ca | `data/sources/glossaries/ca/derom-2026.tsv` | 259 | 203 |
| co | `data/sources/glossaries/co/derom-2026.tsv` | 4 | 4 |
| dlm | `data/sources/glossaries/dlm/derom-2026.tsv` | 110 | 100 |
| es | `data/sources/glossaries/es/derom-2026.tsv` | 224 | 179 |
| fr | `data/sources/glossaries/fr/derom-2026.tsv` | 222 | 176 |
| frp | `data/sources/glossaries/frp/derom-2026.tsv` | 211 | 178 |
| fur | `data/sources/glossaries/fur/derom-2026.tsv` | 245 | 197 |
| gl | `data/sources/glossaries/gl/derom-2026.tsv` | 222 | 186 |
| gsc | `data/sources/glossaries/gsc/derom-2026.tsv` | 229 | 205 |
| ist | `data/sources/glossaries/ist/derom-2026.tsv` | 165 | 145 |
| it | `data/sources/glossaries/it/derom-2026.tsv` | 261 | 199 |
| lij | `data/sources/glossaries/lij/derom-2026.tsv` | 2 | 2 |
| lld | `data/sources/glossaries/lld/derom-2026.tsv` | 201 | 170 |
| lmo | `data/sources/glossaries/lmo/derom-2026.tsv` | 12 | 12 |
| nrf | `data/sources/glossaries/nrf/derom-2026.tsv` | 1 | 1 |
| oc | `data/sources/glossaries/oc/derom-2026.tsv` | 281 | 237 |
| pcd | `data/sources/glossaries/pcd/derom-2026.tsv` | 1 | 1 |
| pms | `data/sources/glossaries/pms/derom-2026.tsv` | 5 | 4 |
| pt | `data/sources/glossaries/pt/derom-2026.tsv` | 222 | 184 |
| rm | `data/sources/glossaries/rm/derom-2026.tsv` | 334 | 275 |
| ro | `data/sources/glossaries/ro/derom-2026.tsv` | 246 | 196 |
| ruo | `data/sources/glossaries/ruo/derom-2026.tsv` | 119 | 106 |
| rup | `data/sources/glossaries/rup/derom-2026.tsv` | 190 | 167 |
| ruq | `data/sources/glossaries/ruq/derom-2026.tsv` | 157 | 139 |
| sc | `data/sources/glossaries/sc/derom-2026.tsv` | 265 | 229 |
| scn | `data/sources/glossaries/scn/derom-2026.tsv` | 15 | 15 |
| vec | `data/sources/glossaries/vec/derom-2026.tsv` | 8 | 8 |
| wa | `data/sources/glossaries/wa/derom-2026.tsv` | 2 | 2 |
| an | `data/sources/glossaries/an/derom-2026-old.tsv` | 9 | 8 |
| ast | `data/sources/glossaries/ast/derom-2026-old.tsv` | 10 | 10 |
| ca | `data/sources/glossaries/ca/derom-2026-old.tsv` | 29 | 27 |
| es | `data/sources/glossaries/es/derom-2026-old.tsv` | 48 | 45 |
| fr | `data/sources/glossaries/fr/derom-2026-old.tsv` | 52 | 44 |
| frp | `data/sources/glossaries/frp/derom-2026-old.tsv` | 15 | 14 |
| gl | `data/sources/glossaries/gl/derom-2026-old.tsv` | 17 | 15 |
| gsc | `data/sources/glossaries/gsc/derom-2026-old.tsv` | 16 | 15 |
| it | `data/sources/glossaries/it/derom-2026-old.tsv` | 15 | 14 |
| lij | `data/sources/glossaries/lij/derom-2026-old.tsv` | 1 | 1 |
| lmo | `data/sources/glossaries/lmo/derom-2026-old.tsv` | 2 | 2 |
| oc | `data/sources/glossaries/oc/derom-2026-old.tsv` | 32 | 28 |
| pt | `data/sources/glossaries/pt/derom-2026-old.tsv` | 21 | 19 |
| rm | `data/sources/glossaries/rm/derom-2026-old.tsv` | 2 | 2 |
| ro | `data/sources/glossaries/ro/derom-2026-old.tsv` | 1 | 1 |
| sc | `data/sources/glossaries/sc/derom-2026-old.tsv` | 6 | 6 |
| vec | `data/sources/glossaries/vec/derom-2026-old.tsv` | 1 | 1 |

Total rows: 4809

## REWOnline (REW, 3rd ed. 1935, as a database)

Zacherl, Florian (ed.). *REWOnline: Romanisches Etymologisches Wörterbuch Online*. LMU
München, 2021–. https://www.rew-online.gwi.uni-muenchen.de/ — the digitised W. Meyer-Lübke,
*Romanisches etymologisches Wörterbuch*, 3rd ed. (Heidelberg: Winter, 1935). Each entry's
JSON, as the entry page loads it (POST `wp-admin/admin-ajax.php`, `action=rew&query=load_page&id_entry=N`,
no login), saved untouched in `cross-lect/raw/scrape-rewonline/entries/` by `fetch_rewonline.py`
(one request at a time, 1 s apart). Parser `parse_rewonline.py`: gloss in German, `latin_etymon`
= the etymon when Latin, `-old` = forms REW marks "A" (Alt: afrz., aprov., ait. …). Learned
words (REW's `[…]`) kept; "s." / "vgl." cross-references and the commentary left out.
Second run: more dialect names mapped (Siebenbürgisch, Portuguese regional, Montañés/Santander/
Sanabria → ast, Muggia → fur, Val Brozzo → pms); REW's region-prefixed names (südit., westfrz.,
südfrz. …, which the site writes as "Süd" + `it.`) no longer go to the standard language; part
of speech kept only where the German gloss agrees with the etymon's.

**THE CRAWL IS NOT FINISHED: these tables come from 2,229 of the site's 10,702 entries (21%),
spread over REW nos. 1–6,999 in the site's own order; nothing yet from nos. 7000–9721 (r- to z-).** The crawler is still running (PID 83781, ~2.4 s an entry, done
around 01:30 on 21 December); then rerun `parse_rewonline.py` and after it
`parse_meyer-luebke-1935-rew.py` (it reads the language list the first one writes).
Second-run mappings: REW "schweiz." (Romand patois) → frp, "comel." → lld; region-prefixed
names ("südit.", "nordfrz.") are left out unless the base is sc, oc or rm; still left out, with
counts, in `cross-lect/rewonline-unmapped.tsv` (southern Italian dialects, Lorraine, Basque…).
A further spot check of 30 rows drawn only from the thin lects (eml, rgn, co, an, wa, pcd, nrf,
lad, dlm) found no wrong row.

**Sample: 50/50 right** (seed 22, on the second-run parser). A first sample (seed 21, first-run
parser) had 48/50: `aggrissu „Streit“` filed under Italian (REW's südit.; fixed) and `nar en`
(a fragment of the phrase "nar en gog magog", REW's own form split; left).


| lect | file | rows | distinct headwords |
|---|---|---|---|
| an | `data/sources/glossaries/an/rewonline-2026.tsv` | 18 | 16 |
| ast | `data/sources/glossaries/ast/rewonline-2026.tsv` | 24 | 22 |
| ca | `data/sources/glossaries/ca/rewonline-2026.tsv` | 387 | 334 |
| co | `data/sources/glossaries/co/rewonline-2026.tsv` | 48 | 42 |
| dlm | `data/sources/glossaries/dlm/rewonline-2026.tsv` | 21 | 21 |
| eml | `data/sources/glossaries/eml/rewonline-2026.tsv` | 105 | 93 |
| es | `data/sources/glossaries/es/rewonline-2026.tsv` | 557 | 493 |
| fr | `data/sources/glossaries/fr/rewonline-2026.tsv` | 603 | 517 |
| frp | `data/sources/glossaries/frp/rewonline-2026.tsv` | 121 | 109 |
| fur | `data/sources/glossaries/fur/rewonline-2026.tsv` | 130 | 117 |
| gallo | `data/sources/glossaries/gallo/rewonline-2026.tsv` | 1 | 1 |
| gl | `data/sources/glossaries/gl/rewonline-2026.tsv` | 36 | 29 |
| gsc | `data/sources/glossaries/gsc/rewonline-2026.tsv` | 34 | 30 |
| ist | `data/sources/glossaries/ist/rewonline-2026.tsv` | 12 | 9 |
| it | `data/sources/glossaries/it/rewonline-2026.tsv` | 641 | 564 |
| lad | `data/sources/glossaries/lad/rewonline-2026.tsv` | 3 | 3 |
| lij | `data/sources/glossaries/lij/rewonline-2026.tsv` | 24 | 23 |
| lld | `data/sources/glossaries/lld/rewonline-2026.tsv` | 48 | 41 |
| lmo | `data/sources/glossaries/lmo/rewonline-2026.tsv` | 243 | 218 |
| mwl | `data/sources/glossaries/mwl/rewonline-2026.tsv` | 4 | 4 |
| nrf | `data/sources/glossaries/nrf/rewonline-2026.tsv` | 44 | 41 |
| oc | `data/sources/glossaries/oc/rewonline-2026.tsv` | 552 | 484 |
| pcd | `data/sources/glossaries/pcd/rewonline-2026.tsv` | 42 | 33 |
| pms | `data/sources/glossaries/pms/rewonline-2026.tsv` | 85 | 77 |
| pt | `data/sources/glossaries/pt/rewonline-2026.tsv` | 553 | 472 |
| rgn | `data/sources/glossaries/rgn/rewonline-2026.tsv` | 19 | 17 |
| rm | `data/sources/glossaries/rm/rewonline-2026.tsv` | 198 | 171 |
| ro | `data/sources/glossaries/ro/rewonline-2026.tsv` | 334 | 281 |
| rup | `data/sources/glossaries/rup/rewonline-2026.tsv` | 52 | 45 |
| ruq | `data/sources/glossaries/ruq/rewonline-2026.tsv` | 8 | 7 |
| sc | `data/sources/glossaries/sc/rewonline-2026.tsv` | 366 | 327 |
| scn | `data/sources/glossaries/scn/rewonline-2026.tsv` | 95 | 90 |
| vec | `data/sources/glossaries/vec/rewonline-2026.tsv` | 132 | 122 |
| wa | `data/sources/glossaries/wa/rewonline-2026.tsv` | 84 | 76 |
| an | `data/sources/glossaries/an/rewonline-2026-old.tsv` | 1 | 1 |
| ca | `data/sources/glossaries/ca/rewonline-2026-old.tsv` | 19 | 18 |
| dlm | `data/sources/glossaries/dlm/rewonline-2026-old.tsv` | 2 | 2 |
| eml | `data/sources/glossaries/eml/rewonline-2026-old.tsv` | 2 | 2 |
| es | `data/sources/glossaries/es/rewonline-2026-old.tsv` | 68 | 62 |
| fr | `data/sources/glossaries/fr/rewonline-2026-old.tsv` | 382 | 337 |
| frp | `data/sources/glossaries/frp/rewonline-2026-old.tsv` | 4 | 4 |
| fur | `data/sources/glossaries/fur/rewonline-2026-old.tsv` | 4 | 3 |
| gl | `data/sources/glossaries/gl/rewonline-2026-old.tsv` | 1 | 1 |
| it | `data/sources/glossaries/it/rewonline-2026-old.tsv` | 143 | 120 |
| lij | `data/sources/glossaries/lij/rewonline-2026-old.tsv` | 10 | 9 |
| lld | `data/sources/glossaries/lld/rewonline-2026-old.tsv` | 1 | 1 |
| lmo | `data/sources/glossaries/lmo/rewonline-2026-old.tsv` | 29 | 27 |
| nrf | `data/sources/glossaries/nrf/rewonline-2026-old.tsv` | 1 | 1 |
| oc | `data/sources/glossaries/oc/rewonline-2026-old.tsv` | 22 | 19 |
| pcd | `data/sources/glossaries/pcd/rewonline-2026-old.tsv` | 5 | 4 |
| pms | `data/sources/glossaries/pms/rewonline-2026-old.tsv` | 1 | 1 |
| pt | `data/sources/glossaries/pt/rewonline-2026-old.tsv` | 47 | 43 |
| rgn | `data/sources/glossaries/rgn/rewonline-2026-old.tsv` | 1 | 1 |
| rm | `data/sources/glossaries/rm/rewonline-2026-old.tsv` | 5 | 4 |
| ro | `data/sources/glossaries/ro/rewonline-2026-old.tsv` | 11 | 9 |
| sc | `data/sources/glossaries/sc/rewonline-2026-old.tsv` | 25 | 23 |
| scn | `data/sources/glossaries/scn/rewonline-2026-old.tsv` | 1 | 1 |
| vec | `data/sources/glossaries/vec/rewonline-2026-old.tsv` | 25 | 23 |
| wa | `data/sources/glossaries/wa/rewonline-2026-old.tsv` | 3 | 2 |

Total rows: 6437

## REW 1935, from the archive.org OCR (doubtful)

Meyer-Lübke, Wilhelm. *Romanisches etymologisches Wörterbuch*. 3rd ed. Heidelberg: Carl Winter,
1935. archive.org OCR `https://archive.org/download/romanischesetymo03meyeuoft/romanischesetymo03meyeuoft_djvu.txt`,
already in the repo as `data/sources/etym/raw/romanischesetymo03meyeuoft_djvu.txt` (a `[[file]]` of
sources.toml; nothing new downloaded). New parser `cross-lect/parse_meyer-luebke-1935-rew.py`;
it reads REW's language abbreviations from `cross-lect/rewonline-languages.tsv`, which
`parse_rewonline.py` now writes from the REWOnline entries (424 abbreviations so far; run
`parse_rewonline.py` first). 8,930 entry heads found (the book has 9,721 numbers plus lettered
ones; heads with OCR-misread numbers are caught by their shape). Gloss in German; a form with
no gloss of its own in an entry's first paragraph has the etymon's meaning (or a numbered or
in-body sub-etymon's); derivatives and compounds only with their own gloss. Same book as
REWOnline: once the REWOnline crawl is complete these tables are redundant and can go.

**Sample: 37/50 right (74%) on the final parser (seed 8) → `.doubtful.tsv`**; seeds 6 and 7, on
the parser just before its last two small fixes, gave 40/50 each, so call it 75–80%; the first pass, seed 4, gave 28/50 and led to the
fixes: unknown abbreviations such as `sondr.`, `kalabr.`, `südfrz.` no longer read as forms,
OCR variants `afız.`/`Irz.`/`iriaul.`, `sp., pg.` sharing, `id.`, phrases). The 10 wrong in
seed 7 (seed 8's 13 are of the same kinds, most of them letters lost or misread: `omä`, `agterne`, `durello` for *burello*): OCR-garbled forms (`cansb` for *cansó*, `pand` for *panâ*, `Zner` for *žner*,
`alttreminare`, `poysio`), a gloss given to the form before the one it belongs to (`brovo`),
an in-body etymon the parser missed (`regamo` „sich erheben“ for „Dosten“), `MA` (REW's
"Mundart") read as a form, a wrong gloss (`babi`), a language misread (`pasador` as sc).
Diacritics are often lost (`dö` for *dó*); `C` often stands for *č*.


| lect | file | rows | distinct headwords |
|---|---|---|---|
| an | `data/sources/glossaries/an/meyer-luebke-1935-rew.doubtful.tsv` | 169 | 159 |
| ast | `data/sources/glossaries/ast/meyer-luebke-1935-rew.doubtful.tsv` | 312 | 290 |
| ca | `data/sources/glossaries/ca/meyer-luebke-1935-rew.doubtful.tsv` | 3757 | 3337 |
| co | `data/sources/glossaries/co/meyer-luebke-1935-rew.doubtful.tsv` | 571 | 538 |
| dlm | `data/sources/glossaries/dlm/meyer-luebke-1935-rew.doubtful.tsv` | 430 | 424 |
| eml | `data/sources/glossaries/eml/meyer-luebke-1935-rew.doubtful.tsv` | 915 | 821 |
| es | `data/sources/glossaries/es/meyer-luebke-1935-rew.doubtful.tsv` | 5401 | 4720 |
| fr | `data/sources/glossaries/fr/meyer-luebke-1935-rew.doubtful.tsv` | 5368 | 4618 |
| frp | `data/sources/glossaries/frp/meyer-luebke-1935-rew.doubtful.tsv` | 995 | 884 |
| fur | `data/sources/glossaries/fur/meyer-luebke-1935-rew.doubtful.tsv` | 1800 | 1654 |
| gallo | `data/sources/glossaries/gallo/meyer-luebke-1935-rew.doubtful.tsv` | 9 | 9 |
| gl | `data/sources/glossaries/gl/meyer-luebke-1935-rew.doubtful.tsv` | 366 | 334 |
| gsc | `data/sources/glossaries/gsc/meyer-luebke-1935-rew.doubtful.tsv` | 290 | 262 |
| ist | `data/sources/glossaries/ist/meyer-luebke-1935-rew.doubtful.tsv` | 77 | 77 |
| it | `data/sources/glossaries/it/meyer-luebke-1935-rew.doubtful.tsv` | 5670 | 4890 |
| lad | `data/sources/glossaries/lad/meyer-luebke-1935-rew.doubtful.tsv` | 14 | 12 |
| lij | `data/sources/glossaries/lij/meyer-luebke-1935-rew.doubtful.tsv` | 335 | 309 |
| lld | `data/sources/glossaries/lld/meyer-luebke-1935-rew.doubtful.tsv` | 469 | 445 |
| lmo | `data/sources/glossaries/lmo/meyer-luebke-1935-rew.doubtful.tsv` | 2334 | 2058 |
| mwl | `data/sources/glossaries/mwl/meyer-luebke-1935-rew.doubtful.tsv` | 36 | 31 |
| nrf | `data/sources/glossaries/nrf/meyer-luebke-1935-rew.doubtful.tsv` | 263 | 242 |
| oc | `data/sources/glossaries/oc/meyer-luebke-1935-rew.doubtful.tsv` | 4772 | 4210 |
| pcd | `data/sources/glossaries/pcd/meyer-luebke-1935-rew.doubtful.tsv` | 274 | 240 |
| pms | `data/sources/glossaries/pms/meyer-luebke-1935-rew.doubtful.tsv` | 862 | 792 |
| pt | `data/sources/glossaries/pt/meyer-luebke-1935-rew.doubtful.tsv` | 5328 | 4558 |
| rgn | `data/sources/glossaries/rgn/meyer-luebke-1935-rew.doubtful.tsv` | 200 | 188 |
| rm | `data/sources/glossaries/rm/meyer-luebke-1935-rew.doubtful.tsv` | 2264 | 2055 |
| ro | `data/sources/glossaries/ro/meyer-luebke-1935-rew.doubtful.tsv` | 2155 | 1860 |
| rup | `data/sources/glossaries/rup/meyer-luebke-1935-rew.doubtful.tsv` | 289 | 257 |
| ruq | `data/sources/glossaries/ruq/meyer-luebke-1935-rew.doubtful.tsv` | 80 | 70 |
| sc | `data/sources/glossaries/sc/meyer-luebke-1935-rew.doubtful.tsv` | 3227 | 2901 |
| scn | `data/sources/glossaries/scn/meyer-luebke-1935-rew.doubtful.tsv` | 931 | 846 |
| vec | `data/sources/glossaries/vec/meyer-luebke-1935-rew.doubtful.tsv` | 1270 | 1152 |
| wa | `data/sources/glossaries/wa/meyer-luebke-1935-rew.doubtful.tsv` | 715 | 633 |
| an | `data/sources/glossaries/an/meyer-luebke-1935-rew-old.doubtful.tsv` | 5 | 5 |
| ast | `data/sources/glossaries/ast/meyer-luebke-1935-rew-old.doubtful.tsv` | 2 | 2 |
| ca | `data/sources/glossaries/ca/meyer-luebke-1935-rew-old.doubtful.tsv` | 109 | 106 |
| co | `data/sources/glossaries/co/meyer-luebke-1935-rew-old.doubtful.tsv` | 1 | 1 |
| dlm | `data/sources/glossaries/dlm/meyer-luebke-1935-rew-old.doubtful.tsv` | 7 | 7 |
| eml | `data/sources/glossaries/eml/meyer-luebke-1935-rew-old.doubtful.tsv` | 20 | 20 |
| es | `data/sources/glossaries/es/meyer-luebke-1935-rew-old.doubtful.tsv` | 578 | 514 |
| fr | `data/sources/glossaries/fr/meyer-luebke-1935-rew-old.doubtful.tsv` | 2821 | 2456 |
| frp | `data/sources/glossaries/frp/meyer-luebke-1935-rew-old.doubtful.tsv` | 18 | 18 |
| fur | `data/sources/glossaries/fur/meyer-luebke-1935-rew-old.doubtful.tsv` | 22 | 19 |
| gl | `data/sources/glossaries/gl/meyer-luebke-1935-rew-old.doubtful.tsv` | 13 | 13 |
| gsc | `data/sources/glossaries/gsc/meyer-luebke-1935-rew-old.doubtful.tsv` | 12 | 11 |
| it | `data/sources/glossaries/it/meyer-luebke-1935-rew-old.doubtful.tsv` | 1032 | 874 |
| lij | `data/sources/glossaries/lij/meyer-luebke-1935-rew-old.doubtful.tsv` | 87 | 78 |
| lld | `data/sources/glossaries/lld/meyer-luebke-1935-rew-old.doubtful.tsv` | 2 | 2 |
| lmo | `data/sources/glossaries/lmo/meyer-luebke-1935-rew-old.doubtful.tsv` | 243 | 227 |
| nrf | `data/sources/glossaries/nrf/meyer-luebke-1935-rew-old.doubtful.tsv` | 6 | 6 |
| oc | `data/sources/glossaries/oc/meyer-luebke-1935-rew-old.doubtful.tsv` | 115 | 107 |
| pcd | `data/sources/glossaries/pcd/meyer-luebke-1935-rew-old.doubtful.tsv` | 34 | 27 |
| pms | `data/sources/glossaries/pms/meyer-luebke-1935-rew-old.doubtful.tsv` | 12 | 12 |
| pt | `data/sources/glossaries/pt/meyer-luebke-1935-rew-old.doubtful.tsv` | 329 | 287 |
| rgn | `data/sources/glossaries/rgn/meyer-luebke-1935-rew-old.doubtful.tsv` | 1 | 1 |
| rm | `data/sources/glossaries/rm/meyer-luebke-1935-rew-old.doubtful.tsv` | 35 | 33 |
| ro | `data/sources/glossaries/ro/meyer-luebke-1935-rew-old.doubtful.tsv` | 92 | 78 |
| rup | `data/sources/glossaries/rup/meyer-luebke-1935-rew-old.doubtful.tsv` | 23 | 19 |
| sc | `data/sources/glossaries/sc/meyer-luebke-1935-rew-old.doubtful.tsv` | 150 | 139 |
| scn | `data/sources/glossaries/scn/meyer-luebke-1935-rew-old.doubtful.tsv` | 16 | 16 |
| vec | `data/sources/glossaries/vec/meyer-luebke-1935-rew-old.doubtful.tsv` | 236 | 219 |
| wa | `data/sources/glossaries/wa/meyer-luebke-1935-rew-old.doubtful.tsv` | 55 | 48 |

Total rows: 58024

## LEI, volume XX only (doubtful; yield too low to go on)

Pfister, Max, Wolfgang Schweickard, and Elton Prifti (eds.). *Lessico Etimologico Italiano*
(LEI), vol. XX: *detergere – \*directiare*. Wiesbaden: Reichert. Free PDF
`https://stampa.lei-digitale.it/pdf/LEI%20XX%20(detergere%20-%20*directiare).pdf` (288 pages,
born digital, text layer), in `cross-lect/raw/lei/` (a `[[file]]` in cross.toml). New parser
`cross-lect/parse_lei.py` (columns split on the line count between them with `pdftotext -bbox`;
dialect labels → lects; paragraph-level glosses; letter-spaced phonetic forms joined; gloss
in Italian).

**Yield, measured as asked: about 655 rows from the volume's 576 columns, 270 of them standard
Italian; the dialect rows are lmo 81, vec 80, scn 45, lij 39, pms 37, eml 29, lld 15, rgn 12,
ist 8.** **Sample: 22/40 right (55%) → `.doubtful.tsv`.** The wrong ones: LEI runs many
localities and senses through one paragraph, so the shared gloss lands on the wrong form;
phrases cut at a capital ("a quél Dio" → `a quél`); the phonetic font maps letters to symbols
(`kwánduátrÏne`). Most LEI dialect material is phrases and phonetic transcriptions. Getting
this over 85% would take hours for a few hundred dialect words a volume, so I stopped after
the one volume. The other volumes (I–XV, XIX, XXI, and the fascicles of the newer ones)
are listed at https://stampa.lei-digitale.it/pdf/latinismi.html.


| lect | file | rows | distinct headwords |
|---|---|---|---|
| dlm | `data/sources/glossaries/dlm/lei-2026.doubtful.tsv` | 1 | 1 |
| eml | `data/sources/glossaries/eml/lei-2026.doubtful.tsv` | 19 | 19 |
| fur | `data/sources/glossaries/fur/lei-2026.doubtful.tsv` | 2 | 2 |
| ist | `data/sources/glossaries/ist/lei-2026.doubtful.tsv` | 8 | 8 |
| it | `data/sources/glossaries/it/lei-2026.doubtful.tsv` | 270 | 244 |
| lij | `data/sources/glossaries/lij/lei-2026.doubtful.tsv` | 31 | 26 |
| lld | `data/sources/glossaries/lld/lei-2026.doubtful.tsv` | 15 | 15 |
| lmo | `data/sources/glossaries/lmo/lei-2026.doubtful.tsv` | 74 | 73 |
| pms | `data/sources/glossaries/pms/lei-2026.doubtful.tsv` | 37 | 37 |
| rgn | `data/sources/glossaries/rgn/lei-2026.doubtful.tsv` | 11 | 11 |
| sc | `data/sources/glossaries/sc/lei-2026.doubtful.tsv` | 2 | 2 |
| scn | `data/sources/glossaries/scn/lei-2026.doubtful.tsv` | 32 | 32 |
| vec | `data/sources/glossaries/vec/lei-2026.doubtful.tsv` | 55 | 55 |
| eml | `data/sources/glossaries/eml/lei-2026-old.doubtful.tsv` | 10 | 10 |
| it | `data/sources/glossaries/it/lei-2026-old.doubtful.tsv` | 28 | 27 |
| lij | `data/sources/glossaries/lij/lei-2026-old.doubtful.tsv` | 8 | 8 |
| lmo | `data/sources/glossaries/lmo/lei-2026-old.doubtful.tsv` | 7 | 7 |
| rgn | `data/sources/glossaries/rgn/lei-2026-old.doubtful.tsv` | 1 | 1 |
| scn | `data/sources/glossaries/scn/lei-2026-old.doubtful.tsv` | 13 | 13 |
| vec | `data/sources/glossaries/vec/lei-2026-old.doubtful.tsv` | 25 | 25 |

Total rows: 649


## Not got, and why

- **REWOnline, the rest of the crawl.** `fetch_rewonline.py` (PID 83781, log
  `acq/cross/rew_fetch.log`) stalled on the evening's network outage (DNS failures from
  entry 11949 on) and resumed by itself at about 19:05; it was still fetching, one entry
  every ~2.4 s, at 19:46 with 2,229 of 10,702 entries on disk (finish ≈ 01:30, 21 Dec). The 403: the site
  answers 403 only to curl's default User-Agent (`curl/8.x`); with our User-Agent the home
  page and the `admin-ajax.php` entry call both answer 200, and the crawler (urllib, our
  User-Agent) gets 200s. So it is a User-Agent filter, not a block on us; the crawler was
  left running. When it prints "done", run `parse_rewonline.py` (it also rewrites
  `rewonline-languages.tsv`, then `parse_meyer-luebke-1935-rew.py` can be rerun).
- **LEI beyond volume XX**: measured, yield too low for the work (see the LEI section).
- **DÉRom**: the 272 articles the site lists are all fetched and parsed; nothing left.
- **REW 1935 OCR**: 8,930 of the book's ~9,800 heads found; the misses are heads whose number
  and gloss quote the OCR both garbled (their reflexes fall into the entry before).

## Leads not on my list

- **VerbaAlpina** (LMU Munich, Alpine dialects; CC BY-SA per the site): a public API,
  `https://www.verba-alpina.gwi.uni-muenchen.de/?api=1&action=getIds&version=232` lists
  374,538 datasets (4,790 concepts `C…`, 19,527 morpho-lexical types `L…`, 2,615 communities,
  327,568 single records `S…`); `action=getRecord&id=C1&version=232` returns one concept as CSV
  with every attestation (IPA and original transcription, source atlas and point, community,
  geonames id, type, POS, German concept name, Wikidata QID). Sources: VSI (Ticino → lmo), ALTR
  (Trentino), AIS, ASLEF (fur), ALD-II (lld), ALF, crowd. Forms are transcriptions
  (`.ipa.tsv`), and communities need a locality → lect map; about half of each concept is German.
  Tried one concept (C1: 1,203 rows, 556 Romance). Not taken further.
- **REW 1935 word index** ("Wortverzeichnisse", end of the same OCR file): every Romance word
  of the book by language with its entry number; REWOnline makes it unnecessary.
- **DÉRom printed volumes** (Buchi & Schweickard, *DÉRom: Genèse, méthodes et résultats*,
  de Gruyter 2014, 2016, 2020): mostly the same articles as the site.
