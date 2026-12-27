"""Japanese integer readings, with an inspectable derivation. Python 3.10+.

Realisation is the process of turning a grammatical structure into its
observable form, whether spoken or written. This module models sound
changes by rewriting kana. The resulting hiragana gives the spelling
of a reading. The optional phonemic module uses the same phrase classes
with WordForm leaves to derive a pronunciation before linearisation.

Consider 六百 (600). In isolation, the readings of 六 and 百 are written
ろく and ひゃく in hiragana. In 六百, the spelling reflects the sound
changes where the two meet.

>>> from numerals.japanese.realisation import analyse
>>> analyse(600).hiragana
'ろっぴゃく'
>>> analyse(3_608).hiragana
'さんぜんろっぴゃくはち'
>>> analyse(3_608).kanji
'三千六百八'
>>> analyse(4, context="month").hiragana
'しがつ'
"""

from __future__ import annotations

import itertools
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Generic, Optional, TypeAlias, TypeVar, final

if TYPE_CHECKING:
    from ..interpretation.japanese_composition import (
        Analysis,
        Composition,
        Place,
        analyse,
        compose,
        lexicalise,
    )

# 1. Japanese units and the range of the vocabulary.

GROUP = 10**4
LARGE_UNITS = (GROUP**3, GROUP**2, GROUP)
UNITS = LARGE_UNITS + (1000, 100, 10)
LIMIT = LARGE_UNITS[0] * GROUP  # exclusive


def _split(n: int) -> tuple[int, int, int]:
    unit = next(u for u in UNITS if u <= n)
    q, r = divmod(n, unit)
    return q, unit, r


def _check(n: int) -> None:
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("expected an integer, excluding bool")
    if abs(n) >= LIMIT:
        raise ValueError(f"magnitude must be below {LIMIT:,} (京)")


# 2. Lexical selection. Store the ordinary reading alongside its spelling.

@dataclass(frozen=True)
class _Node:
    # Selection notes explain a choice without changing lexical identity.
    note: str = field(default="", kw_only=True, compare=False, repr=False)


@dataclass(frozen=True)
@final
class Lexeme(_Node):
    kanji: str
    kana: str

    @property
    def words(self) -> tuple[Lexeme, ...]:
        return (self,)


@dataclass(frozen=True)
@final
class WordForm:
    """One occurrence of a lexeme, with an immutable local derivation."""

    lexeme: Lexeme
    underlying: str
    steps: tuple[tuple[str, str], ...] = ()

    @property
    def kanji(self) -> str:
        return self.lexeme.kanji

    @property
    def note(self) -> str:
        return self.lexeme.note

    @property
    def words(self) -> tuple[WordForm, ...]:
        return (self,)

    @property
    def phonemes(self) -> str:
        return self.steps[-1][1] if self.steps else self.underlying

    def change(self, rule: str, result: str) -> WordForm:
        if result == self.phonemes:
            return self
        return replace(self, steps=self.steps + ((rule, result),))

    @property
    def kana(self) -> str:
        from ._phonemic_kana import read, spell

        return spell(self.phonemes, read(self.lexeme.kana).o_extension)


T = TypeVar("T", Lexeme, WordForm)


class _Phrase(_Node, Generic[T]):
    @property
    def words(self: _Branch[T]) -> tuple[T, ...]:
        return linearise(self)

    @property
    def kanji(self: _Branch[T]) -> str:
        return orthography(self.words)


@dataclass(frozen=True)
@final
class NumeralPhrase(_Phrase[T]):
    """In 十二, 十 is the head and 二 is its post-head dependent."""

    pre_head: UnsignedNumeral[T] | None
    head: T
    post_head: UnsignedNumeral[T] | None = None

    def __post_init__(self) -> None:
        _check_children(self.head, self.pre_head, self.post_head)


UnsignedNumeral: TypeAlias = T | NumeralPhrase[T]


