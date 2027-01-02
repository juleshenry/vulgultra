# Decisions waiting on you, in order

Hand-written; updated as you answer. Each entry says what is being decided, why it comes at this
point, and where the evidence is. Nothing here is picked yet. Where I have a view it is marked
*Suggestion* and is only that.

The order is the roadmap's ([`../TODO.md`](../TODO.md), set on 7 October 2026), and a
decision is numbered by its step. Within the small words the order follows the Bible: the Latin
text was counted word by word ([`eval/bible_lexicon.md`](eval/bible_lexicon.md)), and its commonest
words are the small ones. *Et* is 1 word in 12 of the text; the 100 commonest words are 56% of it.

## Step 0. Spelling, and choosing among equally short forms

Nothing picked later can be written down, or stay picked, until these two are settled.

- **0.1 A letter for each sound that has none** (39 of 62).
  ([`eval/orthography_gaps.md`](eval/orthography_gaps.md), with a proposal per sound)
- **0.2 How to choose among equally short forms.** Mostly settled on 21 December (the
  rule for roots, under "Picked so far"). Still open: whether a root you approve is pinned so that
  adding words cannot change it, whether recognisability or sound-pair variety breaks a tie first,
  which sounds count as close and how much recognition may be given up to keep two words apart, and
  whether the same rule holds for the small words.

## Step 1. Verbs

Yours; nothing is queued here. *To be* is the Bible's third commonest word, after *et* and *in*.

## Step 2. Small words

One at a time, from the shortest attested forms across the 36 lects
([`eval/building_block_candidates.md`](eval/building_block_candidates.md); one page per lect under
[`building_blocks/`](building_blocks/README.md)). The first two decide how many forms the rest
need, so they come before the forms. The number after a word is its Latin word's rank in the text.

- **2.1 Case.** Does a noun or pronoun change by role? *Nouns: settled on 20 December, no case
  (see* Picked so far*).* Prepositions carry the roles. Still open is the pronouns: every daughter
  keeps subject, object and indirect forms there, and 2.4 picks which of them Vulgultra keeps.
- **2.2 Articles.** Latin had none; every daughter has a definite and an indefinite one, agreeing
  in gender and number. Have both, one, or none?
  (*Articles, by gender and number* in [`eval/building_block_candidates.md`](eval/building_block_candidates.md))
- **2.3 Words that never change**: *and* (1), *in* (2), *to* (7), *not* (8), *of, from* (17),
  *with* (23), *on* (24), then *or, but, if, because, for, by, without, yes, no*.
- **2.4 Personal pronouns**, by person and role, once 2.1 is settled: *I* (16), *he, she, it* (4),
  *you* plural (27), *me* (28), and the rest of the table.
- **2.5 Possessives**: *his, her* (10), *your* (11), *my* (21), *our, their*.
- **2.6 Demonstratives and the relative**: *who, which* (5), *that* (15), *this* (18).
- **2.7 Question words and the small adverbs**: *who, what, where, when, how, why; now, here,
  there, also, already, still, never, always*.

## Step 3. Nouns and adjectives

- **3.1 How a noun forms its plural.** By each lect's commonest pattern, in the 31 lects whose
  nouns record a plural: eighteen form the masculine plural in *-s* (Spanish, Portuguese, Catalan,
  French, Occitan, Sardinian, Romansh...); nine change or add a vowel (Italian, Romanian, Sicilian,
  Venetan, Corsican...); three leave it unchanged (Lombard, Piedmontese, Emilian); Romagnol has no
  one pattern. For feminines it is eighteen in *-s* against twelve with a vowel, and Aromanian has
  no one pattern.
  ([`eval/plural_formation.md`](eval/plural_formation.md))
- **3.2 Gender.** Two genders or three (Romanian and Aromanian have a neuter)?

The endings themselves, the junction of root and ending, and whether adjectives share the nouns'
table come once the harvest and its shortlist exist.

## Step 4. Numerals

- **4.1 The numerals.** One to ten, the tens, hundred, thousand; how the numbers between are built
  (a fused word, or ten-and-one); whether an ordinal is a word of its own or built from its
  cardinal. (*Numerals* in [`eval/building_block_candidates.md`](eval/building_block_candidates.md))

## Step 5. Proper nouns

New on 7 October. The Vulgate has about 4,000 name forms that are no dictionary word (*Israel*,
*David*, *Ierusalem*, *Iesus*): one word in twenty of the text. Nothing is harvested yet.

- **5.1 Where a name's form comes from.** The daughters, like any other word: each name as the
  modern Bibles and the lects' own Bible texts write it (*Jésus, Jesús, Gesù, Isus*), and the pick
  made the same way as for a common word. Or one fixed source, adapted to Vulgultra's sounds by a
  rule. *Suggestion: the daughters. The axiom has no exception for names, and the Bibles already on
  disk give the forms. The cost is that the shortest attested form of a name may be an odd one, so
  you may want names picked by how many lects agree rather than by length.*
- **5.2 Whether a name inflects**, once 2.1 and 3.1 are settled: a plural, a case, a gender.

## Step 6. Lexicon: the Bible first, then modern words

- **6.1 Latin as the word list, the five modern Bibles as the guide.** The Vulgate gives the list
  of words a Bible needs and how often each occurs. Each Latin word names a family of daughter
  words (Wiktionary lists 15,600 Latin words with their reflexes); the daughters supply every form,
  Latin none. The modern French, Spanish, Portuguese, Italian and Romanian Bibles show, verse by
  verse, what the daughters say where no Latin word survived (*autem, enim, ut, sed, is*) and give
  the model for word order. *Suggestion: yes.* Limits: a reflex may have drifted in meaning
  (*dominus* gives Portuguese *Dom*, a title). The five are lined up with the Latin verse by verse,
  so each Latin word shows the word every Bible uses for it
  ([`eval/bible_anchor_words.md`](eval/bible_anchor_words.md)).
- **6.3 What counts as a daughter's form.** Sourcing the thin lects turned up four kinds of
  material I have set aside rather than count, pending your word
  ([`sources_bible_lexicon.md`](sources_bible_lexicon.md)):
  - *an earlier stage of a lect*: medieval Béarnais, Gascon charters (and, from 5 October, Old
    French, Old Occitan, Old Spanish);
  - *a written standard that is nobody's speech*: Ladin Dolomitan, Micurà de Rü's common Ladin of
    1833; Rumantsch Grischun raises the same question and is counted today;
  - *forms from an unproofread scan*: counted apart as "scan", never as firm;
  - *"shared" Occitan* from Apertium, which I count for Gascon as the earlier audit did.

  *Suggestion: keep all four out of root-picking; the first two are yours to rule on.*
