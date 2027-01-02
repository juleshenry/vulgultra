The clauses of the grammar page. `scripts/build_grammar_page.py` turns this file into
`docs/grammar/index.html`; edit here, then run it. Nothing above the first chapter is printed.

Format:
  A chapter is a line "# Title", then "part: Name" (chapters of one part are grouped).
  A clause is a line "## Title {#id}". The id is the clause's link and must not change once
  it is in use. Clauses are numbered in the order they stand here.
  Under the heading, one line each, before the text:
    status: decided | build | draft | open | none
    open:   numbers of open decisions in docs/decisions.md, separated by ";"
    picked: opening words of entries under "Picked so far" there, separated by ";"
    said:   date | words of the user's not in the log, separated by ";"
    ia:     numbers of the Interlingua grammar's clauses this one answers ("25-28; 30"). Each of
            its 167 must be cited by a clause here, or its section given a note in
            interlingua_outline.tsv. The table of them all is {{interlingua}}.
    stage:  rules | shapes | sets | lexicon | anytime. Where the clause stands in the order of the
            decisions; every clause with an ask has one. set: names the group it is settled with.
    after:  id | why, separated by ";". The clauses that must be settled before this one. A clause
            of the sets or the lexicon also waits on every clause of the rules, unsaid.
            The picture of them all is {{order}}.
    ask:    question | what stands today, separated by ";". What the clause leaves to the user,
            in one plain question. Every clause that is open, draft or not addressed has one, a
            decided clause has none, and the list of them all is {{waiting}}.
    see:    label | link, separated by ";" (links are relative to docs/grammar/)
  The decisions cited are quoted from docs/decisions.md as it stands, so they are never
  retyped here. A line "{{name}}" is a table the script fills from the code or the build.

# Introduction
part: Introduction

