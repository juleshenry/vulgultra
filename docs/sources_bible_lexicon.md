# Where the lects' Bible vocabulary comes from

Hand-written, 6 October 2026. It records every source behind the count in
[`eval/bible_coverage.md`](eval/bible_coverage.md): what it is, its licence
basis as the source states it, how far its text can be trusted, and what was
looked at and left out. The field notes of the five searches that found most
of it are kept beside this page in [`bible_lexicon_sources/`](bible_lexicon_sources/);
where a note and this page differ, this page is later.

All the data is under `data/`, which is not tracked. Nothing here is
redistributed by the repository: the scripts rebuild it from the sources.

## What changed

On 5 October only 14 of the 36 lects had a form for 2,000 of the Bible's
words by reflex and etymology, and 34 once dictionary glosses were read. All
36 are now over 2,000, and the thin ones have moved the most:

| lect | 5 October | now | of which firm |
|---|---:|---:|---:|
| Istro-Romanian | 811 | 3,615 | 619 |
| Megleno-Romanian | 1,297 | 2,622 | 737 |
| Romagnol | 2,118 | 2,844 | 1,453 |
| Piedmontese | 2,399 | 6,726 | 5,019 |
| Ligurian | 2,488 | 5,479 | 2,534 |
| Istriot | 2,603 | 5,752 | 1,900 |
| Sardinian | 2,649 | 7,020 | 4,347 |
| Dalmatian | 2,802 | 3,912 | 2,102 |
| Ladin | 2,952 | 6,018 | 2,744 |
| Lombard | 3,089 | 6,771 | 3,933 |
| Emilian | 3,153 | 4,718 | 1,222 |
| Romansh | 3,481 | 5,107 | 3,029 |
| Mirandese | 3,493 | 4,290 | 2,164 |

"Firm" is the honest column: a form that a reflex, an etymology, a cognate
note, a translation table or the lect's own Bible gives; or that two separate
sources give by gloss; or that one source gives by gloss and that has the
shape of the word's reflexes in the other lects (Romagnol *sèmpar*, glossed
"always", beside *sempre* and *siempre*). The rest are candidates found
through one dictionary gloss or through a two-step match, and need a sense
check before they compete for a root. In a sample of 25 Romagnol forms the
shape test passed, about 20 were the right word.

## The kinds of source

### 1. Wiktionary, read five more ways

All CC BY-SA. The first three need no gloss language: they tie a lect's form
to the Latin word directly.

| What | Script | Size |
|---|---|---|
| **Translation tables.** A form and a Latin word listed in one table translate the same sense. The French, Spanish, Italian, Portuguese, Catalan, Romanian, Galician and Occitan dumps in `xmls/`; the English, German, Russian, Polish, Dutch, Greek, Czech, Chinese, Japanese, Turkish and Kurdish editions streamed from Kaikki | `extract_wikt_translations.py`, `fetch_kaikki_translations.py` | 144,000 rows from the English edition, 99,000 from the French, 20,000 to 40,000 from most others |
| **Cognates named in etymologies.** The Romanian entry *apă* comes from *aqua* and names Aromanian *apã*, Megleno-Romanian *apu* | `fetch_kaikki_cognates.py` | 23,700 rows |
| **Latin Wikipedia titles.** *Camelus* is linked to the Friulian article *Camêl* | `fetch_wikipedia_titles.py` | 66,800 one-word Latin titles; a few hundred Bible words per lect |
| **The lects' own Wiktionaries.** Each entry's translations and the Latin word its etymology names: Lombard (13,400 entries with an Italian translation), Sicilian (13,500; 5,100 name a Latin source), Occitan (20,800), Galician (12,100), Venetan (1,700), Aragonese, Aromanian | `extract_native_wiktionaries.py` | |
| **Other editions' entries for lect words.** The Polish Wiktionary has 417 Dalmatian, 217 Istriot and 756 Aromanian entries; the Russian 1,435 Friulian. The same editions' Latin entries give the keys, so nobody has to read Polish | `fetch_kaikki_translations.py` | 5,000 to 20,000 lect rows per edition |
| **Lect sections of six editions**, now asked for every lect of every edition (it was a hand list) | `audit_grid_sources.py extract` | |

The Chinese, Kurdish and Japanese editions largely import the English one's
tables, so they count as one witness with it, and their headwords are not used
as keys.

### 2. The five modern Bibles, lined up with the Latin

