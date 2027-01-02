#!/usr/bin/env python3
"""Build docs/decision_flow.html: every design decision as one flow.

The page follows the roadmap's order (TODO.md) and shows, for each topic, what
is decided, what is still open, what it waits on and where the evidence is.

The data below is kept by hand from docs/decisions.md and TODO.md. When a
decision is made there, change its node here and rebuild:

    .venv/bin/python3 scripts/build_decision_flow.py

In the text, *word* is italic and `word` is code. A date is "YYYY-MM-DD".
"""
import argparse
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
AS_OF = "2027-01-02"

BLOCKS = "eval/building_block_candidates.md"

# key: (label, glyph)
STATUS = {
    "decided": ("Decided", "✓"),
    "partly": ("Partly decided", "◐"),
    "open": ("Open, waiting on you", "○"),
    "none": ("Not queued yet", "–"),
}

RULES = [
    "Daughters only, attested only. A thin lect is never padded from a sister.",
    "Grammar comes from the sources, never from the spec's placeholders (19 December 2026).",
    '"Isolating" means dense words, not dropped inflection (19 December 2026).',
    "Nothing grammatical is selected automatically: harvest, pages, shortlist, then your pick.",
]

STAGES = [
    {
        "id": "step-0",
        "label": "Step 0",
        "title": "Sounds, spelling, and the rule for ties",
        "note": "Nothing picked later can be written down, or stay picked, until 0.1 and 0.2 are settled.",
        "anchor": "step-0-spelling-and-choosing-among-equally-short-forms",
        "nodes": [
            {
                "id": "sounds",
                "title": "Sound inventory",
                "ref": "bears on 0.1, 0.2",
                "status": "decided",
                "line": "The 26 sounds most daughters share, plus the tapped and throat r and the nasal vowels; the rest smoothed as you picked.",
                "decided": [
                    ("2026-12-19", "The sounds that more than half the daughters use. Any other sound is "
                     "smoothed onto one of those, and each sound should be about as frequent as in the "
                     'average daughter. In your words: "superhumanly simple", "perfectly average".'),
                    (None, "Measured: 26 sounds against a median daughter's 27. The 23 that already have "
                     "letters, plus ɛ, ɔ and d͡ʒ."),
                    ("2026-12-19", "Diphthongs and triphthongs count as one sound, and hiatus is kept "
                     "(*fría* is two syllables)."),
                    ("2027-01-01", "The smoothing table, row by row, in `tables/lexicon_rules.html`: three r sounds "
                     "(tapped, rolled, throat), every nasal vowel kept, /ʒ/ to /d͡ʒ/ (\"j as in judge\"), d͡z to z, "
                     "ɒ to a, h dropped, /ʎ/ to l + y; the rest as the draft."),
                ],
                "open": [],
                "evidence": [("Sound norms", "eval/sound_norms.md"), ("Smoothing rules", "eval/smoothing.md")],
            },
            {
                "id": "spelling",
                "title": "Spelling",
                "ref": "0.1",
                "status": "partly",
                "line": "sh, ch, j; c before a, o, u and qu before e, i; ñ, ly; plain e and o; accents for stress.",
                "decided": [
                    ("2026-12-20", "A glide is written with its vowel's letter: /w/ is *u* and /j/ is *i* "
                     "(*agua*, *eu*, *noi*). The finer rules (*oyes*, *fría*, *múitu*) are a draft, not your pick."),
                    ("2026-12-19", "A tilde as in Portuguese, and only where Portuguese writes one (*cão*, "
                     "*mãe*). Elsewhere *n* or *m* is the consonant as said (*grande*, *bom*)."),
                    ("2027-01-01", "Stress: a word ending in a vowel, *-s* or *-n* is stressed on the last "
                     "syllable but one, any other on the last; an accent marks stress only where it departs."),
                    ("2027-01-01", "The letters (`phonology.written`): *sh*, *ch*, *j* (judge); no *k*: *c* before "
                     "a, o, u, *qu* before e, i, and *qu* before a, o says kw (*quate*); *ñ* (*beña*), *ly*; open e "
                     "and o plain; every r is *r*; a nasal vowel takes a tilde (*vẽ*), replacing the rule above."),
                ],
                "open": [],
                "waits": [("sounds", "which sounds need a letter")],
                "evidence": [("Sounds with no letter", "eval/orthography_gaps.md")],
            },
            {
                "id": "ties",
                "title": "Choosing among equally short forms",
                "short": "Rule for ties",
                "sub": "the rule the anneal (S.A.) follows",
                "ref": "0.2",
                "status": "partly",
                "line": "Every word of the Bible's list: fewest syllables first, homophones at most 1.2%, the form the most daughters recognise, ties to the form that sounds least like another word. 4,347 roots.",
                "decided": [
                    ("2027-01-02", "A Bible row a small word you picked already stands for gets no root of its own "
                     "(*ubi* is your \"where\", *non* your \"no\"): 53 rows."),
                    ("2027-01-02", "Between two families as large, the Latin word's own goes first: *facio* keeps "
                     "*hacer, fazer* over *adivinar, adivinhar*."),
                    ("2027-01-01", "A word fewer than 10 daughters share gets a root by the same rule; its form must "
                     "be recognised by half the daughters that have it, 2 at least and 5 at most. You: \"go go go\"."),
                    ("2026-12-21", "Roots come from the words 10 or more daughters share, in a form 5 or more recognise."),
                    ("2026-12-21", "Homophones: at most 1.2% of the words, near the standard languages' own rate (1.1%)."),
                    ("2026-12-21", "The order: fewest syllables, then fewest homophones. The commonest words choose first."),
                    ("2026-12-21", "Ties go to the form that sounds least like another word, by the properties its sounds share (Jakobson and Halle): fewer near misses, such as sor and sol."),
                    ("2026-12-20", "Sounds are never counted; syllables are."),
                    ("2026-12-19", "Sound-pair variety is a tie-breaker for density."),
                ],
                "open": [
                    "Which breaks a tie first, recognisability (the present draft) or sound-pair variety, and where sound shares go.",
                    "Which sounds count as close (a draft table), and how much recognition to give up to avoid a near miss (the present draft: 5 daughters).",
                    "Whether a root you approve is pinned, so that adding words cannot change it.",
                ],
                "waits": [("sounds", "the smoothed inventory")],
                "evidence": [("The Bible's words and their roots", "eval/shared_words.html"),
                             ("v1 and the two-lect experiments", "eval/pairs.html"),
                             ("Root selection", "eval/root_selection.md")],
            },
        ],
    },
    {
        "id": "step-1",
        "label": "Step 1",
        "title": "Verbs",
        "note": "Picked by hand, outside the roadmap.",
        "anchor": "step-1-verbs",
        "nodes": [
            {
                "id": "verb-endings",
                "title": "Verb endings and conjugation",
                "short": "Verb endings",
                "ref": "step 1",
                "status": "open",
                "line": "The four regular classes (a, e, i, re). No picks are recorded yet.",
                "decided": [
                    ("2026-12-19", "Verbs keep all six person forms, and their endings are taken from the daughters."),
                ],
                "open": [
                    "The endings for each class, person and tense: ten tenses and moods in the picker. "
                    "All four classes have tentative ones in all ten.",
                    "What later steps need from here: the final tense and person names, whether the "
                    "subject pronoun can be dropped, whether participles decline like adjectives, and "
                    "what a verb's lexicon entry is.",
                ],
                "evidence": [
                    ("Shortlist", "eval/verb_ending_candidates.html"),
                    ("Pages per lect", "conjugations/README.md"),
                    ("Rule-built counterpart", "eval/pure-ai-build.html"),
                ],
            },
            {
                "id": "irregulars",
                "title": "Irregular verbs",
                "ref": "step 1",
                "status": "partly",
                "line": "*stare* is picked in full. *avere*, *esse* and *tenere* are mostly tentative. No silent *h*.",
                "decided": [
                    ("2026-10-17", "*stare*: every tense and mood picked (59 forms: 53 found in the harvest, 6 built)."),
                    ("2027-01-01", "The 2nd person plural always ends in *-tz* (*-rdetz* in the subjunctive future), the 1st never in *-mos*. In *stare*: *tubiratz* in the "
                     "pluperfect, *teit* in the preterite, *te-* all through the subjunctive imperfect. Double consonants are allowed, but *stare* has none (*tesi, tarbemo*)."),
                ],
                "open": [
                    "*dare, andare* (after *stare*), *savere* (after *avere*), *venire, ponere* (after *tenere*): tentative tables in the picker.",
                    "*tenere*: *teño* is picked; the rest of its table is tentative.",
                    "*avere*: the present (*o*), its subjunctive (*aya*), the imperative, the future (*avrò*) and the conditional are picked; the rest is tentative.",
                    "*esse*: a tentative table in the picker. *To be* is the Bible's third commonest word.",
                    "The other irregulars, lect by lect, at the end of the shortlist.",
                ],
                "evidence": [
                    ("All forms on one page", "eval/verb_forms.html"),
                    ("Your notes", "eval/verb_ending_notes.txt"),
                    ("Picks as tables", "eval/verb_picks.html"),
                    ("Shortlist", "eval/verb_ending_candidates.html"),
                ],
            },
        ],
    },
    {
        "id": "step-2",
        "label": "Step 2",
        "title": "Small words",
        "note": "One paradigm at a time, from the shortest attested forms across the 36 lects. Case and "
                "articles come first: they decide how many forms the rest need.",
        "anchor": "step-2-small-words",
        "nodes": [
            {
                "id": "case",
                "title": "Case",
                "ref": "2.1",
                "status": "decided",
                "line": "None. A noun is the same word as subject and as object.",
                "decided": [
                    ("2026-12-20", "No case is restored. A noun or adjective has a gender and a number and "
                     'nothing else, and prepositions carry the roles. In your words: "i dont want to restore cases bro".'),
                ],
                "open": ["Not decided by this: the role forms of the pronouns (2.4)."],
            },
            {
                "id": "articles",
                "title": "Articles",
                "ref": "2.2",
                "status": "partly",
                "line": "Both articles, agreeing in gender and number: *u, a, us, as* and *un, une, uns, unes*.",
                "decided": [
                    ("2027-01-01", "Indefinite *un, une, uns, unes*. Before a vowel the plural article stays *us, as*. A preposition and the "
                     "article join as tightly as they go, in your words \"maximally elided/combined\": *au, à, aus, às* (to the) and "
                     "*nu, na, nus, nas* (in the). *À* carries an accent to stand apart from *a*: an accent on a one-syllable word is fine."),
                ],
                "open": [
                    "The definite *u, a, us, as*, and *l'* before a vowel, are still marked tentative.",
                    "Tentative contractions: *du, da, dus, das* (of the), *pu, pa* (for the), *cu, cua* (with the), *pelu, pela* (by the), *sobru, sobra* (on the).",
                ],
                "today": ["In code as a placeholder: *o, a, os, as*."],
                "evidence": [("Articles, by gender and number", BLOCKS + "#articles-by-gender-and-number"),
                             ("Your picks: articles", "tables/articles.html"),
                             ("Your picks: of the, in the", "tables/contractions.html")],
            },
            {
                "id": "yes-no",
                "title": "Yes / no",
                "sub": "with the other words that never change",
                "ref": "2.3",
                "status": "partly",
                "line": "*si, no, nu*; *e, ou, ma, se, que*; *con, por, per*. Fourteen prepositions are still tentative.",
                "decided": [
                    ("2027-01-01", "Yes *si*, no *no*, not *nu*; *rien, nion, nul, mai*. Conjunctions: *e, ou, ma, se, car, que, dun, com, ni, "
                     "quoique, tan, poi, donc*. Prepositions: *con* (with), *por* (for), *per* (by, through), *enbà* (under, over *sub* "
                     "and *sot*), *prè* (near). An overloaded word is fine: *nu* is also \"in the\", and *que* has five jobs."),
                ],
                "open": [
                    "Tentative prepositions: *de, a, en, sobre, sen, entre, avant, dopo, fin, contra, vers, dre, durant, des*.",
                ],
                "waits": [("ties", "probably the same rule")],
                "evidence": [
                    ("Prepositions", BLOCKS + "#prepositions"),
                    ("Conjunctions", BLOCKS + "#conjunctions"),
                    ("Adverbs and particles", BLOCKS + "#adverbs-and-particles"),
                    ("Your picks: prepositions", "tables/prepositions.html"),
                    ("Your picks: conjunctions", "tables/conjunctions.html"),
                    ("Your picks: yes, no, not", "tables/yes_no.html"),
                ],
            },
            {
                "id": "pronouns",
                "title": "Personal pronouns",
                "ref": "2.4",
                "status": "partly",
                "line": "*noi* is picked. The rest is a tentative table around *el / ela*: *io, tu, el, ela, noi, voi, eles, elas*.",
                "decided": [
                    ("2027-01-01", "*We* is *noi*. After a preposition *he* is *el*: *con el*."),
                ],
                "open": [
                    "Tentative: subjects *io, tu, lei* (polite), *el, ela, voi, eles, elas*; objects *me, te, lo, la, nos, vos, los, las*; "
                    "indirect *li, lis*; after a preposition *mi, ti*; reflexive *se*.",
                    "In that set *it* has no word of its own.",
                ],
                "today": ["In code: six subject pronouns, and no object or possessive forms."],
                "waits": [
                    ("case", "settled for nouns"),
                    ("verb-endings", "person labels, and whether the subject pronoun can be dropped"),
                ],
                "evidence": [("Pronouns, by person and role", BLOCKS + "#personal-pronouns-by-person-and-role"),
                             ("Your picks: pronouns", "tables/pronouns.html")],
            },
            {
                "id": "other-small",
                "title": "Other small words",
                "sub": "possessives, demonstratives, question words",
                "ref": "2.5 to 2.7",
                "status": "decided",
                "line": "*meu, teu, seu, nostre, vostre*; *quest, quel*; *qui, que, on, quand*; *ya, ca, la, anca*.",
                "decided": [
                    ("2027-01-01", "2.5 Possessives: *meu, mia; teu, tua; seu, sua; nostre, nostra; vostre, vostra*, plural in *-s*. *Their* is the *seu* word, not *lor*."),
                    ("2027-01-01", "2.6 *quest* (this) and *quel* (that): two words, not three, alike but for *-st-* and *-l-*. The relative is *que*."),
                    ("2027-01-01", "2.7 Question words: *qui, que, cui, on, quand, comme, porque, quant*. Small adverbs: *ya, ca, la, anca, core, mai, "
                     "sempre, só, mui, bien, quasi, beña, oi, ier, demàn*. Comparison: *mais, meno, tan, que, mior, pior*. Adverbs end in *-ment*."),
                ],
                "waits": [("pronouns", "the person and role table")],
                "evidence": [
                    ("Possessives", BLOCKS + "#possessives"),
                    ("Articles and demonstratives", BLOCKS + "#articles-and-demonstratives"),
                    ("Interrogatives and relatives", BLOCKS + "#interrogatives-and-relatives"),
                    ("Your picks: every table", "tables/index.html"),
                ],
            },
        ],
    },
    {
        "id": "step-3",
        "label": "Step 3",
        "title": "Nouns and adjectives",
        "note": "The harvest for this step is not built yet, so the endings cannot be shortlisted.",
        "anchor": "step-3-nouns-and-adjectives",
        "nodes": [
            {
                "id": "nouns",
                "title": "Noun declension",
                "ref": "3.1, 3.2",
                "status": "partly",
                "line": "No case. Open: how the plural is formed, and two genders or three.",
                "decided": [
                    (None, "No case (20 December 2026), so one table of four cells: masculine and "
                     "feminine, singular and plural."),
                ],
                "open": [
                    "3.1 The plural. Eighteen lects form the masculine plural in *-s*, nine change or "
                    "add a vowel, three leave it unchanged.",
                    "3.2 Gender. Two, or three (Romanian and Aromanian have a neuter).",
                    "After the harvest: the endings themselves, the junction of root and ending, "
                    "whether a zero ending is allowed, one table or several classes, and how a noun gets its gender.",
                ],
                "waits": [("case", "decided")],
                "evidence": [("Plural formation", "eval/plural_formation.md")],
            },
            {
                "id": "adjectives",
                "title": "Adjective declension",
                "ref": "step 3",
                "status": "none",
                "line": "Whether adjectives share the nouns' table. It comes once the harvest exists.",
                "open": [
                    "Whether adjectives share the nouns' table.",
                    "Whether participles decline like adjectives.",
                ],
                "today": [
                    "In the spec: adjectives agree in gender and number, and change for gender only "
                    "where the sources do (*frio, fria*; *grande*).",
                ],
                "waits": [("nouns", "the table"), ("verb-endings", "the participles")],
            },
        ],
    },
    {
        "id": "step-4",
        "label": "Step 4",
        "title": "Numerals",
        "note": "Harvested with the small words, in all 36 lects.",
        "anchor": "step-4-numerals",
        "nodes": [
            {
                "id": "numbers",
                "title": "Numbers",
                "ref": "4.1",
                "status": "decided",
                "line": "*um, dos, trei, quate, sinq, seis, set, ot, nov, diz*; *vint, trente, cent, mil*.",
                "decided": [
                    ("2027-01-01", "*zero, um, dos, trei, quate, sinq, seis, set, ot, nov, diz*. Eleven to sixteen are fused (*onze* to *seize*), then "
                     "*dizet, dizot, diznov, vint*. Tens: *trente, quarante, sinquante, seisante, septante, uitante, nonante*. *cent* (said "
                     "\"sent\", the one spelling exception), *mil*, *milyòn*."),
                    ("2027-01-01", "Ordinals: *prim, segond, tercer* are words of their own; from the fourth they are built with *-è* "
                     "(*quatrè, sinquè … dizè*). *mez, quart, doble, douzia*."),
                ],
                "open": ["Decimals, sums, dates and the time of day."],
                "today": [
                    "Harvested: zero to twelve, the tens to fifty, hundred, thousand, first to third, half.",
                    "In code: the numerals 1 to 5.",
                ],
                "waits": [("adjectives", "for the ordinals")],
                "evidence": [("Numerals", BLOCKS + "#numerals"), ("Your picks: numbers", "tables/numbers.html")],
            },
        ],
    },
    {
        "id": "step-5",
        "label": "Step 5",
        "title": "Proper nouns",
        "note": "Nothing is harvested yet. The Vulgate has about 4,000 name forms: one word in twenty of the text.",
        "anchor": "step-5-proper-nouns",
        "nodes": [
            {
                "id": "names",
                "title": "Names",
                "ref": "5.1, 5.2",
                "status": "open",
                "line": "Where a name's form comes from, and whether a name inflects.",
                "open": [
                    "5.1 The daughters, like any other word (*Jésus, Jesús, Gesù, Isus*), or one fixed "
                    "source adapted by rule. Suggestion on file: the daughters.",
                    "5.2 Whether a name takes a plural or a gender.",
                    "What happens to a sound the inventory lacks.",
                ],
                "waits": [("case", "decided"), ("nouns", "the plural, 3.1")],
            },
            {
                "id": "nationalities",
                "title": "Nationalities",
                "ref": "new",
                "status": "none",
                "line": "No decision is written up. You named it on 20 December.",
                "open": [
                    "Where it would attach, as I read it: the names (5.1, 5.2) for the country, and "
                    "one-word derivatives (6.8) for the word made from it.",
                ],
                "today": [
                    "About a hundred Vulgate names are in the dictionary as words, peoples among them "
                    "(*Aegyptus*, *Iudaeus*, *Galilaeus*).",
                ],
                "waits": [("names", "the country's name"), ("derivatives", "the word built on it")],
            },
        ],
    },
    {
        "id": "step-6",
        "label": "Step 6",
        "title": "Lexicon: the Bible first, then modern words",
        "note": "Roots for every Bible word and a first 6,000 modern senses; the Our Father built from them and measured.",
        "anchor": "step-6-lexicon-the-bible-first-then-modern-words",
        "nodes": [
            {
                "id": "lexicon",
                "title": "Etymology and corpus",
                "sub": "the roots are the result of the S.A.",
                "ref": "6.1 to 6.5",
                "status": "partly",
                "line": "The corpus is on disk and every source is used freely. The roots wait on the rule for ties.",
                "decided": [
                    ("2026-12-19", "Licences (6.2, 6.4): every source is used freely. A licence, or the "
                     "lack of one, is no reason to set a source aside."),
                ],
                "open": [
                    "6.1 Latin as the word list, the five modern Bibles as the guide. Suggestion on file: yes.",
                    "6.3 What counts as a daughter's form: an earlier stage of a lect, a written "
                    "standard that is nobody's speech, forms from an unproofread scan, and shared "
                    "Occitan counted for Gascon.",
                    "6.5 How far to pay for reading the Istro-Romanian and Megleno-Romanian dictionaries from page images.",
                ],
                "today": [
                    "8,069 Bible words traced from the Vulgate. Every lect has a form for 2,000 or more of them.",
                    "4,347 roots serve the open-class words; 2.57 syllables a root, homophones 1.15%.",
                    "The Our Father, from your picks, tables and the roots: 78 syllables, 0.80 of the Latin's, the shortest of 17 texts.",
                ],
                "waits": [("ties", "what the anneal ranks by, and pins"), ("spelling", "to write the roots down")],
                "evidence": [
                    ("The Our Father", "eval/our_father.html"),
                    ("Bible lexicon", "eval/bible_lexicon.md"),
                    ("Anchor words", "eval/bible_anchor_words.md"),
                    ("Coverage", "eval/bible_coverage.md"),
                    ("Sources", "sources_bible_lexicon.md"),
                    ("Corpus", "corpus.md"),
                ],
            },
            {
                "id": "modern",
                "title": "Modern word list",
                "ref": "6.6",
                "status": "partly",
                "line": "A first 6,000 senses the Bible lacks, from the English Wiktionary's translation tables, commonest first, by the Bible's rule.",
                "decided": [
                    ("2027-01-02", "The senses come from the English Wiktionary's translation tables, ranked by the "
                     "English word's count in the film subtitles; nouns, verbs and adjectives of one word, in 3 "
                     "daughters or more. A sense whose daughters' words are a Bible row's keeps that root "
                     "(*computer* is *ordinador*); every Bible root and picked form is taken first."),
                ],
                "open": [
                    "How far: 6,000 rows reach the English word ranked about 21,000; the tables hold 25,600 such senses.",
                    "A headword's lesser senses (four rows for *mean*) and thin ones (*intendere*, recognised by one daughter).",
                ],
                "today": [
                    "6,000 roots: 2.94 syllables a root, homophones 1.08%, "
                    "394 shared by 10 daughters or more; *cafe, tomat, patat, bancu, tren, spital*.",
                ],
                "evidence": [("Modern words and their roots", "eval/modern_words.html")],
                "waits": [("loanwords", "a draft until loans are settled")],
            },
            {
                "id": "loanwords",
                "title": "Loanwords",
                "ref": "6.7",
                "status": "open",
                "line": "Does a loan count as a daughter's form? To settle before any modern row competes.",
                "open": [
                    "A loan is often the shortest form, so it would win: Romansh lists the English "
                    "*computer* beside *calculader*.",
                    "Three options: count loans and learned coinages like any form; count the coinages "
                    "but not the loans; or count a loan only where no daughter has a native form "
                    "(*internet*). Suggestion on file: the third.",
                    "The first modern rows count a loan like any form (*tiquet*, *imeil*): a draft until this is settled.",
                ],
            },
            {
                "id": "derivatives",
                "title": "Phrases, derivatives, compounds",
                "short": "Derivatives",
                "ref": "6.8",
                "status": "partly",
                "line": "A phrase is built from its picked words. One-word derivatives are open.",
                "decided": [
                    ("2026-12-19", "A phrase agrees with its words: *solar panel* is the picked *panel* and the picked *solar*."),
                ],
                "open": [
                    "6.8 Must *solar* share the root picked for *sun*, and *paraguas* the root picked "
                    "for *water*? Suggestion on file: build a word from the picked parts when most "
                    "daughters that have it build it from the same parts; otherwise pick it whole.",
                ],
                "waits": [("lexicon", "the picked parts")],
            },
        ],
    },
    {
        "id": "after",
        "label": "After the lexicon",
        "title": "Derivation and syntax",
        "note": "By the same method as every class.",
        "anchor": None,
        "nodes": [
            {
                "id": "adverbs",
                "title": "Adverb formation",
                "ref": "derivation",
                "status": "none",
                "line": "Not queued. It comes with derivation, after the lexicon.",
                "decided": [
                    ("2026-12-19", "Adjective and adverb formation are taken from the daughters, never from the spec's placeholders."),
                ],
                "open": [
                    "With it: comparison, participles used as adjectives, nominalised infinitives.",
                    "Kept small: each meaning keeps its own shortest attested form, within the limits of 6.8.",
                ],
                "waits": [("adjectives", "what an adverb is built on"), ("derivatives", "6.8")],
            },
            {
                "id": "syntax",
                "title": "Syntax",
                "ref": "spec ch. 5",
                "status": "none",
                "line": "Word order, negation, questions, clauses. One paragraph in the spec today.",
                "open": [
                    "Noun-phrase order, how roles are marked, negation, questions, *que* clauses, "
                    "pronoun placement, coordination, comparison, possession.",
                ],
                "waits": [("verb-endings", "the verb table"), ("irregulars", "the full copula")],
            },
        ],
    },
    {
        "id": "icing",
        "label": "Icing",
        "title": "Any time after the parts it uses",
        "note": "Not needed to build the language.",
        "anchor": None,
        "nodes": [
            {
                "id": "idioms",
                "title": "Idioms",
                "ref": "icing",
                "status": "none",
                "line": "No decision is written up. You named it on 20 December.",
                "decided": [
                    (None, "The one rule that touches it (19 December 2026): a phrase is built from "
                     "words already picked."),
                ],
                "today": ["`books/idioms/` is a stub."],
                "waits": [("derivatives", "phrases are built"), ("syntax", "word order")],
            },
        ],
    },
]

