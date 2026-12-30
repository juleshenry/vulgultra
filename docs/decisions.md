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
