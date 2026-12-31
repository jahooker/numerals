"""Derivation with -ty."""

from dataclasses import dataclass

from .cardinals import CardinalExpression, CardinalLexeme


@dataclass(frozen=True, eq=False)
class TensLexeme(CardinalLexeme, CardinalExpression):
    """A cardinal lexeme derived by suffixing -ty."""

    base: CardinalLexeme