MONTHS = ("January February March April May June July August September October November December").split()


def fmt(text):
    out = html.escape(text, quote=False)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    return re.sub(r"\*([^*]+)\*", r"<i>\1</i>", out)


def date(iso):
    year, month, day = iso.split("-")
    return f"{int(day)} {MONTHS[int(month) - 1]} {year}"


def check(nodes):
    """Every id is unique, every 'waits on' names a node, every link has a file."""
    ids = [node["id"] for node in nodes]
    assert len(ids) == len(set(ids)), "duplicate node id"
    for node in nodes:
        assert node["status"] in STATUS, node["id"]
        for target, _ in node.get("waits", []):
            assert target in ids, f"{node['id']} waits on unknown {target}"
        for _, href in node.get("evidence", []):
            assert (DOCS / href.split("#")[0]).exists(), f"{node['id']}: no file {href}"


def items(title, entries):
    if not entries:
        return ""
    rows = "".join(f"<li>{entry}</li>" for entry in entries)
    return f"<h4>{title}</h4><ul>{rows}</ul>"


def page_of(href: str) -> str:
    """The page of a Markdown file: docs/ is read as HTML (scripts/serve_docs.py), so links name the page."""
    path, mark, anchor = href.partition("#")
    return (path[:-3] + ".html" if path.endswith(".md") else path) + mark + anchor


