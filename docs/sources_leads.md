# Sources: a review of what is on disk, and what to add

Hand-written, 18–19 December 2026. What was fetched in this pass (on disk
now, pinned in [`sources.toml`](../data/sources/sources.toml)); what is wrong
with the data already here; lect by lect, the open or public-domain sources
not yet used; the repository notes these findings overturn; cross-lect
sources; and what needs a person to ask or log in. Nothing here has a parser
yet, and nothing feeds the grid or the Bible lexicon.

"Verified" means the file or page was fetched in this pass and looked at.
Since 20 December 2026 every lead here is taken, whatever its licence, and
the never-scrape list is gone ([`decisions.md`](decisions.md), *Picked so
far*). The licence column below is a record of what each source says, not a
reason to skip it; the word tables from all of them go in git.

## 1. Fetched in this pass

| Path | What | Lects it helps most | Size | Licence |
|---|---|---|---|---|
| `data/sources/ais_reloaded/` | *AIS, reloaded* 2.0.0 (Loporcaro et al., Zurich, April 2026): every form of the Jaberg–Jud atlas, original transcription **and IPA**, 407 points, 3,970 maps, 807,358 forms with IPA; plus 150,898 forms recorded anew in Southern Switzerland and Lombardy. About 1,800–2,400 forms per point | ist (Rovigno 2,431, Dignano 1,909), rgn (Ravenna 1,867), eml (Bologna 1,916, Parma 1,829), lld (Selva in Gardena 2,014, Colfosco 1,839), rm (Ems 2,080, Zernez 2,049), fur, sc (Nuoro, Bitti, Cagliari), lij, pms, lmo, vec | 79 MB | CC BY-NC-SA 4.0; git for the small tables, download for the two form tables |
| `data/sources/tppsr/` | *Tableaux phonétiques des patois suisses romands* (Gauchat, Jeanjaquet, Tappolet 1925), lexibank CLDF v1.1.3: **58 Franco-Provençal localities** recorded 1903–10 (and 4 Franc-Comtois), 480 concepts each with French and Latin glosses, phonetic notation with IPA segments; 27,616 Franco-Provençal forms, plus example phrases | frp | 33 MB checkout | CC BY 4.0; download (git checkout) |
| `data/sources/rvid/` | The whole Romance Verbal Inflection Dataset 2.0.4 (the repo had only its Megleno-Romanian part): 74 varieties, 155,000 forms in IPA with stress, each verb keyed by its Latin etymon (`veˈri` ← *uenire*) | verbs of ruo (32 verbs; the conjugation files have 7), frp (65 + 56; have 5), ist (20; have 9), rgn (21; have 10), dlm 40, rup 48, pcd 49, co 25, sc, rm (Surselvan 103), lld, wa, nrf (Jersey, Guernsey) | 68 MB checkout | GPL-3.0; download (git checkout) |
| `data/sources/etym/raw/` | archive.org OCR of four dictionaries keyed by Latin etymon: Meyer-Lübke's **REW** 3rd ed. 1935 and 1st ed. 1911; **Pușcariu** 1905 (Latin element of Romanian, with `[ar. …, mgl. …, ir. …]` per entry, about 1,950 entries); **Candrea and Densusianu** 1907–14 (A–Putea, Megleno and Aromanian forms with French glosses) | REW: every lect (several hundred forms each for dlm, rup, rgn, eml, wa, pcd, nrf, co; thousands for sc, rm, fur); Pușcariu, Candrea: ruq, ruo, rup | 12 MB | REW: download (1935: public domain under life + 70, US term possibly to end 2030); Pușcariu, Candrea: git |
| `data/sources/frwikt_kaikki/frp.jsonl` | Kaikki extract of the French Wiktionary's Francoprovençal entries: 6,841 rows, **2,356 with IPA**, variety tags (Valaisan 1,922, Valdôtain 965, Vaudois 552, Piémont 494, Lyonnais 409, Fribourgeois 396 …), conjugated forms. 2,584 of its lemmas are not in `frwikt_blocks/frp.jsonl`, which was cut from an older dump and keeps no IPA | frp | 9.6 MB | CC BY-SA; download (Kaikki section, `stable = false`) |
| `data/sources/restaure_picard/` | RESTAURE *Annotated Corpus for Picard* (Zenodo 1484398, 2018): 25 texts from 1862 to 2012, Nord, Pas-de-Calais, Somme and Belgian Picard, CoNLL-U with **lemma, part of speech and French gloss on every token** (`kôp` → *coup*), about 12,600 lines | pcd | 0.6 MB | CC BY-SA 4.0; git |
| `data/sources/aromanian_tales/` | Aromanian tales sentence-aligned with Romanian, English, French and Spanish, the Aromanian in four spellings (Petrariu and Nisioi 2024) | rup | 8 MB checkout | GPL-3.0; download (git checkout). Who holds the rights in the source stories is not stated |
| `data/sources/glossaries/wa/raw/haust-1933_djvu.txt` | Haust, *Dictionnaire liégeois* (1933), Tesseract 5 OCR: about 9 headwords in 10 right; Liège *å* comes out *ä* throughout, one global fix | wa | 3.4 MB | Haust died in **1946** (Wikidata), so public domain in Belgium since 2017; US term possibly to end 2028; download |
| `data/sources/glossaries/sc/raw/spano-2004_djvu.txt` | Spano, *Vocabolariu sardu-italianu* (1851), in Ilisso's 2004 re-typeset edition: clean OCR with the stress accents and the *Log. / Mer. / Sett.* variety tags kept, Latin etyma (`bentu, m. Log. Mer. vento … Lat. ventus`). The repo's notes call Spano's OCR too poor; that was the old scan | sc (spoken varieties, not LSC) | 2.4 MB | Spano d. 1878, text public domain; the edition is Ilisso's, so download only, not committed |