@dataclass(frozen=True)
@final
class CounterPhrase(_Phrase[T]):
    numeral: UnsignedNumeral[T]
    counter: T

    def __post_init__(self) -> None:
        if self.numeral is None:
            raise TypeError("expected a numeral before the counter")
        _check_children(self.counter, self.numeral)


@dataclass(frozen=True)
@final
class NegativePhrase(_Phrase[T]):
    marker: T
    complement: UnsignedNumeral[T]

    def __post_init__(self) -> None:
        if self.complement is None:
            raise TypeError("expected a numeral after the negative marker")
        _check_children(self.marker, self.complement)


_Branch: TypeAlias = NumeralPhrase[T] | CounterPhrase[T] | NegativePhrase[T]
Tree: TypeAlias = T | _Branch[T]
LexicalTree: TypeAlias = Tree[Lexeme]
RealisedTree: TypeAlias = Tree[WordForm]


def _check_children(leaf: T, *children: UnsignedNumeral[T] | None) -> None:
    """Check one level only. Frozen subtrees have already checked their children."""
    if not isinstance(leaf, (Lexeme, WordForm)):
        raise TypeError("expected a Japanese leaf")
    for child in children:
        if child is None:
            continue
        other = child.head if isinstance(child, NumeralPhrase) else child
        if type(other) is not type(leaf):
            raise TypeError("expected an unsigned numeral with the same leaf type")


MINUS = Lexeme("−", "まいなす")
LEXICON = {
    0: Lexeme("零", "れい"),
    1: Lexeme("一", "いち"),
    2: Lexeme("二", "に"),
    3: Lexeme("三", "さん"),
    4: Lexeme("四", "よん"),
    5: Lexeme("五", "ご"),
    6: Lexeme("六", "ろく"),
    7: Lexeme("七", "なな"),
    8: Lexeme("八", "はち"),
    9: Lexeme("九", "きゅう"),
    10: Lexeme("十", "じゅう"),
    100: Lexeme("百", "ひゃく"),
    1000: Lexeme("千", "せん"),
    GROUP: Lexeme("万", "まん"),
    GROUP**2: Lexeme("億", "おく"),
    GROUP**3: Lexeme("兆", "ちょう"),
}
_FINAL_DIGITS = {word.kanji: n % 10 for n, word in LEXICON.items()}


def express_one(unit: int, high: bool) -> bool:
    """Use 一 before large units and before 千 within a higher block, as in 一千万."""
    return unit in LARGE_UNITS or (high and unit == 1000)


def _numeral(n: int, *, high: bool = False) -> UnsignedNumeral[Lexeme]:
    if n < 10:
        return LEXICON[n]
    q, unit, r = _split(n)
    pre_head = None
    if q != 1 or express_one(unit, high):
        pre_head = _numeral(q, high=unit in LARGE_UNITS)
    post_head = _numeral(r, high=high) if r else None
    return NumeralPhrase(pre_head, LEXICON[unit], post_head)


# A context can select a whole word (二十歳) or just a final digit (十四人).
# Both choices precede the sound rules.
@dataclass(frozen=True)
class Context:
    maximum: int
    suffix: Lexeme
    whole: dict[int, str]
    final: dict[int, str]


CONTEXTS = {
    "things": Context(10, Lexeme("つ", "つ"), {
        1: "ひとつ", 2: "ふたつ", 3: "みっつ", 4: "よっつ", 5: "いつつ",
        6: "むっつ", 7: "ななつ", 8: "やっつ", 9: "ここのつ", 10: "とお",
    }, {}),
    "people": Context(LIMIT - 1, Lexeme("人", "にん"),
                      {1: "ひとり", 2: "ふたり"}, {4: "よ"}),
    "age": Context(LIMIT - 1, Lexeme("歳", "さい"), {20: "はたち"}, {}),
    "hour": Context(12, Lexeme("時", "じ"), {}, {4: "よ", 7: "しち", 9: "く"}),
    "minute": Context(59, Lexeme("分", "ふん"), {}, {}),
    "month": Context(12, Lexeme("月", "がつ"), {}, {4: "し", 7: "しち", 9: "く"}),
    "day": Context(31, Lexeme("日", "にち"), {
        1: "ついたち", 2: "ふつか", 3: "みっか", 4: "よっか", 5: "いつか",
        6: "むいか", 7: "なのか", 8: "ようか", 9: "ここのか", 10: "とおか",
        14: "じゅうよっか", 20: "はつか", 24: "にじゅうよっか",
    }, {7: "しち", 9: "く"}),
}


