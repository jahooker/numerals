"""Linearisation, inflection and orthography of English phrases."""

from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from typing import Generic, Optional, TypeVar

from .lexicon import (
    AND,
    DIGIT_WORDS,
    HALF,
    IRREGULAR_ORDINALS,
    ONE,
    PLURALS,
    SCORE,
    TENS_WORDS,
    A,
    CardinalLexeme,
    Lexeme,
    OrdinalLexeme,
    syllables,
)
from .syntax import (
    HalfPhrase,
    LexicalTree,
    ModifiedNumeral,
    NumeralPhrase,
    OrdinalPhrase,
    PostposedHalfPhrase,
    SequencePhrase,
    SignPhrase,
    TensCompound,
    UnsignedNumeral,
)

T = TypeVar("T")


@dataclass(frozen=True)
class Lineariser(Generic[T]):
    """Walk the same phrase structure for individual lexemes or Writer's grouped parts."""

    word: Callable[[Lexeme], tuple[T, ...]]
    compound: Callable[[Lexeme, Optional[Lexeme]], tuple[T, ...]]
    signed: Callable[[Lexeme, tuple[T, ...]], tuple[T, ...]]
    headed: Callable[[tuple[T, ...], Lexeme, Optional[UnsignedNumeral]], tuple[T, ...]]
    group: Callable[[tuple[T, ...], tuple[T, ...]], tuple[T, ...]] = lambda whole, ending: whole + ending

    def __call__(self, tree: LexicalTree, *, omit_initial_one: bool = False) -> tuple[T, ...]:
        match tree:
            case OrdinalPhrase(base):
                return self(base, omit_initial_one=omit_initial_one)
            case Lexeme() if tree in TENS_WORDS:
                return self.compound(tree, None)
            case Lexeme():
                return self.word(tree)
            case SignPhrase(marker, magnitude) | ModifiedNumeral(marker, magnitude):
                return self.signed(marker, self(magnitude))
            case SequencePhrase(parts):
                return tuple(item for part in parts for item in self(part))
            case TensCompound(tens, units):
                return self.compound(tens, units)
            case PostposedHalfPhrase(whole):
                return self.group(self(whole), (*self.word(AND), *self.word(A), *self.word(HALF)))
            case HalfPhrase(head, whole):
                ending = (HALF, A, head) if whole is None else (AND, A, HALF, head)
                return self.group(() if whole is None else self(whole),
                                  tuple(item for word in ending for item in self.word(word)))
            case NumeralPhrase(pre_head, head, post_head):
                omit = omit_initial_one and pre_head == ONE
                count = () if omit else self(pre_head)
                if head == SCORE and post_head is not None:
                    return self.group(self.headed(count, head, None), (*self.word(AND), *self(post_head)))
                prefix = self.headed(count, head, post_head)
                return prefix if post_head is None else (*prefix, *self(post_head))
            case _:
                raise TypeError("expected an English lexical tree")


def _headed(pre_head: tuple[Lexeme, ...], head: Lexeme,
            post_head: Optional[UnsignedNumeral]) -> tuple[Lexeme, ...]:
    # 'one thousand and five', but 'one thousand five hundred'.
    if isinstance(post_head, (Lexeme, TensCompound)):
        return (*pre_head, head, AND)
    return (*pre_head, head)


def linearise(tree: LexicalTree, *, inverted: bool = False,
              omit_initial_one: bool = False) -> tuple[Lexeme, ...]:
    """Order the lexemes and supply conjunctions from the phrase structure."""
    def compound(tens: Lexeme, units: Optional[Lexeme]) -> tuple[Lexeme, ...]:
        if units is None:
            return (tens,)
        return (units, AND, tens) if inverted else (tens, units)

    order = Lineariser[Lexeme](
        word=lambda word: (word,),
        compound=compound,
        signed=lambda marker, complement: (marker, *complement),
        headed=_headed,
    )
    return order(tree, omit_initial_one=omit_initial_one)


def lexeme_count(phrase: LexicalTree, *, inverted: bool = False) -> int:
    """Count the lexemes supplied by linearisation, including conjunctions."""
    return len(linearise(phrase, inverted=inverted))


def syllable_count(phrase: LexicalTree, *, inverted: bool = False,
                   overrides: Optional[Mapping[str, int]] = None) -> int:
    """Count citation-form syllables, allowing overrides by lemma or ordinal form."""
    words = linearise(phrase, inverted=inverted)
    if not isinstance(phrase, OrdinalPhrase):
        return sum(syllables(word, overrides) for word in words)

    *prefix, last = words
    count = sum(syllables(word, overrides) for word in prefix)
    if isinstance(last, CardinalLexeme) and last in IRREGULAR_ORDINALS:
        return count + syllables(IRREGULAR_ORDINALS[last], overrides)

    if overrides and (form := ordinal_form(last)) in overrides:
        return count + syllables(Lexeme(form), overrides)

    # Twentieth has one more syllable than twenty. Fourth has as many as four.
    return count + syllables(last, overrides) + int(last in TENS_WORDS)


