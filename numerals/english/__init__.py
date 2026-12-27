"""English numeral structure, interpretation and realisation."""

from importlib import import_module
from typing import TYPE_CHECKING

from .lexicon import ( # isort: skip
    DIGITS, DIGIT_NAMES,
    AND, A, HALF,
    IRREGULAR_ORDINALS,
    PLUS, MINUS,
    POSITIVE, NEGATIVE,
    ZERO, ONE, TWO, THREE,
    FIRST, SECOND, THIRD,
    TEENS, TENS,
    DOZEN, SCORE, GROSS, MYRIAD,
    Lexeme, CardinalLexeme, OrdinalLexeme,
)

if TYPE_CHECKING:
    from ..analysis import EnglishAnalysis
    from ..interpretation.english import LEXICON, denote, interpret
    from ..writers.english import (
        Writer,
        analyse,
        asyndeton,
        minus,
        negative,
        nwise_from_back,
        polysyndeton,
        spell,
        syndeton,
    )
    from ..writers.english_readings import (
        FewestLexemes,
        FewestSyllables,
        ReadingAnalysis,
        alternatives,
        as_hundreds,
        decompositions,
        fewest_lexemes,
        fewest_syllables,
        lexicalise,
        prefer_dozens,
        prefer_gross,
        prefer_halves,
        prefer_hundreds,
        prefer_myriad,
        prefer_score,
        prefer_sequence,
        prefer_year,
        readings,
        year_readings,
    )
    from .generation import generate, generate_ordinals
    from .realisation import (
        Lineariser,
        WordForm,
        inflect,
        lexeme_count,
        linearise,
        ordinal_form,
        orthography,
        realise,
        segments,
        syllable_count,
    )
    from .scales import EN, SCALE, LongScale, Scale, ShortScale
    from .syntax import (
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
        is_ordinal_base,
    )

# Keep a direct import of English syntax independent of arithmetic and parsing.
_EXPORTS = {
    "..analysis": ("EnglishAnalysis",),
    ".generation": ("generate", "generate_ordinals"),
    "..writers.english_readings": (
        "FewestLexemes", "FewestSyllables", "ReadingAnalysis", "alternatives",
        "as_hundreds", "decompositions", "fewest_lexemes", "fewest_syllables", "lexicalise",
        "prefer_dozens", "prefer_gross", "prefer_halves",
        "prefer_hundreds", "prefer_myriad", "prefer_score", "prefer_sequence", "prefer_year",
        "readings", "year_readings",
    ),
    ".realisation": (
        "Lineariser", "WordForm", "inflect", "lexeme_count", "linearise", "ordinal_form", "orthography", "realise",
        "segments", "syllable_count",
    ),
    ".scales": ("EN", "SCALE", "LongScale", "Scale", "ShortScale",),
    "..interpretation.english": ("LEXICON", "denote", "interpret",),
    ".syntax": (
        "HalfPhrase", "LexicalTree", "ModifiedNumeral", "Numeral", "NumeralPhrase", "OrdinalPhrase",
        "PostposedHalfPhrase", "SequencePhrase", "SignPhrase", "TensCompound", "UnsignedNumeral", "is_ordinal_base",
    ),
    "..writers.english": (
        "Writer", "analyse", "asyndeton", "minus", "negative", "nwise_from_back", "polysyndeton",
        "spell", "syndeton",
    ),
}
_MODULES = {name: module for module, names in _EXPORTS.items() for name in names}
__all__ = [
    "A", "AND", "CardinalLexeme", "DIGIT_NAMES", "DIGITS", "DOZEN", "FIRST", "GROSS", "HALF", "IRREGULAR_ORDINALS",
    "Lexeme", "MINUS", "MYRIAD", "NEGATIVE", "ONE", "OrdinalLexeme", "PLUS", "POSITIVE", "SCORE", "SECOND",
    "TEENS", "TENS", "THIRD", "THREE", "TWO", "ZERO", *_MODULES,
]


def __getattr__(name: str):
    if name not in _MODULES:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = import_module(_MODULES[name], __name__)
    value = globals()[name] = getattr(module, name)
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