`scripts/align_bible.py anchors`. Each word of the French, Spanish,
Portuguese, Italian and Romanian Bibles is brought to its dictionary headword
(form tables from Kaikki, `fetch_kaikki_full.py --forms`), and each Latin word
is paired with the headword that stands for it verse by verse. The Psalms are
renumbered to the Vulgate's count first. About 3,700 Latin words get a
counterpart in each language. The commonest are printed in
[`eval/bible_anchor_words.md`](eval/bible_anchor_words.md).

This is what reads the small lects' dictionaries. A Ligurian dictionary glossed
in Italian is matched to a Latin word through the Italian word the Bible uses
for it, not only through that word's Italian reflex. *Numquid* has no reflex
anywhere; the Bibles say *forse*, *acaso*, *oare*.

### 3. Bible text in the lects themselves

`scripts/align_bible.py lects`. The form standing where the Latin word stands
is an attested form of the lect for that word. Full provenance, verse counts
against the Latin and what was rejected:
[`texts-italy.md`](bible_lexicon_sources/texts-italy.md),
[`texts-west-balkan.md`](bible_lexicon_sources/texts-west-balkan.md).

| Lect | Text | Verses | Licence basis | State of the text |
|---|---|---:|---|---|
| Piedmontese | *La Bibia piemontèisa*, whole Bible, Piedmontese Wikisource | 35,398 | site licence CC BY-SA 4.0; see open questions | proofread |
| Venetan | Matthew, Fontana 1859 | 1,070 | public domain by age | proofread |
| Lombard | Matthew in Milanese (Picozzi 1859) and Bergamasque (Locatelli 1860) | 1,070 each | Public Domain Mark | proofread |
| Ligurian | Matthew in Genoese, Olivieri 1860 | 1,070 | public domain by age | scan's text, not proofread; reads clean |
| Friulian | Matthew, dal Pozzo 1860 | 1,070 | Commons: public domain | scan's text, not proofread; reads clean |
| Romagnol | Matthew in the speech of Faenza, Morri 1865 | 1,070 | Commons: public domain | proofread to 7:2; after that the scan's text, which loses the dots of ṡ ż ṅ |
| Aromanian | Matthew, Mark and eight letters, Farsherot of Albania, 2024 | 2,174 | CC BY-SA 4.0, eBible | publisher's text |
| Walloon | Matthew (Liège, 1862) and Mark (Liège, undated) | 1,069 and 676 | Wikisource CC BY-SA; see open questions | proofread |
| Occitan | Genesis in Provençal, Mistral 1910 | 1,530 | work in the public domain; see open questions | clean |
| Picard | Matthew in the speech of Amiens, Paris 1863 | 1,022 | Gallica: public domain | Gallica's raw machine reading of a phonetic spelling: unreliable word by word |
| Mirandese | Luke 1-10 and 1 Corinthians 7, Monteiro 1894 | 544 | Commons: public domain | machine reading; nasal vowels come out as other letters |
| Romansh | Psalms 90-106 in Vallader (Vulpius 1666), John 18-19 in Sursilvan (Gabriel 1648) | 321 and 82 | public domain by age | the first proofread, the second not |
| Sardinian | Jonah in Logudorese (Spano 1861) and Campidanese (Abis 1861) | 48 each | public domain by age | proofread |
| Emilian, Ladin, Dalmatian, Franco-Provençal, Norman, Gascon | the Prodigal Son, Luke 15:11-32, in six towns of Emilia, six valleys, Veglia, Vionnaz, central Normandy, the Gers | 22 each | public domain by age | Emilian in the Wikisource transcriber's spelling, Fodom in a modern respelling |
| Sicilian | three passages of the Song of Songs | 28 | Commons: public domain | not proofread |

Nothing was found for Corsican, Istriot, Asturian, Aragonese, Extremaduran,
Ladino in Latin script, Gallo, Megleno-Romanian or Istro-Romanian. The
Asturian and Galician Matthews of 1861 exist as scans only.

**How an unproofread text is used.** A form from a clean scan counts as
attested when the same spelling turns up in two verses, or a dictionary has
it. A form from a scan that goes wrong the same way every time (Romagnol after
7:2, Mirandese, Picard) counts only when a dictionary has it. Otherwise the
word is counted in the **scan** column: it is in the text, its spelling has to
be checked against the page.

### 4. Dictionaries and glossaries

