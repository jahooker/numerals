"""Run fast tests with unittest or the full comparison with python -m."""
import random
import unittest
from dataclasses import FrozenInstanceError, replace
from unittest.mock import patch

from numerals.japanese import _phonemic_kana as codec
from numerals.japanese import phonemic as ph
from numerals.japanese import realisation as ja


def select(n, context="number"):
    lexical, = ja.generate(n, context=context)
    return lexical


def forbidden(*args, **kwargs):
    raise AssertionError("Premature linearisation, spelling or reference realisation")


def cases():
    for n in range(10_000):
        yield n, "number"
        if n:
            for scale in ja.LARGE_UNITS:
                yield n * scale, "number"
    for context, spec in ja.CONTEXTS.items():
        for n in range(1, min(spec.maximum, 9_999) + 1):
            yield n, context
    for n in (-3, -600, 10**9 + 1, 10**12 + 1, ja.LIMIT - 1, 1 - ja.LIMIT):
        yield n, "number"
    rng = random.Random(25)
    for _ in range(1_000):
        n = rng.randrange(10_000, ja.LIMIT)
        for context in ("number", "age", "people"):
            yield n, context
        yield -n, "number"


def check_structure(source, realised):
    if source is None:
        if realised is not None:
            raise AssertionError("unexpected child")
        return
    if source.note != realised.note or source.kanji != realised.kanji:
        raise AssertionError("lost spelling or selection note")
    if isinstance(source, ja.Lexeme):
        if not isinstance(realised, ja.WordForm) or realised.lexeme is not source:
            raise AssertionError("wrong leaf")
        return
    if type(source) is not type(realised):
        raise AssertionError("replaced a phrase class")
    if isinstance(source, ja.NumeralPhrase):
        check_structure(source.pre_head, realised.pre_head)
        check_structure(source.head, realised.head)
        check_structure(source.post_head, realised.post_head)
    elif isinstance(source, ja.CounterPhrase):
        check_structure(source.numeral, realised.numeral)
        check_structure(source.counter, realised.counter)
    else:
        check_structure(source.marker, realised.marker)
        check_structure(source.complement, realised.complement)


def compare():
    """Check every word and its source identity, including repeated lexemes."""
    count = 0
    for n, context in cases():
        lexical = select(n, context)
        words = ja.linearise(lexical)
        reference = ja.realise(lexical)
        expected = (reference.parts, ja.mora_count(lexical))
        # Block both names for the shared lineariser and the output codec.
        with patch.object(ja, "linearise", forbidden), patch.object(ja, "realise", forbidden), \
                patch.object(ph, "linearise", forbidden), patch.object(codec, "spell", forbidden):
            trees = [ph.realise_tree(lexical, analysis=a) for a in ph.ANALYSES]
        for analysis, tree in zip(ph.ANALYSES, trees, strict=True):
            check_structure(lexical, tree)
            forms = ja.linearise(tree)
            if not all(f.lexeme is w for f, w in zip(forms, words, strict=True)):
                raise AssertionError((n, context, analysis, "wrong source lexeme"))
            got = (tuple(f.kana for f in forms), ph.mora_count(tree))
            if got != expected:
                raise AssertionError((n, context, analysis, got, expected))
        count += 1
    print(f"{count:,} inputs, {count * len(ph.ANALYSES):,} derivations, zero mismatches")


