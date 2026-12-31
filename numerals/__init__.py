"""The lexicon of English cardinals."""

from .cardinals import CardinalLexeme as CardinalLexeme
from .cardinals import Lexeme as Lexeme
from .teens import TeenLexeme as TeenLexeme
from .tens import TensLexeme as TensLexeme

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
