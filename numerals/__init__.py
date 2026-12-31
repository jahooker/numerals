"""The lexicon and syntax of English cardinals."""

from .cardinals import CardinalLexeme as CardinalLexeme
from .cardinals import Lexeme as Lexeme
from .syntax import TensAndUnits as TensAndUnits
from .teens import TeenLexeme as TeenLexeme
from .tens import TensLexeme as TensLexeme
from .units import UnitLexeme as UnitLexeme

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
