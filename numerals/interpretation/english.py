"""Interpret English numeral constituents under a choice of scale."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Optional

from ..analysis import EnglishAnalysis
from ..english.lexicon import (
    CARDINAL_WORDS,
    COUNTING_HEADS,
    DOZEN,
    GROSS,
    GROUP_HEADS,
    GROUP_SIZES,
    MINUS,
    MYRIAD,
    NEGATIVE_MARKERS,
    OH,
    PLUS,
    SCORE,
    SCORE_REMAINDERS,
    VALUES,
    A,
    Lexeme,
)
from ..english.scales import SCALE, Scale, ShortScale, scale_heads
from ..english.syntax import (
    HalfPhrase,
    LexicalTree,
    ModifiedNumeral,
    Numeral,
    NumeralPhrase,
    OrdinalPhrase,
    PostposedHalfPhrase,
    SequencePhrase,
    SignPhrase,
    TensCompound,
    UnsignedNumeral,
    with_marker,
)
from ..expressions import Add, Atom, Expr, Half, Mul, Neg, Pos, compose, evaluate
from ..reading import NumberSequence, Reading

if TYPE_CHECKING:
    from ..parsing.recognition import Match

# Keep the shared decimal notation for a lexical atom such as ELEVEN.
# This internal bracketing says nothing about its English constituents.
_MEANINGS = {word: compose(value, (10,)) for word, value in VALUES.items()}
LEXICON = {_MEANINGS[word]: word for word in CARDINAL_WORDS}
DOZEN_SIZE = GROUP_SIZES[DOZEN]
SCORE_SIZE = GROUP_SIZES[SCORE]
GROSS_SIZE = GROUP_SIZES[GROSS]
MYRIAD_SIZE = GROUP_SIZES[MYRIAD]
_UNITS = {word: n for n, word in SCALE.items()}


def interpret(phrase: Numeral | OrdinalPhrase, *, scale: type[Scale] = ShortScale) -> Expr:
    """Project a phrase onto the arithmetic expressions shared by the languages."""
    heads = scale_heads(scale)
    units = _UNITS if scale is ShortScale else {head: n for n, head in heads.items()}
    return _interpret(phrase, units)


def reading_for_phrase(phrase: LexicalTree) -> Reading:
    """Keep each group intact, interpreting 'oh' as zero in a reading."""
    if isinstance(phrase, SequencePhrase):
        return NumberSequence(tuple(map(reading_for_phrase, phrase.parts)))
    if phrase == OH:
        return Atom(0)
    return interpret(phrase)


def _unit(head: Lexeme, units: Mapping[Lexeme, int]) -> Atom:
    if head in GROUP_SIZES:
        return Atom(GROUP_SIZES[head])
    if head not in units:
        raise ValueError(f"unknown scale head {head.lemma!r}")
    return Atom(units[head])


def _interpret(phrase: Numeral | OrdinalPhrase, units: Mapping[Lexeme, int]) -> Expr:
    match phrase:
        case OrdinalPhrase(base):
            return _interpret(base, units)
        case Lexeme():
            if phrase not in _MEANINGS:
                raise ValueError(f"no independent cardinal meaning for {phrase.lemma!r}")
            return _MEANINGS[phrase]
        case TensCompound(tens, ones):
            return Add(_MEANINGS[tens], _MEANINGS[ones])
        case PostposedHalfPhrase(whole):
            return Add(_interpret(whole, units), Half(_unit(whole.head, units)))
        case HalfPhrase(head, whole):
            unit = _unit(head, units)
            if whole is None:
                return Half(unit)
            return Add(Mul(_interpret(whole, units), unit), Half(unit))
        case NumeralPhrase(pre_head, head, post_head):
            count = Atom(1) if pre_head == A else _interpret(pre_head, units)
            product = Mul(count, _unit(head, units))
            return product if post_head is None else Add(product, _interpret(post_head, units))
        case SignPhrase(marker, body) | ModifiedNumeral(marker, body):
            magnitude = _interpret(body, units)
            return Neg(magnitude) if marker in NEGATIVE_MARKERS else Pos(magnitude)
        case SequencePhrase():
            raise ValueError("a sequence has no single cardinal denotation")
        case _:
            raise TypeError("expected an English numeral or ordinal phrase")


def denote(phrase: Numeral | OrdinalPhrase, *, scale: type[Scale] = ShortScale) -> int:
    """Return the integer representing a quantity or an ordinal position."""
    return evaluate(interpret(phrase, scale=scale))


def analyse_match(match: Match[Numeral | OrdinalPhrase]) -> Optional[EnglishAnalysis]:
    phrase = match.phrase
    result = EnglishAnalysis(interpret(phrase), match.lexemes, match.text, match.changes, lexical_tree=phrase)
    # An in-range count can exceed the scale limit once grouped into dozens, etc.
    if isinstance(phrase, (NumeralPhrase, HalfPhrase, PostposedHalfPhrase)) and phrase.head in COUNTING_HEADS:
        if result.value >= max(SCALE) * 1000:
            return None
    return result


def has_half(tree: int | Expr) -> bool:
    while isinstance(tree, (Pos, Neg)):
        tree = tree.operand
    return isinstance(tree, Half) or (isinstance(tree, Add) and isinstance(tree.right, Half))


def fits_sequence(reading: NumberSequence, context: str) -> bool:
    """Check the supplied boundaries without flattening or regrouping the sequence."""
    def digit(part: Reading) -> bool:
        return isinstance(part, Atom) and part.value < 10

    def pair(part: Reading) -> bool:
        if isinstance(part, NumberSequence):
            return len(part.parts) == 2 and part.parts[0] == Atom(0) and digit(part.parts[1])
        return 10 <= evaluate(part) < 100

    parts = reading.parts
    if context == "digits":
        return all(map(digit, parts))
    if context not in ("pairs", "year"):
        return False
    # A single padded pair such as "oh one" has no outer sequence.
    if pair(reading):
        return True
    if context == "year":
        return len(parts) == 2 and (digit(parts[0]) or pair(parts[0])) and pair(parts[1])
    # Pairs align from the left, so only the last group may be a single digit.
    return all(map(pair, parts[:-1])) and (digit(parts[-1]) or pair(parts[-1]))


def fits_position(tree: Expr, context: str) -> bool:
    """A whole cardinal filling one digit, pair or year must fit its width."""
    if isinstance(tree, (Neg, Pos)) or has_half(tree):
        return False
    return evaluate(tree) < {"digits": 10, "pairs": 100, "year": 10_000}[context]


def counting_unit(tree: int | Expr) -> Optional[int]:
    """Identify the unit grouping the count, including half dozens and scores with a remainder."""
    match tree:
        case Mul(_, Atom(unit)) if unit in GROUP_HEADS:
            return unit
        case Add(Mul(_, Atom(unit)), rest) if unit == SCORE_SIZE and LEXICON.get(rest) in SCORE_REMAINDERS:
            return unit
        case Half(Atom(unit)) if unit == DOZEN_SIZE:
            return unit
        case Add(Mul(_, Atom(unit)), Half(Atom(other))) if unit == other == DOZEN_SIZE:
            return unit
    return None


def signed_phrase(sign: Pos | Neg, body: Numeral, negative: Lexeme = MINUS) -> Numeral:
    """Only the innermost sign can be realised as an adjective."""
    if isinstance(body, (NumeralPhrase, HalfPhrase, PostposedHalfPhrase)) and body.head in COUNTING_HEADS:
        raise ValueError("expected an unsigned count")
    if isinstance(sign, Pos):
        return SignPhrase(PLUS, body)
    if isinstance(body, (SignPhrase, ModifiedNumeral)):
        return SignPhrase(MINUS, body)
    return with_marker(negative, body)


def phrase_for_expression(tree: Expr, scale: Mapping[int, Lexeme]) -> Numeral:
    """Decode explicit arithmetic inputs for the legacy lexicalise interface."""
    if isinstance(tree, Mul):
        unit = counting_unit(tree)
        if unit is not None and unit not in scale:
            return NumeralPhrase.grouped(_magnitude(tree.left, scale), GROUP_HEADS[unit])
    if isinstance(tree, (Pos, Neg)):
        return signed_phrase(tree, phrase_for_expression(tree.operand, scale))
    return _magnitude(tree, scale)


def _half_head(unit: int, scale: Mapping[int, Lexeme]) -> Lexeme:
    if unit == DOZEN_SIZE:
        return DOZEN
    if unit not in scale:
        raise ValueError(f"unknown scale unit {unit}")
    return scale[unit]


def _magnitude(tree: Expr, scale: Mapping[int, Lexeme]) -> UnsignedNumeral:
    """Match a whole constituent before descending into its children."""
    if tree in LEXICON:
        return LEXICON[tree]
    match tree:
        case Half(Atom(unit)):
            return HalfPhrase(_half_head(unit, scale))
        case Add(Mul(q, Atom(unit)), Half(Atom(other))):
            if unit != other:
                raise ValueError("the whole and half must share a unit")
            whole = _magnitude(q, scale)
            if unit == DOZEN_SIZE:
                from ..english.generation import mixed_dozen_phrases
                return mixed_dozen_phrases(whole)[0]
            return HalfPhrase(_half_head(unit, scale), whole)
        case Add(Mul(_, Atom(10)) as tens, ones):
            return TensCompound(LEXICON[tens], LEXICON[ones])
        case Add(Mul(q, Atom(unit)), rest):
            if unit == SCORE_SIZE and unit not in scale:
                return NumeralPhrase.grouped(_magnitude(q, scale), SCORE, _magnitude(rest, scale))
            return NumeralPhrase(_magnitude(q, scale), scale[unit], _magnitude(rest, scale))
        case Mul(q, Atom(unit)):
            return NumeralPhrase(_magnitude(q, scale), scale[unit])
        case _:
            raise ValueError("unrecognised English constituent")
