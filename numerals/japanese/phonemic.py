"""Japanese phonology at multiplication and counter boundaries.

Every join inspects the original lexical pair. A word can receive an
onset from one join and an independent ending from the next. See
docs/japanese-phonemic.md for the working syncope analysis.
"""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from itertools import pairwise, product
from typing import NamedTuple

from . import realisation as ja
from ._phonemic_kana import morae, read
from .realisation import Lexeme, RealisedTree, WordForm, linearise


class _Join(NamedTuple):
    """Changes to the end of the left word and the onset of the right."""

    width: int = 0
    final: tuple[tuple[str, str], ...] = ()
    initial: str = ""


_PLAIN = _Join()
_VOICED = {
    ("三", "百"): "b", ("三", "千"): "z",
    ("三", "本"): "b", ("千", "本"): "b", ("万", "本"): "b",
}
# Lexical licensing matters. Compare 七 (しち) with 一, or 億 with 六.
_GEMINATING = {
    "百": ("六", "八"),
    "千": ("一", "八"),
    "兆": ("一", "八", "十"),
    "歳": ("一", "八", "十"),
    "分": ("一", "六", "八", "十"),
    "本": ("一", "六", "八", "十", "百"),
}


def _boundary(left: Lexeme, right: Lexeme | None) -> tuple[_Join, ...]:
    if right is None:
        return (_PLAIN,)
    a, b = left.kanji, right.kanji
    if (a, b) in _VOICED:
        return (_Join(initial=_VOICED[a, b]),)
    if b == "分" and a in ("三", "四"):
        return (_Join(initial="p"),)
    if a not in _GEMINATING.get(b, ()):
        return (_PLAIN,)

    onset = read(right.kana).form[0]
    initial = "p" if onset == "h" else ""
    target = initial or onset
    form = read(left.kana).form
    if form == "zyuu":
        # 十 has no stop to expose. Shorten the vowel and copy the onset.
        steps = (("shorten ten", "u"), ("copy onset", "u" + target), ("encode geminate", "uQ"))
        default = _Join(2, steps, initial)
        if b == "本":
            alternate = (("short form of ten", "i"), ("copy onset", "i" + target), ("encode geminate", "iQ"))
            return default, _Join(3, alternate, initial)
        return (default,)

    if not form.endswith(("ti", "ku")):
        raise ValueError(f"expected a final stop and vowel in {form!r}")
    steps = (("delete final vowel", form[-2]), ("assimilate stop", target), ("encode geminate", "Q"))
    default = _Join(2, steps, initial)
    if b == "本" and a in ("八", "百"):
        return default, _PLAIN
    return (default,)


def _word(lexeme: Lexeme, initial: str = "", join: _Join = _PLAIN) -> WordForm:
    if not isinstance(lexeme, Lexeme):
        raise TypeError("expected an unrealised lexeme")
    return WordForm(lexeme, read(lexeme.kana).form, initial, join.final, join.width)


def _numeral(
    tree: ja.UnsignedNumeral[Lexeme], following: Lexeme | None,
) -> Iterator[tuple[ja.UnsignedNumeral[WordForm], str]]:
    """Return a realised subtree and its contribution to the next onset."""
    if isinstance(tree, Lexeme):
        for join in _boundary(tree, following):
            yield _word(tree, join=join), join.initial
        return
    if not isinstance(tree, ja.NumeralPhrase) or not isinstance(tree.head, Lexeme):
        raise TypeError("expected a Japanese lexical tree")

    # The multiplier meets the original head. Addition blocks contact, so
    # only the last pronounced constituent meets the external neighbour.
    prefixes = _numeral(tree.pre_head, tree.head) if tree.pre_head else [(None, "")]
    for pre, initial in prefixes:
        if tree.post_head is None:
            for join in _boundary(tree.head, following):
                head = _word(tree.head, initial, join)
                yield ja.NumeralPhrase(pre, head, note=tree.note), join.initial
        else:
            head = _word(tree.head, initial)
            for post, onset in _numeral(tree.post_head, following):
                yield ja.NumeralPhrase(pre, head, post, note=tree.note), onset


def realise_trees(tree: ja.LexicalTree) -> Iterator[RealisedTree]:
    """Preserve every constituent and each occurrence's source lexeme."""
    if isinstance(tree, ja.CounterPhrase):
        for numeral, onset in _numeral(tree.numeral, tree.counter):
            yield ja.CounterPhrase(numeral, _word(tree.counter, onset), note=tree.note)
    elif isinstance(tree, ja.NegativePhrase):
        for numeral, _ in _numeral(tree.complement, None):
            yield ja.NegativePhrase(_word(tree.marker), numeral, note=tree.note)
    else:
        for numeral, _ in _numeral(tree, None):
            yield numeral


def realise_tree(tree: ja.LexicalTree) -> RealisedTree:
    """Choose the first pronunciation of a lexical tree."""
    return next(realise_trees(tree))


def realise_sequence(words: tuple[Lexeme, ...]) -> Iterator[tuple[WordForm, ...]]:
    """Compatibility for callers that already supplied a flat lexical selection."""
    if any(not isinstance(w, Lexeme) for w in words):
        raise TypeError("expected lexical input")
    for joins in product(*(_boundary(a, b) for a, b in pairwise(words))):
        edges = (_PLAIN, *joins, _PLAIN)
        yield tuple(_word(w, edges[i].initial, edges[i + 1]) for i, w in enumerate(words))


def surface(forms: tuple[WordForm, ...]) -> ja.Surface:
    """Spell completed forms. Show each join independently in the trace."""
    changes = []
    for i, (left, right) in enumerate(pairwise(forms)):
        if not left.final and not right.initial:
            continue
        before = (left.lexeme.kana, right.lexeme.kana)
        after = (replace(left, initial="").kana, replace(right, final=(), width=0).kana)
        if left.final:
            reason = " → ".join(rule for rule, _ in left.final)
            if right.initial:
                reason += f", with {after[1]} as the form of {right.kanji}"
        elif right.initial == "p":
            reason = "分 takes ぷん after 三 or 四"
        else:
            reason = f"voicing after {left.kanji} in {left.kanji}{right.kanji}"
        changes.append(ja.Change(i, before, after, reason))
    return ja.Surface(tuple(w.kana for w in forms), tuple(changes))


def hiragana(tree: RealisedTree) -> str:
    return "".join(word.kana for word in linearise(tree))


def mora_count(tree: RealisedTree) -> int:
    return sum(len(morae(word.phonemes)) for word in linearise(tree))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("number", type=int)
    parser.add_argument("--context", choices=("number", *ja.CONTEXTS), default="number")
    args = parser.parse_args()
    for phrase in ja.generate(args.number, context=args.context):
        for realised in realise_trees(phrase):
            print(f"{hiragana(realised)}   {mora_count(realised)} morae")
            for word in linearise(realised):
                trace = "".join(f" → {result} ({rule})" for rule, result in word.steps)
                print(f"  {word.kanji}   {word.underlying}{trace}   {word.kana}")