def _with_final(phrase: UnsignedNumeral[Lexeme], kana: str) -> UnsignedNumeral[Lexeme]:
    """Only the rightmost lexeme takes the counter-specific reading."""
    if isinstance(phrase, Lexeme):
        return replace(phrase, kana=kana)
    if phrase.post_head is None:
        return replace(phrase, head=replace(phrase.head, kana=kana))
    return replace(phrase, post_head=_with_final(phrase.post_head, kana))


def has_whole_reading(numeral: UnsignedNumeral[Lexeme], spec: Context) -> bool:
    """A whole-word entry blocks the regular counter reading for the same numeral."""
    spelling = numeral.kanji
    return any(_numeral(n).kanji == spelling for n in spec.whole)


def whole_word(n: int, context: str) -> Lexeme:
    """Look up an indivisible counter reading, including 十 without つ."""
    spec = CONTEXTS[context]
    ending = "" if (context, n) == ("things", 10) else spec.suffix.kanji
    spelling = _numeral(n).kanji + ending
    reading = spec.whole[n]
    return Lexeme(spelling, reading, note=f"{spelling} has the whole-word reading {reading}.")


def attach_counter(numeral: UnsignedNumeral[Lexeme], spec: Context) -> CounterPhrase[Lexeme]:
    """Select the final reading from the last lexeme of a productive phrase."""
    last = numeral
    while isinstance(last, NumeralPhrase):
        last = last.post_head or last.head
    final = spec.final.get(_FINAL_DIGITS[last.kanji])
    note = ""
    if final is not None:
        numeral = _with_final(numeral, final)
        note = f"Final {last.kanji} takes {final} before {spec.suffix.kanji}."
    return CounterPhrase(numeral, spec.suffix, note=note)


def generate(n: int, *, context: str = "number") -> Iterator[LexicalTree]:
    """Select a whole word or attach the counter to a numeral."""
    _check(n)
    if not isinstance(context, str):
        raise TypeError("context must be a string")
    if context == "number":
        numeral = _numeral(abs(n))
        yield NegativePhrase(MINUS, numeral) if n < 0 else numeral
        return
    if context not in CONTEXTS:
        raise ValueError(f"unknown context {context!r}")
    spec = CONTEXTS[context]
    if not 1 <= n <= spec.maximum:
        raise ValueError(f"{context} requires 1 to {spec.maximum:,}")
    if n in spec.whole:
        yield whole_word(n, context)
    else:
        yield attach_counter(_numeral(n), spec)


# 3. Linearisation and spelling. Sound changes leave the kanji untouched.

def linearise(tree: Tree[T]) -> tuple[T, ...]:
    """Order either kind of leaf without changing its identity."""
    match tree:
        case Lexeme() | WordForm():
            return (tree,)
        case NegativePhrase(marker, complement):
            return (marker, *linearise(complement))
        case CounterPhrase(numeral, counter):
            return (*linearise(numeral), counter)
        case NumeralPhrase(pre_head, head, post_head):
            prefix = linearise(pre_head) if pre_head is not None else ()
            suffix = linearise(post_head) if post_head is not None else ()
            return (*prefix, head, *suffix)
        case _:
            raise TypeError("expected a Japanese tree")


def orthography(words: tuple[T, ...]) -> str:
    return "".join(word.kanji for word in words)