Under `data/sources/glossaries/{lect}/`, each with the script that made it.
Provenance, sample checks and rejected sources:
[`glossaries-balkan-adriatic.md`](bible_lexicon_sources/glossaries-balkan-adriatic.md),
[`glossaries-north-italy.md`](bible_lexicon_sources/glossaries-north-italy.md),
[`glossaries-islands-iberia-oil.md`](bible_lexicon_sources/glossaries-islands-iberia-oil.md).
"Checked" is the share of 50 random rows with the right headword and gloss.

**German glosses, put into English by machine.** A gloss is matched against
the Latin word's senses in the gloss's own language, and every Bible word has
English senses but far fewer German ones. So the 352,000 distinct German glosses
(Romansh, Ladin, Istro-Romanian, the REW, 1.1 million rows) were machine-translated
into English with the Argos Translate German–English model, run locally
(`scripts/glossaries/translate_glosses.py`; the translations are kept in
`data/sources/translations/de-en.argos.tsv`, and each table's English copy,
`{table}.de-en.tsv`, is rebuilt from them). A one-word gloss goes in a frame
that fixes its part of speech ("Wir wollen gehen." → "We want to go." → *to go*).
Looking each German word up in a dictionary was tried first and thrown out: it
gave *latro* a form meaning "deposit" and *tignum* the form *rapresentant*. A big dictionary's translated
glosses still meet some sense of some Latin word by chance, so the count gives
them their own route, **machine**: a form only they give is kept when it has the
shape of the word's family in the other lects, and is firm only when another
source's own gloss gives it too. The English copy is the same work as the German
table and never a second witness to it. Firm words gained: Ladin 3,957 → 4,571,
Romansh 4,558 → 4,976, Istro-Romanian 1,352 → 1,540, and, through the REW, Catalan
+432, Italian +265, Romanian +228.

The same was done for Croatian: Kovačec's Istro-Romanian dictionary, the largest
modern one (3,371 headwords), is glossed only in Croatian, which no Latin word has
keys in, so it gave nothing. Its glosses were put into English with OPUS-MT's
Serbo-Croatian–English model (`translate_glosses.py hr`, cache
`data/sources/translations/hr-en.opus-mt.tsv`), each comma's part alone, in a frame
from the table's part of speech ("Želimo pokazati." → *to show*). About nine in ten
read right in a sample of 40 (*jabučica* "Adam's apple" came out "apples").
Istro-Romanian firm words 1,540 → 1,686.