The OCR of REW loses letters with diacritics (`h́ic` comes out `Aic`); plain
forms survive (`vegl. fuk`, `megl. ic`, `romagn. fioba`). Pușcariu's OCR keeps
the structure and misreads some letters (`mer` as `tner`). Both need a second
reading or a dictionary check per form, like the repo's other **scan** rows.

## 2. The data already here

Measured on the checkout of 18 December.

**The lemma counts in [`corpus.md`](corpus.md) are entry counts, and most
entries are bare.** The table counts every key of `{code}_words.json`, and for
most large lects those are Apertium headwords or Wiktionary titles with no
gloss, no part of speech and no source sentence:

| lect | entries | with a gloss | what the rest are |
|---|---:|---:|---|
| sc | 103,702 | 1,302 | Apertium, 34,248 of them capitalised names (*Surprenant*, *Latham*, *Șerbu*) |
| mwl | 60,207 | 624 | Apertium; see below |
| an | 58,746 | 1,618 | Apertium; 25,008 capitalised |
| oc | 235,721 | 7,147 | Apertium and titles; 5,807 keys not in Latin script |
| gsc | 66,615 | 0 | Apertium; 99.4% of the keys are also in the Occitan table |
| ca, es, fr, gl | 39,000–61,000 | 0 | Apertium only. The Spanish table holds Asturian forms (*entucáu*, *esllaváu*) |
| lmo | 35,741 | 0 | Lombard Wiktionary titles, 5,089 of them phrases, some Italian (*distare*) |
| wa | 42,716 | 2,598 | Walloon Wiktionary titles |
| frp | 82 | 0 | all 82 are `Wt/frp/…` Incubator page titles with the prefix left on. The Bible lexicon is not this thin: it reads `frwikt_blocks/frp.jsonl` (1,852 rows) and `kaikki_full/frp.jsonl` (893) |
| pcd | 765 | 0 | all 765 are `Wt/pcd/…` titles |
| pms | 4,053 | 845 | 3,020 `Wt/pms/…` titles |

The grid audit and the Bible lexicon read the Kaikki extracts and the glossary
tables directly, so this does not reach the optimizer today. But the gloss
ingest (`vulgultra/pipeline.py`), `families.py` and `harvest_verbix.py` read
these tables, and the 10k bar in `corpus.md` is met on counts that mean little
for Franco-Provençal, Picard, Sardinian, Mirandese and Gascon.

**Bare stems are listed as words.** `scripts/collect_10k.py` (`lemmas_from_dix`)
takes every `<i>…</i>` of an Apertium dictionary as a lemma; `<i>` holds the
invariant part of a paradigm. So Aragonese *espunt, alumbr*, Asturian *rabuñ,
sopl*, Galician *afill, bañ*, Sardinian *istell, cannugr* and Sicilian
*ditirmin, giudizzius* stand beside their infinitives: about 1,900 in an, 1,240
in ast, 1,970 in gl, 3,970 in sc and 8,080 in scn.

**The Mirandese Apertium rows look generated from Portuguese.** A random
sample of the 59,004 Apertium-only entries: *ridicularizaçon, reparabilidade,
cunfucianista, grindélia, pistácia, homogeneizar, mongoloide*, and fragments
(*metalizá, reatibá, catastró, ebé*). These are Portuguese words respelled by
rule, not attested Mirandese, against axiom 3 if they were ever read as
evidence.

**Wiktionary's IPA is on disk and dropped.** The Kaikki extracts carry a
pronunciation for 2,628 Walloon, 951 Piedmontese, 755 Emilian, 925 Romagnol,
1,121 Ligurian, 828 Sardinian, 1,278 Aragonese and 1,708 Corsican entries. No
word table keeps it, and the reader check
([`eval/readers.md`](eval/readers.md)) measures these lects on 4 to 59 cells
of Saenko and IE-CoR (Romagnol on 14, 3 right). The same IPA, cleaned, is in
WikiPron. AIS reloaded and TPPSR above add scholarly transcriptions for the
same purpose.