def render_node(node, by_id):
    label, glyph = STATUS[node["status"]]
    decided = [
        (f"<b>{date(when)}.</b> " if when else "") + fmt(text) for when, text in node.get("decided", [])
    ]
    evidence = [f'<a href="{html.escape(page_of(href))}">{fmt(name)}</a>' for name, href in node.get("evidence", [])]
    waits = ""
    if node.get("waits"):
        chips = " ".join(
            f'<a class="chip s-{by_id[target]["status"]}" href="#{target}" title="{html.escape(why)}">'
            f'{STATUS[by_id[target]["status"]][1]} {fmt(by_id[target].get("short", by_id[target]["title"]))}</a>'
            for target, why in node["waits"]
        )
        waits = f'<p class="waits">waits on {chips}</p>'
    sub = f'<p class="sub">{fmt(node["sub"])}</p>' if node.get("sub") else ""
    details = (
        items("Decided", decided)
        + items("Open", [fmt(text) for text in node.get("open", [])])
        + items("Today", [fmt(text) for text in node.get("today", [])])
        + items("Waits on", [f'{fmt(by_id[t]["title"])}: {fmt(why)}' for t, why in node.get("waits", [])])
        + items("Evidence", evidence)
    )
    return (
        f'<article class="node s-{node["status"]}" id="{node["id"]}">'
        f'<header><h3>{fmt(node["title"])}</h3><span class="ref">{fmt(node["ref"])}</span></header>{sub}'
        f'<p class="status">{glyph} {label}</p>'
        f'<p class="line">{fmt(node["line"])}</p>{waits}'
        f"<details><summary>Details</summary>{details}</details></article>"
    )


