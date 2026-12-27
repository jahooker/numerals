"""Recognise Japanese numeral readings across scripts and counter contexts."""

from collections.abc import Iterator
from functools import lru_cache
from typing import NamedTuple, Optional

from ..parsing.recognition import flags
from . import phonemic as ph
from .realisation import (
    CONTEXTS,
    LARGE_UNITS,
    LEXICON,
    MINUS,
    UNITS,
    Context,
    Lexeme,
    LexicalTree,
    NegativePhrase,
    NumeralPhrase,
    UnsignedNumeral,
    attach_counter,
    express_one,
    has_whole_reading,
    realise,
    whole_word,
)

_HEADS = {LEXICON[unit]: unit for unit in UNITS}


_Models = tuple[ph.Analysis, ...]
_KANJI: dict[str, tuple[Lexeme, ...]] = {w.kanji: (w,) for w in LEXICON.values()}
# Each four-digit block has at most three digit-unit pairs and one digit.
_MAX_PARTS = (len(LARGE_UNITS) + 1) * 7 + len(LARGE_UNITS)


def _parts(phrase: LexicalTree, models: _Models) -> Iterator[tuple[str, ...]]:
    """Compile possible local forms. Only a complete tree can license them."""
    if not models:
        yield realise(phrase).parts
    for model in models:
        tree = ph.realise_tree(phrase, analysis=model)
        yield tuple(w.kana for w in tree.words)


@lru_cache(maxsize=5)
def _numeral_forms(models: _Models) -> dict[str, tuple[Lexeme, ...]]:
    # A spelling can suggest more than one lexeme. Keep all preimages.
    forms: dict[str, tuple[Lexeme, ...]] = {}

    def add(text: str, word: Lexeme) -> None:
        entries = forms.get(text, ())
        if word not in entries:
            forms[text] = (*entries, word)

    for word in LEXICON.values():
        add(word.kana, word)
    for left in LEXICON.values():
        for unit in UNITS:
            head = LEXICON[unit]
            for a, b in _parts(NumeralPhrase(left, head), models):
                add(a, left)
                add(b, head)
    return forms


def _segments(text: str, forms: dict[str, tuple[Lexeme, ...]],
              budget: int = _MAX_PARTS) -> Iterator[list[Lexeme]]:
    if not text:
        yield []
        return
    if budget:
        for form, entries in forms.items():
            if text.startswith(form):
                for tail in _segments(text[len(form):], forms, budget - 1):
                    for word in entries:
                        yield [word, *tail]


@lru_cache(maxsize=64)
def _endings(suffix: Lexeme, final: tuple[tuple[int, str], ...],
             models: _Models) -> tuple[tuple[str, Lexeme], ...]:
    # Cache only the pronunciation inputs. Context tables can change at runtime.
    spec = Context(0, suffix, {}, dict(final))
    endings: dict[tuple[str, Lexeme], None] = {}
    for word in LEXICON.values():
        phrase = attach_counter(word, spec)
        for stem, ending in _parts(phrase, models):
            if (stem, ending) != (word.kana, suffix.kana):
                endings[stem + ending, word] = None
    return tuple(endings)


def _tokens(text: str, spec: Optional[Context], kanji: bool,
            models: _Models) -> Iterator[list[Lexeme]]:
    forms = _KANJI if kanji else _numeral_forms(models)
    if spec is None:
        yield from _segments(text, forms)
        return
    suffix = spec.suffix.kanji if kanji else spec.suffix.kana
    if text.endswith(suffix):
        yield from _segments(text.removesuffix(suffix), forms)
    if not kanji:
        for ending, word in _endings(spec.suffix, tuple(spec.final.items()), models):
            if text.endswith(ending):
                for prefix in _segments(text.removesuffix(ending), forms, _MAX_PARTS - 1):
                    yield [*prefix, word]