**Sardinian's dictionary evidence is all the written standard.** The only
Sardinian glossaries are Apertium's LSC tables (*Limba Sarda Comuna*, the
2006 standard), with coinages such as *sardizatzione, precambrianu,
multimilliardàriu*. The project sets aside Ladin Dolomitan as "a written
standard that is nobody's speech"; LSC is the same kind of thing, and so is
the 396-row Rumantsch Grischun table of the German Wiktionary extract.

**Smaller things.**

- `ist/dallazonca-1978.tsv`: 8,113 of its 15,527 rows have a phrase for a
  headword (*fà dei gran giavolìzzi*); 7,414 are single words.
- `ruq/capidan-1935.tsv`, the trusted table: one of eight random rows had a
  garbled gloss (*căptšúe* "J Y"). The note says one page was compared.
- `nap_words.json` and two Neapolitan Kaikki files are left from before the
  lect list was fixed; Neapolitan is not one of the 36.
- [`sources_bible_lexicon.md`](sources_bible_lexicon.md) still says "All the
  data is under `data/`, which is not tracked. Nothing here is redistributed by
  the repository" (lines 10–11 and 162). Since the sources went into git that
  is no longer so; `data/sources/LICENSES.md` is now the record.
- [`corpus.md`](corpus.md) says the Kaikki JSONL files are gitignored; they are
  in git.

**Thinnest verb paradigms** (`data/conjugation/sources/{lect}.json`):
Franco-Provençal 5, Istro-Romanian 7, Extremaduran 8, Istriot 9, Romagnol 10,
Lombard 28, Aromanian 30, Corsican 32. RVID above covers all of these but
Extremaduran and Lombard's main varieties.

## 3. Sources not yet used, lect by lect

Every lead below was looked at in this pass (metadata, a licence page, a
sample of the text layer) unless its row says otherwise. The cross-lect
datasets of sections 1 and 5 (AIS reloaded, TPPSR, RVID, REW, Sound
Comparisons) are not repeated here. The full field notes, with
samples and the sources rejected, are kept outside the repository; what
matters from them is below. "OCR" means a text layer that needs a parser;
"pages" means page images that need reading.

### Eastern Romance and the Adriatic

| lect | lead | what it adds | licence | cost |
|---|---|---|---|---|
| ruq | Saramandu et al., *Dicționarul dialectului meglenoromân*, in *Fonetică și Dialectologie*: A–Ă (2010), B (2011), Č–Dr (2015), Du–Dv (2016), Ḑ–F (2017), G (2018); PDFs on lingv.ro (e.g. `http://www.lingv.ro/images/FD%202016-13-Saramandu.pdf`) | the modern dictionary: stress, plurals, Romanian gloss, examples, often *Et.: lat. …* | in copyright, free to read: local | born-digital, but the special letters are about 20 private glyphs: a substitution table, then a parser. A C instalment (2012–14) is likely and was not looked for |
| ruq | Candrea, "Glosar megleno-romîn", *Grai și Suflet* III (1927–28), and "Texte meglenite" (I–II): all seven volumes of *Grai și Suflet* are in the mislabelled archive.org item `an.-ateneu-rom.-1927-1929` | a second Megleno glossary, independent of Capidan | public domain (Candrea d. 1950) | OCR: glosses read well, a headword's initial *č* often wrong |
| ruo | Pușcariu, *Studii istroromâne* I (1906, texts with translation) and II (1926, grammar): archive.org `sextil-puscariu-studii-istroromane-vol.-1-1906`, `…-vol.-2-1926`. The repo has only III | glossed texts and the paradigms | public domain | pages (the Istro-Romanian letters do not survive OCR) |
| ruo | Weigand, *Romania* 21 (1892), archive.org `fr307romania20` | texts and a glossary | public domain | OCR, phonetic letters damaged |
| ruo | Miklosich, *Rumunische Untersuchungen* I (Istro- and Macedo-Romanian), in the Vienna *Denkschriften* 31–32 (`denkschriften3132stuoft`) | texts | public domain | OCR, not sampled |
| ruo | Leca Morariu, *Lu frati noștri* (1928), `leca-morariu-lu-frati-nostri-1928` | Istro-Romanian texts | in copyright to the end of 2033: local | OCR |
| rup | `aronlp/aromanian-romanian-MT-corpus` (Hugging Face) | about 80,000 sentence pairs | CC BY-NC 4.0; access is granted by hand on request | structured |
| rup | `alexandru-coman/spacy-aromanian`: the tales corpus again, plus a part-of-speech-tagged file, a suffix-rule lemmatizer and frequency lists | | MIT | structured |
| rup | Weigand, *Die Sprache der Olympo-Walachen* (1888), glossary at the end (`diesprachederol00weiggoog`); a second scan of his *Die Aromunen* II (1894, BSB, `00118310bsb`) to check the Toronto OCR the repo already uses | | public domain (Weigand d. 1930) | OCR, not sampled; Google's OCR of his notation was poor elsewhere |
| rup | Saramandu, "Glosar aromân", *FD* 2023, pp. 103–176 | words missing from Papahagi's dictionary, with Latin etyma | local | born-digital PDF |
| ist | The Centro di Ricerche Storiche di Rovigno gives its dictionaries away as PDFs: Pellizzer 1992, Rovigno (`https://crsrv.org/PDF/Collana-degli-Atti/Antonio-Pellizzer-Giovanni-Pellizzer-Vocabolario-del-dialetto-di-Rovigno-d-Istria.pdf`, 29.5 MB); Balbi and Moscarda Budić 2003, Gallesano (41.5 MB); Cergna 2015, Valle (2.9 MB); and the Dalla Zonca edition the repo already read | Rovigno is the largest Istriot dictionary; Valle is the RVID point | no licence stated: local | likely pages (the Valle file has no text layer); the Dalla Zonca OCR pipeline fits |
| ist | Ive, *Saggi di dialetto rovignese* (1888), `saggididialettor00ivea`: the repo's notes list it as downloaded and not examined | | public domain | not sampled |
| ist | Ive 1900, *I dialetti ladino-veneti dell'Istria* (`idialettiladino00ivegoog`) and Ive 1877, *Canti popolari istriani* (`1877Canti`) | full verb paradigms for Rovigno and its neighbours; running text | public domain (Ive d. 1937) | OCR: the paradigms' phonetic notation is damaged; the songs read well |
| dlm | nothing new. Cubich 1874 is on archive.org (`CubichNotizieNaturaliStoricheIsolaDiVeglia`); its Vegliote pages were not located | | | finishing the repo's Bartoli 1906 parser is still the best step |

