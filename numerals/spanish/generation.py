"""Build Spanish phrases from a requested integer and scale vocabulary."""

from collections.abc import Iterator, Mapping
from typing import Optional

from .._validation import check_magnitude
from .lexicon import CARDINALS, MIL, MINUS, NEGATIVE_MARKERS, Lexeme
from .scales import MILLARDO, Scale, inventory
from .syntax import (
    LexicalTree,
    NumeralPhrase,
    TensCompound,
    UnsignedNumeral,
    with_marker,
)


def generate(n: int, *, scale: type[Scale] | Mapping[int, Lexeme] = Scale,
             millardo: Optional[bool] = None, negative: Lexeme = MINUS,
             marker: Optional[Lexeme] = None, preposed: bool = False) -> Iterator[LexicalTree]:
    """An explicit marker overrides the negative preference. Only adjectives can move."""
    heads = inventory(scale)
    if millardo is not None and not isinstance(millardo, bool):
        raise TypeError("millardo must be a boolean")
    if millardo and MILLARDO not in heads:
        raise ValueError("the selected scale does not include millardo")
    units = sorted((u for u in heads if u >= 1000), reverse=True)
    ordinary = [u for u in units if u != MILLARDO]
    check_magnitude(n, max(ordinary) * 10**6)
    if marker is None and n < 0:
        marker = negative
    if n != 0 and (marker in NEGATIVE_MARKERS) != (n < 0):
        raise ValueError("marker disagrees with the number")
    if not isinstance(preposed, bool):
        raise TypeError("preposed must be a boolean")

    def build(value: int, available: list[int]) -> UnsignedNumeral:
        if value in CARDINALS:
            return CARDINALS[value]
        if value < 100:
            tens, ones = divmod(value, 10)
            return TensCompound(CARDINALS[tens * 10], CARDINALS[ones])
        if value < 1000:
            hundreds, remainder = divmod(value, 100)
            return NumeralPhrase(None, CARDINALS[hundreds * 100], build(remainder, available))
        unit = next(u for u in available if u <= value)
        q, r = divmod(value, unit)
        head = heads[unit]
        pre_head = None if head == MIL and q == 1 else build(q, available)
        return NumeralPhrase(pre_head, head, build(r, available) if r else None)

    def signed(available: list[int]) -> LexicalTree:
        phrase = build(abs(n), available)
        return with_marker(marker, phrase, preposed=preposed)

    first = signed(units if millardo else ordinary)
    yield first
    if millardo is None and MILLARDO in heads and abs(n) >= MILLARDO:
        alternative = signed(units)
        if alternative != first:
            yield alternative
