"""Tests for phonemic recognition. Run this module separately for the extended sweep."""
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from numerals import AmbiguousNumeralError, ParseError, parse, parse_all, recognise
from numerals import japanese as ja
from numerals.japanese import parsing
from numerals.japanese import phonemic as ph
from numerals.japanese import realisation as grammar


def compare():
    from tests.generation.test_japanese_phonemic import cases, check_structure

    count = 0
    for n, context in cases():
        source, = ja.generate(n, context=context)
        original = ja.realise(source).hiragana
        expected = ja.interpret(source)
        trees = tuple(ph.realise_tree(source, analysis=a) for a in ph.ANALYSES)
        for written, text in ((False, original), (True, source.kanji)):
            results = parse_all(text, "ja", context=context, kanji=written, analysis="all")
            if len(results) != 1:
                raise AssertionError((n, context, text, results))
            result, = results
            got = (result.tree, result.lexical_tree, result.hiragana, result.kanji, result.text)
            if got != (expected, source, original, source.kanji, text):
                raise AssertionError((n, context, text, got))
            if tuple(d.analysis for d in result.derivations) != ph.ANALYSES:
                raise AssertionError((n, context, text, "missing analysis"))
            for d, tree in zip(result.derivations, trees, strict=True):
                if d.tree != tree:
                    raise AssertionError((n, context, text, d.analysis, "different derivation"))
                check_structure(result.lexical_tree, d.tree)
            count += 1
    print(f"{count:,} parses across two scripts, {count * len(ph.ANALYSES):,} derivations, zero mismatches")