class GenericPhraseTests(unittest.TestCase):
    def test_shared_types_and_shared_order(self):
        self.assertIs(ph.linearise, ja.linearise)
        self.assertEqual(ja.Tree[ja.Lexeme], ja.LexicalTree)
        self.assertEqual(ja.Tree[ja.WordForm], ja.RealisedTree)
        for n, context in [(606, "number"), (-3608, "number"), (44, "people"),
                           (20, "age"), (21, "age"), (4, "month")]:
            source = select(n, context)
            for analysis in ph.ANALYSES:
                realised = ph.realise_tree(source, analysis=analysis)
                check_structure(source, realised)
                self.assertEqual(source.words, ja.linearise(source))
                self.assertEqual(realised.words, ja.linearise(realised))
                self.assertEqual(source.words, tuple(f.lexeme for f in realised.words))
                self.assertEqual(realised.kanji, source.kanji)
                self.assertEqual(ja.orthography(realised.words), source.kanji)

    def test_phrase_notes_at_multiple_depths(self):
        source = select(21, "age")
        nested = replace(source.numeral, note="inner")
        source = replace(source, numeral=nested, note="outer")
        result = ph.realise_tree(source)
        self.assertEqual((result.note, result.numeral.note), ("outer", "inner"))

    def test_reject_mixed_stages_and_invalid_nesting(self):
        lexical = select(600)
        form = ph.realise_tree(lexical)
        age = select(21, "age")
        with self.assertRaises(TypeError):
            ja.NumeralPhrase(lexical, form.head)
        with self.assertRaises(TypeError):
            ja.NumeralPhrase(None, lexical.head, form)
        with self.assertRaises(TypeError):
            ja.CounterPhrase(form, age.counter)
        with self.assertRaises(TypeError):
            ja.NegativePhrase(ja.MINUS, form)
        with self.assertRaises(TypeError):
            ja.NegativePhrase(ja.MINUS, age)
        with self.assertRaises(TypeError):
            ja.CounterPhrase(select(-6), age.counter)

    def test_no_second_realisation(self):
        for n, context in [(6, "number"), (600, "number"), (-606, "number"), (21, "age")]:
            form = ph.realise_tree(select(n, context))
            with self.assertRaises(TypeError):
                ph.realise_tree(form)
            with self.assertRaises(TypeError):
                ja.realise(form)


