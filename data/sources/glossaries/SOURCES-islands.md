# acq agent "islands": sc, co, scn, oc, gsc (20 December 2026)

Repo paths are relative to /Users/enrique/Desktop/v/vulgultra/data/sources/glossaries/.
"Sample" = 50 random rows printed beside the source line and read; count of rows whose headword
and gloss are as the source gives them.

## Tables

| lect | variety | file | rows | distinct headwords | reference | sample |
|---|---|---|---:|---:|---|---|
| sc | Logudorese (Spano's tag Log.) | `sc/spano-1851-log.tsv` | 25,809 | 14,466 | G. Spano, *Vocabolariu sardu-italianu* (Cagliari 1851), in the re-edition ed. G. Paulis, Nuoro: Ilisso 2004 (Bibliotheca Sarda), with the 5,000 lemmas of Spano's manuscript appendix merged in. archive.org OCR: https://archive.org/download/vocabolariu-sardu-italianu/Vocabolariu_Sardu_Italianu_Spano_djvu.txt (already in sources.toml). Parser `sc/parse_spano-1851-vocabolariu.py` | 45/50 over all seven tables together (errors: 2 OCR-garbled headwords `biscalna`, `aggobbèài`; 1 OCR gloss `giansenòsta`; 1 abbreviation fragment as gloss; 1 Campidanese participle `-au` glossed as its verb, now fixed) |
| sc | Campidanese (Mer.) | `sc/spano-1851-mer.tsv` | 17,341 | 9,891 | same | same |
| sc | all dialects (Dial. Com.) | `sc/spano-1851-common.tsv` | 9,701 | 5,407 | same | same |
| sc | no tag in the entry | `sc/spano-1851-untagged.tsv` | 2,408 | 1,433 | same | same |
| sc? | "Settentrionale" (Sett.) = Sassarese and Gallurese together | `sc/spano-1851-sett.tsv` | 6,845 | 3,731 | same | same |
| sc? | Gallurese (Gall.) | `sc/spano-1851-gall.tsv` | 1,820 | 1,185 | same | same |
| sc? | Sassarese (Sass.) | `sc/spano-1851-sass.tsv` | 61 | 40 | same | same |
| scn | not stated (general) | `scn/dieli-2011-vocabulary.tsv` | 30,627 (18,368 en, 12,259 it) | 12,057 | A. V. Dieli, *Sicilian Vocabulary* (Sicilian–Italian–English and English–Italian–Sicilian, eight pages, last revised May 2011), http://www.dieli.net/SicilyPage/SicilianLanguage/ (SicVoAtoC.html … VocabStoZ.html), fetched 20 Dec 2026. Parser `scn/parse_dieli-2011-vocabulary.py` | 50/50 as the source gives them (pos is the Sicilian cell's `{m}`/`{f}`/`{v}`; a few of Dieli's own pairs are odd, e.g. `mei` "mine" glossed miniera) |
| scn | Palermo | `scn/biundi-1851-vocabolario.tsv` | 5,289 (it) | 3,788 | G. Biundi, *Vocabolario manuale completo siciliano-italiano* (Palermo 1851), archive.org's OCR of the Illinois copy, https://archive.org/details/vocabolariomanua00biun. Parser `scn/parse_biundi-1851-vocabolario.py`. Headwords keep Biundi's stress accents (`campaniàri`); a headword is kept only if its accent-free form is attested in Traina 1868 (either OCR reading), Dieli or GATITOS, and a gloss only if all its words are Italian forms in Wiktionary | 49/50 (the error: OCR `Stòlu` for `Stàtu`, which passes because Traina has a real `stolu`) |
| gsc | Aranese (Salardú, Naut Aran), normative spelling | `gsc/condo-1915-vocabulari.tsv` | 1,535 (ca) | 1,327 | J. Condò, *Vocabulari aranés*, Butlletí de Dialectologia Catalana 3 (1915); here the Institut d'Estudis Aranesi's extract "adaptat ara grafia normativa", 2016, born-digital PDF: https://www.institutestudisaranesi.cat/wp-content/uploads/2017/08/Vocabulari-interior-OK.pdf (`gsc/raw/iea_vocabulari-interior.pdf`). Parser `gsc/parse_condo-1915-vocabulari.py` (word boxes from `pdftotext -bbox`, columns split at the gutter) | 48/50 (errors: an Aranese phrase taken as a Catalan gloss in `dit` "dit pòdo"; a list fragment `carriotar` "pedres") |
| gsc | Aranese, normative (IEA) | `gsc/iea-2017-vocabulari-basic.tsv` | 2,335 (gsc: Aranese definitions and synonyms) | 2,057 | Institut d'Estudis Aranesi, *Vocabulari basic der aranés* (Vielha: IEA, 1st ed. Dec 2017, ISBN 978-84-697-8304-7), https://www.institutestudisaranesi.cat/wp-content/uploads/2018/11/BASIC.pdf. Parser `gsc/parse_iea-2017-vocabulari-basic.py` (pdftotext -bbox, two columns). Monolingual: the gloss is the first sense of the Aranese definition (≤12 words) or a synonym after `Sin.:` | 49/50 (one gloss with a word split by the line break, `sue nhen`; the parser now joins soft-hyphen breaks) |

Spano, second run: the parser now (1) drops a Campidanese participle listed beside its verb
(`avviziài, -au, v. a. e r. Mer.`; the old rule knew only accented `-àu`), and (2) gives forms
listed one after another before a tag that tag too (`isossàre, isossigheddare, v. a. Log.`: both
Log.). Untagged rows fell from 6,360 to 2,408; the other tables grew.

**Gallurese and Sassarese (sett, gall, sass): they should not count as sc.** Both are
Corsican-type varieties (Gallurese is in effect southern Corsican; Sassarese a Corso-Sardinian
transitional variety with Tuscan/Corsican morphology: article `lu`, plural `-i`, `-à` infinitives
in the Sett. forms Spano gives, e.g. `istorrà`, `disseccà`, `estremunzià`). ISO gives them their
own codes (sdn, sdc). They sit in `sc/` only because the parser writes one table per tag. If the
grid should leave them out, move the three tables out of `sc/` (or into `co/` if Gallurese and
Sassarese are to count as Corsican, the question docs/sources_leads.md also raises for the
Gallurese Jonah). The owner decides; I have not moved them.

## Tables whose crawl was still running at the last update (counts are of that moment; re-run the parser when the crawl ends)

| lect | variety | file | rows | distinct headwords | reference | sample |
|---|---|---|---:|---:|---|---|
| sc | all varieties (Puddu's spellings) | `sc/puddu-2026-ditzionariu.tsv` | (see final section) | | M. Puddu, *Ditzionàriu in línia de sa limba e de sa cultura sarda*, https://ditzionariu.nor-web.eu/ (browse pages `/leghe/{letter}/{n}`), fetched 20 Dec 2026. Parser `sc/parse_puddu-2026-ditzionariu.py`. Translations it, fr, en, es, de; the Italian ones carry Puddu's stress accents (`archétto`, `pésce`) as he prints them | 50/50 (structured links) |
| sc | same | `sc/puddu-2026-ditzionariu-crossref.tsv` | | | same: entries with no translation of their own that name another spelling or a bare `→` cross-reference on their head line take that entry's translations (`arbítriu` → `albítriu`, `cànnavu` → `cànnabu`) | 20/20 links read: all spelling variants of the same word |
| sc | same | `sc/puddu-2026-ditzionariu-definitions.tsv` | | | same: Puddu's Sardinian definition (first clause, ≤12 words) for entries with no translation; gloss_lang `sc`, a monolingual gloss: count it only if the grid uses such glosses | read 20: all definitions |
| co | Corsican, all (INFCOR lists variants) | `co/infcor-2026.tsv` | | | ADECEC, INFCOR *Banca di dati di a lingua corsa*, https://adecec.net/infcor/ (the site's search JSON), fetched 20 Dec 2026. Parser `co/parse_infcor-2026.py`. Headword and its listed variants × French, Italian, English glosses | 50/50 as the source gives them (the source has its own slips, e.g. `gitation`, a Corsican word in the Italian field) |
| co | Corsican, by locality (all of Corsica but Bonifacio) | `co/bdlc-2026.tsv` | | | Università di Corsica, BDLC, *Banca di Dati di a Lingua Corsa*, https://bdlc.univ-corse.fr/ (the thematic search pages and the answer JSON its tables load), fetched from 20 Dec 2026. Parser `co/parse_bdlc-2026.py`. Headword = the BDLC's lemma for one locality's answer; gloss = the question's English label (`'tool' used to thresh wheat`) | 50/50 as the source gives them (the gloss is what the atlas asked, so a locality's answer can be a near-synonym: `carru à boii` for 'plough'; labels over eight words are cut to the quoted word: `ommara` 'iron' for "piece of raw 'iron' from which the share is made") |
| co? | Gallurese (La Maddalena) and Sassarese (Sassari) | `co/bdlc-2026-sardinia.tsv` | | | same, the two Sardinian points; kept apart as with Spano's gall/sass | |
| lij | Bonifacio (Ligurian) | `co/bdlc-2026-bonifacio.tsv` | | | same, the Bonifacio point: its dialect is Ligurian, so this table belongs to lij if anywhere | |
| sc | Logudorese (Ozieri) | `sc/casu-2002-vocabolario.tsv` | | | P. Casu, *Vocabolario sardo logudorese-italiano*, ed. G. Paulis (Nuoro: ISRE / Ilisso 2002; Casu wrote it before 1954), online consultation of ISRE, https://www.isresardegna.org/centro-documentale/fondi-storici/vocabolario-casu/consultazione-casu/ (the site's own admin-ajax actions `vocabolario_get_words`, `vocabolario_get_info`), fetched from 20 Dec 2026. Parser `sc/parse_casu-2002-vocabolario.py`. Italian glosses of each sense, ≤4 words; usage notes and example phrases left out | 47/50 on letter A (errors: fragments `al`, `alla ribellione`, the abbreviation `specialm`; the parser now drops all three kinds); 25/25 over all letters after the whole crawl (2026-12-24) |
| oc | Lengadocian | `oc/dicodoc-2026-lengadocian.tsv` | | | Lo Congrès permanent de la lenga occitana, dicod'Òc, https://dicodoc.eu/oc/diccionaris (the site's own search pages), fetched 20 Dec 2026: rows of Laux, *Dictionnaire occitan–français* (Languedoc), and Lagarde. Parser `oc/parse_dicodoc-2026.py oc` | 50/50 (some ≤3-word example phrases kept as pairs: `tu amb ieu` / `toi et moi`) |
| oc | Provençal | `oc/dicodoc-2026-provencau.tsv` | | | same: rows of the CREO Provença dictionary | 24/25 (a feminine head paired with the masculine gloss; the parser now pairs `-aire, -arèla` with `celui…, celle…` by position) |
| oc | Vivaro-Alpine | `oc/dicodoc-2026-vivaroaupenc.tsv` | | | same: rows of Grange (Vivaro-Alpine, with etymologies) | 29/30 read (one fragment, `acaçar` : `d'une couverture`; `s' acautar` with a space, from the page's tags, is now joined) |
| oc | Limousin | `oc/dicodoc-2026-lemosin.tsv` | | | same, French–Occitan, Limousin only (Lexic lemosin, Lo Basic), reversed | |
| oc | Auvergnat | `oc/dicodoc-2026-auvernhat.tsv` | | | same, French–Occitan, Auvergnat only (Omelhièr, Lo Basic), reversed | |
| oc | Provençal, Mistral's spelling | `oc/dicodoc-2026-tdf.tsv` | | | F. Mistral, *Lou Tresor dóu Felibrige* (1879–86), digital version in dicod'Òc | |
| gsc | Gascon | `gsc/dicodoc-2026-gascon.tsv` | | | same as Lengadocian: rows of Per Noste and Rei Bèthvéder. Parser `gsc/parse_dicodoc-2026.py` (runs `oc/parse_dicodoc-2026.py gsc`; raw in `oc/raw/scrape-dicodoc/`) | 25/25 |
| gsc | Aranese | `gsc/dicodoc-2026-aranes.tsv` | | | same, Spanish–Aranese (F. Vergés, *Diccionari castelhan–aranés*) and Catalan–Aranese, reversed: the Aranese word is the headword, the Spanish or Catalan head its gloss | 50/50 (two example phrases had a sentence capital, now lower-cased) |
| gsc | Gascon (Béarnais) | `gsc/dicodoc-2026-palay.tsv` | | | S. Palay, *Dictionnaire du béarnais et du gascon modernes* (1932–34), provisional digital version in dicod'Òc | |

Raw of the crawls: `co/raw/scrape-infcor/swift-mot_corse.jsonl`, `sc/raw/scrape-ditzionariu/leghe/`,
`sc/raw/scrape-isre-casu/`, `oc/raw/scrape-dicodoc/`.

## Not got, and why

- **Casu (sc)**: got whole since; see *Casu crawl finished* below.
- **Lo Congrès's API (api.locongres.org)**: needs a personal key from an account. Needs the owner.
  The crawl used the public search pages instead, which give the same entries.
- **dicod'Òc, oc-oc `CANTAL`** (the Cantal dictionary, Occitan–Occitan): not crawled for want of
  time; config `cantal` is in `crawl_dicodoc.py`.
- **web.archive.org is unreachable from this machine** (empty replies to curl; WebFetch refuses
  the host). That blocks the PDFs that now live only there: Rubattu's *Dizionario universale della
  lingua di Sardegna* (sardegnacultura.it), and the Campidanese lists of Casciu and Onnis Melis.
- **limbasardasudsardigna.it** does not resolve.
- **Martelli, *Vocabolario logudorese-campidanese-italiano* (1930)**, Sardegna Digital Library,
  https://www.sardegnadigitallibrary.it/mmt/fullsize/2009042213012700131.pdf (28 MB, 290 pages):
  downloaded to scratch only, not kept. Image-only, three narrow columns per page of small bold
  type; Tesseract `ita` on one page at 300 dpi gives fragments (`Canscioletta 1, — ala della ca-`),
  no usable head–gloss lines. Would need column cropping and a better model, or reading by eye.
- **Condò 1915 in the IEC scan** (`gsc/raw/condo-1915_iec.pdf`): the printed text uses phonetic
  letters the OCR mangles; the IEA's 2017 re-edition (`gsc/raw/iea_vocabulari-interior.pdf`) gives
  the same vocabulary in normative spelling and is what the table uses.
- **Perez, *Vocabolario siciliano-italiano attenente a cose domestiche, a parecchie arti e ad alcuni
  mestieri* (Palermo 1870)**, archive.org item
  `Vocabolario-siciliano-italiano-Attenente-a-cose-domestiche-a-parecchie-arti-e-ad-PHAIDRA_o_99947`
  (Padua copy, PHAIDRA): looked at, not parsed. The Italian equivalents read well (`..., Soglia.`)
  but the Sicilian heads are in a type the OCR wrecks (`Ffnnniiia` for *Fimmina*, `Sierru` for
  *Sterru*); a new OCR of the heads, or reading them by eye, would be needed. Thematic (house,
  trades), about 286 pages.
- **Puddu, the end of the crawl**: `crawl_puddu.py` was at letter D of 22 when I stopped; it
  resumes. Re-run `sc/parse_puddu-2026-ditzionariu.py` when it ends.

## Leads not on my list

- dicod'Òc also serves Mistral's *Tresor dóu Felibrige* (`historic`, dic TDF; crawled as `tdf`) and
  the Cantal dictionary (`oc-oc`, CANTAL), and French–Occitan for Limousin and Auvergnat (Lexic
  lemosin, Omelhièr, Lo Basic; crawled as `fr-oc-lemosin`, `fr-oc-auvern`).
- BDLC, Banca di Dati di a Lingua Corsa (https://bdlc.univ-corse.fr/): the atlas answers, one
  form per locality for 3,946 questions with English labels; crawled (`co/raw/scrape-bdlc/`). It
  also has La Maddalena (Gallurese), Sassari and Bonifacio (Ligurian) points.
- Aranese: DOA, *Diccionari ortografic der aranés* (https://www.doa.institutestudisaranesi.cat/);
  diccionari.cat's *Diccionari der aranés*; diccionariaranes.com (ethportau.com);
  cercador.aranes.org; aranes.org/docs/lexic-rl.pdf; the IEA's scanned *Ampliacion deth
  diccionari* (2024); the Universitat de Barcelona's LexicAran list.
- Sardinian: Rubattu, *Dizionario universale della lingua di Sardegna* (sardegnacultura.it PDF,
  now only in the Wayback Machine); Casciu, *Vocabulariu campidanesu-italianu*; Onnis Melis,
  *Fueddariu*; Martelli 1930 (Sardegna Digital Library, above); SarduDict; for Sassarese, the
  Togo dictionary.

## State at commit, 21 December 2026

The agent stopped at the usage limit after its last note; the coordinator re-ran the parsers on everything on disk, added the Palay reading to `oc/parse_dicodoc-2026.py` (the agent had crawled Palay but not yet parsed it; sample 45/50 after clean-up), and committed. Counts now:

| table | rows | headwords |
|---|---:|---:|
| `co/infcor-2026.tsv` | 390227 | 90820 |
| `co/bdlc-2026.tsv` | 31384 | 23573 |
| `co/bdlc-2026-sardinia.tsv` | 693 | 678 |
| `co/bdlc-2026-bonifacio.tsv` | 1573 | 1459 |
| `sc/puddu-2026-ditzionariu.tsv` | 164760 | 24879 |
| `sc/puddu-2026-ditzionariu-crossref.tsv` | 181559 | 25869 |
| `sc/puddu-2026-ditzionariu-definitions.tsv` | 31086 | 30759 |
| `sc/casu-2002-vocabolario.tsv` | 69024 | 37855 |
| `oc/dicodoc-2026-lengadocian.tsv` | 10078 | 5660 |
| `oc/dicodoc-2026-provencau.tsv` | 8769 | 5045 |
| `oc/dicodoc-2026-vivaroaupenc.tsv` | 1056 | 713 |
| `gsc/dicodoc-2026-gascon.tsv` | 2019 | 1570 |
| `gsc/dicodoc-2026-aranes.tsv` | 350998 | 128314 |
| `gsc/dicodoc-2026-palay.tsv` | 15969 | 8252 |
| `scn/traina-1868-vocabolario.tsv` | 17834 | 14851 |

- `scn/traina-1868-vocabolario.tsv`: A. Traina, *Nuovo vocabolario siciliano-italiano* (Palermo 1868), archive.org `bub_gb_g3hRYCA1qyYC`, archive.org's OCR and Tesseract read together (`scn/parse_traina-1868-vocabolario.py`, `scn/ocr_traina-1868.py`); written after the agent's last note; 12/12 read right in a spot check.
- Still crawling at commit: Casu (`sc/raw/scrape-isre-casu/entries.jsonl`, 7,346 of 54,683 entries; the server resets connections) and dicod'Òc (palay, then fr-oc-lemosin, fr-oc-auvern, tdf; the server answers 500 for long stretches). A watcher re-runs `sc/parse_casu-2002-vocabolario.py`, `oc/parse_dicodoc-2026.py` and `gsc/parse_dicodoc-2026.py` when they end.

### dicod'Òc crawl finished (21 December)

All seven configs crawled. Rebuilt: `oc/dicodoc-2026-lengadocian.tsv` 81,520 rows / 47,191 headwords;
`oc/dicodoc-2026-provencau.tsv` 77,329 / 46,879; `oc/dicodoc-2026-vivaroaupenc.tsv` 6,602 / 4,785;
`oc/dicodoc-2026-lemosin.tsv` 24,639 / 18,838 (new; reads right in a 10-row check);
`oc/dicodoc-2026-auvernhat.tsv` 12,671 / 7,456 (new; variety tags such as `{ LBR` stripped from heads);
`gsc/dicodoc-2026-gascon.tsv` 14,212 / 11,396. Mistral's *Lou Tresor dóu Felibrige*, as dicod'Òc
serves it, is an OCR of the printed page: `oc/dicodoc-2026-tdf.doubtful.tsv` 52,564 rows / 16,206
headwords, about 30 of 50 right in a sample (garbled heads like `rkdegi`, some glosses that are
places), so it is kept as doubtful and not counted.

### Casu crawl finished (24 December)

All 54,683 entries of `sc/raw/scrape-isre-casu/entries.jsonl` fetched. Rebuilt:
`sc/casu-2002-vocabolario.tsv` 69,024 rows / 37,855 headwords (was 10,559 / 5,254 from the first
7,346 entries). 25 random rows read against their entries: all right (one, `isparinàda` "l'azione di
rompere", is the head of a longer defining phrase).
