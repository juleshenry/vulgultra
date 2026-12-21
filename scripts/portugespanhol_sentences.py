"""Longer sample sentences for the Portugespanhol page (scripts/portugespanhol.py).

Each sentence is given in Spanish and Portuguese, word for word, with the
meaning of each word (``tokens``, ids of vulgultra/romance_swadesh.py).
Rules the sentences keep, so every word stands for one meaning in both:

- No contractions (Spanish al, del; Portuguese no, do, ao, neste): no "in the",
  "at the" or "of the".
- No clitic pronouns, whose place differs (lo veo, vejo-o), and no personal a
  (veo al perro).
- Every word is the word of the meaning's root in the grid (andar, not caminar,
  for walk), so the mixture takes the root's own word, inflected.
- Nouns whose gender differs between the two (el árbol, a árvore) are left out:
  the article follows its own root's language.
"""

from __future__ import annotations

SENTENCES: tuple[dict[str, object], ...] = (
    {
        "en": "The man and the woman eat the meat and drink the cold water.",
        "es": "El hombre y la mujer comen la carne y beben el agua fría.",
        "pt": "O homem e a mulher comem a carne e bebem a água fria.",
        "tokens": ["def_art", "man", "and", "def_art", "woman", "eat", "def_art", "meat", "and", "drink",
                   "def_art", "water", "cold"],
    },
    {
        "en": "If the rain falls and the wind blows, we sleep here, because the road is long and the night is cold.",
        "es": "Si la lluvia cae y el viento sopla, dormimos aquí, porque el camino es largo y la noche es fría.",
        "pt": "Se a chuva cai e o vento sopra, dormimos aqui, porque o caminho é longo e a noite é fria.",
        "tokens": ["if", "def_art", "rain", "fall", "and", "def_art", "wind", "blow", "sleep", "here", "because",
                   "def_art", "road", "copula", "long", "and", "def_art", "night", "copula", "cold"],
    },
    {
        "en": "The old woman sings and the man plays with the black dog.",
        "es": "La mujer vieja canta y el hombre juega con el perro negro.",
        "pt": "A mulher velha canta e o homem joga com o cão preto.",
        "tokens": ["def_art", "woman", "old", "sing", "and", "def_art", "man", "play", "with", "def_art", "dog",
                   "black"],
    },
    {
        "en": "We do not know where the two white cats sleep when the night is long.",
        "es": "No sabemos dónde duermen los dos gatos blancos cuando la noche es larga.",
        "pt": "Não sabemos onde dormem os dois gatos brancos quando a noite é longa.",
        "tokens": ["not", "know", "where", "sleep", "def_art", "two", "cat", "white", "when", "def_art", "night",
                   "copula", "long"],
    },
    {
        "en": "The birds fly, the fish swim, the snake sleeps and we think.",
        "es": "Los pájaros vuelan, los peces nadan, la serpiente duerme y nosotros pensamos.",
        "pt": "Os pássaros voam, os peixes nadam, a serpente dorme e nós pensamos.",
        "tokens": ["def_art", "bird", "fly", "def_art", "fish", "swim", "def_art", "snake", "sleep", "and", "we",
                   "think"],
    },
    {
        "en": "I count the stars and you count the clouds, because I do not sleep.",
        "es": "Yo cuento las estrellas y tú cuentas las nubes, porque no duermo.",
        "pt": "Eu conto as estrelas e tu contas as nuvens, porque não durmo.",
        "tokens": ["i", "count", "def_art", "star", "and", "you_sg", "count", "def_art", "cloud", "because", "not",
                   "sleep"],
    },
    {
        "en": "This mountain is big, and that river is long and wide.",
        "es": "Esta montaña es grande, y ese río es largo y ancho.",
        "pt": "Esta montanha é grande, e esse rio é longo e largo.",
        "tokens": ["this", "mountain", "copula", "big", "and", "that", "river", "copula", "long", "and", "wide"],
    },
    {
        "en": "Many people live there, and they walk, swim and sing when the night falls.",
        "es": "Muchas personas viven allí, y andan, nadan y cantan cuando la noche cae.",
        "pt": "Muitas pessoas vivem ali, e andam, nadam e cantam quando a noite cai.",
        "tokens": ["many", "person", "live", "there", "and", "walk", "swim", "and", "sing", "when", "def_art",
                   "night", "fall"],
    },
    {
        "en": "The wind blows, the snow falls, and the old man burns the sticks.",
        "es": "El viento sopla, la nieve cae, y el hombre viejo quema los palos.",
        "pt": "O vento sopra, a neve cai, e o homem velho queima os paus.",
        "tokens": ["def_art", "wind", "blow", "def_art", "snow", "fall", "and", "def_art", "man", "old", "burn",
                   "def_art", "stick"],
    },
    {
        "en": "The father cuts the meat, the mother washes the fruit, and we all eat.",
        "es": "El padre corta la carne, la madre lava la fruta, y todos comemos.",
        "pt": "O pai corta a carne, a mãe lava a fruta, e todos comemos.",
        "tokens": ["def_art", "father", "cut", "def_art", "meat", "def_art", "mother", "wash", "def_art", "fruit",
                   "and", "all", "eat"],
    },
    {
        "en": "He sings, you laugh, and we all see the moon and the stars.",
        "es": "Él canta, tú ríes, y todos vemos la luna y las estrellas.",
        "pt": "Ele canta, tu ris, e todos vemos a lua e as estrelas.",
        "tokens": ["he", "sing", "you_sg", "laugh", "and", "all", "see", "def_art", "moon", "and", "def_art",
                   "star"],
    },
    {
        "en": "If you hear the wind, do not fear: the dogs do not bite.",
        "es": "Si oyes el viento, no temas: los perros no muerden.",
        "pt": "Se ouves o vento, não temas: os cães não mordem.",
        "tokens": ["if", "hear", "def_art", "wind", "not", "fear", "def_art", "dog", "not", "bite"],
    },
)
