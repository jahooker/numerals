"""Derivation with -teen."""

from dataclasses import dataclass

from .cardinals import CardinalExpression, CardinalLexeme


@dataclass(frozen=True, eq=False)
class TeenLexeme(CardinalLexeme, CardinalExpression):
    """A cardinal lexeme derived by suffixing -teen."""

    base: CardinalLexeme
