"""The syntax of English cardinals."""

from dataclasses import dataclass

from .tens import TensLexeme
from .units import UnitLexeme


@dataclass(frozen=True)
class TensAndUnits:
    """A tens lexeme followed by a unit lexeme, as in *sixty two*."""

    tens: TensLexeme
    units: UnitLexeme