def render_stage(stage, by_id):
    link = (
        f'<a class="src" href="decisions.html#{stage["anchor"]}">in the decisions record</a>' if stage["anchor"] else ""
    )
    nodes = "".join(render_node(node, by_id) for node in stage["nodes"])
    return (
        f'<section class="stage" id="{stage["id"]}"><header><span class="label">{fmt(stage["label"])}</span>'
        f'<h2>{fmt(stage["title"])}</h2><p>{fmt(stage["note"])}</p>{link}</header>'
        f'<div class="nodes">{nodes}</div></section>'
    )


STYLE = """
:root { color-scheme: light dark;
  --bg: #f6f6f4; --card: #ffffff; --text: #1d1f23; --muted: #5d636b; --line: #d9dce1; --strong: #9aa1ab;
  --link: #0b57d0;
  --decided: #1a7f37; --decided-bg: #e3f3e8; --partly: #8a5a00; --partly-bg: #fdf0cf;
  --open: #0b57d0; --open-bg: #e5eefc; --none: #5d636b; --none-bg: #eceef1; }
@media (prefers-color-scheme: dark) { :root {
  --bg: #15171a; --card: #1d2024; --text: #e7e9ec; --muted: #a1a7b0; --line: #353a41; --strong: #6b727c;
  --link: #8ab4f8;
  --decided: #5bd177; --decided-bg: #14301d; --partly: #e6b84a; --partly-bg: #33290e;
  --open: #8ab4f8; --open-bg: #17263f; --none: #a1a7b0; --none-bg: #272a2f; } }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--text); font: 15px/1.5 system-ui, sans-serif; }
main { max-width: 1280px; margin: 0 auto; padding: 1.5rem 1.25rem 4rem; }
a { color: var(--link); text-decoration: none; } a:hover { text-decoration: underline; }
code { font-size: .9em; background: var(--none-bg); padding: .05em .3em; border-radius: 3px; }
h1 { margin: 0 0 .3rem; font-size: 1.7rem; }
.lede { margin: 0 0 1rem; max-width: 60rem; color: var(--muted); }
.bar { display: flex; flex-wrap: wrap; gap: .5rem 1rem; align-items: center; margin-bottom: 1rem; }
.legend { display: flex; flex-wrap: wrap; gap: .4rem; list-style: none; margin: 0; padding: 0; flex: 1; }
.pill, .status { display: inline-block; padding: .08rem .55rem; border-radius: 999px; font-size: .78rem;
  font-weight: 600; background: var(--cb); color: var(--c); }
.s-decided { --c: var(--decided); --cb: var(--decided-bg); }
.s-partly { --c: var(--partly); --cb: var(--partly-bg); }
.s-open { --c: var(--open); --cb: var(--open-bg); }
.s-none { --c: var(--none); --cb: var(--none-bg); }
button { font: inherit; font-size: .85rem; padding: .25rem .7rem; border-radius: 6px; cursor: pointer;
  border: 1px solid var(--strong); background: var(--card); color: var(--text); }
.top { display: grid; grid-template-columns: 3fr 2fr; gap: 1rem; margin-top: 2rem; align-items: start; }
.panel { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: .8rem 1rem; }
.panel h2 { margin: 0 0 .4rem; font-size: .8rem; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); }
.panel ol, .panel ul { margin: 0; padding-left: 1.1rem; font-size: .88rem; }
.panel li { margin: .25rem 0; }
.panel ol { list-style: none; padding-left: 0; }
.panel time { display: inline-block; min-width: 6.2rem; color: var(--muted); font-variant-numeric: tabular-nums; }
.pair { display: grid; grid-template-columns: 3fr 2fr; gap: 1rem; }
.aside { margin: 0 0 .4rem; font-size: .8rem; color: var(--muted); text-align: center; }
.stage { border: 1px solid var(--line); border-radius: 12px; padding: .8rem .9rem .9rem;
  display: grid; grid-template-columns: 190px 1fr; gap: .7rem 1rem; align-items: start;
  align-content: start; }
.pair .stage { grid-template-columns: 1fr; }
.stage .label { font-size: .72rem; font-weight: 700; text-transform: uppercase; letter-spacing: .08em; color: var(--muted); }
.stage h2 { margin: 0; font-size: 1.1rem; }
.stage header p { margin: .2rem 0; font-size: .82rem; color: var(--muted); }
.src { font-size: .82rem; white-space: nowrap; }
.nodes { display: grid; grid-template-columns: repeat(auto-fill, minmax(185px, 1fr)); gap: .7rem; align-items: start; }
.node { background: var(--card); border: 1px solid var(--line); border-left: 4px solid var(--c);
  border-radius: 8px; padding: .65rem .75rem; scroll-margin-top: 1rem; }
.node:target { outline: 2px solid var(--link); outline-offset: 2px; }
.node header { display: flex; flex-wrap: wrap; gap: .2rem .4rem; align-items: flex-start; }
.node h3 { margin: 0; font-size: .98rem; line-height: 1.3; flex: 1; }
.ref { font-size: .72rem; color: var(--muted); border: 1px solid var(--line); border-radius: 999px;
  padding: 0 .45rem; white-space: nowrap; }
.sub { margin: .1rem 0 0; font-size: .8rem; color: var(--muted); }
.status { margin: .45rem 0 .3rem; }
.line { margin: .15rem 0 .4rem; font-size: .88rem; }
.waits { margin: .3rem 0; font-size: .76rem; color: var(--muted); line-height: 1.9; }
.chip { display: inline-block; padding: 0 .45rem; border-radius: 9px; background: var(--cb); color: var(--c);
  font-weight: 600; line-height: 1.5; }
details summary { cursor: pointer; font-size: .8rem; color: var(--muted); }
details h4 { margin: .7rem 0 .15rem; font-size: .7rem; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); }
details ul { margin: 0; padding-left: 1.05rem; font-size: .85rem; }
details li { margin: .25rem 0; }
.join, .arrow { color: var(--strong); position: relative; }
.join svg { display: block; width: 100%; height: 26px; }
.arrow { height: 26px; }
.arrow::before { content: ""; position: absolute; left: 50%; top: 0; bottom: 7px; border-left: 2px solid currentColor; margin-left: -1px; }
.join::after, .arrow::after { content: ""; position: absolute; left: 50%; bottom: 0; margin-left: -6px;
  border: 6px solid transparent; border-top: 8px solid currentColor; border-bottom: 0; }
footer { margin-top: 2rem; font-size: .82rem; color: var(--muted); }
@media (max-width: 900px) {
  .top, .pair, .stage { grid-template-columns: 1fr; }
  .join svg { display: none; } .join { height: 26px; }
  .join::before { content: ""; position: absolute; left: 50%; top: 0; bottom: 7px; border-left: 2px solid currentColor; margin-left: -1px; }
}
"""

