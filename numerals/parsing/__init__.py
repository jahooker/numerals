"""Normalise numeral strings and resolve readings from the selected grammar."""

from __future__ import annotations

from collections.abc import Iterable
from importlib import import_module
from typing import TYPE_CHECKING, Optional, TypeVar
from unicodedata import normalize

from .._languages import get_language

if TYPE_CHECKING:
    from .. import english, japanese, spanish
    from ..analysis import Analysis, ReadingAnalysis
    from ..expressions import Expr
    from ..reading import Reading

__all__ = ["AmbiguousNumeralError", "ParseError", "parse", "parse_all", "parse_reading", "parse_all_readings", "recognise"]


class ParseError(ValueError):
    """The requested grammar did not yield a unique tree."""


class AmbiguousNumeralError(ParseError):
    """The analyses disagree about the structure."""

    def __init__(self, analyses: tuple[Analysis, ...] | tuple[ReadingAnalysis, ...], *,
                 lookup: str = "parse_all"):
        self.analyses = analyses
        super().__init__(f"multiple numeral trees, use {lookup}() or specify the context")


def _normalise(text: str) -> str:
    if not isinstance(text, str):
        raise TypeError("expected a numeral string")
    return " ".join(normalize("NFC", text.lower()).split())


def _matches(text: str, language: str, **options: Optional[str | bool]):
    text = _normalise(text)
    package = get_language(language)
    candidates = import_module(".parsing", package.__name__).candidates
    return candidates(text, **options)


_Result = TypeVar("_Result")


def _distinct(results: Iterable[_Result]) -> tuple[_Result, ...]:
    """Treat trees too deep to render, interpret or hash as unsupported input."""
    try:
        return tuple(dict.fromkeys(results))
    except RecursionError:
        return ()


def recognise(text: str, language: str, **options: Optional[str | bool]) -> tuple[
        english.Numeral | english.OrdinalPhrase | spanish.LexicalTree | japanese.LexicalTree, ...]:
    """Recover distinct phrases before applying any constraints on their values."""
    return _distinct(match.phrase for match in _matches(text, language, **options))


def parse_all(text: str, language: str, **options: Optional[str | bool]) -> tuple[Analysis, ...]:
    """Interpret complete matches, keeping only readings within the supported range."""
    matches = _matches(text, language, **options)
    name = get_language(language).__name__.split(".")[-1]
    interpreter = import_module(f"..interpretation.{name}", __name__)
    results = (interpreter.analyse_match(match) for match in matches)
    return _distinct(result for result in results if result is not None)


def parse(text: str, language: str, **options: Optional[str | bool]) -> Expr:
    """Require one distinct tree. Different readings can share a tree."""
    analyses = parse_all(text, language, **options)
    if not analyses:
        raise ParseError(f"invalid {language} numeral for the requested grammar: {text!r}")
    tree = analyses[0].tree
    if any(a.tree != tree for a in analyses):
        raise AmbiguousNumeralError(analyses)
    return tree


def parse_all_readings(text: str, language: str, *,
                       context: Optional[str] = None) -> tuple[ReadingAnalysis, ...]:
    """Return distinct English reading analyses, inferring the context if omitted."""
    from ..analysis import ReadingAnalysis
    from ..english.parsing import reading_phrases
    from ..english.realisation import linearise
    from ..english.syntax import DIGIT_CONTEXTS
    from ..expressions import Expr
    from ..interpretation.english import fits_position, reading_for_phrase

    text = _normalise(text)
    if language != "en":
        raise ValueError("structured readings are currently available only for English")
    if context is not None:
        if not isinstance(context, str):
            raise TypeError("context must be a string")
        if context not in ("number", *DIGIT_CONTEXTS):
            raise ValueError(f"unknown English context {context!r}")
    matches = {}
    for phrase in _distinct(reading_phrases(text, context)):
        reading = reading_for_phrase(phrase)
        if context == "year" and isinstance(reading, Expr) and not fits_position(reading, context):
            continue
        if reading not in matches:
            lexemes = tuple(word.lemma for word in linearise(phrase))
            matches[reading] = ReadingAnalysis(reading, phrase, lexemes, text)
    return tuple(matches.values())


def parse_reading(text: str, language: str, *, context: Optional[str] = None) -> Reading:
    """Require one reading tree, even when distinct groupings give the same digits."""
    analyses = parse_all_readings(text, language, context=context)
    if not analyses:
        raise ParseError(f"invalid {language} reading for the requested grammar: {text!r}")
    if len(analyses) > 1:
        raise AmbiguousNumeralError(analyses, lookup="parse_all_readings")
    return analyses[0].reading
