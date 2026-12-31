"""The syntax of English cardinals."""

from dataclasses import dataclass

from .cardinals import CardinalExpression


@dataclass(frozen=True)
class AdditivePhrase(CardinalExpression):
    """Two cardinal expressions combined by addition."""

    augend: CardinalExpression
    addend: CardinalExpression
