"""Experimental phonemic realisation of Japanese lexical trees.

Use a tree from realisation.generate, not a tuple of lexemes. Each leaf of
the result retains the original Lexeme. No phrase is linearised until the
caller requests the ordered WordForms. See docs/japanese-phonemic.md.
"""
from __future__ import annotations

from typing import Literal, NamedTuple

from . import realisation as ja
from ._phonemic_kana import morae, read
from .realisation import RealisedTree, WordForm, linearise

Analysis = Literal["replacement", "syncope", "epenthesis"]
ANALYSES: tuple[Analysis, ...] = ("replacement", "syncope", "epenthesis")


class Derivation(NamedTuple):
    """One possible phonological explanation of an accepted reading."""

    analysis: Analysis
    tree: RealisedTree

    def explain(self) -> str:
        words = []
        for form in linearise(self.tree):
            steps = "".join(f" → {result} ({rule})" for rule, result in form.steps)
            words.append(form.underlying + steps)
        return f"{self.analysis}  " + " + ".join(words)


# In the epenthetic analysis only these roots have a latent final vowel.
# The tuple stores the root and the vowel to supply if the stop cannot join
# a geminate. Match the selected reading as well as the key.
_ROOTS = {
    "一": ("it", "i"), "八": ("hat", "i"),
    "六": ("rok", "u"), "百": ("hyak", "u"), "億": ("ok", "u"),
}


def _input(lexeme: ja.Lexeme, analysis: Analysis) -> WordForm:
    if not isinstance(lexeme, ja.Lexeme):
        raise TypeError("expected an unrealised lexeme")
    citation = read(lexeme.kana).form
    if analysis == "epenthesis":
        root = _ROOTS.get(lexeme.kanji)
        if root is not None and citation == root[0] + root[1]:
            return WordForm(lexeme, root[0])
    return WordForm(lexeme, citation)


def _geminates(left: WordForm, onset: str) -> bool:
    # This function is only reached at multiplication or counter attachment.
    # The same generalisation is stated over full and consonant-final inputs.
    form = left.phonemes
    if form.endswith(("ku", "k")):
        return onset == "h"
    return (form.endswith(("ti", "t")) or form == "zyuu") and onset in "hst"


def _double(left: WordForm, onset: str, analysis: Analysis) -> WordForm:
    form = left.phonemes
    if analysis == "replacement":
        tail = morae(form)[-1]
        return left.change("replace final mora", form[:-len(tail)] + "Q")

    if form == "zyuu":
        # A long vowel has no stop to assimilate.
        left = left.change("shorten ten", form[:-1])
        left = left.change("copy onset", left.phonemes + onset)
    else:
        if analysis == "syncope":
            left = left.change("delete final vowel", form[:-1])
        if left.phonemes[-1] not in "kt":
            raise ValueError("Expected an exposed stop")
        left = left.change("assimilate stop", left.phonemes[:-1] + onset)

    if left.phonemes[-1] != onset or onset not in "pst":
        raise ValueError("Expected matching consonants before Q encoding")
    return left.change("encode geminate", left.phonemes[:-1] + "Q")


def _finish(left: WordForm, following: WordForm | None,
            analysis: Analysis) -> tuple[WordForm, WordForm | None]:
    """Resolve a word's final edge exactly once, after any initial change."""
    if following is not None:
        a, b = left.lexeme.kanji, following.lexeme.kanji
        onset, rest = following.phonemes[0], following.phonemes[1:]
        if _geminates(left, onset):
            if onset == "h":
                onset = "p"
                following = following.change("fortition", onset + rest)
            return _double(left, onset, analysis), following
        if a == "三" and b in ("百", "千"):
            following = following.change("voiced series", {"h": "b", "s": "z"}[onset] + rest)
        elif a in ("三", "四") and b == "分":
            following = following.change("minute allomorph", "p" + rest)

    if analysis == "epenthesis":
        root = _ROOTS.get(left.lexeme.kanji)
        if root is not None and left.underlying == root[0]:
            # Keep the modified onset, e.g. pyak → pyaku, not hyak → hyaku.
            left = left.change("insert vowel", left.phonemes + root[1])
    return left, following


def _numeral(tree: ja.UnsignedNumeral[ja.Lexeme], following: WordForm | None,
             analysis: Analysis) -> tuple[ja.UnsignedNumeral[WordForm], WordForm | None]:
    """Pass a licensed neighbour down to the last pronounced leaf."""
    if isinstance(tree, ja.Lexeme):
        return _finish(_input(tree, analysis), following, analysis)

    head = _input(tree.head, analysis)
    pre = post = None
    if tree.pre_head is not None:
        # The multiplier may alter the onset of this head.
        pre, changed_head = _numeral(tree.pre_head, head, analysis)
        assert changed_head is not None
        head = changed_head
    if tree.post_head is None:
        head, following = _finish(head, following, analysis)
    else:
        # Addition blocks contact with the head. The remainder inherits
        # the external neighbour, e.g. 歳 reaches 一 inside 二十一.
        head, _ = _finish(head, None, analysis)
        post, following = _numeral(tree.post_head, following, analysis)
    return ja.NumeralPhrase(pre, head, post, note=tree.note), following


def realise_tree(tree: ja.LexicalTree, *, analysis: Analysis = "syncope") -> RealisedTree:
    """Build a fully realised tree. The input tree is never modified."""
    if analysis not in ANALYSES:
        raise ValueError(f"Unknown analysis {analysis!r}")
    if isinstance(tree, ja.CounterPhrase):
        numeral, counter = _numeral(tree.numeral, _input(tree.counter, analysis), analysis)
        assert counter is not None
        return ja.CounterPhrase(numeral, counter, note=tree.note)
    if isinstance(tree, ja.NegativePhrase):
        complement, _ = _numeral(tree.complement, None, analysis)
        return ja.NegativePhrase(_input(tree.marker, analysis), complement, note=tree.note)
    if isinstance(tree, (ja.Lexeme, ja.NumeralPhrase)):
        return _numeral(tree, None, analysis)[0]
    raise TypeError("Expected a Japanese lexical tree with grammatical relations")


def hiragana(tree: RealisedTree) -> str:
    return "".join(word.kana for word in linearise(tree))


def mora_count(tree: RealisedTree) -> int:
    return sum(len(morae(word.phonemes)) for word in linearise(tree))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("number", type=int)
    parser.add_argument("--context", default="number", choices=("number", *ja.CONTEXTS))
    parser.add_argument("--analysis", choices=ANALYSES)
    args = parser.parse_args()
    lexical, = ja.generate(args.number, context=args.context)
    for choice in ((args.analysis,) if args.analysis else ANALYSES):
        realised = realise_tree(lexical, analysis=choice)
        print(f"{choice}   {hiragana(realised)}   {mora_count(realised)} morae")
        for word in linearise(realised):
            trace = "".join(f" → {s} ({rule})" for rule, s in word.steps)
            print(f"  {word.lexeme.kanji}   {word.underlying}{trace}   {word.kana}")