This page is the whole grammar. Its chapters are those of the Interlingua grammar (spelling and
pronunciation, the parts of speech, word formation, appendices), with one added on syntax. Where
that grammar has a clause and Vulgultra has no rule, the clause is here anyway and says so. Each of
its 167 numbered clauses is [matched to a clause here](#interlingua).

A green box is a decision quoted from `docs/decisions.md`; a red box is a question quoted from
the same file. Tables are read from the code and from the current build each time the page is
made (`python scripts/build_grammar_page.py`).

## What Vulgultra is {#what}
status: decided
picked: isolating

Vulgultra is a Romance language built from the Romance languages themselves. For each meaning it
takes the shortest form that one of them has, and it takes its grammar from them in the same way.
The name is Latin: *vulgus*, the common speech that became Vulgar Latin, and *ultra*, beyond.

It is not a pidgin and it does not drop inflection. Its words are meant to carry a lot in few
sounds.

## The source languages {#sources}
status: build
open: 6.3
picked: every source is used freely
ask: Do an earlier stage of a language, a written standard nobody speaks, an unproofread scan and "shared" Occitan count as a language's forms? | Today all four are kept out of root-picking, and my suggestion in the log is to keep them out.
stage: rules
set: the pool and the ranking

Every form comes from a Romance daughter language. Latin supplies the list of meanings and no
forms. The build reads 36 languages today:

{{lects}}

Which language each current word comes from is in the [word list](#word-list).

## The list of meanings {#meanings}
status: open
open: 6.1; 6.6
ask: Is the Latin Bible the list of meanings, with five modern Bibles as the guide where no Latin word survived? | My suggestion in the log: yes.; Which list supplies the modern meanings, and how far down it? | My suggestion in the log: GATITOS first, then IDS and NorthEuraLex.
stage: lexicon
set: the lexicon

Which meanings get a word is not decided. The build has a basic list today, with some of the
small words (see the [word list](#word-list)). Two lists are proposed for the rest: the Latin
Bible's words, in order of how often they occur, and after them a list of modern meanings that
the Bible has no word for.

## The shortest attested form wins {#shortest}
status: decided
said: 19 December 2026 | "It's not 'sounds' we care about so much as syllables!"; 19 December 2026 | "for example, perro vs cao .. we always pick cao b/c it's one syllable"

For each meaning the forms of all the languages are compared, and the one with the fewest
syllables is taken. Length is counted in syllables, not in letters and not in sounds: Portuguese
*cão* is one syllable and beats Spanish *perro*.

Only a form that a language really has can win. A form is never made by cutting a longer one
(*gat* is Catalan, not Spanish *gato* without its *o*). A language with no word for a meaning does
not compete for it.

## Length is counted on whole words {#whole-words}
status: decided
said: 19 December 2026 | "can't we just score fully fleshed out words from the morpheme set?"

What is counted is the word as it is said, with its endings: a noun in its singular and plural, a
verb in its person forms. A root that is short but takes long endings is not short. Sample
sentences are never the measure, because any choice of sentences favours the words in them.

In the code this is `--measure word`. The two-language mixtures can be built with it. The
36-language build still counts the root alone.

## Choosing among equally short forms {#ties}
status: open
open: 0.2
picked: the rule for roots; tier order; sound-pair variety
ask: Which breaks a tie first, recognisability or sound-pair variety, where do sound shares go, and does the same rule hold for the small words? | Today recognisability goes first, weighed against near misses, and sound-pair variety comes last, as a draft.; Is a root you approve pinned, so that adding words cannot change it? | Today nothing is pinned.; Which sounds count as close, and how much recognition may be given up to keep two words apart? | Today a draft table, and at most 5 daughters for each near miss.
stage: rules
set: the pool and the ranking
after: smoothing | which sounds are close is defined on the sounds that are kept

Many meanings have several forms of the same shortest length. The order that chooses among them
is mostly settled: fewest syllables, counted on the built words; then fewest words that sound
alike; then fewest words that [nearly sound alike](#near-misses), weighed against how many
daughters recognise the form; then more variety of sound pairs. The number of sounds in a form is not counted at all: *sol* is not worse than *su*. The commonest words choose
first. Recognisability ahead of sound-pair variety is a draft, and whether a picked root is
pinned is open.

The word list on this page was built before this rule and does not follow it, so it has words
that sound alike:

{{homophones}}

## Words are kept apart by sound {#near-misses}
status: decided
picked: ties between equally short forms

Two forms of the same length are not equally good if one of them is easily misheard as another
word. So a tie goes to the form that sounds least like the words around it.

The measure is Jakobson and Halle's (*Fundamentals of Language*, 1956): a sound is a bundle of
yes/no properties, and two sounds are as far apart as the properties they differ in. *P* and *b*
differ in voice alone, *s* and *a* in nearly everything. Two words of the same length that differ
in one sound by one property are a **near miss**, and the choice among equally short forms keeps
these as few as it can. It never takes a longer form, or a homophone, to avoid one.

{{near_sounds}}

The table and the limit on what a near miss may cost are drafts, asked about under
[choosing among equally short forms](#ties). The word list on this page was built before this rule
and does not follow it; the [shared words](../eval/shared_words.html) do.

## Nothing is invented {#attested}
status: decided
picked: grammar comes from the sources
said: 19 December 2026 | "you declensed grand-e ? it's grande in both languages!"

A word of Vulgultra is a word of one of its sources, whole. No ending is added that the source
does not add: *grande* is never *grando*. The grammar is taken the same way: articles, verb
endings, pronouns and the ways of forming adjectives and adverbs all come from the daughters.

The code still holds two tables that were written before this: an article *o, a, os, as* and a
present of *to be*. They are placeholders, and this page marks them as such wherever it shows them.

# Sounds
part: Spelling and pronunciation

## The sounds {#sounds}
status: decided
picked: the sound inventory; the sounds are the daughters
ia: 2; 3

Vulgultra uses the sounds that more than half of its source languages use.

{{norm_sounds}}

When sounds are counted, a diphthong counts as one (see [glides and diphthongs](#glides)).

## Sounds outside the inventory {#smoothing}
status: draft
see: The smoothing table, rule by rule | ../eval/smoothing.md; How the norm was measured | ../eval/sound_norms.md
ask: Which sound of the inventory does each outside sound move to? The table is yours to comb row by row. | Today a draft table, applied only in the two-language mixtures.
stage: rules
set: sounds and syllables

A form whose source says a sound outside the inventory is moved onto a sound inside it, on
philological grounds. That much is decided (see [the sounds](#sounds)). The table that says which
sound goes to which is a draft for you to comb row by row, and the 36-language build does not
apply it yet. So the current roots still hold outside sounds:

{{outside}}

The two-language mixtures do apply the table.

## Sounds that have no letter yet {#no-letter}
status: open
open: 0.1
picked: 0.1 is too strict
see: A proposal for each sound | ../eval/orthography_gaps.md
ask: Which letter, pair of letters or context rule writes each sound that has none? Inside the inventory these are /ɛ/, /ɔ/ and /d͡ʒ/. | Today such a sound is printed as its phonetic sign in brackets.
stage: anytime
set: spelling
after: smoothing | only a sound that stays needs a letter

A sound without a letter is printed as its phonetic sign in brackets: *p⟨ɛ⟩i*. That covers the
sounds of the inventory that are outlined in [the sounds](#sounds), and every sound outside it
for as long as smoothing is not applied.

{{unlettered}}

## Nasal vowels {#nasal-vowels}
status: decided
picked: tilde as in portuguese
said: 19 December 2026 | "i told not to use 'n' to nasalize!"

A nasal vowel is written with a tilde, as Portuguese writes it, and only in the words where
Portuguese writes one: *kão*, *mãe*. An *n* or *m* in a word is a consonant that is said:
*grande*, *bom*. A tilde is never spelled out as a vowel and *n*.

## The r sounds {#r-sounds}
status: draft
said: 19 December 2026 | "could we have a system that invents r/ R + ř / Ř ? if differing too much"
ask: Is *ř* a letter of the language for a back r, or do all r sounds become one *r*? | Today *ř* is written only on the two-language pages.
stage: anytime
set: spelling
after: smoothing | whether the back r stays a sound of its own

The sources have several r sounds: the tap of Spanish *caro* /ɾ/, the trill /r/, and the back r
of French and Portuguese, /ʀ/ and /ʁ/. Only /r/ is in the inventory.

On the two-language pages an r too far from the pair's other r is written *ř* (French *řuj*
beside the Italian r), and the tap is written *r*. The 36-language build has no such rule and
prints these sounds in brackets. Whether *ř* becomes a letter of the language is not decided.

# Spelling
part: Spelling and pronunciation

## The letters {#letters}
status: draft
open: 0.1
ask: Do you confirm the letter table, with *x* for "sh", *c* for "ch", and *k* and *g* always hard? | Today it is the code's table.
ia: 1; 4; 7
stage: anytime
set: spelling

A sound that has a letter has one letter, and a letter has one sound. The exceptions are *i* and
*u*, which also spell the glides (see [glides and diphthongs](#glides)). No letter is silent.

{{letters}}

To note: *x* is the sound of English *sh*, *c* is the sound of English *ch*, *k* is always /k/
and *g* is always /ɡ/.

This table is the code's (`IPA_TO_ORTHO`). You have not confirmed it letter by letter.

## Glides and diphthongs {#glides}
status: decided
picked: spelling of glides; diphthongs and triphthongs
ia: 5

A glide is written with the letter of its vowel: /w/ is *u* and /j/ is *i*, as the daughters
write their diphthongs. So *agua*, *eu*, *noi*, *xien*, and never *agwa*.

## Hiatus is kept {#hiatus}
status: decided
picked: hiatus is kept
ia: 5

Two vowels side by side that the source says as two syllables stay two syllables. Spanish *fría*
has two, and *veo* is not *veyo*. A hiatus is not made into a diphthong to save a syllable.

## Writing a hiatus, and the letter y {#hiatus-spelling}
status: draft
ask: Is a vowel of its own beside another vowel marked with an acute (*fría*), and is /j/ between two vowels written *y* (*oyes*)? | Today this is my draft, and every report spells so.
ia: 5
stage: anytime
set: spelling

Because *i* and *u* also spell the glides, a word must show which is meant. These rules are a
draft of mine, made so that every word reads back sound for sound.

| Written | Read as | Example |
|---|---|---|
| *i*, *u* beside another vowel | the glide | *agua*, *eu*, *noi* |
| *í*, *ú* beside another vowel | a vowel of its own | *fría*, *país*, *oír* |
| *y* between two vowels | the glide /j/ | *oyes* |
| two of *i*, *u*, no accent | glide, then vowel | *nui* /nwi/ |
| two of *i*, *u*, accent on the first | vowel, then glide | *múitu* |
| two of *i*, *u*, accent on the second | two vowels | *ruído* |
| *y*, *w* with no vowel beside it | the glide | *any*, *lupy* |

The acute here marks a vowel, not stress (see [stress](#stress)).

## Double consonants {#double-consonants}
status: draft
ask: May a word have a double consonant, written twice (*akkua*)? | Today yes.
ia: 6
stage: rules
set: sounds and syllables
after: syllable | a double consonant is a group like any other

A double consonant is allowed and is written twice. Its halves belong to two syllables
(*ak-kua*), and it adds no syllable.

## Capital letters {#capitals}
status: draft
ask: Which words take a capital letter: names only, or also the first word of a sentence? | Today names keep theirs and the sample sentences begin with one.
ia: 14
stage: anytime
set: spelling

A proper name keeps its capital letter (the sentence printer does this). A sentence on this page
begins with a capital. Nothing else is written about capitals.

## Punctuation {#punctuation}
status: none
ask: Which punctuation marks does Vulgultra use? | Today only the full stop appears.
ia: 16
stage: anytime
set: spelling

Nothing is written. The sample sentences use a full stop and nothing else.

# Syllables and stress
part: Spelling and pronunciation

## The syllable {#syllable}
status: draft
ask: Do you confirm which groups of consonants may begin and end a syllable? | Today the chapter's draft. The code allows more at the end of a syllable than the chapter says.
ia: 13
stage: rules
set: sounds and syllables

A syllable is one vowel with the consonants around it. A word has as many syllables as it has
vowels. A glide is not a vowel and adds none.

A syllable may begin with:

- any one consonant;
- a stop or fricative and then /l/, /r/ or a glide (/tr/, /kl/, /pj/), or a sonorant and a
  glide (/nj/, /lw/);
- /s/, /ʃ/ or /z/ and a consonant, or /s/, /ʃ/ and a consonant and /l/ or /r/ (/stra/);
- a stop or fricative, then /l/ or /r/, then a glide (/trwa/, /grwe/). Latin had none of these;
  the daughters' diphthongs made them (French *trois*, Spanish *grueso*).

It may end in any one consonant, or in two when the first is a sonorant or the pair is /s/ or /ʃ/
and a stop (*port*, *est*).

## Repairing a form {#repair}
status: draft
ask: Is a form with a group of consonants no syllable allows repaired with an *e* (French *quatre*, *katre*), or dropped? | Today repaired, and dropped only if it is still not legal.
stage: rules
set: sounds and syllables
after: syllable | it puts a form into the syllables that are allowed

Before forms are compared, each is put into these syllables:

- an *i* or *u* beside another vowel is read as a glide, unless the source says a hiatus (see
  [hiatus is kept](#hiatus));
- two identical vowels side by side become one (Romanian *cîine*);
- a cluster that no syllable allows gets an *e*, placed where the spelling and the sister
  languages have a vowel (French *quatre* becomes *katre*);
- a form that is still not legal is dropped. It is never kept with a penalty.

Repair may change a form's sounds. It may not make a new word.

## Merged sounds {#merges}
status: draft
see: The chapter's section on merges | grammar.tex
ask: Do the merges recorded on 5 October stand (/ʎ/ to /lj/, /ɲ/ to /nj/ and the rest)? | Today they are applied when a word is transcribed.
stage: rules
set: sounds and syllables

The chapter records these merges as approved on 5 October 2026. They are applied when a word is
transcribed.

A sound that Vulgar Latin made out of a sequence goes back to the sequence:

| Sound | Becomes | From |
|---|---|---|
| /ʎ/ | /lj/ | *l* and yod, as in Latin *filia* |
| /ɲ/ | /nj/ | *n* and yod, as in Latin *vinea* |
| /ʝ/ | /j/ | the glide said as a fricative in Spanish-type languages |

A sound that is only a variant of another becomes that other, in the languages named and no
others:

| Sound | Becomes | In |
|---|---|---|
| /β/ | /b/ | Occitan, Gascon |
| /ɱ/ | /n/ | Occitan, Gascon |
| /ʊ/, /ɪ/ | /o/, /e/ | Galician |
| /ɐ/ | /a/ | Portuguese, Mirandese, Galician |
| /kʷ/ | /kw/ | Portuguese, Mirandese |
| the glide of a nasal diphthong | /w/, /j/ | Portuguese, Mirandese |

The same section said that any sound some daughter uses to tell two words apart is kept. The
decision of 19 December overturned that (see [the sounds](#sounds)).

## Stress {#stress}
status: draft
ask: Where does stress fall, and what marks it in a word that departs from the rule? | Today the chapter says the syllable before the last, unmarked. The code keeps no stress at all.
ia: 10; 11
stage: anytime
set: spelling
after: hiatus-spelling | the acute is already in use there

The chapter's rule: stress falls on the syllable before the last and is not marked. A word whose
source stresses another syllable keeps that stress, and an accent on the stressed vowel shows it.

None of this is in the code. Transcription drops the source's stress, so no word carries a stress
mark today. The mark is not chosen either: the acute is already in use for hiatus (see
[writing a hiatus](#hiatus-spelling)). Most current words are one syllable, where the question
does not arise.

## Vowels that meet between words {#elision}
status: none
ask: When a word that ends in a vowel meets one that begins with one, is a vowel dropped or are the two said as one syllable (French *l'ami*)? | Nothing is written. Every word is counted on its own.
ia: 12
stage: anytime
set: the sentence
after: definite-article | the word that would lose its vowel; prepositions | the same

Nothing is written, and nothing on intonation or on the length of sounds either. It bears on
length: where two such vowels count as one syllable, a sentence is shorter than its words.

# Articles
part: Parts of speech

## The definite article {#definite-article}
status: open
open: 2.2
see: The articles of the 36 languages | ../eval/building_block_candidates.md
ask: Does Vulgultra have a definite article, and which forms? | Today the code's placeholder *o, a, os, as*.
ia: 17
stage: sets
set: articles
after: gender | a form for each gender; plural | its plural forms

No article is picked, and whether Vulgultra has one is itself the question.

The code holds a placeholder. The sample sentences use it. It is not a decision:

{{articles}}

## The indefinite article {#indefinite-article}
status: open
open: 2.2
ask: Does Vulgultra have an indefinite article, and which forms? | Today none.
ia: 19
stage: sets
set: articles
after: gender | a form for each gender; cardinals | in every daughter it is the numeral *one*

None is picked and the code has none. The word list has the numeral:

{{roots ids=one}}

## Article and preposition together {#article-contraction}
status: none
ask: Does an article fuse with a preposition before it (Portuguese *do*, Italian *del*)? | Nothing is written. It waits on the article and the prepositions.
ia: 17
stage: anytime
set: the sentence
after: definite-article | one half of it; prepositions | the other half

Whether an article fuses with a preposition before it (Portuguese *do*, Italian *del*, French
*au*) is not written anywhere. It waits on the article (2.2) and the prepositions (2.3).

## Where an article is used {#article-use}
status: none
ask: Where does an article stand and where is it left out: before a name, before a title, before a whole kind (*man is mortal*)? | Nothing is written.
ia: 18; 20
stage: anytime
set: the sentence
after: definite-article | there must be one; indefinite-article | there must be one

Nothing is written. It waits on whether there is an article at all (2.2).

# Nouns
part: Parts of speech

## A noun is its root {#noun-root}
status: decided
said: 19 December 2026 | "a muhera? seriously, not 'a mulher/mujer'"
ia: 22

The singular of a noun is the root itself, as its source has it. A root is a word, not a stem.
It is not given a vowel it does not have, and its own final vowel is never rewritten. In the
Spanish and Portuguese mixture: *sol*, *gato*, *omem*, *muher*, and never *omemo* or *muhera*.

## Gender {#gender}
status: open
open: 3.2
ask: Two genders or three? | Today two.; Is a noun's gender read from its source word? | Today it is guessed from the root's ending.
ia: 23
stage: shapes
set: nouns and adjectives

Every noun has a gender, and its adjectives and article agree with it. The tables have two today,
masculine and feminine.

How the build knows a noun's gender, as a draft: a short list fixes it for some meanings (*woman*,
*water*, *night* are feminine; *man*, *sun*, *fire* masculine). Any other noun is feminine if its
root ends in *a* after another syllable, and masculine if not.

So the build does not read a noun's gender from its sources. *Kua*, "tail", is feminine in
Piedmontese, where it comes from (*la coa*), and comes out masculine here.

## Male and female of one noun {#sex-pairs}
status: build
ask: Is the female of a person or an animal a word of its own, or the male's root with a feminine ending (*gato*, *gata*)? | Today the build picks each as a meaning of its own.
ia: 24
stage: lexicon
set: the lexicon
after: gender | the feminine ending it would take; derivation | it would be a derived word

The build treats *cat* and *she-cat* as two meanings and picks a word for each, so the two need
not share a root:

{{roots ids=cat,cat_f,dog,dog_f}}

## The plural {#plural}
status: open
open: 3.1
see: How each of the 36 languages forms its plural | ../eval/plural_formation.md
ask: How does a noun form its plural: with *-s* (18 languages), with a vowel (9), or not at all (3)? | Today the build adds *-s*.
ia: 25
stage: shapes
set: nouns and adjectives

How a noun forms its plural is not decided. What the build does today:

{{noun_table}}

The rule the code follows, as a draft. A root that ends in a vowel keeps it before a plural *s*
(*gato*, *gatos*); where the plural is a vowel, it takes the place of the root's (*gato*, *gati*).
A root that ends in a consonant adds only what the plural adds (*sol*, *sols*), with an *e* where
the cluster is not legal (*gat*, *gates*) or where two hissing sounds would meet (*gros*, *groses*,
as Occitan *nases* and Spanish *voces*).

## No case {#case}
status: decided
picked: noun case
ia: 26

A noun or adjective has a gender and a number and nothing else. It is the same word as subject
and as object, and no ending is added for its role. Prepositions and word order carry the roles.

## Possession {#possession}
status: open
open: 2.3
ask: Which preposition marks the owner (*of*)? | Today none is picked.
ia: 26
stage: sets
set: small words
after: prepositions | it is one of them

There is no genitive. The owner follows a preposition (*of*), as in the daughters. Which word
that is has not been picked.

## A noun beside a noun {#apposition}
status: none
ask: May a noun stand right after another to describe it, with nothing between (*virgin forest*, *the river Po*)? | Nothing is written.
ia: 30
stage: anytime
set: the sentence

Nothing is written. A term the daughters say as a phrase is built from its words (see
[phrases](#phrase-terms)), but how two nouns join is not said.

## Proper names {#proper-names}
status: open
open: 5.1; 5.2
ask: Does a name's form come from the daughters like any word, or from one fixed source adapted by rule? | My suggestion in the log: the daughters.; Does a name take a plural or a gender? | Nothing is harvested yet.
ia: 29
stage: sets
set: names
after: plural | whether a name takes one; gender | whether a name has one

Nothing is harvested yet. Two questions are open: where a name's form comes from, and whether a
name takes a plural or a gender.

# Adjectives
part: Parts of speech

## Adjective forms {#adjective-forms}
status: build
said: 19 December 2026 | "you declensed grand-e ? it's grande in both languages!"
ask: Does an adjective that ends in a consonant take a feminine vowel only where every source that has the word does (Romansh *grond*, *gronda*)? | Today the build does this.
ia: 31
stage: shapes
set: nouns and adjectives
after: agreement | with no agreement an adjective has one form; plural | its plural forms

The masculine singular is the root itself. An adjective changes for gender only where its
sources do:

- a root in *o* or *u* takes *a* for the feminine (*frío*, *fría*);
- a root in *e* has one form for both (*grande*);
- a root that ends in a consonant adds a feminine vowel only where every language that has the
  word does (Romansh *grond*, *gronda*). Elsewhere it has one form (*bom*, *azul*).

The plural is formed as for nouns (see [the plural](#plural)). In the current build:

{{adj_table}}

## Adjective agreement {#agreement}
status: draft
ask: Does an adjective agree with its noun in gender and number, also after *to be*? | Today yes.
ia: 32
stage: shapes
set: nouns and adjectives
after: gender | it is what an adjective agrees with

An adjective agrees with its noun in gender and number, also after *to be*: *a agua es fría* in
the Spanish and Portuguese mixture. It is in the chapter and in the sentence printer. You have
not been asked about it.

## Adjective position {#adjective-position}
status: draft
picked: a phrase agrees
ask: Does the adjective follow its noun (*gato roho*)? | Today yes, and the decision on phrases relies on it.
ia: 33
stage: shapes
set: nouns and adjectives

An adjective follows its noun: *gato roho*. The chapter says so, and the decision on phrases
relies on it.

## Comparison {#comparison}
status: none
ask: How are *more*, *most*, *less* and *as ... as* said? | Nothing is written.
ia: 34-37; 50
stage: anytime
set: the sentence
after: adjective-forms | what is compared

*More*, *most*, *less*, *as ... as*: nothing is written. The roadmap places comparison with
derivation, after the lexicon.

## Adjectives used as nouns {#adjective-as-noun}
status: none
ask: May an adjective stand alone as a noun (*the good*, *the small one*), and does it then take an article and a plural? | Nothing is written.
ia: 21; 38-41
stage: anytime
set: the sentence
after: definite-article | *the good*; adjective-forms | the form it keeps

Nothing is written.

# Adverbs
part: Parts of speech

## Adverbs made from adjectives {#adverb-formation}
status: none
ask: How is an adverb made from an adjective (the *-mente* kind)? | Nothing is picked.
ia: 43; 45-49; 51; 143
stage: anytime
set: the sentence
after: adjective-forms | what an adverb is built on; derivation | it is a derived word

No way of forming them is picked, and no decision is queued. Only the principle is set: the
formation is taken from the daughters (see [nothing is invented](#attested)). The roadmap places
it with derivation, after the lexicon.

## Adverbs of place, time and manner {#small-adverbs}
status: open
open: 2.7
ask: Which words for *now, here, there, also, already, still, never, always*? | Today the build picks some like any other word.
ia: 44
stage: sets
set: pointing and asking words

None is picked by you. The word list has these, picked like any other word:

{{roots pos=adv}}

# Pronouns
part: Parts of speech

## Personal pronouns {#personal-pronouns}
status: open
open: 2.4
ask: Which subject pronouns, and are there words for *she* and *it*? | Today six subject forms picked like any other word, with no *she* and no *it*.
ia: 54-56; 58; 61
stage: sets
set: pronouns
after: pronoun-roles | the rows of the table; gender | *he*, *she* and *it*

The table is not decided. The build has a subject form for six persons, picked like any other
word. It has no *she* and no *it*.

{{roots ids=i,you_sg,he,we,you_pl,they}}

## Familiar and polite *you* {#polite-you}
status: none
ask: Is there a polite *you* apart from the familiar one (Spanish *usted*, French *vous*)? | Nothing is written. The word list has one *you* for one person and one for several.
ia: 57
stage: sets
set: pronouns
after: personal-pronouns | it is a row of the same table

Nothing is written.

## Subject, object and indirect forms {#pronoun-roles}
status: open
open: 2.1; 2.4
ask: Does a pronoun keep separate subject, object and indirect forms (Spanish *yo, me, mí*)? | Today the word list has subject forms only.
ia: 62; 63; 72
stage: shapes
set: pronouns

Nouns have no case. Pronouns are the open half of that question: every daughter keeps separate
subject, object and indirect forms (Spanish *yo*, *me*, *mí*). The word list has no object form.

## Leaving out the subject {#pro-drop}
status: draft
ask: May the subject pronoun be left out? | Today the chapter says yes, and the sample sentences print it.
ia: 59; 98
stage: anytime
set: the sentence
after: verb-endings | the ending must show the person

The chapter says the subject pronoun may be left out, since the verb's ending shows the person
(see [six persons](#six-persons)). The sample sentences still print it.

## Reflexive pronouns {#reflexive}
status: none
ask: Is there a reflexive pronoun (*se*)? | Nothing is written.
ia: 66-68
stage: sets
set: pronouns
after: pronoun-roles | it is an object form

Nothing is written. It would be settled with the pronoun table (2.4).

## An unnamed subject {#impersonal}
status: none
ask: How is an unnamed subject said (*one says*, French *on dit*, Spanish *se dice*)? | Nothing is written.
ia: 60; 68; 114
stage: anytime
set: the sentence
after: reflexive | one way the daughters say it

Nothing is written. The daughters use a pronoun of its own, the reflexive, or the passive.

## Where an object pronoun stands {#pronoun-position}
status: none
ask: Does an object pronoun stand before the verb or after it (Spanish *lo veo*, *verlo*), and in what order do two of them go? | Nothing is written. It waits on the object forms.
ia: 69-71; 73
stage: anytime
set: the sentence
after: pronoun-roles | there must be an object form to place

Nothing is written. There is no object form yet to place (see
[subject, object and indirect forms](#pronoun-roles)).

## Possessives {#possessives}
status: open
open: 2.5
ask: Which words for *my, your, his, her, our, their*, and do they agree like adjectives? | Today none.
ia: 64; 65
stage: sets
set: pronouns
after: personal-pronouns | one for each person; gender | whether they agree

None is picked, and the word list has none.

## Demonstratives {#demonstratives}
status: open
open: 2.6
ask: Which words for *this* and *that*? | Today two, picked like any other word.
ia: 78; 79
stage: sets
set: pointing and asking words
after: gender | a form for each gender

Not decided. The word list has two, picked like any other word:

{{roots ids=this,that}}

## The relative pronoun {#relative}
status: open
open: 2.6
ask: Is the relative one word that never changes (*que*)? | Today the chapter's draft says so.
ia: 74-77
stage: sets
set: pointing and asking words

Not decided. The chapter's draft is one word that never changes, *que*.

## Question words {#question-words}
status: open
open: 2.7
ask: Which words for *who, what, where, when, how, why*? | Today five picked like any other word, and no *why*.
ia: 116
stage: sets
set: pointing and asking words

Not decided. The word list has these, and no *why*:

{{roots ids=who,what,where,when,how}}

## Words of quantity {#quantity-words}
status: build

*All, many, some, few, other*. No decision is queued for them. The build picks them like any
other word:

{{roots ids=all,many,some,few,other}}

# Verbs
part: Parts of speech

Verbs are step 1 of the roadmap and yours. No decision is queued for them, because you are
picking the forms by hand.

## Six persons {#six-persons}
status: decided
picked: isolating
ia: 80; 98

A verb has a form of its own for each of six persons: I, you (one), he or she, we, you (several),
they. None is dropped to make the language simpler.

## Tenses and moods {#tenses}
status: draft
ask: Which tenses and moods does a verb have: the ten rows of your notes? | Today the build's own table has six.
ia: 80; 100; 103; 107; 108; 111
stage: shapes
set: verbs

Your notes fill these ten rows for a verb. They are also the rows collected from the 36
languages.

{{tenses}}

Each row has six person forms. The imperative has no first person singular. The build's own
table is smaller: a present, a past and a future, each in the indicative and the subjunctive.

## Your picks so far {#verb-picks}
status: open
see: The picks beside the forms they come from | ../eval/verb_picks.html; Every candidate ending | ../eval/verb_ending_candidates.html
ask: Which forms for the verbs your notes have not finished? | The clause counts what is written.
ia: 115
stage: sets
set: verbs
after: tenses | the rows to fill

The forms you have written in `docs/eval/verb_ending_notes.txt`, as they stand. A small note
after a form is yours.

{{verb_picks}}

## Regular verb endings {#verb-endings}
status: open
see: Candidate endings from the 36 languages | ../eval/verb_ending_candidates.html; A build that takes each tense whole from one language | ../eval/pure-ai-build.html; The conjugations compared | ../eval/conjugation_comparison.md
ask: Which endings does a regular verb take in each tense and person? | Today none is picked, and the build attaches endings nobody chose.
ia: 99; 102; 107; 115
stage: sets
set: verbs
after: tenses | the rows to fill

No regular paradigm is picked.

The chapter's draft rule: one stem for a verb, and an ending kept whole as its source has it
(*-amos* is not cut down). Among the candidates for a form, fewer syllables win.

{{verb_build}}

## Infinitive, participles, imperative {#nonfinite}
status: open
ask: Which endings for the infinitive, the participles and the imperative? | Today the build attaches ones nobody chose.
ia: 81; 91; 93-97; 110
stage: sets
set: verbs
after: tenses | which participles there are

Not picked. The build attaches these, which nobody chose:

{{verb_nonfinite}}

## Uses of the infinitive {#infinitive-uses}
status: none
ask: Which small word, if any, stands before an infinitive (*easy to open*, *in order to see*), and may an infinitive be used as a noun? | Nothing is written.
ia: 83-89; 92
stage: anytime
set: the sentence
after: nonfinite | the infinitive itself; prepositions | the small word before it

Nothing is written.

## To be {#to-be}
status: open
ask: Which forms does *to be* have? | Today the code's placeholder present.
ia: 101; 104
stage: sets
set: verbs
after: tenses | the rows to fill

Not picked. *To be* is the third commonest word of the Latin Bible. Your notes have *stare* in
full and *havere* begun, and nothing yet for *esse* (see [your picks so far](#verb-picks)).

The code holds a placeholder present. The sample sentences use it. It is not a decision:

{{copula}}

## Compound tenses {#compound-tenses}
status: none
ask: Is there a past made of *have* and a participle (Spanish *he comido*)? | Nothing is written.; Is there a progressive made of *stare* and a participle (Spanish *está comiendo*)? | Nothing is written.
ia: 94; 96; 105; 106; 108; 109
stage: anytime
set: the sentence
after: nonfinite | the participle; verb-picks | *have* and *stare*

*Have* and a participle (Spanish *he comido*, French *j'ai mangé*): nothing is written.

## The passive {#passive}
status: draft
ask: Is the passive *to be* and a participle, with no endings of its own? | Today the chapter's draft says so.
ia: 112-114
stage: anytime
set: the sentence
after: nonfinite | the participle; to-be | the verb it is built with

The chapter's draft: *to be* and the passive participle, not a set of endings of its own.

# Numerals
part: Parts of speech

## One to ten {#cardinals}
status: open
open: 4.1
see: The numerals of the 36 languages | ../eval/building_block_candidates.md
ask: Which words for nought to ten? | Today one to five are picked like any other word.
ia: 118; 121
stage: sets
set: numerals
after: gender | *one* and *two* have two forms in many daughters

Not decided. The word list has one to five, picked like any other word:

{{roots pos=num}}

The chapter's draft: decimal, with a one-syllable word for each of nought to ten.

## Tens, hundreds and the numbers between {#higher-numbers}
status: open
open: 4.1
ask: Which words for the tens, hundred and thousand, and is *eleven* one word or *ten and one*? | Nothing is picked.
ia: 118-120; 122
stage: sets
set: numerals
after: cardinals | they are built from them

Nothing is picked: neither the words for the tens, hundred and thousand, nor whether *eleven* is
one fused word or *ten and one*.

## Ordinals {#ordinals}
status: open
open: 4.1
ask: Is an ordinal a word of its own or built from its cardinal? | Nothing is picked.
ia: 125; 130
stage: sets
set: numerals
after: cardinals | whether they are built from them; adjective-forms | an ordinal agrees like an adjective

Nothing is picked: neither the words, nor whether an ordinal is built from its cardinal.

## Fractions, multiples and groups {#fractions}
status: none
ask: How are fractions (*a half*, *three quarters*), multiples (*double*) and groups (*a dozen*) said? | Nothing is written.
ia: 126; 127; 129
stage: sets
set: numerals
after: ordinals | the daughters build fractions from them

Nothing is written.

## Decimals, dates and the time of day {#number-writing}
status: none
ask: How are decimals, sums, dates and the time of day written and said? | Nothing is written.
ia: 123; 124; 131-133
stage: anytime
set: the sentence
after: cardinals | the numbers that are read out

Nothing is written.

# Small words
part: Parts of speech

## Prepositions {#prepositions}
status: open
open: 2.3
ask: Which words for *in, to, of, from, with, on, for, by, without*? | Today three are picked like any other word.
ia: 134; 165-167
stage: sets
set: small words

Not decided. Prepositions matter more here than in Latin, since they carry the roles that case
does not (see [no case](#case)). The word list has three, picked like any other word:

{{roots pos=adp}}

## Conjunctions {#conjunctions}
status: open
open: 2.3
ask: Which words for *and, or, but, if, because*? | Today three are picked like any other word.
ia: 134; 165; 166
stage: sets
set: small words

Not decided. The word list has three, picked like any other word:

{{roots pos=conj}}

## Yes, no and not {#yes-no}
status: open
open: 2.3
ask: Which words for *yes*, *no* and *not*? | Today only *not*.
stage: sets
set: small words

Not decided. The word list has *not*, and neither *yes* nor *no*:

{{roots ids=not}}

# Syntax
part: Syntax

The Interlingua grammar has no chapter of its own on syntax. This one gathers what Vulgultra's
chapter says about the sentence. All of it is draft: the roadmap places syntax after the lexicon.

## Word order {#word-order}
status: draft
ask: Is the order subject, verb, object, and in a noun phrase article, noun, adjective? | Today the chapter's draft.
ia: 33; 52
stage: anytime
set: the sentence

Subject, verb, object. Order and prepositions show who does what, since no ending does (see
[no case](#case)). In a noun phrase the order is article, noun, adjective.

A suggestion of mine under decision 6.1 is to take the model for word order from the five modern
Bibles, verse by verse. It is not decided.

## Negation {#negation}
status: draft
ask: Is a sentence negated by one short word before the verb? | Today the chapter's draft.
ia: 53
stage: anytime
set: the sentence
after: yes-no | the word *not*

The chapter's draft: one short word before the verb. Which word is not decided (see
[yes, no and not](#yes-no)).

## Questions {#questions}
status: none
ask: How is a question formed: by word order, by a word of its own, or by the voice alone? | Nothing is written.
ia: 116
stage: anytime
set: the sentence
after: question-words | the words that open one

Nothing is written: neither the word order of a question nor a question word of its own. The
roadmap lists questions under syntax.

## A clause inside a sentence {#subordinate-clauses}
status: draft
ask: Does one word, *que*, introduce every clause inside a sentence? | Today the chapter's draft.
ia: 90; 117
stage: anytime
set: the sentence
after: relative | the same word may serve; conjunctions | the words that join clauses

The chapter's draft: a clause inside another is introduced by one word, *que*, for *that* and for
the relative *who, which* alike (see [the relative pronoun](#relative)).

# Word formation
part: Word formation

## Phrases are built from picked words {#phrase-terms}
status: decided
picked: a phrase agrees
ia: 28; 159

A meaning that most daughters say as a phrase is not picked whole. It is built from the words
already picked: *solar panel* is the picked *panel* and the picked *solar*, noun first.

## Derived words and compounds {#derivation}
status: open
open: 6.8
ask: Must a derived word share its parent's root (*solar* and *sun*)? | My suggestion in the log: yes, when most daughters that have the word build it from the same parts.
ia: 8; 27; 42; 82; 128; 135-142; 144-158; 160-164
stage: lexicon
set: the lexicon

Must *solar* share the root picked for *sun*? Not decided. Today each meaning keeps its own
shortest form, so a derived word need not look like its parent. No prefix or suffix is part of
the grammar.

## Loans and learned coinages {#loans}
status: open
open: 6.7
ask: Does a loan from outside Romance (*computer*) or a learned coinage (*televisione*) count as a daughter's form? | My suggestion in the log: coinages count, and a loan only where no daughter has a word of its own.
ia: 9
stage: lexicon
set: the lexicon

Whether a word a daughter borrowed from outside Romance counts as one of its forms is not
decided.

# Appendices
part: Appendices

Other pages: the open and settled decisions as a flow ([decision flow](../decision_flow.html)),
the decisions log ([decisions.md](../decisions.md)), the order of the decisions as a form to fill
in ([decision_order.html](../decision_order.html)), the roadmap ([TODO.md](../../TODO.md)), the chapter
this page draws on ([grammar.tex](grammar.tex)).

## Sample sentences {#sample-sentences}
status: build
see: The scorecard these come from | ../eval/romance_scorecard.md; The three two-language mixtures | ../eval/two_lect_samples.html

Ten sentences as the 36-language build says them today. Under each word is the language it comes
from. Three cautions: the article and *to be* are the code's placeholders, the verb endings are
ones nobody picked, and a sound without a letter is in brackets.

{{sentences}}

## Word list {#word-list}
status: build
stage: lexicon
set: the lexicon
after: meanings | which rows there are; loans | which forms compete; derivation | whether a word is picked alone or with its family; sex-pairs | whether *she-cat* is a row; plural | it is counted in every noun's length; adjective-forms | they are counted in every adjective's length; verb-endings | they are counted in every verb's length; adjective-position | a phrase is built noun first; definite-article | it takes its form first; indefinite-article | it takes its form first; prepositions | it takes its form first; conjunctions | it takes its form first; yes-no | it takes its form first; personal-pronouns | it takes its form first; possessives | it takes its form first; demonstratives | it takes its form first; relative | it takes its form first; question-words | it takes its form first; small-adverbs | it takes its form first; to-be | it takes its form first; cardinals | it takes its form first

Every meaning of the current build with its word.

{{wordlist}}

## Everything waiting on you {#waiting}
status: open

Every question this page leaves to you, one line each, in the page's order. The number is only a
handle for answering and changes when a question is settled. A question from a red clause is in
the decisions log; one from a draft clause is a rule you have not confirmed; one from a grey
clause is about something nothing is written on.

{{waiting}}

## The order of the decisions {#order}
status: draft

What has to be settled before what. This order is my reading of how the method works, not a
decision of yours. Two things make one clause wait on another:

- **Shape.** One fixes how many forms the other has, or what is counted in its length. The
  number of genders is the number of columns in the article's table. The plural is counted in
  the length of every noun, so no noun can be picked before it.
- **Claim.** Two words may not sound alike, and a word that is picked keeps its form. So
  whichever is picked first takes the form, and the commonest words go first: the small words
  before the lexicon. A picked word also crowds the forms
  [one property of one sound away](#near-misses): once *sol* is taken, *sor* is a worse choice
  than it was.

The shortest forms are the scarcest, and several meanings want each of them:

{{claims}}

A clause in a dashed box waits on others but holds nothing up. In each stage the clauses are
grouped by the set they are settled with; a set that is *closed on itself* needs nothing but the
rules, so it can be worked on alone. The number after *holds up* counts every clause further
down that waits on that one.

{{order}}

## Open decisions {#open-decisions}
status: open

The numbered decisions of the log, in the roadmap's order, with the clauses each one holds up.

{{open_decisions}}

## Decided so far {#decided}
status: decided

Every decision in the log, with the clauses that state it.

{{picked_list}}

## The Interlingua grammar, clause by clause {#interlingua}
status: build

The grammar this page is modelled on has 167 numbered clauses, spread over 76 pages of
[its site](https://www.interlingua.com/grammatica/grammatica/). Each is listed here in that
site's order, with a line on what it covers and the clause of this page that answers it. The
line is a summary of ours, not its text; a section's title is a link to the page it is on.

A clause here answers the same question. It rarely gives the same answer: Interlingua has no
gender, no agreement and no person endings, and Vulgultra takes all three from its sources.

{{interlingua}}
