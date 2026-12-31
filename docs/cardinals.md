# Cardinals

Consider the language of English cardinal numerals.
Among the strings in this language are:

- "one", "two", "three"
- "sixteen", "forty two", "three hundred"
- "two thousand and twenty six"

## Lexemes

A **lexeme** is an abstract unit of vocabulary.
In the linguistic literature,
lexemes are typically indicated with capitals: TWO.

We implement lexemes with the `Lexeme` class:

```python
class Lexeme:
    """A vocabulary item."""
```

## Forms

The distinction between lexemes and word forms is more apparent with verbs.
Consider:

- *Ketil left yesterday.*
- *Ketil leaves tomorrow.*

Both of these sentences feature the lexeme LEAVE,
but each expresses it in a different form.
The first sentence uses the form *left*;
the second uses *leaves*.
In the linguistic literature,
word forms are typically indicated with italics: *two*.

## Occurrences

Each use of a word form is a separate **occurrence** of that form.

## The medium of realisation

Word forms are realised by various means.
We can spell them; we can speak them.

## Language users

Two users of a language can choose different spellings or pronunciation,
even for the same form.

In writing, this is apparent in different speakers' spellings of the same word: you write "color"; I write "colour".
In speech, this is apparent through different speakers' pronunciations of the same word: you say /ɡɹæs/; I say /ɡɹɑːs/.

## Cardinals

An expression like *two* is a **cardinal numeral**.
We will call the grammatical category **Cardinal**.

The lexemes from ONE to TWELVE are cardinals.
Their membership in Cardinal is intrinsic.

```python
class CardinalLexeme(Lexeme):
    """A lexeme in the category of Cardinals."""


ONE = CardinalLexeme()
TWO = CardinalLexeme()
THREE = CardinalLexeme()
FOUR = CardinalLexeme()
FIVE = CardinalLexeme()
SIX = CardinalLexeme()
SEVEN = CardinalLexeme()
EIGHT = CardinalLexeme()
NINE = CardinalLexeme()
TEN = CardinalLexeme()
ELEVEN = CardinalLexeme()
TWELVE = CardinalLexeme()
```

Each call to `CardinalLexeme` creates a new lexeme.

```pycon
>>> from numerals import CardinalLexeme
>>> from numerals import ONE, TWO, THREE, FOUR, FIVE, SIX
>>> from numerals import SEVEN, EIGHT, NINE, TEN, ELEVEN, TWELVE
>>> ONE is ONE
True
>>> ONE is TWO
False
>>> lexemes = {ONE, TWO, THREE, FOUR, FIVE, SIX, SEVEN, EIGHT, NINE, TEN, ELEVEN, TWELVE}
>>> len(lexemes)
12
>>> all(isinstance(lexeme, CardinalLexeme) for lexeme in lexemes)
True

```

The name `TWO` refers to the lexeme TWO.

## The morphology of cardinals

In our grammar of present-day English,
we treat ONE to TWELVE as morphologically simple.
We therefore assign no internal structure to *eleven* or *twelve*.

Consider the cardinal expressions *sixteen* and *sixty*.
*sixty* and *sixteen* are derived lexemes with morphological structure.
*sixty* consists of the morphemes *six* and *-ty*.
*sixteen* consists of the morphemes *six* and *-teen*.

### Derivation with *-teen*

We represent SIXTEEN as a single lexeme with SIX as its base.
The class `TeenLexeme` tells us which suffix was used.
Even in THIRTEEN, where the stem takes the form *thir-*, the base is THREE.

```pycon
>>> from numerals import TeenLexeme, THIRTEEN, FOURTEEN, FIFTEEN, SIXTEEN
>>> from numerals import SEVENTEEN, EIGHTEEN, NINETEEN
>>> isinstance(SIXTEEN, CardinalLexeme)
True
>>> SIXTEEN.base is SIX
True
>>> teens = (THIRTEEN, FOURTEEN, FIFTEEN, SIXTEEN, SEVENTEEN, EIGHTEEN, NINETEEN)
>>> tuple(teen.base for teen in teens) == (THREE, FOUR, FIVE, SIX, SEVEN, EIGHT, NINE)
True

```

The rule accepts any cardinal lexeme as its base.
It can even apply to its own output.
This lets us explore potential formations such as *eleventeen* and *thirteenteen*,
although we list only THIRTEEN to NINETEEN as established *-teen* lexemes.

```pycon
>>> TeenLexeme(ELEVEN).base is ELEVEN
True
>>> TeenLexeme(THIRTEEN).base is THIRTEEN
True

```

Each call creates a distinct lexeme, even if we supply the same base.

```pycon
>>> TeenLexeme(SIX) == SIXTEEN
False

```

### Derivation with *-ty*

SIXTY and SIXTEEN share the base SIX.
We use `TensLexeme` for derivation with *-ty*
and `TeenLexeme` for derivation with *-teen*.

```pycon
>>> from numerals import TensLexeme, TWENTY, THIRTY, FORTY, FIFTY
>>> from numerals import SIXTY, SEVENTY, EIGHTY, NINETY
>>> SIXTY.base is SIXTEEN.base is SIX
True
>>> tens = (TWENTY, THIRTY, FORTY, FIFTY, SIXTY, SEVENTY, EIGHTY, NINETY)
>>> all(isinstance(lexeme, TensLexeme) for lexeme in tens)
True
>>> bases = (TWO, THREE, FOUR, FIVE, SIX, SEVEN, EIGHT, NINE)
>>> tuple(lexeme.base for lexeme in tens) == bases
True

```

As with *-teen*, any cardinal lexeme can serve as the base.
We can construct a potential lexeme for *onety*,
although our lexicon lists TEN as a simple cardinal.
We can also apply the rule recursively.

```pycon
>>> TensLexeme(ONE).base is ONE
True
>>> TensLexeme(SIXTY).base is SIXTY
True
>>> TensLexeme(SIX) == SIXTY
False

```

## The syntax of cardinals

In our grammar, *sixty two* and *six hundred* are complex cardinal expressions.
Neither is a lexeme.
Each belongs to Cardinal by virtue of a different syntactic rule.

- In *sixty two*, a tens numeral (*twenty*, *thirty*, …, *ninety*)
  combines with a following units numeral (*one*, *two*, …, *nine*).
- In *six hundred*, a cardinal expression (*six*) serves as the multiplier
  of a following scale word (*hundred*).

The first rule also admits *twenty one*.
Neither rule admits *two one*.
The first word is not a tens numeral,
and the second is not a scale word.

The multiplier can itself be a complex cardinal expression.
In *sixty two thousand*, the first rule forms *sixty two*
and the second combines it with *thousand*.
This ability to embed one cardinal expression within another
allows us to build expressions of arbitrary length.

## The semantics of cardinals

The two syntactic rules have different interpretations.
In *sixty two* we add ($60 + 2$).
In *six hundred* we multiply ($6 \times 100$).
In *sixty two thousand* we do both ($(60 + 2) \times 1000$).

The semantics of English cardinals appear quite straightforward:
to a first approximation, they appear to denote integers
(elements of $\mathbb{Z}$).
English cardinals are used to denote the cardinality of collections.

## Further reading

For more information on lexemes, word forms, and grammatical words, see:
[*The Lexicon*, §1.4](https://assets.cambridge.org/97805218/39327/excerpt/9780521839327_excerpt.pdf#page=9), by James Pustejovsky and Olga Batiukova.