Then the Romance gloss languages, because a Latin word has many more English
keys than Italian, French, Spanish or Romanian ones: 211,000 Italian, 247,000
French, 240,000 Spanish and 32,000 Romanian gloss parts, each with OPUS-MT's model
for that language (Italian and French transformer-big; Marian's own weights,
since Hugging Face's port of the Italian one translates nothing). Italian
glosses lose the stress marks old dictionaries print inside a word (*lùrido*:
*lurido*). A translated gloss that is a lone function word ("of", "up", "I") is
not matched, and English keys of one letter (the "i", "e" of "i.e.") were dropped
for every source. Of 40 words made firm this way, 28 were right, 4 wrong
(*mugitus* "fuart"), the rest near (*furo* "matto"). Firm words gained: Ligurian
+671, Sardinian +458, Friulian +432, Asturian +334, Walloon +310, Aromanian
+299, Istriot +266, Venetan +266, Aragonese +205, Franco-Provençal +198;
Megleno-Romanian +71, Extremaduran +52, Picard +42, Gallo +14.

Portuguese (Mirandese, 9,500 gloss parts), Catalan (Sardinian, Gascon, Corsican,
28,000) and Turkish (Judaeo-Spanish, 16,000; a verb goes in as "gitmek
istiyoruz.") the same way: Mirandese firm words 2,811 → 3,036, Judaeo-Spanish
+45, Sardinian +32. Of 12 new Mirandese ones, about 7 were right; the misses
come through English words of two senses (*elicio* "draw out" met *zenhar* "draw
a picture"; *sabbatizo* "observe" met *mirar*).

| Lect | Source | Rows | Licence basis | Checked |
|---|---|---:|---|---|
| Istro-Romanian | Pușcariu, glossary to *Studii istroromâne* I (1929), all 32 pages read from the page images | 1,630 | public domain (d. 1948) | 13 of 13 on one column; no 50-row sample; 25 headwords the readers marked unsure set aside |
| Istro-Romanian | Maiorescu, *Itinerar în Istria și vocabular istriano-român* (1900), machine reading, German meanings | 936 | public domain (d. 1864) | not checked; counted as scan, and his spelling is made to look like Romanian |
| Istro-Romanian | Glavina's two word lists of 1904, in the same book: 11 pages read from the images, 19 by machine | 272 and 363 | public domain | the machine reading agrees with the eye reading on the page compared; it is counted as scan. Footnoted forms set aside |
| Megleno-Romanian | Saramandu et al., *Dicționarul dialectului meglenoromân*, letters A-Ă (2010) and C (2012), read from the Iași library's page images, every head twice and the disagreements by a third reader | 3,395 | none stated (Institutul de Lingvistică) | 50 rows against the print: 45 right; 787 rows of unsettled heads set aside |
| Megleno-Romanian | Capidan, *Dicționar meglenoromân* (1935), machine reading | 1,832, of which 361 name a Latin source | public domain where the term is life + 70 (d. 1953) | one page compared; 951 entries with his special letters set aside |
| Megleno-Romanian, Istro-Romanian | the English Wiktionary's own entries (every page of its two lemma categories), with the Latin source each names | 371 and 111 | CC BY-SA | rows read by eye against the pages: right |
| Extremaduran | *Diccionario Virtual de Extremadura* (blog, 2018-2026): town vocabularies of Cáceres and Badajoz, Santos Coco 1940, the vernacular names of birds, mammals, reptiles and plants; the Fala towns and the posts on America left out | 48,169 | none stated | 50 rows traced to the post: 47 right; the three wrong ones (two entry shapes) mended since |
| Picard | six modern word lists from PicardIA's collection: Lecointe's *Lexique du cultivateur picard* (1988), the Estaires and Vermandois glossaries, the computing vocabulary (2025), two lists of the Chés Diseux site | 4,243 | none stated | 50 rows traced to the source text: 47 right, the 3 wrong mended since |
| Ligurian (Monégasque) | Barral and Simone, *Dictionnaire français-monégasque* (Mairie de Monaco 1983), French to Monégasque, the text layer of traditions-monaco.com's scan | 11,133 | © Mairie de Monaco; served free | 44/50 traced to the text, four of the six kinds of error mended since; counted as scan |
| Romagnol | Berti, *Vocabolario romagnolo* (current edition, Istituto Friedrich Schürr), Italian to Romagnol, from its digital edition | 40,715 | none stated; offered as a free download | 50 rows traced to the source data: 50 right |
| Dalmatian | Bartoli, *Das Dalmatische* II (1906), the Vegliote word list, all 34 pages read from the page images | 3,214 | public domain (d. 1946) | 50 rows against the print: 50 meanings and 49 forms letter for letter (the 50th is printed with an optional ending); 145 rows of heads the readers could not settle set aside |
| Dalmatian | Ive, *L'antico dialetto di Veglia* (1886), the word index, all 21 pages read from the page images | 1,463 | public domain (d. 1937, from memory) | 50 rows against the print: 50 forms and meanings right |
| Istriot | Dalla Zonca, *Vocabolario dignanese-italiano* (written before 1857, printed 1978), whole book | 15,527 | see open questions | reproduces the earlier A-D table row for row; not sampled |
| Aromanian | Cunia, *Dictsiunar a limbãljei armãneascã* (2008): English, Romanian and French glosses | 42,784 each | author's waiver; see open questions | not measured |
| Emilian | Ferrari, *Vocabolario bolognese-italiano* (1835), machine reading | 4,045 | Public Domain Mark | headwords right on the page compared, but accents on capitals are lost: counted as scan |
| Piedmontese | *Dissionari Italian-Piemontèis*, Piedmontese Wikisource | 22,481 | CC BY-SA 4.0 | 49 of 50 |
| Ladin | Videsott (ed.), *Vocabolar dl ladin leterar* 1 (2020), eleven valley idioms | 70,600 | CC BY-SA 4.0 | 48 of 50 |
| Sardinian | Apertium Sardinian-Italian and Catalan-Sardinian | 24,908 and 22,076 | GPL | 50 of 50 |
| Ladino | Kantoniko (the Ladinokomunita dictionary data) | 10,277 | CC BY-SA 4.0 | 50 of 50 |
| Corsican | Apertium Corsican-Italian; Corsican Wiktionary, with 1,441 Latin sources | 3,075; 11,767 | GPL; CC BY-SA | 50 and 49 of 50 |
| Gascon | Apertium Occitan-French and Occitan-Catalan, the Gascon and Aranese forms; Lespy and Raymond 1887; Cénac-Moncaut 1863 | 53,000; 14,600; 2,200 | GPL; public domain | 49 to 50 of 50; the two books read for plausibility only |
| Norman | Du Bois and Travers 1856, Decorde 1852 (Project Gutenberg, proofread); Métivier 1870 (Guernsey) | 9,466; 3,069; 1,451 | public domain | 49, 50, 48 of 50 |
| Norman (Jersey) | Société Jersiaise, *Vocabulaithe Jèrriais-Angliais* | 6,841 | none stated; used freely (decision 6.4) | not checked |
| Gallo | Orain 1886 | 1,406 | public domain | 48 of 50, plausibility only |
| Friulian, Ligurian, Lombard, Venetan | GATITOS (Google), 4,000 common English words translated by hand | 4,000 to 5,700 each | CC BY 4.0 | 50 of 50 |
| Romansh, Friulian, Venetan | German Wiktionary entries; Unicode CLDR names | small | CC BY-SA; Unicode licence | 50 of 50 |

Set aside and not counted:

- **Tables their parser could not vouch for** (`*.doubtful.tsv`): Hécart 1834,
  Corblet 1851 and Ledieu 1893 for Picard (16,000 rows between them), Fleury
  1886 and Joret 1881 for Norman, Coulabin 1891 for Gallo, and the uncertain
  rows of Bartoli, Capidan, Cunia and Dalla Zonca. Each was under 85% on a
  read of 50 rows.
- **An earlier stage of a lect**: medieval Béarnais and the Gascon charters.
- **Written standards that are nobody's speech**: Ladin Dolomitan and Micurà
  de Rü's common Ladin of 1833.

## Licence notes

Every source is used freely (decision 6.4, 19 December 2026). These notes only
record what each source states.

1. **Cunia's Aromanian dictionary.** The author's preface waives copyright
   "for the time being" for "any Aromanian" and names no licence. His English
   glosses are his own; the Romanian and French ones are taken from Papahagi's
   1974 dictionary, which is in copyright. All three tables are used for
   matching.
2. **Dalla Zonca.** The 1978 imprint reserves rights. The public-domain case
   is an argument, not a statement of the source: the author died in 1857, and
   the rights in a first printing and in a critical edition have run out. The
   editor's introduction and supplement are left out.
3. **The Piedmontese Bible.** Wikisource publishes it under CC BY-SA. Whether
   the Old Testament's translators released their text themselves, and whether
   its stated reliance on a copyrighted English Bible's editorial work matters,
   the source does not settle.
4. **The Walloon Matthew** was written in 1862 and first printed in 2022, so a
   publication right on that printing is possible. Who released the Walloon
   Mark is not verified.
5. **Mistral's Genesis.** The work is in the public domain; the e-text used
   carries a rights notice from the centre that digitised it. The same
   printing is on Occitanica under an open licence, as page images only.
6. **Capidan** died in 1953: public domain where the term is life plus 70.

## What is left to do

In order of what it would buy:

- **Istro-Romanian.** Done for Popovici 1909 and Byhan 1899 (28 December
  2026): both read from the page images, every head twice, with a third look
  where the two readings differed (`ruo/readings/`). What is left is
  Maiorescu 1900 past its machine reading, and Glavina 1905.
- **Megleno-Romanian.** The 951 Capidan entries set aside need reading from
  the page. Papahagi 1902 has a machine reading of its glossary pages and no
  parser. Weigand 1892 is a PDF only.
- **Romagnol.** Morri 1840 and Mattioli 1879 are on disk; the machine reading
  gets the Italian side right and the Romagnol headwords wrong. They need a
  person, or a reader, on the page images.
- **Emilian.** Ferrari's accents: the same.
- **Dalmatian.** Done: Bartoli and Ive read from the page (December 2026).
- **Mirandese.** Leite de Vasconcelos's etymological vocabulary (700 entries,
  each with its Latin source): the long s defeats one reading; two would do.
- **Ladin.** Done (29 December 2026): the Videsott tables keep the Latin
  source the dictionary names (1,595 of 3,767 Badiot heads); the etymology
  route for Ladin went from 218 to 834 words.
- **Piedmontese, Ligurian.** Sant'Albino 1859 and Casaccia 1876 are on disk
  unread.
- **Live dictionary sites not touched**, each needing permission or a bulk
  file: Casu's Logudorese dictionary, INFCOR for Corsican, Lo Congrès for
  Gascon, DEIZE for Genoese, the Rovigno Istriot dictionaries. PanLex now
  states CC BY-NC-SA and offers no file.
