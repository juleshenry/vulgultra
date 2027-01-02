<p align="center"><img src="site/static/img/flag.svg" width="720" alt="Flag of Vulgultra: thirty-six ribbons of coloured light, one per Romance lect, merge through ten spheres into one white beam"></p>

# Vulgultra

*Vulgus* + *ultra*: beyond Vulgar Latin. A constructed language that
**reverses the Vulgar Latin process** and first takes the shortest legal
attested forms in a meaning-aligned Romance grid. Each concept is first
restricted to its shortest legal forms; simulated annealing chooses among
those ties to maximize the union of IPA segments observed in the grid.

well, let's see - the whole enterprise began when i started french. I realized, in my mind, I can form incredibly terse sentences combining spanish/portuguese and french. I wonder, what would happen if I created a
  systematic way to formalize a language with the minimal naturalistic romance blend? I envisioned it as a cyberpunk aesthetic in which a new romance nation alliance was formed and efficiency was prized above all
  else. Then, time was taken to recover all possibilites from all of the daughter langs entirely. In a nutshell, a Romance isolating language. That's the ethos

Canonical spec: [`docs/grammar/grammar.tex`](docs/grammar/grammar.tex).
The optimizer must follow that document.

The grammar as one page: [`docs/grammar/index.html`](docs/grammar/index.html). Every clause is
listed at the top with a link of its own, and marked decided, current build, draft, open or not
addressed. It is made by `python scripts/build_grammar_page.py` from
[`docs/grammar/clauses.md`](docs/grammar/clauses.md), [`docs/decisions.md`](docs/decisions.md),
the code's tables and the current lexicon.

- Every question the grammar still leaves to its author is on the page in one list
  (`index.html#waiting`); `python scripts/build_grammar_page.py --waiting` prints it.
- What must be settled before what is on the page too (`index.html#order`): each undecided clause
  names the clauses it waits on, and the build refuses an order that runs in a circle.
- [`docs/decision_order.html`](docs/decision_order.html), which the same script writes, is that
  order as a form: an answer box under every question, and a Save button that writes the page with
  the answers in it. The answers live in that file. A build reads them out and writes them back;
  `--answers` prints them, and `--take FILE` takes in a copy saved somewhere else.
- The page is modelled on the Interlingua grammar. Each of that grammar's 167 numbered clauses is
  matched to a clause here (`index.html#interlingua`), from
  [`docs/grammar/interlingua_outline.tsv`](docs/grammar/interlingua_outline.tsv) and
  [`docs/grammar/interlingua_gist.tsv`](docs/grammar/interlingua_gist.tsv); the build fails if
  one is left unanswered.

## Architecture

```
Python prep (G2P + repair)  →  JSON candidates  →  Rust SA  →  JSON lexicon
   vulgultra/                       data/              vulgultra-cli/    data/
```

The Python concern boundaries are documented in
[`docs/architecture.md`](docs/architecture.md). The sources are in git under
`data/sources/` and catalogued in [`docs/sources_manifest.md`](docs/sources_manifest.md);
the dumps and scans that are not are pinned in
[`data/sources/sources.toml`](data/sources/sources.toml) and downloaded by
`scripts/fetch_sources.py`. [`CONTRIBUTING.md`](CONTRIBUTING.md) says how to
set up and how to add a source.

