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
Each can also serve as a complete cardinal expression on its own.
For example, TWO can occur by itself in *two books*.

```python
class CardinalLexeme(Lexeme):
    """A lexeme in the category of cardinals."""


class CardinalExpression:
    """A complete cardinal expression."""


class SimpleCardinalLexeme(CardinalLexeme, CardinalExpression):
    """A morphologically simple cardinal that can stand alone."""


ONE = SimpleCardinalLexeme()
TWO = SimpleCardinalLexeme()
THREE = SimpleCardinalLexeme()
FOUR = SimpleCardinalLexeme()
FIVE = SimpleCardinalLexeme()
SIX = SimpleCardinalLexeme()
SEVEN = SimpleCardinalLexeme()
EIGHT = SimpleCardinalLexeme()
NINE = SimpleCardinalLexeme()
TEN = SimpleCardinalLexeme()
ELEVEN = SimpleCardinalLexeme()
TWELVE = SimpleCardinalLexeme()
```

Each call to `SimpleCardinalLexeme` creates a new lexeme.

```pycon
>>> from numerals import CardinalExpression, CardinalLexeme, SimpleCardinalLexeme
>>> from numerals import ONE, TWO, THREE, FOUR, FIVE, SIX
>>> from numerals import SEVEN, EIGHT, NINE, TEN, ELEVEN, TWELVE
>>> ONE is ONE
True
>>> ONE is TWO
False
>>> lexemes = {ONE, TWO, THREE, FOUR, FIVE, SIX, SEVEN, EIGHT, NINE, TEN, ELEVEN, TWELVE}
>>> len(lexemes)
12
>>> all(isinstance(lexeme, SimpleCardinalLexeme) for lexeme in lexemes)
True
>>> isinstance(TWO, CardinalLexeme) and isinstance(TWO, CardinalExpression)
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
class TeenLexeme(CardinalLexeme, CardinalExpression):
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
class TensLexeme(CardinalLexeme, CardinalExpression):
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

- In *sixty two*, two cardinal expressions combine to form an additive phrase.
- In *six hundred*, a cardinal expression and a scale lexeme form a multiplicative phrase.

The multiplier can itself be a complex cardinal expression.
In *sixty two thousand*, the first rule forms *sixty two*
and the second combines it with *thousand*.
This ability to embed one cardinal expression within another
allows us to build expressions of arbitrary length.

### Multiplicative phrases

We can say *six books* and *six hundred books*.
In the latter expression, *six* is the **multiplier** and *hundred* is the **scale**.
Together they form a **multiplicative phrase**.

In our grammar, HUNDRED and THOUSAND require a multiplier.
They are cardinal lexemes, but neither can stand alone as a complete cardinal expression.

```python
class ScaleLexeme(CardinalLexeme):
    """A cardinal lexeme that requires a multiplier."""


HUNDRED = ScaleLexeme()
THOUSAND = ScaleLexeme()


@dataclass(frozen=True)
class MultiplicativePhrase(CardinalExpression):
    """A cardinal expression followed by a scale lexeme."""

    multiplier: CardinalExpression
    scale: ScaleLexeme
```

```pycon
>>> from numerals import HUNDRED, THOUSAND, MultiplicativePhrase, ScaleLexeme
>>> isinstance(HUNDRED, ScaleLexeme) and isinstance(HUNDRED, CardinalLexeme)
True
>>> isinstance(HUNDRED, CardinalExpression)
False
>>> six_hundred = MultiplicativePhrase(SIX, HUNDRED)
>>> six_hundred.multiplier is SIX and six_hundred.scale is HUNDRED
True
>>> isinstance(six_hundred, CardinalExpression)
True
>>> isinstance(six_hundred, CardinalLexeme)
False

```

The whole phrase *six hundred* can itself serve as a multiplier.

```pycon
>>> six_hundred_thousand = MultiplicativePhrase(six_hundred, THOUSAND)
>>> six_hundred_thousand.multiplier is six_hundred
True

```

The type checker flags a bare scale in the multiplier position,
as in `MultiplicativePhrase(HUNDRED, THOUSAND)`,
and an ordinary numeral in the scale position,
as in `MultiplicativePhrase(SIX, TWO)`.
Python accepts both calls at runtime.
We have yet to restrict the order of scales, so the rule also admits *six hundred hundred*.

### Additive phrases

Consider the expression *two thousand and twelve*.
This is an example of what we call an **additive phrase**.
It comprises two cardinal expressions coordinated by the conjunction AND.
Here, *two thousand* is the **augend** and *twelve* is the **addend**.

Under our analysis,
*twenty six* is also an additive phrase,
but its conjunction is silent.

We implement additive phrases with the class `AdditivePhrase`.
The class variable `conjunction` refers to `AND`.

The constructor takes an augend and an addend.

```python
from typing import ClassVar


class ConjunctionLexeme(Lexeme):
    """A conjunction."""


AND = ConjunctionLexeme()


@dataclass(frozen=True)
class AdditivePhrase(CardinalExpression):
    """Two cardinal expressions combined by addition."""

    augend: CardinalExpression
    conjunction: ClassVar[ConjunctionLexeme] = AND
    addend: CardinalExpression
```

```pycon
>>> from numerals import AND, AdditivePhrase
>>> twenty_six = AdditivePhrase(TWENTY, SIX)

```

### Combining the two rules

In *two thousand and twenty six*, the augend is a multiplicative phrase
and the addend is an additive phrase.
The two additive phrases share the conjunction AND,
which is pronounced only in the outer phrase.

```pycon
>>> two_thousand = MultiplicativePhrase(TWO, THOUSAND)
>>> phrase = AdditivePhrase(two_thousand, twenty_six)
>>> phrase.augend is two_thousand and phrase.addend is twenty_six
True
>>> phrase.conjunction is twenty_six.conjunction is AND
True

```

Conversely, in *sixty two thousand*, an additive phrase supplies the multiplier.

```pycon
>>> sixty_two = AdditivePhrase(SIXTY, TWO)
>>> sixty_two_thousand = MultiplicativePhrase(sixty_two, THOUSAND)
>>> sixty_two_thousand.multiplier is sixty_two
True

```

### *Sixty ten*

This syntactic rule allows us to construct the (perhaps unusual) *sixty ten*,
even though English speakers ordinarily say *seventy*.
This we deem to be a matter of convention.
French---after all---permits *soixante dix*.

```pycon
>>> sixty_ten = AdditivePhrase(SIXTY, TEN)

```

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
