"""Japanese script preferences and per-utterance counter contexts."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Optional

from ..analysis import JapaneseAnalysis, analyse_japanese
from ..expressions import Expr, evaluate
from ..interpretation.japanese import interpret
from ..japanese.phonemic import hiragana, realise_tree, realise_trees
from ..japanese.realisation import (
    LexicalTree,
    generate,
    lexeme_count,
    syllable_count,
)
from ..preferences import Preference


def decompositions(n: int) -> Iterator[Expr]:
    for phrase in generate(n):
        yield interpret(phrase)


def _phrases(source: int | Expr, context: str) -> Iterator[LexicalTree]:
    if isinstance(source, int):
        yield from generate(source, context=context)
        return
    for phrase in generate(evaluate(source), context=context):
        if interpret(phrase) != source:
            raise ValueError("incompatible tree for this grammar, use regroup(tree, units) first")
        yield phrase


def lexicalise(tree: Expr, *, context: str = "number") -> LexicalTree:
    """Keep an explicit grouping only if Japanese licenses it."""
    return next(_phrases(tree, context))


def fewest_lexemes(tree: Expr | LexicalTree) -> int:
    return -lexeme_count(lexicalise(tree) if isinstance(tree, Expr) else tree)


def fewest_syllables(tree: Expr | LexicalTree) -> int:
    return -syllable_count(lexicalise(tree) if isinstance(tree, Expr) else tree)


@dataclass(frozen=True, kw_only=True)
class Writer:
    """Choose a script once and supply the counter context for each numeral."""

    kanji: bool = False
    preference: Optional[Preference] = None

    def __post_init__(self):
        if not isinstance(self.kanji, bool):
            raise TypeError("kanji must be a boolean")
        if self.preference is not None and not callable(self.preference):
            raise TypeError("preference must be callable")

    def _analyses(self, source: int | Expr, context: str) -> Iterator[JapaneseAnalysis]:
        for phrase in _phrases(source, context):
            tree = source if isinstance(source, Expr) else interpret(phrase)
            for realised in realise_trees(phrase):
                yield analyse_japanese(phrase, tree, kanji=self.kanji, realised_tree=realised)

    def analyse(self, source: int | Expr, *, context: str = "number") -> JapaneseAnalysis:
        return next(self._analyses(source, context))

    def analyse_all(self, source: int | Expr, *, context: str = "number") -> tuple[JapaneseAnalysis, ...]:
        return tuple(self._analyses(source, context))

    def spell(self, source: int | Expr, *, context: str = "number") -> str:
        phrase = next(_phrases(source, context))
        return phrase.kanji if self.kanji else hiragana(realise_tree(phrase))


def analyse_all(source: int | Expr, *, context: str = "number", kanji: bool = False,
                preference: Optional[Preference] = None) -> tuple[JapaneseAnalysis, ...]:
    """Return every pronunciation in default-first order."""
    return Writer(kanji=kanji, preference=preference).analyse_all(source, context=context)


def analyse(source: int | Expr, *, context: str = "number", kanji: bool = False,
            preference: Optional[Preference] = None) -> JapaneseAnalysis:
    """Analyse one numeral with the requested script and counter context."""
    return Writer(kanji=kanji, preference=preference).analyse(source, context=context)


def spell(source: int | Expr, *, context: str = "number", kanji: bool = False,
          preference: Optional[Preference] = None) -> str:
    """Return the Japanese reading in hiragana, or its spelling with kanji=True."""
    return Writer(kanji=kanji, preference=preference).spell(source, context=context)
