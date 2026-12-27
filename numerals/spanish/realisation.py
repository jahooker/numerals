"""Agreement, inflection and spelling of Spanish phrases."""

from collections.abc import Iterator
from typing import TypeVar

from .lexicon import (
    AND,
    GENDERS,
    MIL,
    ONE,
    SIGN_ADJECTIVES,
    Lexeme,
    Occurrence,
    WordForm,
    maybe_apocopate,
    syllables,
)
from .scales import PLURALS
from .syntax import (
    InflectedTree,
    LexicalTree,
    ModifiedNumeral,
    NumeralPhrase,
    OccurrenceTree,
    SignPhrase,
    TensCompound,
    Tree,
    Unsigned,
    _leaf,
    map_tree,
)


def _scale_noun(head: Lexeme) -> bool:
    return head.plural_form is not None or head in PLURALS


def agree(tree: LexicalTree, *, gender: str = "standalone") -> OccurrenceTree:
    """Assign agreement locally while preserving constituent boundaries."""
    if gender not in GENDERS:
        raise ValueError("gender must be standalone, masculine or feminine")
    if not isinstance(_leaf(tree), Lexeme):
        raise TypeError("expected a Spanish lexical tree")
    match tree:
        case SignPhrase(sign, complement):
            return SignPhrase(Occurrence(sign), agree(complement, gender=gender))
        case ModifiedNumeral(adjective, head):
            if tree.preposed and gender != "standalone":
                raise ValueError("preposed sign adjectives require a standalone number")
            return ModifiedNumeral(Occurrence(adjective, gender), _agree_unsigned(head, gender),
                                   preposed=tree.preposed)
        case _:
            return _agree_unsigned(tree, gender)


def _agree_unsigned(tree: Unsigned[Lexeme], gender: str) -> Unsigned[Occurrence]:
    match tree:
        case Lexeme():
            return Occurrence(tree, gender)
        case TensCompound(tens, units):
            return TensCompound(Occurrence(tens), Occurrence(units, gender))
        case NumeralPhrase(pre_head, head, post_head):
            if pre_head is None:
                before = None
                item = Occurrence(head, gender, continuing=post_head is not None)
            else:
                # Feminine agreement passes through mil, but millón is masculine.
                local = "feminine" if head == MIL and gender == "feminine" else "masculine"
                before = _agree_unsigned(pre_head, local)
                item = Occurrence(head, plural=pre_head != ONE and _scale_noun(head))
            after = None if post_head is None else _agree_unsigned(post_head, gender)
            return NumeralPhrase(before, item, after)


def explain(tree: OccurrenceTree) -> Iterator[str]:
    """Trace the controller at each structural position, including unchanged forms."""
    if not isinstance(_leaf(tree), Occurrence):
        raise TypeError("expected a Spanish occurrence tree")

    def show(item: Occurrence, path: str, source: str) -> str:
        if item.lexeme.lemma == "ciento":
            source = "local post-head dependent" if item.continuing else "no local post-head dependent"
        return f"{path or 'root'}  {item.lexeme.lemma}  {item.gender}  ({source})"

    def visit(node: OccurrenceTree, path: str, source: str) -> Iterator[str]:
        prefix = path + "." if path else ""
        match node:
            case SignPhrase(sign, complement):
                yield show(sign, prefix + "head", "fixed")
                yield from visit(complement, prefix + "complement", source)
            case ModifiedNumeral(adjective, head):
                yield show(adjective, prefix + "adjective", source)
                yield from visit(head, prefix + "head", source)
            case NumeralPhrase(before, head, after):
                if before is not None:
                    controller = f"{prefix}head {head.lexeme.lemma}"
                    if head.lexeme == MIL:
                        controller += f" within {source}"
                    yield from visit(before, prefix + "pre_head", controller)
                if head.lexeme == MIL:
                    yield f"{prefix}head  mil  invariant"
                elif _scale_noun(head.lexeme):
                    number = "plural" if head.plural else "singular"
                    yield f"{prefix}head  {head.lexeme.lemma}  {number}  (from {prefix}pre_head)"
                else:
                    yield show(head, prefix + "head", source)
                if after is not None:
                    yield from visit(after, prefix + "post_head", source)
            case TensCompound(tens, units):
                yield show(tens, prefix + "tens", "fixed")
                yield show(units, prefix + "units", source)
            case Occurrence():
                yield show(node, path, source)

    yield from visit(tree, "", "outer context")


