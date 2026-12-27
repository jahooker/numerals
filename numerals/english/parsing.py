"""Recognise English signs, ordinal endings, spellings and alternative word orders."""

import re
from collections.abc import Iterator
from typing import Optional

from ..parsing.recognition import Match, flags, split_signs
from .lexicon import (
    AND,
    CARDINAL_WORDS,
    COUNTING_HEADS,
    DIGIT_NAMES,
    DIGIT_WORDS,
    DOZEN,
    HALF,
    HUNDRED,
    OH,
    ONE,
    PLURALS,
    SCORE,
    SIGN_ADJECTIVES,
    SIGNS,
    TEEN_WORDS,
    TENS_WORDS,
    A,
    Lexeme,
)
from .realisation import ordinal_form, realise, render
from .scales import SCALE
from .syntax import (
    HalfPhrase,
    LexicalTree,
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

_CARDINALS = (*CARDINAL_WORDS, *SCALE.values())
_FORMS = {word.lemma: word for word in (*_CARDINALS, A, *COUNTING_HEADS, HALF)}
_FORMS.update({form: head for head, form in PLURALS.items()})
_ORDINALS = {ordinal_form(word): word.lemma for word in _CARDINALS}
_SIGNS = {word.lemma: word for word in SIGNS}
_ADJECTIVES = {word.lemma: word for word in SIGN_ADJECTIVES}
_HEADS = {word: unit for unit, word in SCALE.items()}
_FUSED_SCORE = re.compile(r"(?<=\w)score\b")


def _phrase(words: list[Lexeme], inverted: bool, *, independent: bool = True) -> UnsignedNumeral:
    """A complete count can use 'fifteen hundred'. A block within a count cannot."""
    head = max((word for word in words if word in _HEADS), key=_HEADS.__getitem__, default=None)
    if head is None:
        if len(words) == 1 and words[0] in CARDINAL_WORDS:
            return words[0]
        if len(words) == 2:
            a, b = words
            return TensCompound(b, a) if inverted else TensCompound(a, b)
        raise ValueError("expected a cardinal constituent")
    if words.count(head) != 1:
        raise ValueError("repeated scale head")
    i = words.index(head)
    pre_head = _block(words[:i], inverted)
    if head == HUNDRED and not independent and pre_head not in DIGIT_WORDS:
        raise ValueError("a nested hundred requires a single digit")
    post_head = _phrase(words[i + 1:], inverted, independent=False) if i + 1 < len(words) else None
    return NumeralPhrase(pre_head, head, post_head)


def _block(words: list[Lexeme], inverted: bool) -> UnsignedNumeral:
    """The pre-head dependent of a short-scale head is at most a hundreds phrase."""
    if any(word in _HEADS and word != HUNDRED for word in words):
        raise ValueError("expected a single short-scale block")
    return _phrase(words, inverted, independent=False)


def _count(words: list[Lexeme], inverted: bool) -> UnsignedNumeral:
    return A if words == [A] else _phrase(words, inverted)


def _magnitude(words: list[Lexeme], inverted: bool) -> UnsignedNumeral:
    """Recognise grouping only around a complete count."""
    match words:
        case [half, article, head] if (half, article) == (HALF, A):
            if head == DOZEN or (head in _HEADS and head != HUNDRED):
                return HalfPhrase(head)
        case [*pre_head, head, article, half] if (head, article, half) == (DOZEN, A, HALF):
            count = _count(pre_head, inverted)
            if count != ONE:
                return PostposedHalfPhrase(NumeralPhrase(count, head))
        case [*whole, article, half, head] if (article, half) == (A, HALF):
            if head == DOZEN:
                return HalfPhrase(head, _phrase(whole, inverted))
            if head in _HEADS and head != HUNDRED:
                return HalfPhrase(head, _block(whole, inverted))
        case [*pre_head, head, post_head] if head == SCORE:
            return NumeralPhrase(_count(pre_head, inverted), head, post_head)
        case [*pre_head, head] if head in COUNTING_HEADS:
            return NumeralPhrase(_count(pre_head, inverted), head)
    return _phrase(words, inverted)


def candidates(text: str, *, ordinal: Optional[bool] = None,
               inverted: Optional[bool] = None, fuse_score: Optional[bool] = None,
               context: Optional[str] = None) -> Iterator[Match[Numeral | OrdinalPhrase]]:
    ordinals = flags(ordinal, "ordinal")
    orders = flags(inverted, "inverted")
    if ordinal and inverted:
        raise ValueError("inverted order is supported for cardinals only")
    if context not in (None, "number", "things"):
        raise ValueError(f"unknown English cardinal context {context!r}")
    if context == "things" and ordinal:
        raise ValueError("counting things requires a cardinal count")
    # Recover the word boundary before parsing. Rendering checks the original spelling.
    spaced, joins = _FUSED_SCORE.subn(" score", text)
    if fuse_score is None:
        fuse_score = bool(joins)
    elif not isinstance(fuse_score, bool):
        raise TypeError("fuse_score must be a boolean")
    signs, words = split_signs(spaced.replace("-", " ").split(), _SIGNS)
    adjective = _ADJECTIVES.get(words[0]) if words else None
    if adjective is not None:
        words = words[1:]
    if not words:
        return
    is_ordinal = words[-1] in _ORDINALS
    if is_ordinal not in ordinals:
        return
    if is_ordinal:
        words[-1] = _ORDINALS[words[-1]]
    try:
        tokens = [_FORMS[w] for w in words if w != AND.lemma]
    except KeyError:
        return
    grouped = any(word in COUNTING_HEADS for word in tokens)
    if context is None:
        context = "things" if grouped else "number"
    if grouped and context != "things":
        return
    if context == "things" and (signs or adjective is not None or is_ordinal):
        return
    for order in orders:
        if order and is_ordinal:
            continue
        try:
            magnitude = _magnitude(tokens, order)
            base = with_marker(adjective, magnitude)
            for sign in reversed(signs):
                base = SignPhrase(sign, base)
            phrase = OrdinalPhrase(base) if is_ordinal else base
            lemmas, surface, changes = render(phrase, inverted=order, fuse_score=fuse_score)
        except ValueError:
            continue
        if surface == text:
            yield Match(phrase, lemmas, surface, changes)


# A hyphen joins a single cardinal group. Spaces separate sequence members.
_DIGITS = frozenset(DIGIT_NAMES.values())
_GROUPS: dict[str, Lexeme | TensCompound] = {
    word.lemma: word for word in (*_DIGITS, *TEEN_WORDS, *TENS_WORDS)
}
for tens in TENS_WORDS:
    for unit in DIGIT_WORDS[1:]:
        compound = TensCompound(tens, unit)
        _GROUPS[realise(compound)] = compound


def _sequence(parts: list[LexicalTree]) -> LexicalTree:
    return parts[0] if len(parts) == 1 else SequencePhrase(tuple(parts))


def _paired_phrase(parts: list[LexicalTree], *, year: bool) -> Optional[LexicalTree]:
    """Pairs align from the left, years from the right. Only 'oh' can pad a pair."""
    groups: list[LexicalTree] = []
    i = 0
    if year:
        width = sum(1 if part in _DIGITS else 2 for part in parts)
        if width > 4:
            return None
        if width % 2:
            if parts[0] not in _DIGITS:
                return None
            groups.append(parts[0])
            i = 1
    while i < len(parts):
        first = parts[i]
        i += 1
        if first not in _DIGITS or (i == len(parts) and not year):
            groups.append(first)
        elif first == OH and i < len(parts) and parts[i] in _DIGITS:
            groups.append(SequencePhrase((first, parts[i])))
            i += 1
        else:
            return None
    return _sequence(groups)


def reading_phrases(text: str, context: Optional[str]) -> Iterator[LexicalTree]:
    """Recover group boundaries before interpretation or conversion to digits."""
    if context in (None, "number", "year"):
        for match in candidates(text, ordinal=False, inverted=False, context="number"):
            yield match.phrase
    if context == "number" or not text:
        return
    try:
        parts: list[LexicalTree] = [_GROUPS[word] for word in text.split()]
    except KeyError:
        return
    if context in (None, "digits") and all(p in _DIGITS for p in parts):
        yield _sequence(parts)
    if context in (None, "pairs"):
        pairs = _paired_phrase(parts, year=False)
        if pairs is not None:
            yield pairs
    if context in (None, "year"):
        year = _paired_phrase(parts, year=True)
        if isinstance(year, SequencePhrase):  # Whole years were handled above.
            yield year
