"""Derivation with -teen."""

from dataclasses import dataclass

from .cardinals import CardinalLexeme


@dataclass(frozen=True, eq=False)
class TeenLexeme(CardinalLexeme):
    """A cardinal lexeme derived by suffixing -teen."""

    base: CardinalLexeme
