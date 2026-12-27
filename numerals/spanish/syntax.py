"""Spanish constituent structure, with lexical, agreement or inflected leaves."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Generic, Optional, TypeAlias, TypeVar

from .lexicon import (
    AND,
    CARDINALS,
    HUNDREDS,
    MIL,
    ONE,
    SIGN_ADJECTIVES,
    SIGN_MARKERS,
    SIGNS,
    ZERO,
    Lexeme,
    Occurrence,
    WordForm,
)

_TENS = {CARDINALS[n] for n in range(30, 100, 10)}
_UNITS = {CARDINALS[n] for n in range(1, 10)}

Leaf = Lexeme | Occurrence | WordForm
T = TypeVar("T", bound=Leaf)
U = TypeVar("U", bound=Leaf)


def _lexeme(item: Leaf) -> Lexeme:
    """Check grammatical restrictions against the same lexeme at every stage."""
    if isinstance(item, Lexeme):
        return item
    if isinstance(item, (Occurrence, WordForm)) and isinstance(item.lexeme, Lexeme):
        return item.lexeme
    raise ValueError("expected a Spanish leaf")


@dataclass(frozen=True)
class TensCompound(Generic[T]):
    """The two lexemes in 'treinta y uno'. 'Veintiuno' is a single lexeme."""

    tens: T
    units: T

    def __post_init__(self):
        if _lexeme(self.tens) not in _TENS or _lexeme(self.units) not in _UNITS:
            raise ValueError("expected a tens word from treinta onwards and a nonzero digit")
        _same_stage(self.tens, self.units)


@dataclass(frozen=True)
class NumeralPhrase(Generic[T]):
    """Bare mil and lexical hundreds such as quinientos have no pre-head dependent."""

    pre_head: Optional[Unsigned[T]]
    head: T
    post_head: Optional[Unsigned[T]] = None

    def __post_init__(self):
        head = _lexeme(self.head)
        if head in SIGN_MARKERS or head == AND:
            raise ValueError("expected a numeral head")
        for part in (self.pre_head, self.post_head):
            if part is not None:
                _require_unsigned(part, self.head)
                if isinstance(part, Leaf) and _lexeme(part) == ZERO:
                    raise ValueError("expected a nonzero unsigned numeral")
        if head in HUNDREDS:
            if self.pre_head is not None or self.post_head is None:
                raise ValueError("a lexical hundred takes only a post-head dependent")
            if isinstance(self.post_head, NumeralPhrase) or _lexeme(_leaf(self.post_head)) in HUNDREDS:
                raise ValueError("expected a post-head dependent below one hundred")
        elif head == MIL:
            if isinstance(self.pre_head, Leaf) and _lexeme(self.pre_head) == ONE:
                raise ValueError("mil omits uno")
        elif head in CARDINALS.values() or self.pre_head is None:
            raise ValueError("expected a scale noun with a pre-head dependent")


Unsigned: TypeAlias = T | TensCompound[T] | NumeralPhrase[T]


def _require_unsigned(part: Unsigned[T], sibling: T) -> None:
    if not isinstance(part, (TensCompound, NumeralPhrase)):
        if _lexeme(part) not in CARDINALS.values():
            raise ValueError("expected an unsigned numeral")
    _same_stage(sibling, _leaf(part))


@dataclass(frozen=True)
class SignPhrase(Generic[T]):
    """A sign takes any numeral, including zero and already signed numerals."""

    head: T
    complement: Tree[T]

    def __post_init__(self):
        if _lexeme(self.head) not in SIGNS:
            raise ValueError("expected más or menos")
        if isinstance(self.complement, (SignPhrase, ModifiedNumeral)):
            _same_stage(self.head, _leaf(self.complement))
        else:
            _require_unsigned(self.complement, self.head)


@dataclass(frozen=True)
class ModifiedNumeral(Generic[T]):
    """A polarity adjective modifies the whole numeral, which is the head."""

    adjective: T
    head: Unsigned[T]
    preposed: bool = field(default=False, kw_only=True)

    def __post_init__(self):
        if _lexeme(self.adjective) not in SIGN_ADJECTIVES:
            raise ValueError("expected positivo or negativo")
        if not isinstance(self.preposed, bool):
            raise TypeError("preposed must be a boolean")
        _require_unsigned(self.head, self.adjective)


Tree: TypeAlias = Unsigned[T] | SignPhrase[T] | ModifiedNumeral[T]
if TYPE_CHECKING:
    UnsignedNumeral: TypeAlias = Unsigned[Lexeme]
    Numeral: TypeAlias = Tree[Lexeme]
else:
    # Keep the existing aliases usable with isinstance.
    UnsignedNumeral = Lexeme | TensCompound | NumeralPhrase
    Numeral = UnsignedNumeral | SignPhrase | ModifiedNumeral
LexicalTree = Numeral
OccurrenceTree: TypeAlias = Tree[Occurrence]
InflectedTree: TypeAlias = Tree[WordForm]


def _leaf(tree: Tree[T]) -> T:
    """One leaf identifies the stage of an already validated, immutable subtree."""
    match tree:
        case NumeralPhrase() | SignPhrase():
            return tree.head
        case TensCompound():
            return tree.tens
        case ModifiedNumeral():
            return tree.adjective
        case _:
            return tree


def _same_stage(left: Leaf, right: Leaf) -> None:
    if type(left) is not type(right):
        raise TypeError("expected Spanish leaves at the same stage")


def map_tree(f: Callable[[T], U], tree: Tree[T]) -> Tree[U]:
    """Transform each leaf occurrence in structural order, preserving adjective position."""
    def apply(item: T) -> U:
        # A missing result must never silently remove an optional dependent.
        if not isinstance(item, Leaf):
            raise TypeError("expected a Spanish leaf")
        result = f(item)
        if not isinstance(result, Leaf):
            raise TypeError("mapping must return a Spanish leaf")
        return result

    def unsigned(part: Unsigned[T]) -> Unsigned[U]:
        match part:
            case TensCompound(tens, units):
                return TensCompound(apply(tens), apply(units))
            case NumeralPhrase(before, head, after):
                return NumeralPhrase(None if before is None else unsigned(before), apply(head),
                                     None if after is None else unsigned(after))
            case _:
                return apply(part)

    match tree:
        case SignPhrase(sign, complement):
            return SignPhrase(apply(sign), map_tree(f, complement))
        case ModifiedNumeral(adjective, head):
            return ModifiedNumeral(apply(adjective), unsigned(head), preposed=tree.preposed)
        case _:
            return unsigned(tree)


def with_marker(marker: Optional[Lexeme], magnitude: UnsignedNumeral, *, preposed: bool = False) -> LexicalTree:
    """Only an adjective has a choice of position relative to the numeral."""
    if marker in SIGN_ADJECTIVES:
        return ModifiedNumeral(marker, magnitude, preposed=preposed)
    if preposed:
        raise ValueError("only an adjective can be preposed")
    return magnitude if marker is None else SignPhrase(marker, magnitude)
