"""The constituents of Spanish cardinals, before agreement and inflection."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .lexicon import (
    AND,
    CARDINALS,
    HUNDREDS,
    MIL,
    ONE,
    SIGN_ADJECTIVES,
    SIGN_MARKERS,
    SIGNS,
    ZERO,
    Lexeme,
)

_TENS = {CARDINALS[n] for n in range(30, 100, 10)}
_UNITS = {CARDINALS[n] for n in range(1, 10)}


@dataclass(frozen=True)
class TensCompound:
    """The two lexemes in 'treinta y uno'. 'Veintiuno' is a single lexeme."""

    tens: Lexeme
    units: Lexeme

    def __post_init__(self):
        if self.tens not in _TENS or self.units not in _UNITS:
            raise ValueError("expected a tens word from treinta onwards and a nonzero digit")


@dataclass(frozen=True)
class NumeralPhrase:
    """Bare mil and lexical hundreds such as quinientos have no pre-head dependent."""

    pre_head: Optional[UnsignedNumeral]
    head: Lexeme
    post_head: Optional[UnsignedNumeral] = None

    def __post_init__(self):
        if not isinstance(self.head, Lexeme) or self.head in SIGN_MARKERS or self.head == AND:
            raise ValueError("expected a numeral head")
        for part in (self.pre_head, self.post_head):
            if part is not None:
                _require_nonzero(part)
        if self.head in HUNDREDS:
            if self.pre_head is not None or self.post_head is None:
                raise ValueError("a lexical hundred takes only a post-head dependent")
            if isinstance(self.post_head, NumeralPhrase) or self.post_head in HUNDREDS:
                raise ValueError("expected a post-head dependent below one hundred")
        elif self.head == MIL:
            if self.pre_head == ONE:
                raise ValueError("mil omits uno")
        elif self.head in CARDINALS.values() or self.pre_head is None:
            raise ValueError("expected a scale noun with a pre-head dependent")


UnsignedNumeral = Lexeme | TensCompound | NumeralPhrase


def _require_unsigned(part: UnsignedNumeral) -> None:
    if isinstance(part, (TensCompound, NumeralPhrase)):
        return
    if not isinstance(part, Lexeme) or part not in CARDINALS.values():
        raise ValueError("expected an unsigned numeral")


def _require_nonzero(part: UnsignedNumeral) -> None:
    _require_unsigned(part)
    if part == ZERO:
        raise ValueError("expected a nonzero unsigned numeral")


@dataclass(frozen=True)
class SignPhrase:
    """A sign takes any numeral, including zero and already signed numerals."""

    head: Lexeme
    complement: Numeral

    def __post_init__(self):
        if self.head not in SIGNS:
            raise ValueError("expected más or menos")
        if not isinstance(self.complement, (SignPhrase, ModifiedNumeral)):
            _require_unsigned(self.complement)


@dataclass(frozen=True)
class ModifiedNumeral:
    """A polarity adjective modifies the whole numeral, which is the head."""

    adjective: Lexeme
    head: UnsignedNumeral
    preposed: bool = field(default=False, kw_only=True)

    def __post_init__(self):
        if self.adjective not in SIGN_ADJECTIVES:
            raise ValueError("expected positivo or negativo")
        if not isinstance(self.preposed, bool):
            raise TypeError("preposed must be a boolean")
        _require_unsigned(self.head)


Numeral = UnsignedNumeral | SignPhrase | ModifiedNumeral
LexicalTree = Numeral


def with_marker(marker: Optional[Lexeme], magnitude: UnsignedNumeral, *, preposed: bool = False) -> LexicalTree:
    """Only an adjective has a choice of position relative to the numeral."""
    if marker in SIGN_ADJECTIVES:
        return ModifiedNumeral(marker, magnitude, preposed=preposed)
    if preposed:
        raise ValueError("only an adjective can be preposed")
    return magnitude if marker is None else SignPhrase(marker, magnitude)
