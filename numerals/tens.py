"""Derivation with -ty."""

from dataclasses import dataclass

from .cardinals import CardinalLexeme


@dataclass(frozen=True, eq=False)
class TensLexeme(CardinalLexeme):
    """A cardinal lexeme derived by suffixing -ty."""

    base: CardinalLexeme
