"""The syntax of English cardinals."""

from dataclasses import dataclass
from typing import ClassVar

from .cardinals import CardinalExpression, ScaleLexeme
from .conjunctions import AND, ConjunctionLexeme


@dataclass(frozen=True)
class AdditivePhrase(CardinalExpression):
    """Two cardinal expressions combined by addition."""

    augend: CardinalExpression
    conjunction: ClassVar[ConjunctionLexeme] = AND
    addend: CardinalExpression


@dataclass(frozen=True)
class MultiplicativePhrase(CardinalExpression):
    """A cardinal expression followed by a scale lexeme."""

    multiplier: CardinalExpression
    scale: ScaleLexeme