_ORDINAL_ENDINGS = (
    ("ve", "fth"),    # five, twelve
    ("nine", "ninth"),
    ("ght", "ghth"),  # eight, nought
    ("y", "ieth"),    # twenty
    ("o", "oeth"),    # a group ending in zero
)


def ordinal_form(lemma: Lexeme | str, *, zero: str = "zeroth") -> str:
    """Inflect a single lexeme or the end of a formatted writer group."""
    if isinstance(lemma, OrdinalLexeme):
        raise ValueError("expected a cardinal, got an ordinal")
    if isinstance(lemma, Lexeme):
        if isinstance(lemma, CardinalLexeme) and lemma in IRREGULAR_ORDINALS:
            return IRREGULAR_ORDINALS[lemma].lemma
        lemma = lemma.lemma
    else:
        if any(lemma == word.lemma for word in IRREGULAR_ORDINALS.values()):
            raise ValueError("expected a cardinal, got an ordinal")
        # A writer may already have joined the words, even without a separator.
        for cardinal, ordinal in IRREGULAR_ORDINALS.items():
            if lemma.endswith(cardinal.lemma):
                return lemma.removesuffix(cardinal.lemma) + ordinal.lemma

    if lemma == "zero":
        return zero
    for ending, replacement in _ORDINAL_ENDINGS:
        if lemma.endswith(ending):
            return lemma.removesuffix(ending) + replacement
    return lemma + "th"


@dataclass(frozen=True)
class WordForm:
    lexeme: Lexeme
    form: str


def head_form(head: Lexeme, pre_head: tuple[str, ...]) -> str:
    """Use the head's plural form, if available, after a plural pre-head dependent."""
    if pre_head in ((), ("a",), ("one",), ("half", "a")):
        return head.lemma
    return PLURALS.get(head, head.lemma)


def inflect(phrase: LexicalTree, *, inverted: bool = False,
            omit_initial_one: bool = False) -> tuple[WordForm, ...]:
    """Linearise the phrase and inflect its final lexeme, retaining the underlying lexeme."""
    lexemes = linearise(phrase, inverted=inverted, omit_initial_one=omit_initial_one)
    forms = [WordForm(item, item.lemma) for item in lexemes]
    if isinstance(phrase, OrdinalPhrase):
        last = lexemes[-1]
        forms[-1] = WordForm(last, ordinal_form(last))
    elif lexemes and lexemes[-1] in PLURALS:
        last = lexemes[-1]
        pre_head = tuple(word.lemma for word in lexemes[:-1])
        forms[-1] = WordForm(last, head_form(last, pre_head))
    return tuple(forms)


def head_separator(prefix: str, head: Lexeme, *, fuse_score: bool) -> str:
    """Join score to the preceding numeral, keeping the article in 'a score' separate."""
    return "" if fuse_score and head == SCORE and prefix != A.lemma else " "


def orthography(words: tuple[WordForm, ...], *, fuse_score: bool = False) -> str:
    """Hyphenate tens and units and optionally join score to its pre-head dependent."""
    if not isinstance(fuse_score, bool):
        raise TypeError("fuse_score must be a boolean")
    pieces: list[str] = []
    for i, word in enumerate(words):
        if i:
            previous = words[i - 1]
            compound = previous.lexeme in TENS_WORDS and word.lexeme in DIGIT_WORDS
            pieces.append("-" if compound else head_separator(previous.form, word.lexeme, fuse_score=fuse_score))
        pieces.append(word.form)
    return "".join(pieces)


def segments(tree: LexicalTree) -> Iterator[LexicalTree]:
    """Keep word joining and hyphenation local to each sequence member."""
    if isinstance(tree, SequencePhrase):
        for part in tree.parts:
            yield from segments(part)
    else:
        yield tree


def render(phrase: LexicalTree, *, inverted: bool = False,
           omit_initial_one: bool = False, fuse_score: bool = False) -> tuple[tuple[str, ...], str, tuple[str, ...]]:
    """Keep the lemmas and inflection of one segment alongside the written form."""
    words = inflect(phrase, inverted=inverted, omit_initial_one=omit_initial_one)
    changes = ()
    if words and words[-1].form != words[-1].lexeme.lemma:
        last = words[-1]
        rule = "ordinal" if isinstance(phrase, OrdinalPhrase) else "plural"
        changes = (f"{last.lexeme.lemma} → {last.form} ({rule})",)
    lemmas = tuple(word.lexeme.lemma for word in words)
    return lemmas, orthography(words, fuse_score=fuse_score), changes


def realise(phrase: LexicalTree, *, inverted: bool = False, fuse_score: bool = False) -> str:
    """Write a phrase directly, without computing or selecting a denotation."""
    if not isinstance(inverted, bool):
        raise TypeError("inverted must be a boolean")
    if inverted and isinstance(phrase, OrdinalPhrase):
        raise ValueError("inverted order is supported for cardinals only")
    return " ".join(
        render(part, inverted=inverted, fuse_score=fuse_score)[1]
        for part in segments(phrase)
    )
