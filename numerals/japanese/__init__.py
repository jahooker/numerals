"""Japanese numeral structure, counters and pronunciation."""

from importlib import import_module
from typing import TYPE_CHECKING

from .realisation import (
    CONTEXTS,
    LIMIT,
    UNITS,
    Change,
    Context,
    CounterPhrase,
    Lexeme,
    LexicalTree,
    NegativePhrase,
    NumeralPhrase,
    RealisedTree,
    Selection,
    Surface,
    Tree,
    UnsignedNumeral,
    WordForm,
    generate,
    lexeme_count,
    linearise,
    mora_count,
    orthography,
    realise,
    realise_all,
    syllable_count,
)

if TYPE_CHECKING:
    from ..analysis import JapaneseAnalysis
    from ..interpretation.japanese import JA, denote, interpret
    from ..interpretation.japanese_composition import Composition, Place
    from ..writers.japanese import (
        Writer,
        analyse,
        analyse_all,
        decompositions,
        fewest_lexemes,
        fewest_syllables,
        lexicalise,
        spell,
    )
    from .phonemic import realise_tree, realise_trees

_EXPORTS = {
    ".phonemic": ("realise_tree", "realise_trees"),
    "..analysis": ("JapaneseAnalysis",),
    "..interpretation.japanese_composition": ("Composition", "Place"),
    "..interpretation.japanese": ("JA", "denote", "interpret"),
    "..writers.japanese": (
        "decompositions", "fewest_lexemes", "fewest_syllables", "lexicalise", "Writer", "analyse", "analyse_all", "spell",
    ),
}
_MODULES = {name: module for module, names in _EXPORTS.items() for name in names}
__all__ = [
    "CONTEXTS", "LIMIT", "UNITS", "Change", "Context",
    "CounterPhrase", "Lexeme", "LexicalTree", "NegativePhrase", "NumeralPhrase",
    "RealisedTree", "Tree", "UnsignedNumeral", "WordForm",
    "lexeme_count", "mora_count", "syllable_count", "Selection", "Surface", "generate",
    "linearise", "orthography", "realise", "realise_all", *_MODULES,
]


def __getattr__(name: str):
    if name not in _MODULES:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = import_module(_MODULES[name], __name__)
    value = globals()[name] = getattr(module, name)
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
