"""English constituent structure. Scale inventories are supplied by the caller."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .lexicon import (
    CARDINAL_WORDS,
    COUNTING_HEADS,
    DIGIT_WORDS,
    DOZEN,
    NON_HEADS,
    ONE,
    SCORE,
    SCORE_REMAINDERS,
    SIGN_ADJECTIVES,
    SIGNS,
    TENS_WORDS,
    ZERO,
    A,
    CardinalLexeme,
    Lexeme,
    OrdinalLexeme,
)


@dataclass(frozen=True)
class TensCompound:
    """e.g. "twenty one"."""

    tens: Lexeme
    units: Lexeme

    def __post_init__(self):
        if self.tens not in TENS_WORDS or self.units not in DIGIT_WORDS or self.units == ZERO:
            raise ValueError("a tens compound requires a tens word and a nonzero unit")


def _require_head(head: Lexeme) -> None:
    if (not isinstance(head, Lexeme) or isinstance(head, (CardinalLexeme, OrdinalLexeme))
            or head in NON_HEADS):
        raise ValueError("expected a scale head")


@dataclass(frozen=True)
class HalfPhrase:
    """A unit with an optional whole part, e.g. 'half a dozen' or 'two and a half thousand'."""

    head: Lexeme
    whole: Optional[UnsignedNumeral] = None

    def __post_init__(self):
        _require_head(self.head)
        if self.whole is not None:
            _require_nonzero(self.whole)


@dataclass(frozen=True)
class NumeralPhrase:
    """In "five hundred and six", "five" and "six" depend on the head "hundred"."""

    pre_head: UnsignedNumeral
    head: Lexeme
    post_head: Optional[UnsignedNumeral] = None

    @classmethod
    def grouped(cls, count: UnsignedNumeral, head: Lexeme,
                post_head: Optional[UnsignedNumeral] = None) -> NumeralPhrase:
        """Use the article for a single group by default."""
        if head not in COUNTING_HEADS:
            raise ValueError("expected a counting unit")
        return cls(A if count == ONE else count, head, post_head)

    @classmethod
    def dozens(cls, count: UnsignedNumeral) -> NumeralPhrase:
        return cls.grouped(count, DOZEN)

    def __post_init__(self):
        _require_head(self.head)
        if self.head in COUNTING_HEADS:
            if self.post_head is not None and (self.head != SCORE or self.post_head not in SCORE_REMAINDERS):
                raise ValueError("only score accepts a remainder from one to nineteen")
            if self.pre_head == A:
                return
        _require_nonzero(self.pre_head)
        if self.post_head is not None:
            _require_nonzero(self.post_head)


@dataclass(frozen=True)
class PostposedHalfPhrase:
    """In 'a dozen and a half', the final half takes its unit from 'a dozen'."""

    whole: NumeralPhrase

    def __post_init__(self):
        if not isinstance(self.whole, NumeralPhrase) or self.whole.post_head is not None:
            raise ValueError("expected a whole number of units before 'and a half'")

    @property
    def head(self) -> Lexeme:
        return self.whole.head


UnsignedNumeral = Lexeme | TensCompound | NumeralPhrase | HalfPhrase | PostposedHalfPhrase


def _require_unsigned(part: UnsignedNumeral) -> None:
    if isinstance(part, Lexeme) and part in CARDINAL_WORDS:
        return
    if not isinstance(part, (TensCompound, NumeralPhrase, HalfPhrase, PostposedHalfPhrase)):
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
            raise ValueError("expected plus or minus")
        if not isinstance(self.complement, (SignPhrase, ModifiedNumeral)):
            _require_unsigned(self.complement)


@dataclass(frozen=True)
class ModifiedNumeral:
    """A polarity adjective modifies the whole numeral, which is the head."""

    adjective: Lexeme
    head: UnsignedNumeral

    def __post_init__(self):
        if self.adjective not in SIGN_ADJECTIVES:
            raise ValueError("expected positive or negative")
        _require_unsigned(self.head)


Numeral = UnsignedNumeral | SignPhrase | ModifiedNumeral


def with_marker(marker: Optional[Lexeme], magnitude: UnsignedNumeral) -> Numeral:
    """Use the same lexical distinction in generation and recognition."""
    if marker is None:
        return magnitude
    if marker in SIGN_ADJECTIVES:
        return ModifiedNumeral(marker, magnitude)
    return SignPhrase(marker, magnitude)


def is_ordinal_base(phrase: Numeral) -> bool:
    """Exclude halves and counting groups even when nested in a larger numeral."""
    match phrase:
        case Lexeme():
            return phrase in CARDINAL_WORDS
        case TensCompound():
            return True
        case SignPhrase(_, magnitude) | ModifiedNumeral(_, magnitude):
            return is_ordinal_base(magnitude)
        case NumeralPhrase(pre_head, head, post_head):
            return (head not in COUNTING_HEADS and is_ordinal_base(pre_head)
                    and (post_head is None or is_ordinal_base(post_head)))
        case _:
            return False


@dataclass(frozen=True)
class OrdinalPhrase:
    """Ordinality applies to the entire numeral, including any sign."""

    base: Numeral

    def __post_init__(self):
        if not is_ordinal_base(self.base):
            raise ValueError("expected an ordinary numeral as the ordinal base")


DIGIT_CONTEXTS = ("digits", "pairs", "year")


@dataclass(frozen=True)
class SequencePhrase:
    parts: tuple[LexicalTree, ...]

    def __post_init__(self):
        if not isinstance(self.parts, tuple) or len(self.parts) < 2:
            raise ValueError("a sequence needs at least two parts")
        if not all(isinstance(part, (UnsignedNumeral, SequencePhrase)) and not isinstance(part, OrdinalLexeme)
                   for part in self.parts):
            raise ValueError("expected unsigned numeral or sequence parts")


LexicalTree = Numeral | OrdinalPhrase | SequencePhrase