- **6.5 Paying for page readings.** Istro-Romanian and Megleno-Romanian are the two lects whose
  dictionaries exist only as printed pages that a machine misreads. Reading them from the page
  images works (Pușcariu's glossary is read in full, and was right on the column I compared) and
  costs usage: ten pages took about 240,000 tokens. Popovici is 72 pages, Byhan 224, and Capidan
  has 951 entries to re-read. *Settled on 20 December: as far as it takes (see* Picked so far*).*
- **6.6 The modern word list.** The Bible's list has no car, hospital or computer, so modern words
  come as a second set of rows, keyed by sense rather than by a Latin word. Which list, and how
  far? Candidates: GATITOS's 4,000 common English words, already translated by hand into four of
  the lects; the Intercontinental Dictionary Series and NorthEuraLex (about 1,300 and 1,000
  concepts); ranked by how often the anchors use each word today. *Suggestion: GATITOS first, since
  it is everyday modern vocabulary, then IDS and NorthEuraLex for what it lacks; each modern row
  goes in after the Bible's, with the Bible's roots pinned.*
  Expect fewer lects behind each word: in the English Wiktionary's tables, six large lects
  included, 25,275 senses with no Latin word have forms in five or more daughters, but only 595
  reach ten. All three lists and the subtitle counts are on disk (20 December): GATITOS with forms
  in nine lects, IDS and NorthEuraLex with forms in the six large lects only, and PanLex beside
  them for 34 daughters.
  ([`../TODO.md`](../TODO.md), *Then modern words*)
- **6.7 Loans and learned coinages.** Is a word a daughter took from outside Romance one of its
  forms? Romansh lists the English *computer* beside *calculader*, Norman lists *e-mail*, and a loan
  is often the shortest form, so it would win. Learned coinages from Latin and Greek
  (*microprocessore*, *televisione*) are a second case: every large lect shares them. Count both
  like any form; count the coinages but not the loans; or count a loan only where no daughter has
  a native form (*internet*). *Suggestion: the third. Coinages are built from Latin inside the
  daughters, so they count. A loan counts only when no daughter has anything else.*
- **6.8 One-word derivatives and compounds.** A phrase is built from words already picked (see
  *Picked so far*, 19 December). Open is the one-word case: must *solar* share the root picked for
  *sun* (the Bible gives *sol*, rank 632), and *paraguas* the root picked for *water*? Building them
  overturns "morpheme uniformity is not a goal" in [`../TODO.md`](../TODO.md) (*Derivation*). The
  daughters do not always agree on the parts: for *umbrella* Asturian *paragües* and Ligurian
  *pægua* stop water, Norman *parapi*, Occitan *parapluèja* and Romansh *paraplievgia* stop rain.
  *Suggestion: build a word from the picked parts when most daughters that have it build it from
  the same parts (sun → solar); otherwise pick it whole, like any word.*

## Picked so far

- **19 December 2026, the sound inventory (bears on 0.1 and 0.2): simple, and as realistic as any
  daughter.** In your words: "superhumanly simple", "not ridiculously small", "use the norms of the
  source langs", "perfectly average". So:
  - Vulgultra uses the sounds that more than half the daughters use.
  - Any other sound is smoothed onto one of those on philological grounds.
  - Each sound should be about as frequent as in the average daughter.

  This overturns grammar.tex §2.4's "a segment that some daughter uses to tell two words apart is kept,
  however rare it is", and with it axiom 4's "maximize root contrast".

  The measured norm is 26 sounds against a median daughter's 27: the 23 that already have letters,
  plus ɛ, ɔ and d͡ʒ ([`eval/sound_norms.md`](eval/sound_norms.md)).

  *Measured again on 21 December*, on 1,921 meanings instead of the 213 test meanings ("way too small
  a sample"): the same 26 sounds. The shares moved (i 4.9% to 6.4%, a 11.3% to 12.2%), and two random
  halves of the sample now agree within 1.8%, against 6.7% for the 213.

  *Still yours:* the smoothing table, row by row (`scripts/smoothing.py`), and where the sound-share
  tier sits in the order ([`eval/root_selection.md`](eval/root_selection.md)). Nothing in the
  transcriber or the spec is changed until then.

- **19 December 2026, follow-ups on the same day.**
  - **A tilde as in Portuguese, and only where Portuguese writes one** (*cão, mãe, irmã, põe*). A nasal
    the word is written with *n* or *m* is that consonant, as said: *grande* is "grahn-djee" and *bom*
    is "bohm", not *grãde* and *bõ*.
    - The Portuguese reader now keeps the *n*/*m* the voice says (*grande, kantar, bom, um, omem*).
    - Smoothing writes the *n* back in the northern lects that no longer say it (French *bon* → *bon*,
      *vin* → *ven*, *monde* → *mond*).
  - **Transcriber fixes, at your request:**
    - **Hiatus is kept.** Spanish *fría* is 2 syllables, not *frya*; *veo* is not *veyo*. Where a voice
      reads the word, its stress tells a hiatus from a diphthong. Elsewhere an accented í/ú does
      (Galician *día*, Asturian *ríu*). Lects with neither, such as Romanian *ziua*, are unchanged.
    - **One-letter words** are read as words, not letter names (*é* is [ɛ], not "é agudo"). This was
      the other session's change.
  - **Diphthongs and triphthongs count as one sound** in the norm and the sound-share tier
    (`scripts/syllable_units.py`).
  - **Grammar comes from the sources.** Articles, verb endings, pronouns, adjective and adverb
    formation are all taken from the daughters, never from the spec's placeholders. So:
    - The sample sentences take each word whole, inflected as its source language inflects it.
    - The root anneal no longer checks homophones against the spec's placeholder article and copula.
      The grid's own article and copula are meanings like any other.
  - **Tier order: fewest syllables › no homophones › sound diversity.** Corrected 20 December: you
    asked for syllable minimisation with sound diversity as the tie-breaker, never for counting
    sounds. I had read "homophone → fewer sound" as a count of sounds and put that tier second; it
    picked *su*, *fo*, *bo* over *sol*, *fok*, *bon*, and gave the only two-sound word for "sky"
    (Ligurian *çê*) priority over "if". The sound count is out of the order. The rule of 21 December
    (below) completes the order.
  - **"Isolating" means density, not dropping inflection.** Vulgultra reverses Vulgar Latin; it is not
    fully isolating. Verbs keep all six person forms, and the grammar still comes from the sources.
    What "isolating" asks for is words that carry a lot in few sounds.
  - **The sounds are the daughters' common ones.** Not every sound of all 36 daughters can be kept, so
    the inventory is the sounds most of them share (above).
  - **Sound diversity is sound-pair variety, the tie-breaker for density** (being measured). With the sounds fixed, the
    variety of their combinations is what keeps short words apart: the step counts the different
    pairs of neighbouring sounds across all roots, word edges included (*sol*: #s, so, ol, l#), and
    prefers more. `bigrams` in `anneal_ranked.rs` and `scripts/anneal_exact.py`.
  - **0.1 is too strict as framed.** No Romance spelling has one letter per sound: Spanish *c* in
    *comer* and in *vicios* are two sounds. Context rules, digraphs and how to write diphthongs are
    all open, so "39 sounds need a letter" is not the right framing.
  - *Smoothing is for you to comb by hand:* [`eval/smoothing.md`](eval/smoothing.md) lists every rule,
    the lects and words it changes, and the assumptions in question first.

- **19 December 2026, licences (6.2 and 6.4): every source is used freely.** In your words: "use all
  freely", "remove caring". A licence, or the lack of one, is no longer a reason to set a source
  aside or to keep its words out of a report.
  - The six sources 6.4 asked about are used as before: Cunia's Aromanian dictionary, Dalla Zonca's
    Istriot dictionary, the Piedmontese Old Testament, the Walloon Matthew and Mark, Mistral's
    Genesis, and Capidan's Megleno-Romanian dictionary.
  - The Société Jersiaise's Jèrriais vocabulary (6,841 rows) has moved out of `nrf/pending-licence/`
    and is read with the other Norman tables.
  - Cornilescu stays the Romanian Bible (6.2), and [`eval/bible_anchor_words.md`](eval/bible_anchor_words.md)
    now prints its words.

  What goes into git is unchanged: downloads are still listed in `sources.toml` rather than
  committed (`CONTRIBUTING.md`).

- **20 December 2026, sources: every word, at all costs (6.5).** In your words: "acquire all words
  at all costs", "remove never-scrape rule. remove open source license rule", "we'll use pdf's if
  we have to; it's open source KNOWLEDGE. There is no copyright on the word for salamander in
  Asturian". So:
  - No source is set aside for its licence or for having none: in-copyright dictionaries, PDFs
    given away or not, scans, and dictionary websites are all read. Words are facts; the tables
    of words drawn from any of them go into git.
  - The never-scrape list (Pledari, DRG, TalkBank, Verbix site-wide, vlaski-zejanski) is gone.
    Sites are fetched one request at a time with a pause between, and a login stops a script:
    an export behind one waits for you.
  - Pages a machine misreads are read from the images, as far as it takes (6.5).
  - The books themselves (a PDF, a scan, its OCR, a site's pages) stay downloads, out of git.

- **19 December 2026, a phrase agrees with its words.** In your words: "we get 'solar' from the
  bible sweep. then solar panel must also agree and so on." A term that the daughters say as a
  phrase is built from the words already picked, not picked whole: *solar panel* (Asturian and
  Galician *panel solar*) is the picked *panel* and the picked *solar*. So:
  - A modern meaning that most daughters say as a phrase gets no shortlist of its own. It records
    its parts and waits for them.
  - Its word order comes from the syntax step (noun before adjective, as in every daughter here).
  - Whether one-word derivatives and compounds are built the same way is still open (6.8).

- **20 December 2026, noun case (2.1): none. No case is restored.** In your words: "accusative case
  was never part of the spec!" and "i dont want to restore cases bro". A noun or adjective has a
  gender and a number and nothing else. It is the same word as subject and as object, and no
  ending is added for its role.
  - Where it came from: `grammar.tex` had said "Restore case (nom / acc / gen)" since the commit
    of 21 September 2026, with an accusative *-n* and a genitive on every noun (*solon*, *peson*),
    and the noun tables, the optimizer and the sentence printer were built on it.
  - What changed: the grammar chapter, the noun tables in Python and in the Rust optimizer (twelve
    cells down to four: masculine and feminine, singular and plural), the sentence printer and the
    tests. Italian, Sicilian, Venetian, Ligurian and Istriot had been given Latin's *-os* as their
    plural; they now have their own *-i* / *-e*.
  - Not decided by this: the role forms of pronouns (2.4), and how a noun forms its plural (3.1).

- **20 December 2026, spelling of glides (part of 0.1): a glide is written with its vowel's
  letter.** In your words: "agua should not be agwa" (19 December) and "dipthongs over 'y' is best".
  /w/ is *u* and /j/ is *i*, as the daughters write their diphthongs (*agua*, *eu*, *noi*).
  - The rest of the rule is a draft of mine, so that a word still reads back sound for sound:
    /j/ between two vowels is *y* (*oyes*); an *i* or *u* that is a vowel of its own beside
    another vowel takes an acute (*fría*, *país*); two of *i*/*u* side by side read glide then
    vowel when bare (*nui* is /nwi/), vowel then glide with an acute on the first (*múitu*), and
    two vowels with an acute on the second (*ruído*); a glide with no vowel beside it keeps *y*
    or *w* (Catalan *any*).
  - Where it is: `phonology.spelling` and `from_orthography`, and the same rule in the Rust build
    (`phonemes_to_ortho`), so every report spells this way, not only the two-lect pages. The
    code's own ending tables stay one letter a sound (`from_letters`), and a free choice among
    equal forms is ordered by sounds, not by spelling, so respelling changed no root.
  - Not decided by this: a letter for each sound that has none, and the mark for stress, which may
    be the same acute.

- **21 December 2026, the rule for roots (0.2): the words ten or more daughters share, in forms five
  or more recognise, with homophones at most 1.2%.** You asked for "the k-intersection where at
  least say 10 daughters have a word available to us", to "focus on these", and then "yea down to
  1.2 ceiling, okay".
  - **The words:** those of the Bible's list that 10 or more daughters share, by recorded descent or,
    where none is recorded, by likeness of form.
  - **The forms:** one at least 5 daughters recognise (have within one sound of theirs); where a word
    has none, its best recognised form.
  - **The order:** fewest syllables, counted on the built words › fewest homophones › fewest near
    misses (the entry below), weighed against recognisability › sound-pair variety. The commonest
    words of today choose first. Recognisability ahead of sound-pair variety is a draft of mine: you
    named sound diversity as the tie-breaker and have not said which of the two goes first.
  - **The ceiling:** at most 1.2% of the words share their form with another, at every size of the
    list. Two words that three or more daughters also say alike are one word with two senses and do
    not count. It stands beside the daughters' own rate: on the same words the median of the eight
    standard languages is 1.1%.
  - **Corrected the same day:** an adjective whose masculine had lost its last consonant was counted as
    if its feminine had too, so *bo*, *du* and *gro* passed for shorter words than *bon*, *dur* and
    *gros*. The feminine now adds its syllable (Galician *boa*, Catalan *bona*).
  - Where it is: `scripts/shared_words.py`; the words and their draft forms are on the page
    [`eval/shared_words.html`](eval/shared_words.html).
  - Not decided by this: whether a root you approve is pinned; where sound shares go in the order;
    what to do with a word fewer than 10 daughters share; and any single root on the page.

- **21 December 2026, ties between equally short forms (0.2): the form that sounds least like another
  word.** In your words: "we use the IPA clustering to increase sonoric difference in tie breakers!
  lovely".
  - **The method** is Jakobson and Halle's (*Fundamentals of Language*, 1956). A sound is a bundle of
    yes/no properties (voice, place, nose, stopped or flowing, how open), and two sounds are as far
    apart as the properties they differ in. *P* and *b* differ in voice alone; *s* and *a* differ in
    nearly everything.
  - **A near miss** is two words of the same length that differ in one sound by one property: *sor* and
    *sol*, *lun* and *lum*. *Sol* and *sal* are not one, since *o* and *a* are two steps apart.
  - **Its place in the order:** after syllables and homophones, before sound-pair variety. It is never
    paid for with a syllable or a homophone.
  - **What it does:** on the 3,529 shared words, near misses fall from 350 pairs to 202, at the same
    2.49 syllables a root. On the same words 7.4% of Vulgultra's roots have one, against 8.3% of the
    daughters' own words (both medians over 24 lects).
  - **What it means for the order of the decisions:** a word that is picked takes its form and now also
    crowds the forms one property away. Of the seven words that are one vowel long, only three can be
    used with no near miss among them (*a, i, o*), so the small words press on one another harder than
    homophones alone showed. And what counts as close is defined on the sounds that are kept, so this
    rule waits on the smoothing table.
  - **Two drafts of mine**, yours to change:
    - *The table of close sounds* (`vulgultra/near_sounds.py`). The rows most open to doubt matter
      little: without *i/u, e/o, ɛ/ɔ* 23 roots change, and with *b/v* added 7 do.
    - *The limit:* being rid of a near miss may cost at most 5 daughters' recognition, the number that
      already makes a form eligible. Ranked strictly ahead of recognisability, as I had proposed, it
      turned *part* (34 daughters) into *puart* (10) and *art* (33) into *ɛrt* (9).
  - Where it is: `scripts/shared_words.py`. The 36-language build (`scripts/run_vulgultra.py`) does not
    follow it yet.
  - Not decided by this: whether the small words follow the same rule.

- **1 January 2027, verbs: "you (plural)" always ends in *-tz*, and double consonants are allowed.**
  - *-tz*: you said "normalize" to one ending for the 2nd person plural. In *stare*: *tatz, tavatz,
    tietz, taretz, tubiratz, teatz, tesetz, tubirdetz, tarbatz*.
  - *stare*, subjunctive imperfect: one stem, *te-*, through the row: *tessi, tesses, tesse, tessimo,
    tessetz, tessen* (it had *tases, tase, tasez, tasen* in four of the six).
  - *Double consonants*: in your words, "double consonants fly". I read that as yes, they are allowed.
    *stare* no longer has any: later that day you said "might as well remove 'ss' and 'mm' from
    estare", so *tarbemo* and *tesi, teses, tese, tesimo, tesetz, tesen*.
  - *Subjunctive future, "you all": -rdetz* in every verb: *cantardetz, mangerdetz, viverdetz, ecrirdetz,
    furdetz, tubirdetz, tiverdetz, ubirdetz*. A blend no language has whole: *-rd-* from Portuguese,
    Galician and Mirandese (*-ardes, -erdes, -irdes*), *-tz* from Gascon. It keeps "if you all sing"
    (*cantardetz*) apart from "you all will sing" (*cantaretz*), at no cost in syllables.
  - *"We" never ends in -mos*: the subjunctive future, the last row that had it, is *cantarmo, tubirmo,
    furmo, tivermo, ubirmo*. You: "yup, remove the 's'".
  - *stare*, subjunctive present: *tea, teas, tea, team, teatz, tean* (Asturian of Somiedo *tea*, Galician
    *estea*), since *te* is also "you" and *ten, tem* "has". The imperative takes *tea, team, tean* from it.
  - *No silent h, anywhere.* You: "i'm in favor of removing h muet entirely". So *havere* is written *avere*.
  - *avere*, present: *o, as, à, em, avetz, an*, your picks (*ho, as, à, hèmm, avètz, an*) without the *h*,
    the double *m* and the accents the stress rule makes needless. *à* keeps its accent to differ from
    the article *a*; it is also "to the" before a feminine, and *as* is also the feminine plural article.
  - *esse*, "he, she is": *est* stays, every letter said (/est/), as in Sardinian and Latin, so it keeps
    the rule that no letter is silent.
  - *avere*, subjunctive present: *aya, ayas, aya, ayam, ayatz, ayan*. First *aja* (Occitan, Gascon); you:
    "i think 'j' is meaning 'y'", "aya it is". The imperative: *à, aya, ayam, avetz, ayan*.
  - *avere*, future *avrò, avràs, avrà, avremo, avretz, avràn* and conditional *avrei, avries, avrie,
    avriemo, avrietz, avrien* (Italian *avrò*), to go with *avetz*; *abrà* looked like "open".
  - *Tentative: five more irregular verbs, each copying one of yours* in the present, the future and the
    subjunctive present, with a past of its own. You asked whether the four "set the precedent". *dare*
    (*doi, das, da*; past *die*) and *andare* (*vo, vas, va*; otherwise regular) after *stare*; *savere*
    (*so, sas, sa, sem, savetz, san*; past *sube*) after *avere*; *venire* (*veño, vens, vien*; past
    *vine*) and *ponere* (*poño, pons, pon*; past *puse*) after *tenere*. "I know" is *so*; *sé* was
    weighed and dropped. *-arba* stays with *stare*.
  - *andare*, "I go": *vo* (Ladino; Corsican *vò*), picked. It was *voi*, which is also "you all".
  - *da, das* are both "gives, you give" and "of the" (feminine). You: "da/das happens in portuguese,
    too. it's fine".
  - *stare*, "we stood": *tiemo* (Aragonese *estiemos*), since *temo* is also "I fear".
  - *stare*, "he stood": *teit* in place of *tèt*, to keep it apart from *tetz* (since replaced by *teatz*).
  - *The conditional in -arba is for stare only* (Aragonese *estarba*). You: "i was just focused on
    estare for arba". Regular Aragonese verbs have *-aría*.
  - *Tentative, not decided:* the *-are* endings, marked (?) in the picker
    (`eval/verb_ending_candidates.html`): six rows read off *stare*; the preterite, pluperfect and
    subjunctive future suggested by me; the conditional is *-arei, -aries, -arie,
    -ariemo, -arietz, -arien*, your pick of Italian for "I" and Mirandese for the rest, a syllable
    shorter than *-aría*.
  - *tenere*, "I have": *teño* (Galician), your pick.
  - *Also tentative:* *-er*, *-ir* and *-ere* built on the *-are* table at your request (*-ere* takes the
    *-er* endings), and the rest of *tenere*: *teño, tiens, tien, tenemo, tenetz, tienen*, past stem
    *tiv-*, future *tendr-*, subjunctive *teña*, and an irregular imperfect, *tiña*, because you asked
    for fewer syllables there (*teneva* has one more). *esse*: *soi, es, est, som, sotz, son*,
    imperfect *era*, the other pasts on *fu-*, future *serò*, conditional *serei*, subjunctive *sia*.
    "We were" is *fuimo*, your pick: *fumo* is also "I smoke". "He was" is *fu* (Italian), confirmed by you.
    "We are" is *som*, your pick: French *sommes* as it is said, Catalan *som* as it is written.
    *avere* (its present is now picked, below), imperfect *eba*, past
    *ub-*. All forms on one page: `eval/verb_forms.html`.

- **1 January 2027, the whole form answered: 72 of 72.** Your words, unedited. An answer that says
  "tbd" or asks for a table leaves its question open. The form: `docs/decision_order.html`. Not yet
  written into the clauses of the grammar.
  - **1** (§2 #sources) Do an earlier stage of a language, a written standard nobody speaks, an unproofread scan and "shared" Occitan count as a language's forms?
    → "keep out"
  - **2** (§3 #meanings) Is the Latin Bible the list of meanings, with five modern Bibles as the guide where no Latin word survived?
    → "yes, but will continue to remaining dictionaries"
  - **3** (§3 #meanings) Which list supplies the modern meanings, and how far down it?
    → "sure ... down the line we shall go to 50,000+ words though , recall"
  - **4** (§6 #ties) Which breaks a tie first, recognisability or sound-pair variety, where do sound shares go, and does the same rule hold for the small words?
    → "recognisability -> sound pair variety -> near misses"
  - **5** (§6 #ties) Is a root you approve pinned, so that adding words cannot change it?
    → "yes, the verb stems are to be chosen as I lay out"
  - **6** (§6 #ties) Which sounds count as close, and how much recognition may be given up to keep two words apart?
    → "rough ipa classification distance"
  - **7** (§10 #smoothing) Which sound of the inventory does each outside sound move to? The table is yours to comb row by row.
    → "tbd"
  - **8** (§11 #no-letter) Which letter, pair of letters or context rule writes each sound that has none? Inside the inventory these are /ɛ/, /ɔ/ and /d͡ʒ/.
    → "phonetic in brakcets is fine"
  - **9** (§13 #r-sounds) Is *ř* a letter of the language for a back r, or do all r sounds become one *r*?
    → "ř is trilled r. not sure how useful."
  - **10** (§14 #letters) Do you confirm the letter table, with *x* for "sh", *c* for "ch", and *k* and *g* always hard?
    → "for my eyes, please use sh and ch. that way, we can simplify later."
  - **11** (§17 #hiatus-spelling) Is a vowel of its own beside another vowel marked with an acute (*fría*), and is /j/ between two vowels written *y* (*oyes*)?
    → "sure, but dipthongs exist. accent breaks dipthong. sure, 'y' is fine but dipthongs should subsume. naturally, oyes must be inferred from /j/ in orthography. 'oes' wouldn't imply a /j/ sensibly"
  - **12** (§18 #double-consonants) May a word have a double consonant, written twice (*akkua*)?
    → "yes"
  - **13** (§19 #capitals) Which words take a capital letter: names only, or also the first word of a sentence?
    → "follow the rules of the major romance . capitalize sentence starts and proper nouns while keeping days, months, seasons, languages, and nationalities lowercase [Fin del texto destacado]"
  - **14** (§20 #punctuation) Which punctuation marks does Vulgultra use?
    → "{,-?!}"
  - **15** (§21 #syllable) Do you confirm which groups of consonants may begin and end a syllable?
    → "no, that is open ended"
  - **16** (§22 #repair) Is a form with a group of consonants no syllable allows repaired with an *e* (French *quatre*, *katre*), or dropped?
    → "don't auto-repair, because we are not blocking anything apriori, musicality must under go epethesis after lexicon established"
  - **17** (§23 #merges) Do the merges recorded on 5 October stand (/ʎ/ to /lj/, /ɲ/ to /nj/ and the rest)?
    → "yes, for now"
  - **18** (§24 #stress) Where does stress fall, and what marks it in a word that departs from the rule?
    → "paroxyton is the default stress pattern in orthography"
  - **19** (§25 #elision) When a word that ends in a vowel meets one that begins with one, is a vowel dropped or are the two said as one syllable (French *l'ami*)?
    → "see 22. we have articles:= {u,a,us,as} with optional "l'+noun" if starting with vowel/h muet. Elision when convenient"
  - **20** (§26 #definite-article) Does Vulgultra have a definite article, and which forms?
    → "o, a, os, as. keep in mind it's [u],[u]s sounding. maybe, we rewrite as 'u' for now"
  - **21** (§27 #indefinite-article) Does Vulgultra have an indefinite article, and which forms?
    → "yes, as yet to be determined tbh. for sure sing.-f,sing-m,plur-f,plur-m variations. i'd have to see a table to analyze"
  - **22** (§28 #article-contraction) Does an article fuse with a preposition before it (Portuguese *do*, Italian *del*)?
    → "hell yea"
  - **23** (§29 #article-use) Where does an article stand and where is it left out: before a name, before a title, before a whole kind (*man is mortal*)?
    → "no articles before names/title . before whole kind, always. e.g. 'L'homme est cruel' ; We bake in an retrograde elision 'L' into nouns starting with vowels/"h muet"  e.g. to the effect of  " o chat "= the cat  ; "l'hom = the man" .  For simplicity!"
  - **24** (§31 #gender) Two genders or three?
    → "two"
  - **25** (§31 #gender) Is a noun's gender read from its source word?
    → "yes"
  - **26** (§32 #sex-pairs) Is the female of a person or an animal a word of its own, or the male's root with a feminine ending (*gato*, *gata*)?
    → "ofc it depends. nuera/ yerno"
  - **27** (§33 #plural) How does a noun form its plural: with *-s* (18 languages), with a vowel (9), or not at all (3)?
    → "s"
  - **28** (§35 #possession) Which preposition marks the owner (*of*)?
    → "not sure, sing.-f,sing-m,plur-f,plur-m variations for sure though. i'd have to see a table to analyze"
  - **29** (§36 #apposition) May a noun stand right after another to describe it, with nothing between (*virgin forest*, *the river Po*)?
    → "tbd. what's the overwhelming norm?"
  - **30** (§37 #proper-names) Does a name's form come from the daughters like any word, or from one fixed source adapted by rule?
    → "from daughters, adopted sound-wise to vulgultra inventory"
  - **31** (§37 #proper-names) Does a name take a plural or a gender?
    → "yes. as determined by daughter"
  - **32** (§38 #adjective-forms) Does an adjective that ends in a consonant take a feminine vowel only where every source that has the word does (Romansh *grond*, *gronda*)?
    → "yes"
  - **33** (§39 #agreement) Does an adjective agree with its noun in gender and number, also after *to be*?
    → "yes"
  - **34** (§40 #adjective-position) Does the adjective follow its noun (*gato roho*)?
    → "yes, and  emphasis can be formed with ADJ - NOUN ."
  - **35** (§41 #comparison) How are *more*, *most*, *less* and *as ... as* said?
    → "tbd via table"
  - **36** (§42 #adjective-as-noun) May an adjective stand alone as a noun (*the good*, *the small one*), and does it then take an article and a plural?
    → "requires articles/plurality"
  - **37** (§43 #adverb-formation) How is an adverb made from an adjective (the *-mente* kind)?
    → "table needed. ~ment most likely"
  - **38** (§44 #small-adverbs) Which words for *now, here, there, also, already, still, never, always*?
    → "sure, go for it."
  - **39** (§45 #personal-pronouns) Which subject pronouns, and are there words for *she* and *it*?
    → "haha! of course we need 'she' . i'd have to see a table to analyze"
  - **40** (§46 #polite-you) Is there a polite *you* apart from the familiar one (Spanish *usted*, French *vous*)?
    → "yes, but must be"
    → finished in chat the same evening: "yes, but must be based on all langs" I feel Lei is the right
    one , homage to latin
  - **41** (§47 #pronoun-roles) Does a pronoun keep separate subject, object and indirect forms (Spanish *yo, me, mí*)?
    → "yes. requires table to analyze"
  - **42** (§48 #pro-drop) May the subject pronoun be left out?
    → "definitely"
  - **43** (§49 #reflexive) Is there a reflexive pronoun (*se*)?
    → "yes, probably 'se' . depends on competing homophones"
  - **44** (§50 #impersonal) How is an unnamed subject said (*one says*, French *on dit*, Spanish *se dice*)?
    → "the former. one says,"
  - **45** (§51 #pronoun-position) Does an object pronoun stand before the verb or after it (Spanish *lo veo*, *verlo*), and in what order do two of them go?
    → "io do verb, like italian/es/pt"
  - **46** (§52 #possessives) Which words for *my, your, his, her, our, their*, and do they agree like adjectives?
    → "yes, and yes"
  - **47** (§53 #demonstratives) Which words for *this* and *that*?
    → "i'd have to see a table to analyze."
  - **48** (§54 #relative) Is the relative one word that never changes (*ke*)?
    → "no, it has variations."
  - **49** (§55 #question-words) Which words for *who, what, where, when, how, why*?
    → "i'd have to see a table to analyze"
  - **50** (§58 #tenses) Which tenses and moods does a verb have: the ten rows of your notes?
    → "pretty much all of the above"
  - **51** (§59 #verb-picks) Which forms for the verbs your notes have not finished?
    → "still working on all."
  - **52** (§60 #verb-endings) Which endings does a regular verb take in each tense and person?
    → "still working on it"
  - **53** (§61 #nonfinite) Which endings for the infinitive, the participles and the imperative?
    → "infinitive: -ar,-ir,-er,-ere ; needs table for analysis; imperative is ongoing via verb table"
  - **54** (§62 #infinitive-uses) Which small word, if any, stands before an infinitive (*easy to open*, *in order to see*), and may an infinitive be used as a noun?
    → "none needed. "j'aime etre". yes, as a noun"
  - **55** (§63 #to-be) Which forms does *to be* have?
    → "ser"
  - **56** (§64 #compound-tenses) Is there a past made of *have* and a participle (Spanish *he comido*)?
    → "yes"
  - **57** (§64 #compound-tenses) Is there a progressive made of *stare* and a participle (Spanish *está comiendo*)?
    → "yes"
  - **58** (§65 #passive) Is the passive *to be* and a participle, with no endings of its own?
    → "yes"
  - **59** (§66 #cardinals) Which words for nought to ten?
    → "picked like any word, but needs special care for concordance. 1-20 are special cases also in ordinal form, but extends"
  - **60** (§67 #higher-numbers) Which words for the tens, hundred and thousand, and is *eleven* one word or *ten and one*?
    → "tbd by analysis. mil for sure is 1000; eleven one word. ..."
  - **61** (§68 #ordinals) Is an ordinal a word of its own or built from its cardinal?
    → "built from cardinal"
  - **62** (§69 #fractions) How are fractions (*a half*, *three quarters*), multiples (*double*) and groups (*a dozen*) said?
    → "developed based on ordinal..."
  - **63** (§70 #number-writing) How are decimals, sums, dates and the time of day written and said?
    → "pi would be 3,14152 ... ; to be determined by analyzing usage across languages. should be simple tho. ~Oggi é ...."
  - **64** (§71 #prepositions) Which words for *in, to, of, from, with, on, for, by, without*?
    → "i'd have to see a table to analyze"
  - **65** (§72 #conjunctions) Which words for *and, or, but, if, because*?
    → "i'd have to see a table to analyze"
  - **66** (§73 #yes-no) Which words for *yes*, *no* and *not*?
    → "i'd have to see a table to analyze"
  - **67** (§74 #word-order) Is the order subject, verb, object, and in a noun phrase article, noun, adjective?
    → "yes, yes"
  - **68** (§75 #negation) Is a sentence negated by one short word before the verb?
    → "yes"
  - **69** (§76 #questions) How is a question formed: by word order, by a word of its own, or by the voice alone?
    → "Word order as pt/it/es"
  - **70** (§77 #subordinate-clauses) Does one word, *ke*, introduce every clause inside a sentence?
    → "yes"
  - **71** (§79 #derivation) Must a derived word share its parent's root (*solar* and *sun*)?
    → "yes, of course, and this is so difficult"
  - **72** (§80 #loans) Does a loan from outside Romance (*computer*) or a learned coinage (*televisione*) count as a daughter's form?
    → "yes, coinages are fine"

- **1 January 2027, tables to decide from.** You asked for "separate table.htmls for the tbd analysing":
  one picker page for each closed set is at `docs/tables/index.html` (`scripts/build_word_tables.py`).
  Nothing in them is decided until you pick it; the few boxes filled in come from your form answers, and
  *(?)* marks those you left open.

- **1 January 2027, your picks from seven tables.** As saved; *(?)* is tentative. *Where* and *when*
  are mine, at your request ("select per your knowledge question words").
  - *Articles:* the masculine *u (?)*, the feminine *a (?)*, the masc. plural *us (?)*, the fem. plural *as (?)*, the, before a vowel masculine *l' (?)*, the, before a vowel feminine *l' (?)*, the, before a vowel masc. plural *gl*, the, before a vowel fem. plural *gl*, a, some masculine *un*, a, some feminine *une*, a, some masc. plural *uns*, a, some fem. plural *unes*.
  - *Question words and relatives:* who *chi*, whom *qui*, what *che*, which *que*, whose *cui*, where *on (?)*, when *quand (?)*, how *comme*, why *porque*, how much *quant*, how many *quant*, the relative (the man who, that) *que*.
  - *Conjunctions:* and *e*, or *ou*, but *ma*, if *se*, because *că*, that *ke*, while *dun*, as *com*, than *que*, nor *ni*, although *quoique*, so *tan*, then *poi*, therefore *donc*.
  - *Yes, no, not:* yes *sì*, no *no*, not *nu*, nothing *rien*, nobody *nion*, none, not any *no*, never *mai*.
  - *More, most, less, as:* more *mais*, most *mais*, less *meno*, least *minim*, as (as big as) *tan*, than *che*, better *miôr*, worse *pior*, much *molt*, too much *trop*, enough *basta*.
  - *Adverbs from adjectives:* -ly *-ment*.
  - *Numbers:* 0 *nul*, 1 *um*, 2 *dos*, 3 *trei*, 4 *quate*, 5 *cinq*, 6 *seis*, 7 *sèt*, 8 *ot*, 9 *nóv*, 10 *dix*, 11 *onze*, 12 *douze*, 13 *treize*, 14 *quatorze*, 15 *quinze*, 16 *seize*, 17 *dixet*, 18 *dixòt*, 19 *dixnov*, 20 *vingt*, 30 *trente*, 40 *quarante*, 50 *cinquante*, 60 *seisante*, 70 *septante*, 80 *huitante*, 90 *nonante*, 100 *cent*, 1000 *mil*, million *millón*, 1st *prim[a]*, 2nd *segond[a]*, 3rd *tercer[a]*, 9th *novè*, 10th *dixième*, half *mez*, quarter *quart.*, double *doble*, dozen *douzia*.

- **1 January 2027, *ki* and *ke*.** You: "on / quand are good . also, repition of que is okay. it's
  overloaded in many languages yes, go ahead". So, over the picks above:
  - *ki* is who and whom; *ke* is what, which, that (relative and conjunction) and than. One word with
    several jobs is fine here.
  - Where *on*, when *quand*: decided.
  - *esse*, "is": *est*, not *et*, to keep it apart from *e* (and).
  - Ordinals in *-è*: 4th *quatrè*, 5th *cinquè*, 6th *seisè*, 7th *setè*, 8th *otè*, 9th *novè*, 10th *dixè*.
  - *Open:* the spelling of the ordinals. You: "also may need to normalize orthography of ordinals but
    gist is there!" The forms stand; their letters wait on the spelling rules (*qu* or *k*, soft *c*,
    *x*, and what an accent marks), and the cardinals need the same pass.
  - *Numbers respelled:* you: "dix->diz ; sinq, please". 5 *sinq*, 10 *diz*; and, following them, 17
    *dizet*, 18 *dizòt*, 19 *diznov*, 50 *sinquante*, 5th *sinquè*, 10th *dizè*.
  - *Accents in the numbers normalized*, as you asked: an accent marks stress only, never an open or
    closed vowel, and only where the stress is not where the rule puts it. One mark, the grave. So 7
    *set*, 9 *nov*, 18 *dizot*, million *millòn*; the ordinals in *-è* keep theirs.
    *My proposal, not yet confirmed:* a word ending in a vowel, *-s* or *-n* is stressed on the last
    syllable but one (your rule), and one ending in another consonant on the last (*dizet, tercer,
    cantar*), so that no infinitive needs an accent. The other tables and the verbs are not respelled yet.
  - 100 is *cent*, said "sent". You: "keep as 'cent', irregular orthography but proununced 'sent'".
    A spelling exception: elsewhere the s-sound is written *s* (*sinq*).

- **1 January 2027, stress and its accent (18): decided.** You: "yes, simplest orthopgrahy preferred".
  - A word ending in a vowel, *-s* or *-n* is stressed on the last syllable but one; ending in any other
    consonant, on the last (*cantar, dizet*).
  - An accent marks stress only, never an open or closed vowel; only where the stress is elsewhere; always
    the grave (*setè, taràs, tubìramo*). A word of one syllable has none (*te, ho, si, so*).
  - *My reading, for you to check:* a final *-ei, -oi* ends in the glide /j/, a consonant, so *tarbei* and
    *cantarei* are stressed on the last with no accent. And every *-tz* is stressed last (*tavatz*).
  - Applied to the numbers, the verbs (54 forms) and the small words.
- **1 January 2027, small adverbs: picked.** now *ya*, here *ca*, there *la*, already *ya*, still *gia*,
  never *mai*, always *sempre*, again *core*, only *so*, very *mui*, well *bien*, almost *quasi*, perhaps
  *begna*, today *oi*, yesterday *ier*, tomorrow *demàn*. Also *anca*. (Saved as *cá, là, già,
  só, bègna, ièr, deman*; respelled by the rule above.)
  - *Only* is now *só*. You: "só should be 'only'". The accent tells it from *so*, "I know", as *à* from
    *a*. I had written it *sò*; you: "no, i'm fine with both accents". So the acute is allowed beside the
    grave, which amends "always the grave" in the stress rule (18). Words already written with the grave
    keep it. Open: whether the two marks differ in meaning.
  - *begna* stays over *forse*. You: "just for fun we choose it. it sounds like bem-ya aka portuguese
    'good-well'".
- **1 January 2027, this and that (47): *kest, kesta, kestes, kestas; kel, kela, keles, kelas*.** Two
  words, not three. Chosen for recognisability and for the match between them: *-st-* near, *-l-* far,
  the endings the same. *Ke* is not shortened before *est*, or "that is" would sound like *kest*.
- **1 January 2027, tentative sets of mine, not decided** (marked (?) in their tables, made at your request
  for "maximal recognisability / symmetry"):
  - *Possessives:* *meu, mia, meus, mias; teu, tua, teus, tuas; seu, sua, seus, suas; nostre, nostra,
    nostres, nostras; vostre* likewise; *lor, lors* with no feminine. The feminines were *meua, teua,
    seua* until you asked "teuas? tuas, you mean".
  - *Past participle:* *-at, -ut, -ut, -it* for *-ar, -er, -ere, -ir*; it agrees as *kest* does (*cantat,
    cantata, cantates, cantatas*). *-ing form:* *-and, -end, -end, -ind*.
- **1 January 2027, "their": *lor*, plural *lors*, no feminine. Withdrawn the same evening, see below.** You: "thats fine feminin their not
  existing". (*As suas*, which you recalled from Portuguese, is the *seu* word: *suas* is in the table
  under his / her.)
- **1 January 2027, my / your / his: *meu, mia; teu, tua; seu, sua*.** You: "should be meu/mia ;teu/tua;
  seu/sua". Plurals in *-s*: *meus, mias; teus, tuas; seus, suas*. *Nostre* and *vostre* are still
  tentative.
- **1 January 2027, participles and the -ing form (53): decided.** You: "i'm happy with it". Past
  participle *-at, -ut, -it* (*cantat, vendut, dormit*) for *-ar*, *-er / -ere*, *-ir*; -ing form *-and,
  -end, -ind* (*cantand, vendend, dormind*). Irregular participles are still to pick, word by word.
- **1 January 2027, "their" is the *seu* word: *seu, sua, seus, suas*. No *lor*.** You: "i just dont agree
  with lor/lor. seus/suas, right?" As in Spanish and Portuguese, one word serves his, her, its and
  their, and it agrees with the thing owned. *His house* and *their house* are then said alike; where it
  matters, *of them* after the noun tells them apart (Portuguese *a casa deles*), once the pronouns are picked.
- **1 January 2027, our and your (several): *nostre, nostra, nostres, nostras; vostre, vostra, vostres,
  vostras*.** You: "nostre/vostre fine". The possessives (46) are all picked.
- **1 January 2027, three words changed: still *core*, none *nul*, 0 *zero*.** You: "agreed with all 3 of
  your suggestions". *Core* is now *still* and *again* (French *encore*, Italian *ancora* are both); it
  was *gia*, which is *already* in Italian. *Nul* is French "no, none"; it was 0. So the earlier lists
  of picks above are out of date for these three. Where each word comes from: `docs/word_origins.md`.
- **1 January 2027, *-tz* for "you all" stays.** You: "want to keep 'tz'". It is Occitan and Gascon
  (*cantatz*), from Latin *-tis* (*cantatis*).
  - *Open, for the smoothing table:* its draft rule /ts/ → /s/ would make 52 of the 80 *-tz* forms the same as
    "you" singular (*tatz, tas*), so *-tz* needs an exception there.
- **1 January 2027, pronouns.** *We* is *noi*: you, "i like noi". The rest of the table is a tentative set
  of mine around *el / ela* (which you asked to "satisfy more langs"), marked (?) in
  `tables/pronouns.html`: *io, tu, lei, el, ela, noi, voi, eles, elas*; objects *me, te, lo, la, nos, vos,
  los, las*; indirect *li, lis*; after a preposition *mi, ti*; reflexive *se*.
  - *He, after a preposition: el.* You first asked for *il*, then: "oh , shit nvm 'with him' => 'con el'".
- **1 January 2027, "with": *con*.** You: "yea, con". It stays apart from *com* (as). *Con el* is
  "with him".
- **1 January 2027, prepositions (28, 64) read again.** You: "honestly prepositions were poorly translated".
  The page listed any word whose dictionary entry names the meaning anywhere (French *à* under *with*);
  `build_word_tables.py` now keeps a word only where the meaning leads its entry (`leading`), and each row
  says what it is asked for (*by: made by her*). To "review and revise with me": a tentative set of mine,
  marked (?): *de* (of, from), *a* (to, at), *en*, *con* (yours), *sur* (on), *por* (for), *per* (by,
  through), *sen*, *entre*, *sot*, *sobre* (over, about), *avant*, *dopo*, *fin*, *contra*, *vers*, *pres*,
  *dre*, *durant*, *des* (since).
- **1 January 2027, contractions (22, 28): joined as tightly as they go.** You: "i think contractions should
  be maximally elided/combined. have at it". The rule I built from that, tentative: the preposition keeps
  its first consonant and takes the article. *du da dus das; au à aus às; nu na nus nas; su sa sus sas;
  pu pa pus pas; cu cua cus cuas; pelu pela pelus pelas*. Open: *nu* is also *not*; *à* sounds as *a*
  (the); *cua* and *pel-* step aside from the rule to keep clear of *ca* (here) and *pu, pa*.
- **1 January 2027, "not" is *no*, no longer *nu*. Withdrawn minutes later, see below.** You: "no-> not". One word for *no* and *not*, as
  Spanish and Italian have it. That frees *nu* for "in the": *nu, na, nus, nas* are no longer tentative.
- **1 January 2027, "to the": *au, à, aus, às*.** You: "accents on monosyllables is fine". This amends the
  stress rule (18), which had no accent on a one-syllable word. My reading, to be checked: the accent is
  allowed there only to tell two words apart (*à* to the, *a* the); one-syllable words respelled earlier
  (*ca, ya*) stay without.
- **1 January 2027, "not" is *nu* after all, and "in the" is *no, na, nos, nas*. The second half withdrawn, see below.** You: "i feel, then, we
  can actually do 'nu' as not and no/na/nos/nas . \"NO\" is \"no\", not \"not\"". So *no* answers a
  question and *nu* negates a verb. *No* (in the, masculine) is spelled as *no* (the answer); it is the one
  contraction with *o* where the others have *u* (*du, au, cu*).
- **1 January 2027, "in the" is *nu, na, nus, nas*; *nu* is also "not".** You: "i forget we spell it
  phonetically. probably should return to nu/na/nus/nas" and "overloaded nu is fine with all meanings". So
  every contraction has the article's *u*, and *no* is only the answer.
  - Confirmed against the other route (*non* as the answer, *no, na, nos, nas* for "in the"): you, "oh yea,
    'A'!". *No* stays the answer.
- **1 January 2027, *por* is for, *per* is by and through.** You: "#1, yes" (to keeping two words, so that
  "made for her" and "made by her" differ).
- **1 January 2027, under: *sub*. Withdrawn the same evening, see below.** You: "sub", over *sot*. Romanian *sub*, Portuguese *sob*, and the
  prefix every daughter knows. *Sur* (on) and *sobre* (over, about) beside it are still tentative.
  - You then: "right, sub/sur doesn't seem a natuarl pair". So *sur* is dropped and *sobre* is tentatively
    on as well as over and about (Spanish, Portuguese, Catalan *sobre*): the pair is *sub / sobre*. "On
    the" is tentatively *sobru, sobra, sobrus, sobras*.
- **1 January 2027, near: *pres*.** You: "'close' stays as 'pres' , which in our orthography is probably
  prai". The word is decided; its spelling is open. *Ai* is so far the diphthong (*mai*, *mais*), and the
  open e has no letter yet (form answer 8: "phonetic in brakcets is fine"), so *prai* would be read
  "pry". Kept as *pres* until you say which *ai* is.
  - Settled: ***prè***. You: "lmao, prè is what it should be". French *près* as it sounds, the grave on a
    one-syllable word as in *à*. *Ai* stays a + i (*mai*, *mais*).
- **1 January 2027, under: *enba*.** You: "i like 'enba' <= 'en bas' for under actually" and "sub/sobre are
  too close". French *en bas*; Brazilian Portuguese says *embaixo de* for under. Open: by the stress rule
  *enba* is stressed on *en*; said as French, on the last syllable, it would be written *enbà*. *Sobre*
  (on, over, about) beside it is still tentative.
  - Settled: ***enbà***, stressed on the last syllable. You: "enbà".
- **1 January 2027, one form for what the lexicon waits on.** You: "unify these under one html" and "i need
  a decision form cuz i cant just in my head tell every sound change". `tables/lexicon_rules.html`
  (`scripts/build_lexicon_rules.py`, with `--picks` and `--take`): the 37 sound changes of the draft
  smoothing table, each with the sound and its target to play, the doubt, words it changes and the
  choices to press; the letters for /ɛ/, /ɔ/, /d͡ʒ/ and a second r (form questions 8, 9); and what is
  left of questions 71 and 72. Nothing is picked in it yet. Your form answers to 71 ("yes, of course, and
  this is so difficult") and 72 ("yes, coinages are fine") stand: I had wrongly called both unanswered.
- **1 January 2027, sounds and letters, decided apart.** You asked whether `tables/lexicon_rules.html` was
  "sound inventory or orthography, too, cuz that seems to get mixed up". It was both. The sounds decide
  which word wins (syllables, homophones and near misses are counted on sounds), while the letters change
  no root, so the sounds come first. Your form picks stand, with these changes from the chat the same night:
  - **Sounds** (`scripts/smoothing.py`):
    - The /ʒ/ of French *je* and Portuguese *joelho* becomes /d͡ʒ/, "j as in judge or 'pagode'", and not
      /ʃ/ as first picked.
    - Three r sounds, tapped, rolled and in the throat (3c), all written *r*: ɾ and ʀ are kept although
      fewer than half the daughters use them. ʁ becomes the rolled r, as you picked.
    - Every nasal vowel is kept and takes a tilde (3b): French *vin* is *vẽ*. This replaces the
      19 December rule that wrote the *n* back. The Portuguese reader still keeps the *n* the voice says
      (*grande*), as you asked then.
    - d͡z becomes *z* and ɒ becomes *a* (4a).
    - /ʎ/ becomes *l* + *y*, written *ly* ("ly"), as form answer 17 has it. /ɲ/ is written *ñ*:
      "begna -> beña if we're being honest".
  - **Letters** (`phonology.written`, a layer over the sounds. The code's own one-letter notation is unchanged,
    so no root moves):
    - *sh*, *ch*, and *j* for /d͡ʒ/; *y* stays the glide.
    - "no 'k' please; use qu": *c* before a, o and u (*cantar*), and *qu* before e and i (*quest, qui, que*).
    - *Qu* before a or o says /kw/ ("yes kw"): *quate, quand*.
    - Open e and o are plain *e* and *o*. An accent marks stress, "and what not" (*prè, à, só*).
  - **The picked words, respelled** the same night ("finish the job"), wherever a rule settles it; earlier
    entries above keep the old spelling:
    - no *k*: *quest, questa, questes, questas; quel, quela, queles, quelas; qui* (who, whom); *que* (what,
      which, that, than). Most are now words a daughter writes, which *kest, ki, ke* were not.
    - *ñ*: *beña* (perhaps). *Ly*: *milyòn* (million). No silent *h*: *uitante* (80). *J*: the sample verb
      of the *-er* class is *manjer*.
    - Kept as you chose them: *cent* ("sent", with its *c*) and *sinq*, where the rule would write *sinc*.
    - The three the rules left open, by your answer "use 'car'; drop 2; vint, yea": because is *car*
      (French), no longer *că*; "the" plural before a vowel is plain *us, as*, and *gl* is dropped; 20 is
      *vint* (Catalan, Occitan), no longer *vingt*.
      These forms are now taken, so three roots moved: wagon *car* to *shar*, dear *car* to *quer*, use *us*
      to *uz*.
    - Dear is *sher*, not *quer*. You: "chere, from french then huh?" French *cher, chère* is said /ʃɛʀ/, which
      is *sher* in your letters; *chere* would be said with the *ch* of *church* and two syllables. Fewer
      daughters recognise it (4, against 13 for *quer*). Fixed in `scripts/pinned_words.py`.
- **1 January 2027, the root count after the sound picks.** Measured against today's code with the old picks, your
  three sound picks cost recognition: the tapped r 3,518 daughter-recognitions over all roots, the throat r 1,008,
  the nasal vowels 992 (the average root fell from 9.7 daughters to 8.5). The r's cost was mostly the count's:
  it compares the daughters' words in Vulgultra's sounds, so once the three r's were apart, a daughter with
  another r than the root's spent its one allowed difference on the r. What you approved ("yea"):
  - **Recognition hears the three r's as one** (`smoothing.HEARD_AS_ONE`). They stay three sounds.
  - **Homophones are counted on the spelling**, so two roots written alike are a homophone even if their r
    differs (*par* father with a throat r, *par* even with a tapped one).
  - The nasal vowels stay: "i'm fine with liban-> libã. that works well enough".
  - **The tie order of your form answer 4**: recognisability, then sound-pair variety, then near misses. My
    draft of 21 December had weighed near misses against recognisability first.
  - **Your picks are taken first** (form answer 5, `scripts/pinned_words.py`): the nine irregular verbs (*sum,
    habeo, sto, teneo, do, vado, sapio, venio, pono*) are not chosen by the rule, and no root takes one of the
    636 forms you picked for small words, numbers and verbs.
  - Now: 3,520 roots, 2.51 syllables a root, 9.5 daughters recognise each, homophones 1.19%, near misses 7.6%.
- **1 January 2027, every word of the Bible's list, and the Our Father.** You: "go go go and acheive".
  - **The rarer words by the same rule** (`scripts/shared_words.py`): a word any daughter has gets a root; its form
    must be recognised by half the daughters that have the word, at least 2 and at most 5 (5 for the words ten or
    more share, as before). From sources read again the same night, with the fixes of 2 January below: 4,347
    roots; with your picks and verbs, 7,184 of the 7,864 open-class words have a word, and the 680 without one
    are 0.5% of the text's uses (names and rare forms: *azotum, moabites, tryphon*). 2.57 syllables a root,
    homophones 1.15%.
  - **The Our Father** (`scripts/our_father.py`, `eval/our_father.html`), built only from your picks, your tentative
    tables and the roots: *Par nostre, que es nus chels, sia santificat teu nom. Veña teu reñ; sia fata tua volunta,
    com nu chel e na ter. Da nos oi nostre pan ordinariu, e perdona nos nostres debits, com noi perdonamo a nostres
    debitors. E nu nos indusas en tentasion, ma libra nos du mau.* 78 syllables from "Our Father" to "from evil":
    0.80 of the Latin's 97 and 0.79 of the median daughter's 99, the shortest of 17 texts (French 81).
  - *Open:* "daily" is *ordinariu*: the rule serves *cotidianus* with the family of *ordinarius*, which four
    daughters recognise, since dictionaries gloss "daily" with "ordinary" words. *cotidian* (Spanish, Italian
    *cotidiano*) is the other form.
- **2 January 2027, the roots' fixes, the two-lect experiments and the first modern words.** Still "go go go".
  - **Three fixes to the root rule** (`scripts/shared_words.py`, `scripts/smoothing.py`, `scripts/pinned_words.py`):
    - Between two families as large, the Latin word's own goes first: in the Spanish + Portuguese run *facio*
      had taken *adivinar, adivinhar* over *hacer, fazer*.
    - A Bible row one of your small words already stands for gets no root: *ubi* is your "where", *non* your
      "no", *unus* your "one" (it had become *u*). A row counts as your pick's when a third or more of its
      daughters' words, three at least, are among the forms the pick's table shows; 53 rows.
    - A sound the table has no rule for is read as the sound it varies from: ɣ and β as g and b (*ba⟨ɣ⟩a* →
      *baga*, *a⟨β⟩a* → *aba*), and marks come off (Romanian *ie⟨rʲ⟩*, Piedmontese *es⟨ü⟩rdi*). No root is
      left with a sound it has no letter for.
  - **The two-lect experiments, redone on the v1 rule** (`shared_words.py --lects es,pt`;
    `eval/pairs.html`): the same rule on two daughters alone, nothing picked by hand.

    | | roots | syllables a root | one syllable | homophones |
    |---|---:|---:|---:|---:|
    | v1, 36 daughters | 4,347 | 2.57 | 13.7% | 1.15% |
    | Spanish + Portuguese | 4,145 | 2.84 | 3.1% | 0.24% |
    | Italian + French | 4,550 | 2.67 | 12.5% | 1.32% |
    | Romanian + Romansh | 2,892 | 2.52 | 15.0% | 1.52% |

    Thirty-six daughters give shorter words than Spanish and Portuguese (2.84) or Italian and French (2.67)
    together, though 636 forms are kept out of v1's reach for your picks; only Romanian and Romansh, with the
    fewest words in common, are shorter (2.52). Two daughters alone cannot always keep homophones under 1.2%: the ceiling gives way where no choice
    keeps it (31 words for Italian + French, 39 for Romanian + Romansh).
  - **The first modern words** (`scripts/modern_words.py`, `eval/modern_words.html`; decision 6.6): senses from the
    English Wiktionary's translation tables, ranked by the English word's count in the film subtitles; nouns,
    verbs and adjectives of one word, in three daughters or more, and a headword's lesser senses left out. 6,399
    senses met on the way are Bible rows already (*computer* is *ordinador*, the Bible's *ordinator*). The next
    6,000 get roots by the Bible's rule, every Bible root and picked form taken first: 2.94 syllables a root,
    homophones 1.08%; *cafe, tomat, patat, bancu, radio, tren, spital, bisicleta, aviõ*.
  - *Open:* loans count like any form in these rows (*tiquet*, *imeil*) until decision 6.7 is settled; how far
    the modern list goes (the tables hold 25,600 such senses); thin senses recognised by one daughter
    (*intendere*).
- **2 January 2027, Spanish j.** You: "i feel spanish 'j' -> 'dj' as in portuges, tho", "if it is a leading 'j' in
  spanish", and "reloj -> relogio in portuguese, so that tracks". The jota [x] (`smoothing.jota`) is d͡ʒ, written
  *j*, at the start of a word, after a consonant and at the end, where Portuguese has *j* or *g* (*juvenil*;
  *franja*; *objeción, objeção*; *reloj, relógio*), and stays ʃ between vowels, where Portuguese has *x* (*faja,
  faixa*; *quejar, queixar*; *vejiga, bexiga*). Rebuilt the same day: 29 roots changed, among them *reloj*,
  *juntar*, *judaísmo*, *juventu*, *perjurio*, *conjunsion* and *anjel* (was *anshel*); the totals hardly moved
  (4,347 roots, 2.57 syllables a root, homophones 1.15%).
- **2 January 2027, Vulgultrassima** (`scripts/vulgultrassima.py`, on `eval/our_father.html`). You: "an absolute
  shortest word in any language attempt on our father, and just kind of fudged the conjugation", "naturalistically
  without sound smoothing; just syllable focus", and of *sant[σ]*, "isnt the stem santific[sigma]?". Every word the
  shortest any daughter has, as it writes and says it; a verb the shortest stem of a real verb and a one-syllable
  ending [σ] (*santo*, "holy", is no verb: Romanian *a sfinți*, "to sanctify", gives *sfinț[σ]*). 61 syllables
  against Vulgultra's 78: about 9 of the 17 are the verbs' real endings, 8 the longer words many daughters share
  (*ordinariu*, *tentasion*, *debitors*).

