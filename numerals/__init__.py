"""The lexicon and syntax of English cardinals."""

from .cardinals import CardinalExpression as CardinalExpression
from .cardinals import CardinalLexeme as CardinalLexeme
from .cardinals import Lexeme as Lexeme
from .cardinals import ScaleLexeme as ScaleLexeme
from .cardinals import SimpleCardinalLexeme as SimpleCardinalLexeme
from .conjunctions import AND as AND
from .conjunctions import ConjunctionLexeme as ConjunctionLexeme
from .syntax import AdditivePhrase as AdditivePhrase
from .syntax import MultiplicativePhrase as MultiplicativePhrase
from .teens import TeenLexeme as TeenLexeme
from .tens import TensLexeme as TensLexeme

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

HUNDRED = ScaleLexeme()
THOUSAND = ScaleLexeme()