def inflect_one(item: Occurrence) -> WordForm:
    """Select the form licensed by this occurrence, also used to index parses."""
    lexeme = item.lexeme
    lemma = lexeme.lemma
    if item.plural:
        return WordForm(lexeme, lexeme.plural_form or PLURALS[lexeme], "plural scale noun")
    if lemma == "ciento" and not item.continuing:
        return WordForm(lexeme, "cien", "exact hundred")
    if item.gender == "masculine" and lemma.endswith("uno"):
        return WordForm(lexeme, maybe_apocopate(lemma), "apocope before a masculine noun or mil")
    if item.gender == "feminine":
        if lexeme in SIGN_ADJECTIVES or lemma.endswith("uno"):
            return WordForm(lexeme, lemma[:-1] + "a", "feminine agreement")
        if lemma.endswith("ientos"):
            return WordForm(lexeme, lemma[:-2] + "as", "feminine agreement")
    return WordForm(lexeme, lemma)


def inflect(occurrences: tuple[Occurrence, ...]) -> tuple[WordForm, ...]:
    return tuple(inflect_one(item) for item in occurrences)


def inflect_tree(tree: OccurrenceTree) -> InflectedTree:
    """Inflect each occurrence once, using the same rule as the inverse grammar."""
    if not isinstance(_leaf(tree), Occurrence):
        raise TypeError("expected a Spanish occurrence tree")
    return map_tree(inflect_one, tree)


W = TypeVar("W", Occurrence, WordForm)
_Y = Occurrence(AND)
_Y_FORM = inflect_one(_Y)


def _ordered(tree: Tree[W], conjunction: W) -> Iterator[W]:
    """Insert y and choose adjective position only when ordering the leaves."""
    match tree:
        case SignPhrase(sign, complement):
            yield sign
            yield from _ordered(complement, conjunction)
        case ModifiedNumeral(adjective, head):
            if tree.preposed:
                yield adjective
            yield from _ordered(head, conjunction)
            if not tree.preposed:
                yield adjective
        case NumeralPhrase(before, head, after):
            if before is not None:
                yield from _ordered(before, conjunction)
            yield head
            if after is not None:
                yield from _ordered(after, conjunction)
        case TensCompound(tens, units):
            yield tens
            yield conjunction
            yield units
        case _:
            yield tree


def linearise(tree: LexicalTree, *, gender: str = "standalone") -> tuple[Occurrence, ...]:
    """Provide the original tuple of ordered occurrences."""
    return tuple(_ordered(agree(tree, gender=gender), _Y))


def linearise_forms(tree: InflectedTree) -> tuple[WordForm, ...]:
    """Order a phrase or subtree without reassigning agreement."""
    if not isinstance(_leaf(tree), WordForm):
        raise TypeError("expected a Spanish inflected tree")
    return tuple(_ordered(tree, _Y_FORM))


def _forms(phrase: LexicalTree, gender: str) -> tuple[WordForm, ...]:
    return linearise_forms(inflect_tree(agree(phrase, gender=gender)))


def lexeme_count(phrase: LexicalTree) -> int:
    """Count ordered lexemes, including y and any sign marker."""
    return len(linearise(phrase))


def syllable_count(phrase: LexicalTree, *, gender: str = "standalone") -> int:
    """Count syllables after apocope, agreement and pluralisation."""
    return sum(syllables(word.form) for word in _forms(phrase, gender))


def orthography(words: tuple[WordForm, ...]) -> str:
    return " ".join(word.form for word in words)


def realise(phrase: LexicalTree, *, gender: str = "standalone") -> str:
    """Write a phrase without assigning it a numerical interpretation."""
    return orthography(_forms(phrase, gender))


def render(phrase: LexicalTree, *, gender: str) -> tuple[tuple[str, ...], str, tuple[str, ...]]:
    words = _forms(phrase, gender)
    changes = tuple(f"{w.lexeme.lemma} → {w.form} ({w.reason})" for w in words if w.reason)
    return tuple(w.lexeme.lemma for w in words), orthography(words), changes
