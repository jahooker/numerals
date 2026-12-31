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
Of these, only ONE to NINE can follow SIXTY to form a cardinal like *sixty two*.
We call these nine lexemes **unit lexemes**.

```python
class CardinalLexeme(Lexeme):
    """A lexeme in the category of Cardinals."""


class UnitLexeme(CardinalLexeme):
    """A cardinal lexeme from ONE to NINE."""


ONE = UnitLexeme()
TWO = UnitLexeme()
THREE = UnitLexeme()
FOUR = UnitLexeme()
FIVE = UnitLexeme()
SIX = UnitLexeme()
SEVEN = UnitLexeme()
EIGHT = UnitLexeme()
NINE = UnitLexeme()
TEN = CardinalLexeme()
ELEVEN = CardinalLexeme()
TWELVE = CardinalLexeme()
```

Each call to `CardinalLexeme` or `UnitLexeme` creates a new lexeme.

```pycon
>>> from numerals import CardinalLexeme, UnitLexeme
>>> from numerals import ONE, TWO, THREE, FOUR, FIVE, SIX
>>> from numerals import SEVEN, EIGHT, NINE, TEN, ELEVEN, TWELVE
>>> ONE is ONE
True
>>> ONE is TWO
False
>>> units = (ONE, TWO, THREE, FOUR, FIVE, SIX, SEVEN, EIGHT, NINE)
>>> lexemes = {*units, TEN, ELEVEN, TWELVE}
>>> len(lexemes)
12
>>> all(isinstance(lexeme, CardinalLexeme) for lexeme in lexemes)
True
>>> {lexeme for lexeme in lexemes if isinstance(lexeme, UnitLexeme)} == set(units)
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

Among the English cardinal lexemes are those derived by suffixing *-teen*:
THIRTEEN, FOURTEEN, FIFTEEN, etc.

SIXTEEN, for example, we represent as a single lexeme with SIX as its base.

Such "teen cardinals" are implemented with the class `TeenLexeme`.

```python
from dataclasses import dataclass


@dataclass(frozen=True, eq=False)
class TeenLexeme(CardinalLexeme):
    """A cardinal lexeme derived by suffixing -teen."""

    base: CardinalLexeme
```

```pycon
>>> from numerals import TeenLexeme, THIRTEEN, FOURTEEN, FIFTEEN, SIXTEEN
>>> from numerals import SEVENTEEN, EIGHTEEN, NINETEEN
>>> isinstance(SIXTEEN, CardinalLexeme)
True
>>> SIXTEEN.base is SIX
True
>>> teens = (THIRTEEN, FOURTEEN, FIFTEEN, SIXTEEN, SEVENTEEN, EIGHTEEN, NINETEEN)
>>> all(isinstance(lexeme, TeenLexeme) for lexeme in teens)
True
>>> tuple(teen.base for teen in teens) == (THREE, FOUR, FIVE, SIX, SEVEN, EIGHT, NINE)
True

```

Any cardinal lexeme can be the base of a teen lexeme.
This derivational rule can even apply to its own output,
producing such potential formations as *eleventeen* and *thirteenteen*.
We name only THIRTEEN to NINETEEN as established *-teen* lexemes.

```pycon
>>> TeenLexeme(ELEVEN).base is ELEVEN
True
>>> TeenLexeme(THIRTEEN).base is THIRTEEN
True

```

Each call to `TeenLexeme` creates a distinct lexeme,
even with the same base.
By specifying `eq=False`,
we retain the identity-based equality inherited from `CardinalLexeme`.

```pycon
>>> TeenLexeme(SIX) == SIXTEEN
False

```

### Derivation with *-ty*

Among English cardinals are those derived by suffixation with *-ty*.
We use `TensLexeme` to implement this derivation.

```python
@dataclass(frozen=True, eq=False)
class TensLexeme(CardinalLexeme):
    """A cardinal lexeme derived by suffixing -ty."""

    base: CardinalLexeme
```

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

```

Each call to `TensLexeme` likewise creates a distinct lexeme,
even with the same base.

```pycon
>>> TensLexeme(SIX) == SIXTY
False

```

### Stem allomorphy

The base of both THIRTEEN and THIRTY is THREE.
In both derivatives, the stem takes the form *thir-*.
Our implementation records the identity of the base.
It does not yet represent stem allomorphy.

```pycon
>>> THIRTEEN.base is THIRTY.base is THREE
True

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

### Tens and units

The first rule specifies the category of each constituent and their order.
We implement it with `TensAndUnits`.

```python
@dataclass(frozen=True)
class TensAndUnits:
    """A tens lexeme followed by a unit lexeme, as in *sixty two*."""

    tens: TensLexeme
    units: UnitLexeme
```

In *sixty two*, SIXTY and TWO are the two immediate constituents.
SIX is the morphological base of SIXTY.

```pycon
>>> from numerals import TensAndUnits
>>> sixty_two = TensAndUnits(SIXTY, TWO)
>>> sixty_two.tens is SIXTY
True
>>> sixty_two.units is TWO
True
>>> sixty_two.tens.base is SIX
True
>>> isinstance(sixty_two, CardinalLexeme)
False

```

The type checker `ty` flags the first argument in `TensAndUnits(TWO, TWO)`
and the second in `TensAndUnits(SIXTY, SIXTY)`.
Python accepts both calls at runtime.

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