class InverseTests(unittest.TestCase):
    def test_distinct_mechanisms_both_scripts(self):
        expected = {
            "replacement": ("roku", "roQ"),
            "syncope": ("roku", "rok", "rop", "roQ"),
            "epenthesis": ("rok", "rop", "roQ"),
        }
        for model, trace in expected.items():
            for text in ("六百", "ろっぴゃく"):
                with self.subTest(model=model, text=text):
                    result, = parse_all(text, "ja", analysis=model)
                    derivation, = result.derivations
                    self.assertEqual(derivation.analysis, model)
                    self.assertEqual(result.text, text)
                    self.assertEqual(result.value, 600)
                    self.assertIn(model, result.explain())
                    self.assertIsInstance(result.lexical_tree, ja.NumeralPhrase)
                    self.assertIsInstance(derivation.tree, ja.NumeralPhrase)
                    six = derivation.tree.pre_head
                    self.assertIsInstance(six, ja.WordForm)
                    self.assertIs(six.lexeme, result.lexical_tree.pre_head)
                    self.assertEqual((six.underlying, *(f for _, f in six.steps)), trace)
                    self.assertEqual(parse(text, "ja", analysis=model), result.tree)

    def test_same_lexeme_different_occurrences(self):
        result, = parse_all("ろっぴゃくろく", "ja", analysis="all")
        self.assertEqual(result.lexemes, ("ろく", "ひゃく", "ろく"))
        self.assertEqual(tuple(d.analysis for d in result.derivations), ph.ANALYSES)
        for d in result.derivations:
            first, _, second = ja.linearise(d.tree)
            self.assertIs(first.lexeme, second.lexeme)
            self.assertEqual((first.phonemes, second.phonemes), ("roQ", "roku"))

    def test_ambiguity_is_lexical(self):
        readings = parse_all("十", "ja", analysis="all")
        self.assertEqual(len(readings), 2)
        self.assertEqual({r.hiragana for r in readings}, {"じゅう", "とお"})
        self.assertTrue(all(len(r.derivations) == 3 for r in readings))
        self.assertEqual(len(recognise("十", "ja", analysis="all")), 2)
        self.assertEqual(parse("十", "ja", analysis="all"), readings[0].tree)
        self.assertEqual(len(recognise("六百", "ja", analysis="all")), 1)
        self.assertEqual(parse_all("十", "ja", context="things", analysis="all")[0].hiragana, "とお")

    def test_models_must_agree_on_the_entire_reading(self):
        # Artificial disagreement to exercise a distinction that the current
        # vocabulary cannot reveal. One model leaves both words unchanged.
        realise = ph.realise_tree

        def variant(phrase, *, analysis):
            if analysis == "epenthesis" and phrase.kanji == "六百":
                return ja.NumeralPhrase(ja.WordForm(phrase.pre_head, "roku"),
                                        ja.WordForm(phrase.head, "hyaku"))
            return realise(phrase, analysis=analysis)

        def readings(text):
            return {r.hiragana: tuple(d.analysis for d in r.derivations)
                    for r in parse_all(text, "ja", context="number", analysis="all")}

        parsing._numeral_forms.cache_clear()
        self.addCleanup(parsing._numeral_forms.cache_clear)
        with patch.object(ph, "realise_tree", variant):
            self.assertEqual(readings("六百"), {
                "ろっぴゃく": ("replacement", "syncope"), "ろくひゃく": ("epenthesis",)
            })
            self.assertEqual(readings("ろくひゃく"), {"ろくひゃく": ("epenthesis",)})
            self.assertEqual(readings("ろっぴゃく"), {"ろっぴゃく": ("replacement", "syncope")})
            self.assertEqual(readings("ろっひゃく"), {})
            self.assertEqual(readings("ろくぴゃく"), {})

    def test_counter_and_sign_structure(self):
        result, = parse_all("にじゅういっさい", "ja", analysis="all")
        self.assertIsInstance(result.lexical_tree, ja.CounterPhrase)
        for d in result.derivations:
            self.assertEqual(d.tree.numeral.post_head.phonemes, "iQ")
            self.assertEqual(d.tree.numeral.head.phonemes, "zyuu")
            self.assertIs(d.tree.counter.lexeme, result.lexical_tree.counter)
        negative, = parse_all("−三千六百八", "ja", analysis="all")
        self.assertEqual(negative.value, -3608)
        for d in negative.derivations:
            self.assertIsInstance(d.tree, ja.NegativePhrase)
            self.assertEqual(d.tree.complement.head.phonemes, "zeN")
            self.assertEqual(d.tree.complement.post_head.head.phonemes, "pyaku")

    def test_indivisible_entries_and_selection_notes(self):
        whole, = parse_all("はたち", "ja", analysis="all")
        self.assertIsInstance(whole.lexical_tree, ja.Lexeme)
        self.assertTrue(all(isinstance(d.tree, ja.WordForm) for d in whole.derivations))
        self.assertIn("whole-word", whole.changes[0])
        result, = parse_all("よんじゅうよにん", "ja", analysis="all")
        self.assertEqual(result.lexemes, ("よん", "じゅう", "よ", "にん"))
        self.assertTrue(result.lexical_tree.note)
        for d in result.derivations:
            self.assertEqual(d.tree.note, result.lexical_tree.note)
        self.assertEqual(parse_all("にじゅっさい", "ja", analysis="all"), ())

    def test_only_a_complete_reading_is_licensed(self):
        bad = ["ろくひゃく", "ろっひゃく", "ろくぴゃく", "ろっびゃく", "よんびゃく",
               "いちおっぴゃく", "きゅっぷん", "いちふん", "よんふん", "さんせん",
               "ろっせん", "じゅっさん", "さんぜんろっひゃくはち", "いちにん",
               "まいなすれい", "ろっ", "っぴゃく", "六ぴゃく", "いち" * 5000]
        for model in (*ph.ANALYSES, "all"):
            for text in bad:
                with self.subTest(model=model, text=text[:16]):
                    self.assertEqual(parse_all(text, "ja", analysis=model), ())
            self.assertEqual(parse("いちおくひゃく", "ja", analysis=model),
                             parse("一億百", "ja", analysis=model))
            with self.assertRaises(ParseError):
                parse("ろくひゃく", "ja", analysis=model)

    def test_no_legacy_surface_or_number_enumeration(self):
        def forbidden(*args, **kwargs):
            raise AssertionError("used the kana realiser or enumerated numbers")

        parsing._numeral_forms.cache_clear()
        parsing._endings.cache_clear()
        with (patch.object(parsing, "realise", forbidden),
              patch.object(grammar, "realise", forbidden),
              patch.object(grammar, "generate", forbidden),
              patch.object(grammar, "_boundary", forbidden)):
            for model in (*ph.ANALYSES, "all"):
                for text, n in [("ろっぴゃく", 600), ("いっせんまん", 10**7),
                                ("じゅっぷん", 10), ("二十一歳", 21), ("はたち", 20)]:
                    result, = parse_all(text, "ja", analysis=model)
                    self.assertEqual(result.value, n)

    def test_dynamic_counter_collisions_and_cache_keys(self):
        spec = ja.Context(3, ja.Lexeme("枚", "まい"), {1: "にまい"}, {3: "に"})
        with patch.dict(ja.CONTEXTS, sample=spec):
            options = dict(context="sample", analysis="all")
            matches = parse_all("にまい", "ja", **options)
            self.assertEqual({r.value for r in matches}, {1, 2, 3})
            self.assertTrue(all(len(r.derivations) == 3 for r in matches))
            with self.assertRaises(AmbiguousNumeralError):
                parse("にまい", "ja", **options)
            spec.final[3] = "よ"
            spec.whole[1] = "ひとまい"
            self.assertEqual(parse_all("よまい", "ja", **options)[0].value, 3)
            self.assertEqual(len(parse_all("にまい", "ja", **options)), 1)
            self.assertEqual(parse_all("ひとまい", "ja", **options)[0].value, 1)

    def test_range_script_and_options(self):
        self.assertTrue(recognise("十三月", "ja", analysis="all"))
        self.assertEqual(parse_all("十三月", "ja", analysis="all"), ())
        self.assertEqual(parse_all("六百", "ja", analysis="all", kanji=False), ())
        self.assertEqual(parse_all("ろっぴゃく", "ja", analysis="all", kanji=True), ())
        self.assertEqual(parse_all("ろっぴゃく", "ja", analysis="all", context="minute"), ())
        self.assertEqual(parse_all(" ろっぴゃく ", "ja", analysis="all")[0].value, 600)
        self.assertFalse(parse_all("六百", "ja")[0].derivations)
        with self.assertRaises(TypeError):
            parse("六百", "ja", analysis=True)
        with self.assertRaises(ValueError):
            parse("六百", "ja", analysis="unknown")

    def test_cli(self):
        def run(*args):
            return subprocess.run([sys.executable, "-m", "numerals", "-l", "ja", *args],
                                  cwd=Path(__file__).resolve().parents[1],
                                  capture_output=True, text=True)

        result = run("--parse", "--explain", "--analysis", "all", "ろっぴゃく")
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in ph.ANALYSES:
            self.assertIn(name, result.stdout)
        self.assertEqual(result.stdout.count("600 ="), 1)
        self.assertNotEqual(run("--analysis", "all", "600").returncode, 0)


if __name__ == "__main__":
    compare()