@dataclass(frozen=True)
class Selection:
    """The flat view of the selected lexemes and their explanation."""

    words: tuple[Lexeme, ...]
    note: str = ""

    @property
    def kanji(self) -> str:
        return orthography(self.words)


# 4. Morphophonology. Only adjacent lexical identities license an alternation.
# For example, both さん and よん end in ん, but only 三 voices 百.

VOICED = {"百": "びゃく", "千": "ぜん"}
GEMINATING = {
    "百": (("六", "八"), "ぴゃく"),
    "千": (("一", "八"), "せん"),
    "兆": (("一", "八", "十"), "ちょう"),
    "歳": (("一", "八", "十"), "さい"),
    "分": (("一", "六", "八", "十"), "ぷん"),
}


@dataclass(frozen=True)
class Change:
    index: int  # zero-based position of the left word
    before: tuple[str, str]
    after: tuple[str, str]
    reason: str

    def __str__(self) -> str:
        return f"{' + '.join(self.before)} → {''.join(self.after)}  ({self.reason})"


def _boundary(i: int, left: Lexeme, right: Lexeme) -> Optional[Change]:
    a, b = left.kanji, right.kanji
    before = (left.kana, right.kana)
    if a == "三" and b in VOICED:
        after = (left.kana, VOICED[b])
        return Change(i, before, after, f"voicing after 三 in 三{b}")
    if b == "分" and a in ("三", "四"):
        return Change(i, before, (left.kana, "ぷん"), "分 takes ぷん after 三 or 四")
    if b in GEMINATING:
        triggers, unit_form = GEMINATING[b]
        if a in triggers:
            # For these four stems the final kana is ち, く or う.
            after = (left.kana[:-1] + "っ", unit_form)
            reason = "っ marks a long consonant"
            if unit_form != right.kana:
                reason += f", with {unit_form} as the form of {b}"
            return Change(i, before, after, reason)
    return None


@dataclass(frozen=True)
class Surface:
    parts: tuple[str, ...]
    changes: tuple[Change, ...]

    @property
    def hiragana(self) -> str:
        return "".join(self.parts)


def realise(selection: tuple[Lexeme, ...] | Selection | LexicalTree) -> Surface:
    """Return surface kana and a record of the licensed boundary changes."""
    words = selection if isinstance(selection, tuple) else selection.words
    if any(not isinstance(word, Lexeme) for word in words):
        raise TypeError("realise expects lexical input, not completed word forms")
    parts = [word.kana for word in words]
    changes: list[Change] = []
    for i, (left, right) in enumerate(itertools.pairwise(words)):
        change = _boundary(i, left, right)
        if change:
            parts[i:i + 2] = change.after
            changes.append(change)
    return Surface(tuple(parts), tuple(changes))


def lexeme_count(phrase: LexicalTree) -> int:
    """Count the expressed lexemes before sound changes."""
    return len(linearise(phrase))


def syllable_count(phrase: LexicalTree) -> int:
    """Estimate syllables within each realised numeral or counter part."""
    # Group non-initial い, う and お with the preceding syllable, including
    # both long vowels (きゅう) and sequences such as つい in ついたち.
    # A part boundary always starts a syllable, as in ひゃく + いち.
    return sum(1 + sum(kana not in "ゃゅょんっいうお" for kana in part[1:])
               for part in realise(phrase).parts)


def mora_count(phrase: LexicalTree) -> int:
    """Count morae in the realised hiragana of this grammar."""
    # Count kana,
    # apart from small ゃ, ゅ, ょ,
    # which share a mora with the preceding kana.
    return sum(kana not in "ゃゅょ" for kana in realise(phrase).hiragana)


def __getattr__(name: str):
    """Keep the standalone explanation API available at its original import path."""
    if name in ("Place", "Composition", "compose", "lexicalise", "Analysis", "analyse"):
        from numerals.interpretation import japanese_composition
        return getattr(japanese_composition, name)
    raise AttributeError(name)
