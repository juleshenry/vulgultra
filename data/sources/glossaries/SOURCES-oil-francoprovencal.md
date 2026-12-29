# Acquisition agent "oil": frp, gallo, pcd, nrf, wa (20 December 2026)

Two runs (the first with two helper forks, cut off by the usage limit; the second finishing it).
All tables are in `data/sources/glossaries/{lect}/`, header `headword	gloss	gloss_lang	pos`,
each with its parser `parse_{name}.py` beside it, rebuilt from `raw/` alone. Downloads and scrapes
are in `acq/oil.toml`. "Sample" = 50 random rows (seeded) printed beside the raw text they come
from and read; the figure is rows whose headword and gloss are as the source gives them.

## Tables

| lect | variety | file | rows | headwords | source | sample |
|---|---|---|---|---|---|---|
| frp | Savoyard (all Savoy, localities given per form) | `frp/viret-2023-savoyard.tsv` | 152,177 | 117,942 | R. Viret, *Dictionnaire français-savoyard*, 10th ed. 2023, born-digital PDF, https://www.arpitania.eu/aca/documents/Dictionnaire_Viret_Francais_Savoyard.pdf | 48/50 (one French word taken as a form, one gloss keeping Viret's `~ //` notation) |
| frp | Suisse romande (Vaud, Fribourg, Valais, Neuchâtel) | `frp/bridel-1866-suisse-romande.tsv` | 8,879 | 8,279 | Ph.-C. Bridel, *Glossaire du patois de la Suisse romande*, 1866, https://archive.org/details/glossairedupatoi00briduoft | 45/50 (OCR damage in 3 headwords/glosses: `tserrl`, `bollëton`, `fcrsil`) |
| frp | Valdôtain | `frp/cerlogne-1907-valdotain.tsv` | 9,243 | 9,004 | J.-B. Cerlogne, *Dictionnaire du patois valdôtain*, 1907, https://archive.org/details/dictionnairedupa00cerluoft | The first run's table read archive.org's OCR: 36/50 (u/n, ii/u garble). **Second run: parser switched to the Tesseract re-reading** (`raw/cerlogne-1907_tesseract-fra.txt`): 45/50, then Tesseract's `=` read as `—` split as variant mark, which removes 2 of the 5 errors |
| frp | Savoyard (Haute-Savoie) | `frp/fenouillet-1903-savoyard.tsv` | 10,034 | 9,564 | Fenouillet, *Monographie du patois savoyard*, 1903, https://archive.org/details/fenouillet_savoyard | 47/50 |
| frp | Savoyard (Albertville) | `frp/brachet-1883-albertville.tsv` | 1,457 | 1,453 | F. Brachet, *Dictionnaire du patois savoyard ... canton d'Albertville*, 1883, https://archive.org/details/DictionnaireDuPatoisSavoyard | 48/50; second run removes the scan's "Digitized by Google" footer from 5 glosses |
| frp | many localities (Savoy, Vaud, Valais, Aosta, Lyonnais, Forez, Bresse, Dauphiné ...) | `frp/stich-2001-inventaire.tsv` | 3,428 | 3,373 | D. Stich, *Francoprovençal: proposition d'une orthographe supra-dialectale standardisée*, thesis 2001, the "inventaire des variantes dialectales", https://www.arpitania.eu/aca/documents/These_Stich_2001.pdf | 47/50 |
| frp | Valais, Valdôtain, Vaud, Piedmont, Lyonnais ... (TPPSR/ALF transcriptions among them) | `frp/frwikt-2026-kaikki.tsv` | 4,374 | 4,256 | French Wiktionary Francoprovençal entries, Kaikki extract `data/sources/frwikt_kaikki/frp.jsonl` | 50/50 as the source gives them; some headwords are phonetic transcriptions (`ĕ́kŏ̀sằ̩ꭒ`) copied from TPPSR into Wiktionary |
| frp | Valdôtain, per commune (glosses fr and it, one row each) | `frp/patoisvda-2026.tsv` | 102,291 (all 71 communes; crawl finished 21 December) | 43,382 | patoisvda.org, Guichet linguistique, dictionnaires par communes, https://www.patoisvda.org/dictionnaires-par-communes/ (scrape) | 40/40. Participles keep their infinitive in brackets, as the site gives them (`coppà (coppé)`) |
| frp | Blonay (Vaud) | `frp/odin-1910-blonay.tsv` | 2,493 | 2,207 | L. Odin, *Glossaire du patois de Blonay*, 1910, https://archive.org/details/glossairedupatoi00odinuoft | second run: headwords that a Tesseract 5 re-reading of the scan also has, with an all-French gloss: 28/30 and 46/50 (two reads) |
| frp | Blonay (Vaud) | `frp/odin-1910-blonay.doubtful.tsv` | 6,424 | 6,282 | same, the other rows | the first run's whole table was under 85 % (about 40/50) |
| frp | Fribourg (Broye, Gruyère/Sarine, Veveyse/Glâne) | `frp/haefelin-1879-fribourg.tsv` | 237 | 227 | F. Haefelin, *Les patois romans du canton de Fribourg*, 1879, https://archive.org/details/lespatoisromansd00haefuoft | second run: articles of a Tesseract 5 re-reading of the scan whose headword archive.org's OCR also has, with an all-French gloss: 37/40 |
| frp | Fribourg | `frp/haefelin-1879-fribourg.doubtful.tsv` | 1,196 | 1,160 | same, all other rows of both readings | first run: under 85 % |
| gallo | Upper Brittany, many places (Chubri's processed cards) | `gallo/chubri-2026.tsv` | 3,005 | 1,852 | Chubri, ChuMétiv Gallo–French dictionary, https://www.chubri-galo.bzh/ (cards served from https://y9k39.hatchboxapp.com/fr/chumetiv) | 47/50 |
| gallo | Upper Brittany (cards copying Alory 2000, Lecomte 1910, Coulabin 1891, Burin 2018, Beaujard 2007, Boiteau 2005, Maurugeon 2017 ...) | `gallo/chubri-2026-articles.tsv` | 8,998 | 7,824 | same, cards "awaiting processing" | 43/50 at first; second run strips leftover labels (`s. m`, `N. m.,`, `pr.,`, `Att. en Anjou.:`), sense numbers in headwords (`nunu 2°)`), partitives (`de la Rouzine`); re-read 30: 25/30 before the last fix, which removes 3 of the 5 errors |
| gallo | Héric (Loire-Atlantique) | `gallo/motier-2019-heric.tsv` | 515 | 494 | Atelier de gallo (Résidence La Perrière, Héric), *Motier galo-françaez*, 2019 (PDF) | 46/50 |
| gallo | Upper Brittany (thematic) | `gallo/ricaud-2011-canepin.tsv` | 3,579 | 3,431 | Ricaud, *Mon canepin de galo*, v3.2, 2011, https://archive.org/download/galocanepin/galo%20canepin.pdf | 49/50 (many rows are phrases) |
| gallo | Dol-de-Bretagne | `gallo/lecomte-1910-dol.tsv` | 896 | 889 | C. Lecomte, *Le parler dolois*, 1910, https://archive.org/details/leparlerdolois00lecouoft (two OCR witnesses) | 43/50; second run drops debris glosses (`cl n`) and "Ce verbe a trois sens" (2 of the 7 errors) |
| pcd | Boulonnais | `pcd/haignere-1903-boulonnais.tsv` | 5,968 | 5,907 | D. Haigneré, *Le patois boulonnais*, vol. 2 (vocabulary), 1903, https://archive.org/details/lepatoisboulonna02haig (Tesseract re-reading already in `raw/`) | 41/50 at first; second run reads the OCR's `v, a.` as a label and splits `ragréier ou ragréyer` (3 of the 9 errors): about 44/50 |
| pcd | Lille, French Flanders | `pcd/vermesse-1867-flandre.tsv` | 3,690 | 3,574 | L. Vermesse, *Dictionnaire du patois de la Flandre française ou wallonne*, 1867, https://archive.org/details/dictionnairedupa00vermuoft | 45/50 (3 OCR slips in glosses, 2 wrong glosses) |
| pcd | Picard texts 1862-2012 (word forms as written, inflected) | `pcd/restaure-2018-picud.tsv` | 2,965 | 2,684 | RESTAURE Annotated Corpus for Picard, Zenodo 1484398 (CC BY-SA 4.0), `data/sources/restaure_picard/picud/` | 48/50 |
| pcd | Nord (chti) | `pcd/tiot-2003-chti.tsv` | 521 | 494 | Tiot diqchionnaire chti, paroledechti.com 2003, https://web.archive.org/web/2012id_/http://www.paroledechti.com/dico.pdf | 27/30; second run fixes the colon-less entries (`avec` had taken `babache`'s senses) and drops `voir X` |
| pcd | Picard (ARLP standard) | `pcd/dawson-2020-dffp-extract.tsv` | 326 | 315 | A. Dawson and O. Smirnova, *Dictionnaire fondamental français-picard*, ARLP 2020, 33-page extract (à – baisser) | 27/30 |
| pcd | Picard (ARLP standard) | `pcd/arlp-2018-ecole.tsv` | 197 | 190 | ARLP, *Ech vogabulaire ed l'ecole in picard*, 2018 | 25/25 |
| pcd | Warloy-Baillon (Somme), Carnoy's phonetic spelling | `pcd/carnoy-1880-warloy.tsv` | 1,192 | 1,119 | H. Carnoy, *Vocabulaire du patois picard parlé à Warloy-Baillon*, manuscript c. 1880, transcribed online at http://warloy.baillon.free.fr/ (scrape) | 47/50 |
| pcd | Amiénois (Ferrières, Dreuil-Hamel), modern | `pcd/chesdiseux-2010-amienois.tsv` | 3,638 | 3,546 | "Chés mots d'éch Baroumoaite", word list of the Chés Diseux d'Achteure webmaster (1998 on), http://ches.diseux.free.fr/vrac/mots_0.htm (scrape) | 48/50 |
| pcd | Amiénois | `pcd/jouancoux-1880-amienois.tsv` | 638 | 638 | J.-B. Jouancoux, *Études pour servir à un glossaire étymologique du patois picard*, vol. 1 (A-F) 1880, vol. 2 (G-M) 1890, https://archive.org/details/EtudesPourServirUnGlossairetymologiqueDuPatoisPicard1 and `..._611`; Tesseract 5 re-OCR of the scans (archive.org's OCR loses the accents) | 46/50. Only articles of the form `HEADWORD, gloss.` with an all-French gloss; vol. 2 mostly puts variants and part of speech first (`MAINÉE, mainnée, manée. Subst. ...`) and gives few rows |
| pcd | Mons and Hainaut (Montois, Borain) | `pcd/sigart-1870-mons.tsv` | 995 | 975 | J. Sigart, *Glossaire étymologique montois*, 2nd ed. 1870, https://archive.org/details/glossairetymol00sigauoft; Tesseract 5 re-reading of the scan, headwords checked against archive.org's OCR (raw moved from wa/raw to pcd/raw: Montois is Picard) | 44/50 |
| pcd | Mons and Hainaut | `pcd/sigart-1870-mons.doubtful.tsv` | 3,585 | 3,455 | same, every other row of either reading | archive.org's OCR alone: about 33/50 |
| pcd | Santerre (Somme), modern | `pcd/lecointe-1988-cultivateur.tsv` (parse_picardia-2026.py) | 1,249 | 1,174 | A. Lecointe, *Lexique du cultivateur picard*, Eklitra 49, Amiens 1988, PicardIA's copy (https://huggingface.co/datasets/PicardIA/Lexique_du_cultivateur_picard, from ches.diseux.free.fr/sons/DicoLecointe.pdf); PDF text layer. Meaning up to the first example or V. | 50-row sample of the six PicardIA tables (seed 79): 47/50; the 3 wrong (all Estaires) mended since |
| pcd | Estaires (Nord), modern | `pcd/estaires-2026-patois.tsv` | 1,346 | 1,133 | Le patois d'Estaires, https://estaires.com/patois.htm, PicardIA's CSV; phrases and article-only lines left out | as above |
| pcd | Picard (computing words) | `pcd/agence-picard-2025-informatique.tsv` | 109 | 102 | *Dictionnaire du vocabulaire de l'informatique en picard* (2025, calameo), PicardIA's PDF | as above |
| pcd | Vermandois (Saint-Quentin, Aisne), modern | `pcd/vermandois-2002-glossaire.tsv` | 637 | 628 | *Glossaire des mots picards, termes et expressions encore en usage dans le Vermandois* (memchau.free.fr, PDF of 2002), PicardIA's copy | as above |
| pcd | Picard argot | `pcd/chesdiseux-2026-argot.tsv` | 196 | 172 | *Ech picard il ergote-ti?*, http://ches.diseux.free.fr/vrac/pic_arg.htm, PicardIA's text | as above |
| pcd | Picard words shared with Old French | `pcd/chesdiseux-2026-viux-francais.tsv` | 706 | 633 | *Viux français ou viux picard?*, http://ches.diseux.free.fr/vrac/anc_fr.htm, PicardIA's CSV: the Picard word and its French meaning | as above |
| pcd | Nord (chti), the web version | `pcd/tiot-2003-chti-laplouve.tsv` (parse_picard-web-2026.py) | 665 | 607 | the same Ch'ti dictionary as the Tiot PDF, as laplouve.free.fr/Dictionnaire/ serves it (26 letter pages, raw/laplouve/), with about 160 more words; named so the count takes it for the same source as tiot-2003-chti | the parser's output read on 30 rows: right after the bracket and label fixes |
| pcd | Quiévy (Nord, Cambrésis) | `pcd/bauduin-waxin-quievy.tsv` | 329 | 253 | F. Bauduin and J. Waxin, petit glossaire in *Quiévy, quatre cent mille ans d'histoire*, http://quievy.free.fr/glossaire.htm (raw/quievy/) | 14 rows read: right |
| nrf | Yères valley (Upper Normandy) | `nrf/delboulle-1876-yeres.tsv` | 1,716 | 1,708 | A. Delboulle, *Glossaire de la vallée d'Yères*, 1876, https://archive.org/details/glossairedelaval00delbuoft | 46/50 |
| nrf | Pont-Audemer (Eure) | `nrf/vasnier-1862-pont-audemer.tsv` | 160 | 159 | L.-F. Vasnier, *Petit dictionnaire du patois normand*, 1862, https://archive.org/details/petitdictionnai00vasngoog | 23/25; only headwords two OCR witnesses agree on, so few rows |
| nrf | Jersey, Guernsey, Sark (glosses en) | `nrf/kaikki-2026-wiktionary.tsv` | 8,483 | 7,768 | English Wiktionary Norman entries, Kaikki extract `data/words/kaikki-nrf.jsonl` | 40/40 as the source gives them |
| nrf | mainland | `nrf/moisy-1887-mainland.tsv` | 3,312 | 3,135 | H. Moisy, *Dictionnaire de patois normand*, 1887 (raw already in git); the first run fixed the parser's crash, re-run in the second: same output | 38/40 |
| wa | Liège | `wa/haust-1933-liege.tsv` | 10,627 | 10,063 | J. Haust, *Dictionnaire liégeois*, 1933, https://archive.org/details/dictionnaire-liegeois (raw already in git) | first run 35/50 (OCR `c` read as `e`, French words taken as variants, debris). Second run: word-initial `e`→`c` repair, French-only parts (fr_50k + Kaikki French forms) moved to the gloss, debris dropped: **44/50** (seed 77) |
| wa | Liège (French→Walloon book, read as Walloon→French) | `wa/haust-1948-francais-liegeois.tsv` | 3,221 | 2,993 | J. Haust, *Dictionnaire français-liégeois*, 1948, https://archive.org/details/dictionnaire-francais-liegeois | only Walloon forms that another Walloon table also has (Haust 1933, DTW, Pirsoul): about 37/40 right in the sample read |
| wa | Liège | `wa/haust-1948-francais-liegeois.doubtful.tsv` | 3,301 | 3,195 | same, the forms no other table confirms | whole French→Walloon set read 36/50 before the split |
| wa | Liège (pre-Feller spelling) | `wa/grandgagnage-1845-liege.tsv` | 597 | 591 | Ch. Grandgagnage, *Dictionnaire étymologique de la langue wallonne*, 1845-1880, https://archive.org/details/DictionnairetymologiqueLangueWallonne | only forms another Walloon table has, with an all-French gloss: 39/40 |
| wa | Liège | `wa/grandgagnage-1845-liege.doubtful.tsv` | 2,626 | 2,612 | same, the other rows | about 14/20 |
| wa | all Walloon (normalised "rifondou" spelling; sources per entry) | `wa/dtw-2026.tsv` | 52,910 (crawl finished 21 December, a to z) | 34,822 | *Li Diccionaire di Tot l' Walon* (DTW, Motî walon-francès), https://dtw.walon.org/ (scrape) | 38/40 on the partial table |
| nrf | Eure (Roumois, Lieuvin ...) | `nrf/robin-1882-eure.tsv` | 2,010 | 1,945 | Robin, Le Prévost, Passy, de Blosseville, *Dictionnaire du patois normand en usage dans le département de l'Eure*, 1882, https://archive.org/details/normand_eure (Tesseract re-OCR) with `dictionnairedup00leugoog` as second witness | 44/50 (the remaining errors are remarks taken as glosses; the last filter removes most of them) |
| nrf | Val de Saire (north-east Cotentin) | `nrf/romdahl-1881-val-de-saire.tsv` | 349 | 347 | A. Romdahl, *Glossaire du patois du Val de Saire (Manche)*, Linköping 1881, https://archive.org/details/glossairedupato00romdgoog (archive.org OCR; headwords checked against a Tesseract re-reading of the scan) | 47/50 |
| nrf | Val de Saire | `nrf/romdahl-1881-val-de-saire.doubtful.tsv` | 316 | 314 | same, headwords the second reading does not confirm | about 12/15 |
| wa | Namur | `wa/pirsoul-1934-namur.tsv` | 3,649 | 3,571 | L. Pirsoul, *Dictionnaire wallon-français (dialecte namurois)*, 2nd ed. 1934, https://archive.org/details/dictionnaire-wallon-francais-dialecte-na2 | second run: rows whose headword has a second witness (the 1902 first edition's OCR, `dictionnaire-wallon-francais-dialecte-na`, or DTW/Haust headwords) and whose gloss is all French: 47/50 |
| wa | Namur | `wa/pirsoul-1934-namur.doubtful.tsv` | 6,079 | 6,042 | same, the other rows | first run's whole table was under 85 % (OCR-damaged headwords: `ataurdjf`, `RBerdèleû`) |

## Not got, and why

- **nrf, Jersey: F. Le Maistre, *Dictionnaire jersiais-français* (1966).** The only copies on archive.org, `dictionnairejers00lema` and `dictionnairejers0000unse`, are lending items whose files are private: borrowing needs an archive.org login. Needs the owner. (`dictionnairejers00lema` is in archive.org's `panlex` collection, so PanLex may already hold its words.)
- **nrf, Guernsey: M. de Garis, *Dictiounnaire Angllais-Guernésiais* (1967; 4th ed. 2012).** No copy online. The Guernsey Museum sells the book. Needs the owner (a bought copy).
- **pcd: the full *Dictionnaire fondamental français-picard* (Dawson & Smirnova, ARLP 2020, ISBN 9782956882114).** Only the extract is free (https://languepicarde.fr/wp-content/uploads/2020/04/DFFP1-30.pdf, already in `pcd/dawson-2020-dffp-extract.tsv`). The book, and its 2024 follow-up *Dictionnaire pratique et phraséologique français-picard*, are sold by the ARLP. Needs the owner.
- **pcd: Jouancoux, tome III (N-Z).** Never published. The work stops at M.
- **wa: DTW crawl, finished 21 December; the four tables below were rebuilt in the order given.** At the time of the report the crawl of https://dtw.walon.org/ had covered a to po- (about 2,000 queries, one request every 1.2 s). It is still running (`wa/fetch_dtw-2026.py`, log `acq/oil/wa/dtw_fetch.log`, PID in `acq/oil/wa/dtw.pid`) and resumes from `raw/scrape-dtw.walon.org/index.tsv` if restarted. When it ends, run:
  - `python3 wa/parse_dtw-2026.py`;
  - then, so they use DTW as a witness and in this order (each uses the ones before), `python3 wa/parse_pirsoul-1934-namur.py`, `python3 wa/parse_grandgagnage-1845-liege.py` and `python3 wa/parse_haust-1948-francais-liegeois.py`.

  The first two runs of the crawler wasted queries: the site drops `-` and spaces from a query, so a `b-` branch walked the whole `b` subtree again. They also saved the site's "nothing found, near matches" fallback pages. The crawler now uses bracket classes (`[-]`, `[ ]`) and skips fallback pages. The parser reads each entry once, by its ID.
- **frp: patoisvda.org crawl, finished 21 December, resumed once for lost pages, table rebuilt.** 45 of the 71 communes were done at the time of the report. `frp/patoisvda-2026.tsv` is the parse of what is on disk. When the crawl ends, run it once more for the pages that failed in the network outage, then run `python3 frp/parse_patoisvda-2026.py`.

## Leads not on the list

- **wa**
  - lucyin.walon.org links a spreadsheet, http://lucyin.walon.org/diccionairaedje/tolras.xls.
  - Also: the Charleroi French-Walloon list at http://rifondou.walon.org/dicc-franwalicot.html, and the Liège French-Walloon dictionary at http://lorint.walon.org/lh/wa/dic/.
- **pcd**
  - Older and local dictionaries:
    - Daire, *Dictionnaire picard, gaulois et françois* (18th c.), archive.org `dictionnairepic00dair`;
    - Desèvre, *Glossaire du patois des matelots boulonnais*, archive.org `glossairedupatoi00deseuoft`;
    - *Lexique saint-polois*, and Debuire du Buc's *Dictionnaire du patois de Lille* (both Google Books, linked from Lexilogos).
  - Web lists:
    - Lecointe, *Lexique du cultivateur picard* (https://web.archive.org/web/20201205145006id_/http://ches.diseux.free.fr/sons/DicoLecointe.pdf);
    - *Glossaire des mots picards* (http://memchau.free.fr/articles-sha/glossaire_picard.pdf);
    - Quiévy glossary (http://quievy.free.fr/glossaire.htm);
    - Estaires (https://estaires.com/patois.htm);
    - *Petit lexique de ch'ti* (web.archive.org copy of lachoulette.com dictionchti.pdf).
  - The Picartext corpus (https://www.u-picardie.fr/lesclap/recherche-dun-mot-dans-le-corpus/) is a corpus, not a dictionary.
  - Tables for Hécart (Rouchi), Corblet and Ledieu (Démuin) were already in `pcd/` before this run, as .doubtful tables.
- **nrf**
  - `nrf/raw/vasnier-1862_vision.txt` (a page-image reading of Vasnier) is on disk but not yet used: it could raise `nrf/vasnier-1862-pont-audemer.tsv` well above its 160 rows.
  - Fleury (La Hague) and Joret (Bessin) are .doubtful tables from before this run. The same Tesseract-witness split used for Romdahl and Odin would likely raise them.
- **frp**
  - archive.org `dictionnairepato00guiluoft`: Guillemaut, *Dictionnaire patois de la Bresse louhannaise*. Check whether its variety is Francoprovençal or Burgundian before using it.
