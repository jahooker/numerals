"""Tests for phonemic recognition. Run this module separately for the extended sweep."""
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from numerals import AmbiguousNumeralError, ParseError, parse, parse_all, recognise
from numerals import japanese as ja
from numerals.japanese import parsing
from numerals.japanese import realisation as grammar


def compare():
    from tests.generation.test_japanese_phonemic import cases, check_structure

    count = 0
    for n, context in cases():
        variants = ja.analyse_all(n, context=context)
        kanji = variants[0].kanji
        recovered = parse_all(kanji, "ja", context=context, kanji=True)
        if recovered != ja.analyse_all(n, context=context, kanji=True):
            raise AssertionError((n, context, kanji, recovered))
        count += 1
        for reading in variants:
            results = parse_all(reading.hiragana, "ja", context=context, kanji=False)
            if results != (reading,):
                raise AssertionError((n, context, reading, results))
            check_structure(results[0].lexical_tree, results[0].realised_tree)
            count += 1
    print(f"{count:,} parses across two scripts, zero mismatches")


class InverseTests(unittest.TestCase):
    def test_syncope_both_scripts(self):
        for text in ("六百", "ろっぴゃく"):
            result, = parse_all(text, "ja")
            self.assertEqual(result.text, text)
            self.assertEqual(result.value, 600)
            self.assertIsInstance(result.lexical_tree, ja.NumeralPhrase)
            self.assertIsInstance(result.realised_tree, ja.NumeralPhrase)
            six = result.realised_tree.pre_head
            self.assertIs(six.lexeme, result.lexical_tree.pre_head)
            self.assertEqual([f for _, f in six.steps], ["rok", "rop", "roQ"])
            self.assertEqual(parse(text, "ja"), result.tree)

    def test_same_lexeme_different_occurrences(self):
        result, = parse_all("ろっぴゃくろく", "ja")
        self.assertEqual(result.lexemes, ("ろく", "ひゃく", "ろく"))
        first, _, second = ja.linearise(result.realised_tree)
        self.assertIs(first.lexeme, second.lexeme)
        self.assertEqual((first.phonemes, second.phonemes), ("roQ", "roku"))

    def test_lexical_and_phonological_ambiguity(self):
        for text, phrases in [("十", 2), ("七本", 2), ("六百本", 1), ("十本", 1)]:
            self.assertEqual(len(recognise(text, "ja")), phrases)
            first, second = parse_all(text, "ja")
            self.assertNotEqual(first.realised_tree, second.realised_tree)
            self.assertEqual(parse(text, "ja"), first.tree)
            self.assertEqual(first.tree, second.tree)
            for reading in (first, second):
                match, = parse_all(reading.hiragana, "ja")
                self.assertEqual(match.realised_tree, reading.realised_tree)
                self.assertEqual(match.changes, reading.changes)

    def test_long_objects_in_both_scripts(self):
        for n, kanji, readings in [
            (1, "一本", ("いっぽん",)), (3, "三本", ("さんぼん",)), (4, "四本", ("よんほん",)),
            (7, "七本", ("ななほん", "しちほん")), (8, "八本", ("はっぽん", "はちほん")),
            (10, "十本", ("じゅっぽん", "じっぽん")), (100, "百本", ("ひゃっぽん", "ひゃくほん")),
            (18, "十八本", ("じゅうはっぽん", "じゅうはちほん")),
            (20, "二十本", ("にじゅっぽん", "にじっぽん")), (21, "二十一本", ("にじゅういっぽん",)),
            (300, "三百本", ("さんびゃっぽん", "さんびゃくほん")),
            (600, "六百本", ("ろっぴゃっぽん", "ろっぴゃくほん")),
            (800, "八百本", ("はっぴゃっぽん", "はっぴゃくほん")),
            (3_000, "三千本", ("さんぜんぼん",)), (10_000, "一万本", ("いちまんぼん",)),
        ]:
            with self.subTest(kanji=kanji):
                tree = ja.interpret(next(ja.generate(n)))
                self.assertEqual(parse(kanji, "ja"), tree)
                matches = parse_all(kanji, "ja")
                self.assertEqual(tuple(a.hiragana for a in matches), readings)
                for kana in readings:
                    result, = parse_all(kana, "ja")
                    self.assertEqual((result.kanji, result.hiragana), (kanji, kana))
                    self.assertEqual(parse(kana, "ja", context="long_objects"), tree)

    def test_counter_variants_are_local(self):
        for text in ("じっ", "じっほん", "じゅうぽん", "はちぽん", "ひゃくぽん",
                     "ろくほん", "ろくひゃくほん", "ろっひゃくほん", "じっいっぽん",
                     "さんせんぼん", "ぴゃっぽん", "零本", "−一本", "ろっひゃっぽん",
                     "いちおっぽん", "しっぽん", "ろっぴゃくぽん", "さんぴゃっぽん"):
            self.assertEqual(parse_all(text, "ja"), (), text)
        self.assertFalse(parse_all("じっぽん", "ja", context="minute"))
        self.assertFalse(parse_all("はちほん", "ja", kanji=True))

    def test_counter_and_sign_structure(self):
        result, = parse_all("にじゅういっさい", "ja")
        self.assertIsInstance(result.lexical_tree, ja.CounterPhrase)
        self.assertEqual(result.realised_tree.numeral.post_head.phonemes, "iQ")
        self.assertEqual(result.realised_tree.numeral.head.phonemes, "zyuu")
        self.assertIs(result.realised_tree.counter.lexeme, result.lexical_tree.counter)
        negative, = parse_all("−三千六百八", "ja")
        self.assertEqual(negative.value, -3608)
        self.assertIsInstance(negative.realised_tree, ja.NegativePhrase)
        self.assertEqual(negative.realised_tree.complement.head.phonemes, "zeN")
        self.assertEqual(negative.realised_tree.complement.post_head.head.phonemes, "pyaku")

    def test_indivisible_entries_and_selection_notes(self):
        whole, = parse_all("はたち", "ja")
        self.assertIsInstance(whole.lexical_tree, ja.Lexeme)
        self.assertIsInstance(whole.realised_tree, ja.WordForm)
        self.assertIn("whole-word", whole.changes[0])
        result, = parse_all("よんじゅうよにん", "ja")
        self.assertEqual(result.lexemes, ("よん", "じゅう", "よ", "にん"))
        self.assertTrue(result.lexical_tree.note)
        self.assertEqual(result.realised_tree.note, result.lexical_tree.note)
        self.assertEqual(parse_all("にじゅっさい", "ja"), ())

    def test_only_a_complete_reading_is_licensed(self):
        bad = ["ろくひゃく", "ろっひゃく", "ろくぴゃく", "ろっびゃく", "よんびゃく",
               "いちおっぴゃく", "きゅっぷん", "いちふん", "よんふん", "さんせん",
               "ろっせん", "じゅっさん", "さんぜんろっひゃくはち", "いちにん",
               "まいなすれい", "ろっ", "っぴゃく", "六ぴゃく", "いち" * 5000]
        for text in bad:
            with self.subTest(text=text[:16]):
                self.assertEqual(parse_all(text, "ja"), ())
        self.assertEqual(parse("いちおくひゃく", "ja"),
                         parse("一億百", "ja"))
        with self.assertRaises(ParseError):
            parse("ろくひゃく", "ja")

    def test_no_legacy_surface_or_number_enumeration(self):
        def forbidden(*args, **kwargs):
            raise AssertionError("used the kana realiser or enumerated numbers")

        parsing._numeral_forms.cache_clear()
        parsing._endings.cache_clear()
        with patch.object(grammar, "realise", forbidden), patch.object(grammar, "generate", forbidden):
            for text, n in [("ろっぴゃく", 600), ("いっせんまん", 10**7),
                            ("じゅっぷん", 10), ("二十一歳", 21), ("はたち", 20)]:
                result, = parse_all(text, "ja")
                self.assertEqual(result.value, n)

    def test_register_dai_after_import(self):
        machines = ja.Context(ja.LIMIT - 1, ja.Lexeme("台", "だい"), {}, {})
        with patch.dict(ja.CONTEXTS, machines=machines):
            for n, kana, kanji in [(2, "にだい", "二台"), (600, "ろっぴゃくだい", "六百台")]:
                result = ja.analyse(n, context="machines")
                self.assertEqual(result.realised_tree.counter.phonemes, "dai")
                self.assertEqual(ja.spell(n, context="machines"), kana)
                self.assertEqual(result.kanji, kanji)
                for text in (kana, kanji):
                    self.assertEqual(parse(text, "ja"), result.tree)
                    self.assertEqual(parse(text, "ja", context="machines"), result.tree)
            for text in ("六百", "ろっぴゃく"):
                self.assertEqual(parse(text, "ja"), ja.analyse(600).tree)
        self.assertEqual(parse_all("にだい", "ja"), ())

    def test_unsupported_custom_reading_does_not_block_other_matches(self):
        unknown = ja.Context(10, ja.Lexeme("例", "☆"), {}, {})
        with patch.dict(ja.CONTEXTS, unknown=unknown):
            for text in ("六百", "ろっぴゃく", "六百本", "ろっぴゃっぽん"):
                self.assertEqual(parse(text, "ja"), ja.analyse(600).tree)
            self.assertEqual(parse_all("に☆", "ja"), ())
            with self.assertRaisesRegex(ValueError, "Unsupported kana"):
                parse("に☆", "ja", context="unknown")
            with self.assertRaisesRegex(ValueError, "Unsupported kana"):
                ja.spell(2, context="unknown")

    def test_unsupported_variant_does_not_hide_a_valid_sibling(self):
        sample = ja.Context(10, ja.Lexeme("枚", "まい"), {}, {2: ("☆", None)})
        with patch.dict(ja.CONTEXTS, sample=sample):
            self.assertEqual(parse("にまい", "ja"), ja.analyse(2).tree)
            self.assertEqual(parse("二枚", "ja"), ja.analyse(2).tree)
            sample.final[2] = "ふた"
            self.assertEqual(parse("ふたまい", "ja"), ja.analyse(2).tree)

    def test_dynamic_counter_collisions_and_cache_keys(self):
        spec = ja.Context(3, ja.Lexeme("枚", "まい"), {1: "にまい"}, {3: "に"})
        with patch.dict(ja.CONTEXTS, sample=spec):
            options = {"context": "sample"}
            matches = parse_all("にまい", "ja", **options)
            self.assertEqual({r.value for r in matches}, {1, 2, 3})
            self.assertTrue(all(r.realised_tree for r in matches))
            with self.assertRaises(AmbiguousNumeralError):
                parse("にまい", "ja", **options)
            spec.final[3] = "よ"
            spec.whole[1] = "ひとまい"
            self.assertEqual(parse_all("よまい", "ja", **options)[0].value, 3)
            self.assertEqual(len(parse_all("にまい", "ja", **options)), 1)
            self.assertEqual(parse_all("ひとまい", "ja", **options)[0].value, 1)

    def test_range_script_and_options(self):
        self.assertTrue(recognise("十三月", "ja"))
        self.assertEqual(parse_all("十三月", "ja"), ())
        self.assertEqual(parse_all("六百", "ja", kanji=False), ())
        self.assertEqual(parse_all("ろっぴゃく", "ja", kanji=True), ())
        self.assertEqual(parse_all("ろっぴゃく", "ja", context="minute"), ())
        self.assertEqual(parse_all(" ろっぴゃく ", "ja")[0].value, 600)

    def test_cli(self):
        result = subprocess.run(
            [sys.executable, "-m", "numerals", "-l", "ja", "--parse", "--explain", "六百本"],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ろっぴゃっぽん", result.stdout)
        self.assertIn("ろっぴゃくほん", result.stdout)
        self.assertIn("delete final vowel", result.stdout)


if __name__ == "__main__":
    compare()