Python segments IPA with PanPhon and **repairs before scoring** (glide
formation on both sides of a vowel, so `ai`/`eu` are 1σ; identical-vowel
collapse; last-resort epenthesis; unrepairable
forms are discarded). A *glide* is an *i*/*u* said as a consonant (/j/, /w/)
and adds no syllable; a *diphthong* is a vowel plus a glide in one syllable
(`ai`, `eu`); a *hiatus* is two neighbouring vowels in separate syllables
(es *co-mí-a*, 2 syllables for `-ía`). A glide is written with its vowel's
letter, as the daughters write their diphthongs (*agua*, *noi*, not *agwa*,
*noy*); an *i* or *u* that is a vowel of its own beside another vowel takes an
acute (*fría*), and /j/ between two vowels is *y* (*oyes*). The segment pool is derived from the active Romance
grid; there is no fixed target-inventory ceiling. The minimum-syllable slice
is a hard shortlist, so Rust SA cannot buy a shorter word with extra sounds.

## Quick Start

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python3 scripts/run_vulgultra.py --iterations 2000000
```

The command also refreshes the phrase report from that exact annealed
lexicon. An optional five-language Bible lexicon grid can be compiled as
described in [`docs/bible_grid.md`](docs/bible_grid.md), then passed with
`--bible-grid data/bible/concept_grid.json`. This importer is the one on
disk; step 6 of [`TODO.md`](TODO.md) replaces it with rows built from
each lect's candidate forms.
Once the five aligned TSVs exist, the complete Bible-to-lexicon run is:

```bash
.venv/bin/python3 scripts/run_vulgultra.py \
  --bible-input-dir data/bible/lexicons
```

The repository does not auto-align Bible words: the five TSVs are the
auditable, licensed lexical input. The Bible texts themselves (Latin and the
five anchors) are fetched by `scripts/fetch_bible_texts.py` into the
untracked `data/` folder; see [`docs/bible_sources.md`](docs/bible_sources.md).
The run compiles the TSVs into a concept grid, merges that grid with the
36-lect Romance grid, shortlists legal candidates, anneals roots, selects
endings, and renders the scorecard.

The report at [`docs/eval/romance_scorecard.md`](docs/eval/romance_scorecard.md)
is generated by `scripts/es_pt_beta.py` (the script's name is historical).
The source grid is 36 lects, and the report embeds the source list and input
hashes. Check that it matches the candidates and lexicon the run wrote
(`data/candidates.json`, `data/vulgultra_lexicon.json`) with:

```bash
.venv/bin/python3 scripts/es_pt_beta.py --check
```

## Energy

```
Stage 1: hard shortlist of each concept's shortest legal grid forms.
Root SA: maximize |Φ_root|; ending costs are fixed during root moves.
Then choose morphology with E_morph = −|Φ_root ∪ Φ_ending|
  + 200 Σ σ(ending) + 1e5 · collisions
  + 2000 · leftover violations
(collisions = identical noun cells + identical non-finite verb cells;
 finite verb rows have no collision or distance term)
```

There is no target inventory size or phoneme ceiling. The root tie-break is
kept separate so a productive ending assembled from the full grid cannot
pre-fill the inventory before roots are annealed. Attested lect paradigms
remain candidates (verb cells keep their attested length, noun cells are
1σ); a separate `grid-inventory` paradigm builds legal 1σ
endings from the segments in the shortlisted grid. Those combinations are
productive proposals, not claims that the sequence is an attested morpheme.
Source lect and evidence stay visible for auditing, but neither source spread
nor inferred morpheme uniformity affects selection. Every root candidate
comes from the grid.

Proper-name rows (`pos=proper_noun` or `character`) are retained as lexical
roots but realized invariantly. Verb rows choose legal person endings first
and then maximize newly contributed phones; noun/adjective tables use the same
post-root morphology objective.

## Phonotactics (reverse VL)

- Latin `sC` onsets are legal (undo Western *e*-prothesis)
- Sonorant + glide (`nj`, `lw`) is a legal onset
- Any single coda; `CC` if sonorant+C or `s`+stop
- **Geminates are legal.** IPA vowel qualities remain distinct when they occur
- Glides `/j w/` are consonants; syllable count = number of vowels
- Penultimate stress by default. A word stressed elsewhere in its source lect keeps that stress, marked with an accent

## Morphology

- **Nouns and adjectives:** gender × number = 4 cells. The singular is the root itself, as attested; the plural ending is 1σ. There is no case: none is restored, and a noun is the same word as subject and as object
- **Verbs:** one stem; each finite cell may come from any lect and keeps its attested ending whole (`amos` stays `amos`; only nominal cells are clipped to 1σ). Fewer syllables still win among candidates. Among equal-length ties, prefer concordance (shared person coda across tenses, e.g. present `ons` tips future toward `erons`).
- No collision or distance rule on finite verb rows: person syncretism (Venetian 3sg = 3pl) is legal. Noun cells and the non-finite verb cells stay distinct.
- Inchoative infix (Spanish `-zc-` *conocer*, Italian `-isc-` *finire*, Romanian `-ez`/`-esc`, Catalan `-eix-`, Occitan/French `-iss-`) is a stem allomorph: it is stripped into the stem before ending extraction, the verb joins its conjugation class, and regular 1sg is `-o`.
- Articles `o/a/os/as` mark definiteness; word order and prepositions mark role
- Copula is suppletive (`so / es / e / som / sos / son`)

## Project structure

```
vulgultra/                  Python package
  *_constants.py        grammar/source values with rationale
  phonology.py          IPA, repair, syllabify, orthography
  grid.py               evidence-bearing grid cells
  g2p.py                transcription/repair boundary
  candidate_prep.py     legal filtering + minimum-σ shortlist
  paradigms.py          attested tables + productive grid-inventory endings
  optimizer.py          Python SA (testing/reference)
  serialization.py      Python↔Rust JSON boundary
  pipeline.py           CLI/orchestration facade
  realize.py            gender, number, articles, copula

vulgultra-cli/         Rust SA (root ties; endings enumerated from catalog)
scripts/               fetch, harvest, audit and report scripts
site/                  lesson site skeleton; built by scripts/build_site.py (site/README.md)
docs/grammar/grammar.tex
docs/grammar/index.html             # generated from clauses.md; scripts/build_grammar_page.py
docs/eval/romance_scorecard.md      # generated; run is |L| daughters
data/words/             per-lect corpora
data/sources/           glossaries, OCR, extracts, notes; sources.toml pins the downloads
xmls/                   Wiktionary / Wikipedia dumps (downloaded: scripts/fetch_sources.py)
```

## Source lects

36 Romance daughters, grouped by branch. Latin (`la`) and English (`en`)
are reserved: they never compete in the knapsack.

| Branch | Theme | Lects |
|---|---|---|
| Ibero | `o` (`u` in ast/ext) | `es` Spanish, `pt` Portuguese, `gl` Galician, `an` Aragonese, `ast` Asturian, `ext` Extremaduran, `lad` Ladino, `mwl` Mirandese |
| Occitano | `e` | `oc` Occitan, `ca` Catalan, `gsc` Gascon |
| Oil | `e` | `fr` French, `wa` Walloon, `pcd` Picard, `nrf` Norman, `gallo` Gallo (no ISO 639-3; `glw` is Glavda) |
| Arpitan | `o` | `frp` Franco-Provençal |
| Gallo-Italian | `o` | `lmo` Lombard, `pms` Piedmontese, `lij` Ligurian, `eml` Emilian, `rgn` Romagnol |
| Italo-Dalmatian | `o` / `u` | `it` Italian, `vec` Venetan, `ist` Istriot, `dlm` Dalmatian (`o`); `scn` Sicilian, `co` Corsican (`u`) |
| Rhaeto | mixed | `rm` Romansh, `fur` Friulian, `lld` Ladin |
| Sardinian | `u` | `sc` Sardinian |
| Eastern | `u` | `ro` Romanian, `rup` Aromanian, `ruo` Istro-Romanian, `ruq` Megleno-Romanian |

Norman is `nrf`. Extremaduran is kept (book source). Empty grid cells stay
unknown unless a sourced direct/nearest equivalent is supplied. The grid
defaults to the curated core list and can be extended with the five anchor
Bible lexicons.

Corpus counts: [`docs/corpus.md`](docs/corpus.md). Remaining work, in order:
[`TODO.md`](TODO.md). Decisions waiting: [`docs/decisions.md`](docs/decisions.md).

If you want to grow the thin lects, the [Wikimedia Incubator](https://incubator.wikimedia.org/) takes entries.

## Licence

[MIT](LICENSE). Source files under `data/` keep their own licences, listed in
[`data/sources/LICENSES.md`](data/sources/LICENSES.md).