### Northern Italy and the Alps

| lect | lead | what it adds | licence | cost |
|---|---|---|---|---|
| rgn | Guerrini, *Sonetti romagnoli* (1920), multilingual Wikisource, `Index:Sonetti_Romagnoli.djvu`: 298 of 320 pages proofread (22 have no text); more in `Category:Rumagnôl`, e.g. *Alcuni canti popolari romagnoli* (1880, validated) | the first sizeable running text in Romagnol; the footnotes gloss words in Italian | CC BY-SA, work public domain (Guerrini d. 1916): git | wikitext |
| rgn | Ercolani, *Vocabolario romagnolo-italiano* (1960 ed.), `vocabolarioromag00ercouoft` | the cleanest Romagnol headword OCR seen, accents kept | in copyright (archive.org's NOT_IN_COPYRIGHT flag is wrong): local | OCR |
| rgn | Schürr, *Romagnolische Dialektstudien* I–II (1918–19), `oahi-1874`, `oahi-1881` | living Romagnol varieties point by point, with Latin etyma | Schürr d. 1980: local | OCR; the phonetic notation will not survive it |
| rgn | *la Ludla*, the Istituto Schürr's periodical, PDFs on dialettiromagnoli.it | running text in modern spelling, labelled by town | no licence: local | born-digital text |
| eml | Dictionaries whose OCR keeps the headword accents: Malaspina 1856–59, Parmigiano (`vocabolarioparm00malagoog`); Foresti 1836, Piacentino (`vocabolariopiac00foregoog`); Meschieri 1876, Mirandolese (`vocabulariomira00mescgoog`); Ferri 1889, Ferrarese (`vocabolarioferr00ferrgoog`); Maranesi 1893, Modenese (`vocabolariomode00maragoog`); less clean, Ferrari 1832, Reggiano (`vocabolarioregg00ferrgoog`; V read as Y) and Azzi 1857, Ferrarese (`vocabolariodome00azzigoog`) | seven Emilian towns with Italian glosses; Emilian lacks 128 of the 1,000 commonest Vulgate words, the fifth-largest gap ([bible_coverage.md](eval/bible_coverage.md)) | public domain | OCR. Coronedi Berti and Ungarelli (Bolognese) do not survive OCR |
| lld | Frontull and Moser (Innsbruck) on Hugging Face: `sfrontull/lld_valbadia-ita` (18,140 phrase pairs), `sfrontull/lld_gherd-ita` (19,971), `sfrontull/la-usc_valbadia_loresmt24` (237,343 Val Badia sentences), and `sfrontull/lld_valbadia-lld_gherd` pairing the two valleys | glossed phrases in two valleys; running text | CC BY-NC-SA (the phrases come from micura.it, whose own terms were not read) | structured |
| lld | Alton 1879, *Die ladinischen Idiome* (`dieladinischeni00altogoog`) | per-valley forms with Latin etyma | public domain | OCR, good |
| rm | **Pledari Grond** declares its data CC BY 4.0 ("Die Daten des Pledari Grond stehen unter der CC Attribution 4.0 International (CC BY 4.0) Lizenz", `https://www.pledarigrond.ch/assets/i18n/de.json`) and has an Export function behind a login | the reference dictionary of all idioms | CC BY 4.0: git | structured, once someone logs in and exports. [`sources_romansh.md`](sources_romansh.md) calls it rights-gated; that is now wrong |
| rm | Lia Rumantscha's spell-checkers, all six idioms (`farscrl/spellcheckers-rumantschs`; Sursilvan 235,709 stems); the Rumantsch Grischun morphological corpus (`simon-clmtd/romansh-grischun-morphological-corpus`); ZurichNLP corpora (`ZurichNLP/romansh_theater_plays` by idiom, `ZurichNLP/romansh-municipal-text-corpus`); `swiss-ai/apertus-pretrain-romansh` (*La Quotidiana* from 2008, bilingual corpora, tagged by idiom where known) | full forms by idiom; lemma ↔ form with features; running text | MIT; CC BY-SA; CC0; CC BY-SA | structured (no glosses in the spell-checkers) |
| rm | Pallioppi 1895, Engadine–German (`dizionaridelsid00pallgoog`) | Puter and Vallader with Latin etyma inline | public domain | OCR, good |
| fur | the Friulian MySpell list (`tmtfx/myspell-fur`) | full forms | GPL | structured, no glosses. The COF lemma list (24k) has no licence; the big ARLeF dictionary has no open data |
| pms | Zalli 1830, Piedmontese–Italian–Latin–French (`dizionariopiemo00zallgoog`) | a Latin equivalent on every entry | public domain | OCR, good |
| lmo | Angiolini 1897, Milanese (`vocabolariomilan00angiuoft`) | stress and pronunciation marked | public domain if the author died before 1956 (not checked) | OCR, good |
| lij, vec | their Wikisources' running text | | CC BY-SA | wikitext. Boerio's OCR is unusable; no structured version exists |

### Oïl and Franco-Provençal

| lect | lead | what it adds | licence | cost |
|---|---|---|---|---|
| frp | Bridel 1866, *Glossaire du patois de la Suisse romande* (`glossairedupatoi00briduoft`), often with the Latin etymon; Cerlogne 1907, Valdôtain (`dictionnairedupa00cerluoft`) | two dictionaries of two areas | public domain | OCR, good |
| frp | Odin, *Glossaire du patois de Blonay* (1910, `glossairedupatoi00odinuoft`, 746 pp.), the largest Vaud glossary, with many example sentences; Haefelin, *Les patois romans du canton de Fribourg* (1879, `lespatoisromansd00haefuoft`): grammar, songs, glossary; for Savoy, Brachet 1883, Albertville (`DictionnaireDuPatoisSavoyard`) and Fenouillet 1903 (`fenouillet_savoyard`) | glossaries with running text, two of them in TPPSR's area | public domain | OCR: samples read well. Constantin and Désormaux 1902 (Savoyard), Puitspelu (Lyonnais) and Gras (Forez) do not survive OCR |
| frp | Viret, *Dictionnaire français-savoyard*, 10th ed. 2023 (arpitania.eu, 27 MB, 3,981 pages) | the largest Savoyard dictionary | "Tout droit de reproduction même partielle… réservé": local | born-digital text |
| pcd | Haigneré vol. 1 (1901, `lepatoisboulonna01haig`): the repo has only vol. 2 | | public domain | OCR |
| pcd | Jouancoux, *Études pour servir à un glossaire étymologique du patois picard* (1880–90, `EtudesPourServirUnGlossairetymologiqueDuPatoisPicard1`, `…1_611`); Edmont, *Quatre légendes du Pays de Saint-Pol* (1902, `quatrelgendesdu00edmogoog`) | Amiens Picard with etyma; Saint-Pol running text by the ALF's fieldworker | public domain (Edmont d. 1926) | OCR, not sampled |
| nrf | Delboulle 1876, *Glossaire de la vallée d'Yères* (`glossairedelaval00delbuoft`); Robin et al. 1882, Eure, in two scans (`normandeure`, `dictionnairedup00leugoog`) | two more mainland glossaries; two scans of one book let the headwords be checked against each other | public domain | OCR, clean headwords |
| nrf | Vasnier, *Petit dictionnaire du patois normand* (1862, Pont-Audemer, `petitdictionnai00vasngoog`) | a third mainland glossary | public domain | OCR, not sampled |
| nrf | The English Wiktionary's Norman extract (`data/words/kaikki-nrf.jsonl`, 11,245 words tagged Jersey, Guernsey or Sark, often with a Latin etymon) is pinned and in git, but no glossary table or note uses it | | CC BY-SA | already on disk |
| wa | Pirsoul 1934, Namur (`dictionnaire-wallon-francais-dialecte-na`, `…-na2`), clean OCR; Haust 1948, French to Liège (`dictionnaire-francais-liegeois`); Grandgagnage 1845–80, Liège headwords with Latin and Germanic etyma (`DictionnairetymologiqueLangueWallonne`); Sigart 1870, Mons (`glossairetymol00sigauoft`); fr.wikisource has proofread pages of Haust, Forir and Pirsoul to measure OCR against | | public domain in Belgium (Pirsoul d. 1947) | OCR |
| gallo | Lecomte 1910, *Le parler dolois*, is on disk (`gallo/raw/leparlerdolois00lecouoft_djvu.txt`): headwords and glosses read well, the comparisons with other dialects do not | | public domain | OCR: a headword–gloss parser only. No new structured Gallo source exists; Dottin and Langouët's Pléchâtel glossary is page images on HathiTrust, US only; Dottin's Bas-Maine glossary (1899) is Mayenne, not Gallo |

### Ibero-Romance, Occitan, the islands

| lect | lead | what it adds | licence | cost |
|---|---|---|---|---|
| sc | **Casu**, *Vocabolario sardo logudorese-italiano*, at ISRE: 54,696 stressed entries, Logudorese of Ozieri, Italian glosses, examples, audio | the largest spoken-variety Sardinian dictionary | ISRE's legal page: "tutti i contenuti pubblicati su questo sito … sono soggetti alla licenza Creative Commons – Attribuzione – versione 4.0" (Casu d. 1954): git | no bulk file: ask ISRE for a dump, or fetch slowly (a decision; see below) |
| sc | `asereze/hunspell-sc` (CROS 2.0, the Region's spell-checker) | 42,899 entries whose affix rules generate full paradigms | AGPL-3.0 | structured; LSC, the written standard |
| co | nothing open. The BDLC (Università di Corsica) has phonetic data by locality, but no export and no licence; Falcucci 1915 and Alfonsi 1932 have no digital copy | | | ask the University of Corsica |
| lad | Col·lectivaT's corpora on Hugging Face: `collectivat/salom-ladino-articles` (*Şalom* newspaper), `una-fraza-al-diya`, `tatoeba-ladino`, `skad_ladino_parallel` | running and parallel text | CC BY 4.0 each, by the dataset cards: git | structured; sizes not fetched |
| lad | Anadil.org word lists (`Anadilorg/Anadil_Ladino_Wordlist`: 9,489 Ladino–Turkish and 4,265 Ladino–English pairs) | | "all rights reserved" on the site: local | structured |
| lad | Col·lectivaT's JSON of the *Judeo-Espanyol–Türkçe Sözlük* (`CollectivaT-dev/judeo-espanyol-resources`), about 10,000 entries, a stress accent on every headword, etymology tags; `collectivat/lad-spa-dictionary` on Hugging Face, 3,884 + 2,379 pairs with verb forms | | the dictionary's text is its publisher's: local; the Hugging Face set CC BY | structured |
| mwl | Leite de Vasconcelos, *Estudos de philologia mirandesa* vol. 1 (1900; `estudosdephilolo00leit`): phonetics and grammar; the vocabulary is in vol. 2, which the repo already uses | | public domain | OCR, not sampled |
| mwl | the Casa de la Lhéngua lexicon (LREC 2014): about 200,000 inflected forms with transcription and stress | | unknown | only a Wayback snapshot, which could not be opened: ask the authors |
| ext | Cabrera, *Voces extremeñas* (BRAE 1916–17), PDFs on apps.rae.es | the oldest Extremaduran glossary | public domain by age | the RAE server failed (520) all day: not seen |
| oc, gsc | Lo Congrès news corpus (`https://zenodo.org/records/8411197`), Occitan–French sentences split by dialect (Gascon 619 kB, Lengadocian 678 kB) | running text by dialect | CC BY 4.0: git | structured |
| gsc | Condò, *Vocabulari aranés* (1915), a re-typeset PDF with text on ieoparis.free.fr | Aranese, which has almost nothing | public domain if Condò died in 1919 (not checked) | born-digital text |
| scn | Cchiù dâ Palora (`ewdowiak/cchiu-da-palora`): 115 verbs with stressed stems in its notes; the Dieli and Traina files in the repository are empty placeholders | | GPL | ask the author for the Dieli file. Pasqualino 1785–95 (with Latin) and Traina 1868 are on archive.org, OCR not sampled |
| an | `Juanpabl/hunspell-an` | paradigms through affix rules | GPL | structured |
| an | Aragonario, the Government of Aragón's dictionary (`lenguasdearagon/aragonario`): only the code is public, but its test files show the database keeps forms by local variety (Benasquese) and conjugations | | code AGPL; data not public | ask the Government of Aragón |
| ast, gl | nothing new: the search ran out before them | | | |

### Bible and parallel text

| lect | lead | verses | licence | cost |
|---|---|---:|---|---|
| ca | *Lo nou testament* (1836), Catalan Wikisource, `Llibre:Lo nou testament de nostre senyor Jesu-Christ (1836).djvu`: 346 pages, 344 proofread and 2 validated, verse-numbered | about 7,950 | public domain; transcription CC BY-SA: git | wikitext |
| sc | Spano's Logudorese (1858) and Abis's Campidanese (1860) Matthews, critical edition of the Centro di Studi Filologici Sardi: `https://www.filologiasarda.eu/pubblicazioni/pdf/cfsvangeli/03vangelo.pdf` (141 pp., clean text), with the editors' glossary of both versions (`04glossario.pdf`) | about 2,140 (now 48, from Jonah) | the texts are public domain; the editions © CUEC 2005, 2007: local | born-digital text |
| co, ast, nrf, scn | Bonaparte's Matthews typed and verse-numbered on YouVersion: Corsican 1861 (`CORS1861`, version 3454), Asturian 1861 (`AST1861`, 3836), Métivier's Guernsey Matthew 1863 (`GUE1863`, 1641), Sicilian Ruth, Song of Songs and Matthew 1861 (2764). [`sources_bible_lexicon.md`](sources_bible_lexicon.md) says the Asturian and Galician Matthews exist "as scans only" and that nothing was found for Corsican | about 1,070 each | the texts are public domain by age; YouVersion may not be scraped | ask the Digital Bible Society for the USFM files, or the Digital Bible Library (login) |
| ist, co, lld, rgn | Papanti 1875, *I parlari italiani in Certaldo* (`iparlariitalian00villgoog`): one Decameron tale in Dignano, Rovigno, about a dozen Corsican towns, Badia, Gardena, Ravenna, Faenza | not Bible: parallel to the Italian | public domain | OCR, fair to poor; footnote marks land inside words |
| gsc, frp, pcd, nrf, oc, wa | Coquebert de Montbret and Bottin, *Mélanges sur les langues, dialectes et patois* (Paris 1831, `mlangessurlesla00mlgoog`): the Prodigal Son from the 1807–12 survey, verse-numbered | 22 each, many towns | public domain | OCR |
| Italian lects, co | Zuccagni-Orlandini, *Raccolta di dialetti italiani* (1864, `raccoltadidialet00zuccuoft`); Biondelli, *Saggio sui dialetti gallo-italici* (1853, `saggiosuidialet00biongoog`) for lmo, eml, pms | dialogues and parables | public domain | OCR, contents not checked |
| co (Gallurese) | *La profezia di Giona*, Tempio 1862 (Porqueddu), proofread on multilingual Wikisource; also Spano's Sassarese Jonah (1863) | 48 | CC BY-SA, work public domain | wikitext; only if Gallurese and Sassarese count as Corsican |
| rm, frp | Stalder 1819 (`dielandessprache00staluoft`): Luke 15 in several Romansh idioms (Gabriel 1648 Sursilvan, Catholic Sursilvan, Domleschg) and in Fribourg Franco-Provençal | 22 each | public domain | OCR, fair |
| lad | Ferrara Bible, 1553 (`idoc.pub_biblia-de-ferrara-1553`) | whole Old Testament | public domain | page images only |
| many | UDHR XML, now at `github.com/eric-muller/udhr` (unicode.org stopped hosting it in 2024): Franco-Provençal ×4, Romansh ×7, Ladino in Latin script, Ladin, Corsican, Romagnol, Ligurian, Venetan, Friulian, Asturian, Galician, Mirandese, Picard, Walloon, Occitan ×4, Logudorese, Aromanian | one short text each | no licence stated: unclear | structured |

Looked at and set aside: Mistral's *Tresor dóu Felibrige* (OCR garbles the
headwords), the Google copy of Porru (worse than the repo's), Vrabie's
English–Aromanian dictionary (in copyright, uploaded by a third party),
AroTranslate's Cunia form table (CC BY-NC-ND, no meanings), and the second
Catalan New Testament (1888), a scan only.

Nothing new for Romanian: eBible has only `ron1924` (Cyrillic) and `ronbl`
(New Testament), so there is still no clearly public-domain Latin-script whole
Bible to replace Cornilescu. Nothing found for Gallo, Gascon, Aragonese,
Extremaduran, Megleno- or Istro-Romanian; the Bolognese (Pepoli), Provençal
(Feraud) and Gallurese Matthews were not found.

## 4. What the notes in this repository now get wrong

- [`sources_romansh.md`](sources_romansh.md): Pledari Grond's data is CC BY 4.0
  by the site's own statement, with an official export.
- [`sources_bible_lexicon.md`](sources_bible_lexicon.md), "Live dictionary
  sites not touched": Casu's dictionary is under ISRE's CC BY 4.0; the Rovigno
  dictionaries are given away as PDFs by their publisher (no licence, so still
  local).
- [`sources_bible_lexicon.md`](sources_bible_lexicon.md), section 3: typed
  texts exist for the Corsican, Asturian, Guernsey and Sicilian Matthews, the
  Sardinian Matthews, and a Catalan New Testament.
- The glossary notes judge Spano's OCR too poor; the 2004 edition's is clean.
- Haust died in 1946, not 1953.
- Morri's Romagnol dictionary (1840) is no longer untranscribed: a
  Wikisource transcription began in June 2026 (14 pages, none proofread).
  Check again later.

## 5. Cross-lect sources, not fetched

- **REWOnline** (LMU Munich, <https://www.rew-online.gwi.uni-muenchen.de/>):
  the REW of 1935 as a database, every reflex with its language, the special
  letters intact, meanings linked to Wikidata. Roughly 10,700 entries and
  100,000+ forms. No licence, no export, and the REST API needs a login. A
  dump from the author (Florian Zacherl) would be the best single file for a
  grid keyed by Latin word. Ask; do not crawl.
- **LEI** (*Lessico Etimologico Italiano*): the printed volumes are free PDFs
  (<https://stampa.lei-digitale.it/pdf/latinismi.html>), volumes from about IX
  on born digital with a text layer. Latin etyma A–*commitere*, D–*directiare*,
  E–*excambiare* only; every Italo-Romance dialect, including Rovigno Istriot,
  Romagnol, Bolognese and Corsican. No licence stated, in copyright: local.
- **Sound Comparisons**, Romance study (Heggarty et al.): 126 varieties, about
  130 words each in narrow IPA with the Latin etymon. Has Gallo (Janzé), five
  Norman points, Picard, Walloon, Gascon of Béarn and Aran, four
  Franco-Provençal points, five Romansh idioms, Ladin, four Corsican and four
  Sardinian points, Mirandese, Istro-Romanian (Žejane). The site's JSON gives
  the data; no licence is stated anywhere found. Local until the authors are
  asked.
- **ASJP** (lexibank/asjp, CC BY 4.0): 40-item lists for Istriot, Dalmatian,
  three Romagnol and three Emilian points, Aranese, Turia Aromanian and others.
  Small, transcribed.
- **DÉRom** (ATILF): 227 published articles, all rights reserved, no export.
  For checking a cell by hand.
- **Pronunciation lexica for the majors**: Lexique 4.15 for French (CC BY-SA,
  <https://www.lexique.org/databases/Lexique/Lexique415.zip>); the MFA
  dictionaries for Spanish and Portuguese (CC BY 4.0); dexonline's GPL database
  for Romanian stress. Nothing better than Wiktionary was found for Catalan,
  Italian or Galician.
- **PanLex**: CC BY-NC-SA, but the snapshot downloads are gone and the
  database host does not resolve.
- UniMorph has only tiny files for ast, fur, lld, oci, vec. Universal
  Dependencies has treebanks for Occitan (2), Ligurian, Corsican, Sicilian,
  Sardinian (2) and Norman speech (French-ParolesDeNormands); running text
  only.

## 6. What needs a person

None of these can be done by a script without someone's say-so; each would
open a large, clean source.

| Ask | Of whom | Opens |
|---|---|---|
| Log in to Pledari Grond and run its Export | the site (CC BY 4.0 by its own statement) | the Romansh reference dictionary, all idioms |
| A dump of Casu's dictionary, or leave to fetch it slowly | ISRE, Nuoro | 54,696 stressed Logudorese entries, CC BY 4.0 |
| The USFM files of the 1861–63 Corsican, Asturian, Guernsey and Sicilian Matthews | the Digital Bible Society, or a Digital Bible Library account | four public-domain Matthews, typed |
| Access to `aronlp/aromanian-romanian-MT-corpus` | its owners, on Hugging Face | about 80,000 Aromanian–Romanian pairs, CC BY-NC |
| A dump of REWOnline | Florian Zacherl, LMU Munich | REW as a database, special letters intact |
| A licence for Sound Comparisons | Paul Heggarty and colleagues | 126 Romance varieties in narrow IPA |
| The Mirandese full-form lexicon of LREC 2014 | its authors | about 200,000 forms with stress |
| `dieli_sc_utf8.txt` and the edited Traina | Eryk Wdowiak (*Cchiù dâ Palora*) | the Dieli Sicilian–English dictionary |
| Data from the BDLC | the University of Corsica | Corsican by locality, the one lect with nothing open |
