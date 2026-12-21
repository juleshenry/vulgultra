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
    see:    label | link, separated by ";" (links are relative to docs/grammar/)
  The decisions cited are quoted from docs/decisions.md as it stands, so they are never
  retyped here. A line "{{name}}" is a table the script fills from the code or the build.

# Introduction
part: Introduction

This page is the whole grammar. Its chapters are those of the Interlingua grammar (spelling and
pronunciation, the parts of speech, word formation, appendices), with one added on syntax. Where
that grammar has a clause and Vulgultra has no rule, the clause is here anyway and says so.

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

Every form comes from a Romance daughter language. Latin supplies the list of meanings and no
forms. The build reads 36 languages today:

{{lects}}

Which language each current word comes from is in the [word list](#word-list).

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
picked: tier order; sound-pair variety

Many meanings have several forms of the same shortest length. Two tie-breakers are decided, in
this order: a form that would sound the same as a word already chosen loses, then the form with
fewer sounds wins. What ranks after them is open.

The 36-language build does not apply them yet. Its choice among equal forms is still the random
one that decision 0.2 describes, so it has words that sound alike.

{{homophones}}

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

Vulgultra uses the sounds that more than half of its source languages use.

{{norm_sounds}}

When sounds are counted, a diphthong counts as one (see [glides and diphthongs](#glides)).

## Sounds outside the inventory {#smoothing}
status: draft
see: The smoothing table, rule by rule | ../eval/smoothing.md; How the norm was measured | ../eval/sound_norms.md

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

A sound that has a letter has one letter, and a letter has one sound. The exceptions are *i* and
*u*, which also spell the glides (see [glides and diphthongs](#glides)). No letter is silent.

{{letters}}

To note: *x* is the sound of English *sh*, *c* is the sound of English *ch*, *k* is always /k/
and *g* is always /ɡ/.

This table is the code's (`IPA_TO_ORTHO`). You have not confirmed it letter by letter.

## Glides and diphthongs {#glides}
status: decided
picked: spelling of glides; diphthongs and triphthongs

A glide is written with the letter of its vowel: /w/ is *u* and /j/ is *i*, as the daughters
write their diphthongs. So *agua*, *eu*, *noi*, *xien*, and never *agwa*.

## Hiatus is kept {#hiatus}
status: decided
picked: hiatus is kept

Two vowels side by side that the source says as two syllables stay two syllables. Spanish *fría*
has two, and *veo* is not *veyo*. A hiatus is not made into a diphthong to save a syllable.

## Writing a hiatus, and the letter y {#hiatus-spelling}
status: draft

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

A double consonant is allowed and is written twice. Its halves belong to two syllables
(*ak-kua*), and it adds no syllable.

## Capital letters {#capitals}
status: draft

A proper name keeps its capital letter (the sentence printer does this). A sentence on this page
begins with a capital. Nothing else is written about capitals.

## Punctuation {#punctuation}
status: none

Nothing is written. The sample sentences use a full stop and nothing else.

# Syllables and stress
part: Spelling and pronunciation

## The syllable {#syllable}
status: draft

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

The chapter's rule: stress falls on the syllable before the last and is not marked. A word whose
source stresses another syllable keeps that stress, and an accent on the stressed vowel shows it.

None of this is in the code. Transcription drops the source's stress, so no word carries a stress
mark today. The mark is not chosen either: the acute is already in use for hiatus (see
[writing a hiatus](#hiatus-spelling)). Most current words are one syllable, where the question
does not arise.

# Articles
part: Parts of speech

## The definite article {#definite-article}
status: open
open: 2.2
see: The articles of the 36 languages | ../eval/building_block_candidates.md

No article is picked, and whether Vulgultra has one is itself the question.

The code holds a placeholder. The sample sentences use it. It is not a decision:

{{articles}}

## The indefinite article {#indefinite-article}
status: open
open: 2.2

None is picked and the code has none. The word list has the numeral:

{{roots ids=one}}

## Article and preposition together {#article-contraction}
status: none

Whether an article fuses with a preposition before it (Portuguese *do*, Italian *del*, French
*au*) is not written anywhere. It waits on the article (2.2) and the prepositions (2.3).

# Nouns
part: Parts of speech

## A noun is its root {#noun-root}
status: decided
said: 19 December 2026 | "a muhera? seriously, not 'a mulher/mujer'"

The singular of a noun is the root itself, as its source has it. A root is a word, not a stem.
It is not given a vowel it does not have, and its own final vowel is never rewritten. In the
Spanish and Portuguese mixture: *sol*, *gato*, *omem*, *muher*, and never *omemo* or *muhera*.

## Gender {#gender}
status: open
open: 3.2

Every noun has a gender, and its adjectives and article agree with it. The tables have two today,
masculine and feminine.

How the build knows a noun's gender, as a draft: a short list fixes it for some meanings (*woman*,
*water*, *night* are feminine; *man*, *sun*, *fire* masculine). Any other noun is feminine if its
root ends in *a* after another syllable, and masculine if not.

So the build does not read a noun's gender from its sources. *Kua*, "tail", is feminine in
Piedmontese, where it comes from (*la coa*), and comes out masculine here.

## The plural {#plural}
status: open
open: 3.1
see: How each of the 36 languages forms its plural | ../eval/plural_formation.md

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

A noun or adjective has a gender and a number and nothing else. It is the same word as subject
and as object, and no ending is added for its role. Prepositions and word order carry the roles.

## Possession {#possession}
status: open
open: 2.3

There is no genitive. The owner follows a preposition (*of*), as in the daughters. Which word
that is has not been picked.

## Proper names {#proper-names}
status: open
open: 5.1; 5.2

Nothing is harvested yet. Two questions are open: where a name's form comes from, and whether a
name takes a plural or a gender.

# Adjectives
part: Parts of speech

## Forms {#adjective-forms}
status: build
said: 19 December 2026 | "you declensed grand-e ? it's grande in both languages!"

The masculine singular is the root itself. An adjective changes for gender only where its
sources do:

- a root in *o* or *u* takes *a* for the feminine (*frío*, *fría*);
- a root in *e* has one form for both (*grande*);
- a root that ends in a consonant adds a feminine vowel only where every language that has the
  word does (Romansh *grond*, *gronda*). Elsewhere it has one form (*bom*, *azul*).

The plural is formed as for nouns (see [the plural](#plural)). In the current build:

{{adj_table}}

## Agreement {#agreement}
status: draft

An adjective agrees with its noun in gender and number, also after *to be*: *a agua es fría* in
the Spanish and Portuguese mixture. It is in the chapter and in the sentence printer. You have
not been asked about it.

## Position {#adjective-position}
status: draft
picked: a phrase agrees

An adjective follows its noun: *gato roho*. The chapter says so, and the decision on phrases
relies on it.

## Comparison {#comparison}
status: none

*More*, *most*, *less*, *as ... as*: nothing is written. The roadmap places comparison with
derivation, after the lexicon.

# Adverbs
part: Parts of speech

## Adverbs made from adjectives {#adverb-formation}
status: none

No way of forming them is picked, and no decision is queued. Only the principle is set: the
formation is taken from the daughters (see [nothing is invented](#attested)). The roadmap places
it with derivation, after the lexicon.

## Adverbs of place, time and manner {#small-adverbs}
status: open
open: 2.7

None is picked by you. The word list has these, picked like any other word:

{{roots pos=adv}}

# Pronouns
part: Parts of speech

## Personal pronouns {#personal-pronouns}
status: open
open: 2.4

The table is not decided. The build has a subject form for six persons, picked like any other
word. It has no *she* and no *it*.

{{roots ids=i,you_sg,he,we,you_pl,they}}

## Subject, object and indirect forms {#pronoun-roles}
status: open
open: 2.1; 2.4

Nouns have no case. Pronouns are the open half of that question: every daughter keeps separate
subject, object and indirect forms (Spanish *yo*, *me*, *mí*). The word list has no object form.

## Leaving out the subject {#pro-drop}
status: draft

The chapter says the subject pronoun may be left out, since the verb's ending shows the person
(see [six persons](#six-persons)). The sample sentences still print it.

## Reflexive pronouns {#reflexive}
status: none

Nothing is written. It would be settled with the pronoun table (2.4).

## Possessives {#possessives}
status: open
open: 2.5

None is picked, and the word list has none.

## Demonstratives {#demonstratives}
status: open
open: 2.6

Not decided. The word list has two, picked like any other word:

{{roots ids=this,that}}

## The relative pronoun {#relative}
status: open
open: 2.6

Not decided. The chapter's draft is one word that never changes, *ke*.

## Question words {#question-words}
status: open
open: 2.7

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

A verb has a form of its own for each of six persons: I, you (one), he or she, we, you (several),
they. None is dropped to make the language simpler.

## Tenses and moods {#tenses}
status: draft

Your notes fill these ten rows for a verb. They are also the rows collected from the 36
languages.

{{tenses}}

Each row has six person forms. The imperative has no first person singular. The build's own
table is smaller: a present, a past and a future, each in the indicative and the subjunctive.

## Your picks so far {#verb-picks}
status: open
see: The picks beside the forms they come from | ../eval/verb_picks.html; Every candidate ending | ../eval/verb_ending_candidates.html

The forms you have written in `docs/eval/verb_ending_notes.txt`, as they stand. A small note
after a form is yours.

{{verb_picks}}

## Regular verb endings {#verb-endings}
status: open
see: Candidate endings from the 36 languages | ../eval/verb_ending_candidates.html; A build that takes each tense whole from one language | ../eval/pure-ai-build.html; The conjugations compared | ../eval/conjugation_comparison.md

No regular paradigm is picked.

The chapter's draft rule: one stem for a verb, and an ending kept whole as its source has it
(*-amos* is not cut down). Among the candidates for a form, fewer syllables win.

{{verb_build}}

## Infinitive, participles, imperative {#nonfinite}
status: open

Not picked. The build attaches these, which nobody chose:

{{verb_nonfinite}}

## To be {#to-be}
status: open

Not picked. *To be* is the third commonest word of the Latin Bible. Your notes have *stare* in
full and *havere* begun, and nothing yet for *esse* (see [your picks so far](#verb-picks)).

The code holds a placeholder present. The sample sentences use it. It is not a decision:

{{copula}}

## Compound tenses {#compound-tenses}
status: none

*Have* and a participle (Spanish *he comido*, French *j'ai mangé*): nothing is written.

## The passive {#passive}
status: draft

The chapter's draft: *to be* and the passive participle, not a set of endings of its own.

# Numerals
part: Parts of speech

## One to ten {#cardinals}
status: open
open: 4.1
see: The numerals of the 36 languages | ../eval/building_block_candidates.md

Not decided. The word list has one to five, picked like any other word:

{{roots pos=num}}

The chapter's draft: decimal, with a one-syllable word for each of nought to ten.

## Tens, hundreds and the numbers between {#higher-numbers}
status: open
open: 4.1

Nothing is picked: neither the words for the tens, hundred and thousand, nor whether *eleven* is
one fused word or *ten and one*.

## Ordinals {#ordinals}
status: open
open: 4.1

Nothing is picked: neither the words, nor whether an ordinal is built from its cardinal.

# Small words
part: Parts of speech

## Prepositions {#prepositions}
status: open
open: 2.3

Not decided. Prepositions matter more here than in Latin, since they carry the roles that case
does not (see [no case](#case)). The word list has three, picked like any other word:

{{roots pos=adp}}

## Conjunctions {#conjunctions}
status: open
open: 2.3

Not decided. The word list has three, picked like any other word:

{{roots pos=conj}}

## Yes, no and not {#yes-no}
status: open
open: 2.3

Not decided. The word list has *not*, and neither *yes* nor *no*:

{{roots ids=not}}

# Syntax
part: Syntax

The Interlingua grammar has no chapter of its own on syntax. This one gathers what Vulgultra's
chapter says about the sentence. All of it is draft: the roadmap places syntax after the lexicon.

## Word order {#word-order}
status: draft

Subject, verb, object. Order and prepositions show who does what, since no ending does (see
[no case](#case)). In a noun phrase the order is article, noun, adjective.

A suggestion of mine under decision 6.1 is to take the model for word order from the five modern
Bibles, verse by verse. It is not decided.

## Negation {#negation}
status: draft

The chapter's draft: one short word before the verb. Which word is not decided (see
[yes, no and not](#yes-no)).

## Questions {#questions}
status: none

Nothing is written: neither the word order of a question nor a question word of its own. The
roadmap lists questions under syntax.

## A clause inside a sentence {#subordinate-clauses}
status: draft

The chapter's draft: a clause inside another is introduced by one word, *ke*, for *that* and for
the relative *who, which* alike (see [the relative pronoun](#relative)).

# Word formation
part: Word formation

## Phrases are built from picked words {#phrase-terms}
status: decided
picked: a phrase agrees

A meaning that most daughters say as a phrase is not picked whole. It is built from the words
already picked: *solar panel* is the picked *panel* and the picked *solar*, noun first.

## Derived words and compounds {#derivation}
status: open
open: 6.8

Must *solar* share the root picked for *sun*? Not decided. Today each meaning keeps its own
shortest form, so a derived word need not look like its parent. No prefix or suffix is part of
the grammar.

## Loans and learned coinages {#loans}
status: open
open: 6.7

Whether a word a daughter borrowed from outside Romance counts as one of its forms is not
decided.

# Appendices
part: Appendices

Other pages: the open and settled decisions as a flow ([decision flow](../decision_flow.html)),
the decisions log ([decisions.md](../decisions.md)), the roadmap ([TODO.md](../../TODO.md)), the
chapter this page draws on ([grammar.tex](grammar.tex)).

## Sample sentences {#sample-sentences}
status: build
see: The scorecard these come from | ../eval/romance_scorecard.md; The three two-language mixtures | ../eval/two_lect_samples.html

Ten sentences as the 36-language build says them today. Under each word is the language it comes
from. Three cautions: the article and *to be* are the code's placeholders, the verb endings are
ones nobody picked, and a sound without a letter is in brackets.

{{sentences}}

## Word list {#word-list}
status: build

Every meaning of the current build with its word.

{{wordlist}}

## Open decisions {#open-decisions}
status: open

Every decision waiting on you, in the roadmap's order, with the clauses it holds up.

{{open_decisions}}

## Decided so far {#decided}
status: decided

Every decision in the log, with the clauses that state it.

{{picked_list}}