def _phrase(words: list[Lexeme], *, high: bool = False) -> UnsignedNumeral[Lexeme]:
    """Read one block before a large unit, or one digit before a small unit."""
    head = max((w for w in words if w in _HEADS), key=_HEADS.__getitem__, default=None)
    if head is None:
        if len(words) == 1:
            return words[0]
        raise ValueError("expected a digit")
    unit = _HEADS[head]
    if words.count(head) != 1 or (high and unit in LARGE_UNITS):
        raise ValueError("unexpected unit within a Japanese block")
    i = words.index(head)
    if i == 0:
        if express_one(unit, high):
            raise ValueError("missing 一")
        pre_head = None
    else:
        pre_head = _phrase(words[:i], high=unit in LARGE_UNITS)
        if unit not in LARGE_UNITS and isinstance(pre_head, NumeralPhrase):
            raise ValueError("expected a single digit before a small unit")
        if pre_head == LEXICON[1] and not express_one(unit, high):
            raise ValueError("unexpected 一")
    post_head = _phrase(words[i + 1:], high=high) if i + 1 < len(words) else None
    return NumeralPhrase(pre_head, head, post_head)


def _phrases(text: str, name: str, written: bool, models: _Models) -> Iterator[LexicalTree]:
    """Recognise complete words and productive phrases independently."""
    spec = None if name == "number" else CONTEXTS[name]
    if spec is not None:
        for n, reading in spec.whole.items():
            if not 1 <= n <= spec.maximum or (not written and text != reading):
                continue
            word = whole_word(n, name)
            if not written or text == word.kanji:
                yield word

    minus = MINUS.kanji if written else MINUS.kana
    negative = spec is None and text.startswith(minus)
    unsigned = text.removeprefix(minus) if negative else text
    for tokens in _tokens(unsigned, spec, written, models):
        if LEXICON[0] in tokens and (negative or len(tokens) != 1):
            continue
        try:
            numeral = _phrase(tokens)
        except ValueError:
            continue
        if spec is not None:
            # A lexicalised reading such as はたち blocks the productive form.
            if has_whole_reading(numeral, spec):
                continue
            phrase = attach_counter(numeral, spec)
        elif negative:
            phrase = NegativePhrase(MINUS, numeral)
        else:
            phrase = numeral
        yield phrase


class JapaneseMatch(NamedTuple):
    phrase: LexicalTree
    context: str
    kanji: bool
    derivations: tuple[ph.Derivation, ...] = ()


def _verify(phrase: LexicalTree, text: str, name: str, written: bool,
            models: _Models) -> Iterator[JapaneseMatch]:
    if written and phrase.kanji != text:
        return
    if not models:
        if written or realise(phrase).hiragana == text:
            yield JapaneseMatch(phrase, name, written)
        return

    # Never accept the union of locally plausible pieces. A single model
    # must account for the entire reading, with its actual grammatical joins.
    readings: dict[str, list[ph.Derivation]] = {}
    for model in models:
        tree = ph.realise_tree(phrase, analysis=model)
        kana = ph.hiragana(tree)
        if written or kana == text:
            readings.setdefault(kana, []).append(ph.Derivation(model, tree))
    for explanations in readings.values():
        yield JapaneseMatch(phrase, name, written, tuple(explanations))


def candidates(text: str, *, context: Optional[str] = None,
               kanji: Optional[bool] = None,
               analysis: Optional[str] = None) -> Iterator[JapaneseMatch]:
    """Omit analysis for the original kana path, or select one model or all."""
    models: _Models = ()
    if analysis is not None:
        if not isinstance(analysis, str):
            raise TypeError("analysis must be a string")
        models = tuple(m for m in ph.ANALYSES if analysis in (m, "all"))
        if not models:
            raise ValueError(f"unknown phonemic analysis {analysis!r}")
    contexts = ("number", *CONTEXTS)
    if context is not None:
        if not isinstance(context, str):
            raise TypeError("context must be a string")
        if context not in contexts:
            raise ValueError(f"unknown context {context!r}")
        contexts = (context,)
    for written in flags(kanji, "kanji"):
        for name in contexts:
            for phrase in _phrases(text, name, written, models):
                yield from _verify(phrase, text, name, written, models)
