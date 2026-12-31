"""The grammar of English cardinals."""

from dataclasses import dataclass


class Lexeme:
    """A lexical unit."""


class CardinalLexeme(Lexeme):
    """A lexeme in the category of cardinals."""


@dataclass(frozen=True, eq=False)
class TeenLexeme(CardinalLexeme):
    """A cardinal lexeme derived by suffixing -teen."""

    base: CardinalLexeme


@dataclass(frozen=True, eq=False)
class TensLexeme(CardinalLexeme):
    """A cardinal lexeme derived by suffixing -ty."""

    base: CardinalLexeme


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

THIRTEEN = TeenLexeme(THREE)
FOURTEEN = TeenLexeme(FOUR)
FIFTEEN = TeenLexeme(FIVE)
SIXTEEN = TeenLexeme(SIX)
SEVENTEEN = TeenLexeme(SEVEN)
EIGHTEEN = TeenLexeme(EIGHT)
NINETEEN = TeenLexeme(NINE)

TWENTY = TensLexeme(TWO)
THIRTY = TensLexeme(THREE)
FORTY = TensLexeme(FOUR)
FIFTY = TensLexeme(FIVE)
SIXTY = TensLexeme(SIX)
SEVENTY = TensLexeme(SEVEN)
EIGHTY = TensLexeme(EIGHT)
NINETY = TensLexeme(NINE)