class PhonemicTests(unittest.TestCase):
    def test_two_occurrences_of_one_lexeme(self):
        lexical = select(606)
        for analysis in ph.ANALYSES:
            with self.subTest(analysis=analysis):
                form = ph.realise_tree(lexical, analysis=analysis)
                self.assertIsInstance(form, ja.NumeralPhrase)
                first, last = form.pre_head, form.post_head
                self.assertIsInstance(first, ja.WordForm)
                self.assertIs(first.lexeme, last.lexeme)
                self.assertIs(first.lexeme, lexical.pre_head)
                self.assertIsNot(first, last)
                self.assertEqual((first.phonemes, last.phonemes), ("roQ", "roku"))
                self.assertEqual((first.kana, last.kana), ("ろっ", "ろく"))
                self.assertEqual(first.lexeme.kana, "ろく")
                with self.assertRaises(FrozenInstanceError):
                    first.underlying = "different"

    def test_complete_before_linearisation(self):
        lexical = select(21, "age")
        with patch.object(ja, "linearise", forbidden), patch.object(ja, "realise", forbidden), \
                patch.object(ph, "linearise", forbidden), patch.object(codec, "spell", forbidden):
            form = ph.realise_tree(lexical)
            self.assertIsInstance(form, ja.CounterPhrase)
            one = form.numeral.post_head
            self.assertIs(one.lexeme, lexical.numeral.post_head)
            self.assertEqual(one.underlying, "iti")
            self.assertEqual([s for _, s in one.steps], ["it", "is", "iQ"])
            self.assertEqual(form.numeral.head.phonemes, "zyuu")
            self.assertEqual(form.counter.phonemes, "sai")
        self.assertEqual(ph.hiragana(form), "にじゅういっさい")
        self.assertEqual(ph.mora_count(form), 7)

    def test_three_distinct_derivations(self):
        tree = select(600)
        self.assertEqual(ph.realise_tree(tree), ph.realise_tree(tree, analysis="syncope"))
        for analysis, six, hundred in [
            ("replacement", ("roku", "roQ"), ("hyaku", "pyaku")),
            ("syncope", ("roku", "rok", "rop", "roQ"), ("hyaku", "pyaku")),
            ("epenthesis", ("rok", "rop", "roQ"), ("hyak", "pyak", "pyaku")),
        ]:
            result = ph.realise_tree(tree, analysis=analysis)
            for w, expected in ((result.pre_head, six), (result.head, hundred)):
                self.assertEqual((w.underlying, *(s for _, s in w.steps)), expected)
            self.assertEqual(result.head.lexeme.kana, "ひゃく")
            self.assertEqual(ph.hiragana(result), "ろっぴゃく")

    def test_remainder_can_itself_multiply(self):
        for analysis in ph.ANALYSES:
            form = ph.realise_tree(select(3608), analysis=analysis)
            self.assertEqual(form.head.phonemes, "zeN")
            self.assertEqual(form.post_head.pre_head.phonemes, "roQ")
            self.assertEqual(form.post_head.head.phonemes, "pyaku")
            self.assertEqual(ph.hiragana(form), "さんぜんろっぴゃくはち")

    def test_ten(self):
        for analysis in ("syncope", "epenthesis"):
            form = ph.realise_tree(select(30, "minute"), analysis=analysis)
            self.assertEqual([s for _, s in form.numeral.head.steps], ["zyu", "zyup", "zyuQ"])
            self.assertEqual(form.counter.phonemes, "puN")

    def test_selected_contextual_and_indivisible_readings(self):
        for n, context, expected in [
            (3, "things", "みっつ"), (10, "things", "とお"), (20, "age", "はたち"),
            (8, "day", "ようか"), (1, "day", "ついたち"), (24, "day", "にじゅうよっか"),
        ]:
            source = select(n, context)
            form = ph.realise_tree(source)
            self.assertIsInstance(form, ja.WordForm)
            self.assertIs(form.lexeme, source)
            self.assertEqual(form.steps, ())
            self.assertEqual(form.kana, expected)
        four = select(4, "month")
        result = ph.realise_tree(four)
        self.assertIs(result.numeral.lexeme, four.numeral)
        self.assertEqual(result.numeral.underlying, "si")

    def test_grammatical_contrasts_and_all_changing_pairs(self):
        for n, context, expected in [
            (300, "number", "さんびゃく"), (400, "number", "よんひゃく"),
            (600, "number", "ろっぴゃく"), (800, "number", "はっぴゃく"),
            (3_000, "number", "さんぜん"), (6_000, "number", "ろくせん"),
            (8_000, "number", "はっせん"), (10**7, "number", "いっせんまん"),
            (10**12, "number", "いっちょう"), (8*10**12, "number", "はっちょう"),
            (10**13, "number", "じゅっちょう"), (81*10**12, "number", "はちじゅういっちょう"),
            (1, "age", "いっさい"), (8, "age", "はっさい"), (10, "age", "じゅっさい"),
            (1, "minute", "いっぷん"), (3, "minute", "さんぷん"), (4, "minute", "よんぷん"),
            (6, "minute", "ろっぷん"), (8, "minute", "はっぷん"), (10, "minute", "じゅっぷん"),
            (9, "minute", "きゅうふん"), (13, "number", "じゅうさん"),
            (100_000_100, "number", "いちおくひゃく"), (-600, "number", "まいなすろっぴゃく"),
            (14, "people", "じゅうよにん"), (9, "hour", "くじ"), (7, "month", "しちがつ"),
        ]:
            source = select(n, context)
            for analysis in ph.ANALYSES:
                with self.subTest(n=n, context=context, analysis=analysis):
                    result = ph.realise_tree(source, analysis=analysis)
                    self.assertEqual(ph.hiragana(result), expected)
                    self.assertEqual(ph.mora_count(result), ja.mora_count(source))
                    for f, w in zip(ph.linearise(result), ja.linearise(source), strict=True):
                        self.assertIs(f.lexeme, w)

    def test_reject_input_without_structure(self):
        source = select(600)
        for wrong in (source.words, ja.Selection(source.words), ph.realise_tree(source)):
            with self.assertRaises(TypeError):
                ph.realise_tree(wrong)
        with self.assertRaises(ValueError):
            ph.realise_tree(source, analysis="unknown")


if __name__ == "__main__":
    compare()