SCRIPT = """
const all = [...document.querySelectorAll('.node details')];
const button = document.getElementById('toggle');
button.addEventListener('click', () => {
  const open = all.some(d => !d.open);
  all.forEach(d => { d.open = open; });
  button.textContent = open ? 'Close all details' : 'Open all details';
});
function reveal() {
  const node = document.getElementById(location.hash.slice(1));
  if (node && node.classList.contains('node')) node.querySelector('details').open = true;
}
addEventListener('hashchange', reveal);
reveal();
"""

JOIN = (
    '<div class="join" aria-hidden="true"><svg viewBox="0 0 100 20" preserveAspectRatio="none">'
    '<path d="M30 0 V9 H80 V0 M50 9 V14" fill="none" stroke="currentColor" stroke-width="2" '
    'vector-effect="non-scaling-stroke"/></svg></div>'
)
ARROW = '<div class="arrow" aria-hidden="true"></div>'


def build():
    nodes = [node for stage in STAGES for node in stage["nodes"]]
    check(nodes)
    by_id = {node["id"]: node for node in nodes}

    legend = "".join(
        f'<li class="pill s-{key}">{glyph} {label}: {sum(node["status"] == key for node in nodes)}</li>'
        for key, (label, glyph) in STATUS.items()
    )
    made = sorted(
        [(when, node, text) for node in nodes for when, text in node.get("decided", []) if when],
        key=lambda row: row[0],
    )
    timeline = "".join(
        f'<li><time>{date(when)}</time> <a href="#{node["id"]}">{fmt(node["title"])}</a>: {fmt(text)}</li>'
        for when, node, text in made
    )
    rules = "".join(f"<li>{fmt(rule)}</li>" for rule in RULES)

    first, second, *rest = STAGES
    flow = (
        '<p class="aside">Steps 0 and 1 run side by side.</p>'
        f'<div class="pair">{render_stage(first, by_id)}{render_stage(second, by_id)}</div>{JOIN}'
        + ARROW.join(render_stage(stage, by_id) for stage in rest)
    )
    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>Decision flow</title><style>{STYLE}</style></head><body><main>"
        "<h1>Decision flow</h1>"
        '<p class="lede">Every design decision, in the order the roadmap takes them: what is decided, '
        "what is open, and what each one waits on. Kept by hand from "
        f'<a href="decisions.html">the decisions record</a> and <code>TODO.md</code>, as of {date(AS_OF)}.</p>'
        f'<div class="bar"><ul class="legend">{legend}</ul>'
        f'<a href="#decided">{len(made)} dated decisions so far</a>'
        '<button id="toggle" type="button">Open all details</button></div>'
        f"{flow}"
        f'<div class="top"><section class="panel" id="decided"><h2>Decided so far</h2><ol>{timeline}</ol></section>'
        f'<section class="panel"><h2>Holds at every step</h2><ul>{rules}</ul></section></div>'
        "<footer>Built by <code>scripts/build_decision_flow.py</code>, which holds the flow as data. "
        "Rebuild with <code>.venv/bin/python3 scripts/build_decision_flow.py</code>.</footer>"
        f"</main><script>{SCRIPT}</script></body></html>\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=DOCS / "decision_flow.html")
    args = parser.parse_args()
    args.out.write_text(build(), encoding="utf-8")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
