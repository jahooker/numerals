"""An arithmetic expression cannot tell us which words the speaker chose."""

import unittest

from numerals import Atom, Neg, parse, parse_all, recognise
from numerals import spanish as es


class SpanishSigns(unittest.TestCase):
    def test_wording_survives_recognition(self):
        five = es.Lexeme("cinco")
        cases = {
            "cinco": five,
            "más cinco": es.SignPhrase(es.PLUS, five),
            "cinco positivo": es.ModifiedNumeral(es.POSITIVO, five),
            "positivo cinco": es.ModifiedNumeral(es.POSITIVO, five, preposed=True),
            "menos cinco": es.SignPhrase(es.MINUS, five),
            "cinco negativo": es.ModifiedNumeral(es.NEGATIVO, five),
            "negativo cinco": es.ModifiedNumeral(es.NEGATIVO, five, preposed=True),
        }
        self.assertEqual(len(set(cases.values())), len(cases))
        for text, phrase in cases.items():
            with self.subTest(text=text):
                self.assertEqual(recognise(text, "es"), (phrase,))
                self.assertEqual(es.realise(phrase), text)
                expected = Neg(Atom(5)) if text in ("menos cinco", "cinco negativo", "negativo cinco") else Atom(5)
                self.assertEqual(parse(text, "es"), expected)
                self.assertEqual(es.interpret(phrase), expected)
        self.assertEqual(recognise("  MA\u0301S  CINCO ", "es"), (cases["más cinco"],))

    def test_adjective_position_survives_the_round_trip(self):
        for n, adjective in [(21_021, es.POSITIVO), (-21_021, es.NEGATIVO)]:
            head, = es.generate(abs(n))
            for preposed in (False, True):
                phrase, = es.generate(n, marker=adjective, preposed=preposed)
                self.assertEqual(phrase, es.ModifiedNumeral(adjective, head, preposed=preposed))
                text = es.realise(phrase)
                self.assertEqual(recognise(text, "es"), (phrase,))
                self.assertEqual(es.denote(phrase), n)

    def test_agreement_changes_forms_only(self):
        phrase = es.ModifiedNumeral(es.POSITIVO, es.ONE)
        self.assertEqual(es.realise(phrase), "uno positivo")
        self.assertEqual(es.realise(phrase, gender="feminine"), "una positiva")
        result, = parse_all("una positiva", "es")
        self.assertEqual(result.lexical_tree, phrase)
        self.assertEqual(result.lexemes, ("uno", "positivo"))
        self.assertIn("positivo → positiva (feminine agreement)", result.changes)
        self.assertEqual(result.tree, Atom(1))
        self.assertEqual(es.syllable_count(phrase, gender="feminine"), 6)
        self.assertFalse(recognise("una positiva", "es", gender="standalone"))
        self.assertFalse(recognise("cinco positiva", "es", gender="masculine"))
        self.assertFalse(recognise("positivo cinco", "es", gender="feminine"))
        with self.assertRaises(ValueError):
            es.realise(es.ModifiedNumeral(es.POSITIVO, es.ONE, preposed=True), gender="feminine")

    def test_scope_and_local_agreement(self):
        base = next(es.generate(21_000_221))
        words = "veintiún millones doscientas veintiuna"
        for marker, text, extra in [
            (es.PLUS, f"más {words}", 1), (es.MINUS, f"menos {words}", 2),
            (es.POSITIVO, f"{words} positiva", 4), (es.NEGATIVO, f"{words} negativa", 4),
        ]:
            with self.subTest(text=text):
                value = -21_000_221 if marker in (es.MINUS, es.NEGATIVO) else 21_000_221
                phrase = next(es.generate(value, marker=marker))
                self.assertEqual(es.realise(phrase, gender="feminine"), text)
                self.assertEqual(recognise(text, "es"), (phrase,))
                self.assertEqual(es.lexeme_count(phrase), es.lexeme_count(base) + 1)
                self.assertEqual(es.syllable_count(phrase, gender="feminine"),
                                 es.syllable_count(base, gender="feminine") + extra)
                tree = es.interpret(base)
                self.assertEqual(parse(text, "es"), Neg(tree) if marker in (es.MINUS, es.NEGATIVO) else tree)

    def test_no_regrouping_or_global_sign_preference(self):
        a, b = es.generate(10**9)
        self.assertNotEqual(es.interpret(a), es.interpret(b))
        for base in (a, b):
            phrase = es.SignPhrase(es.PLUS, base)
            text = es.realise(phrase)
            self.assertEqual(parse(text, "es", menos_or_negativo="negativo"), es.interpret(base))
            self.assertEqual(recognise(text, "es"), (phrase,))
        self.assertFalse(recognise("más un millardo", "es", millardo=False))
        self.assertFalse(recognise("negativo cinco", "es", menos_or_negativo="menos"))
        self.assertEqual(es.spell(1), "uno")
        self.assertEqual(es.spell(-1), "menos uno")
        self.assertEqual(es.spell(-1, menos_or_negativo="negativo"), "uno negativo")

    def test_agreement_and_negative_filter_under_signs(self):
        phrase = es.SignPhrase(es.PLUS, es.ModifiedNumeral(es.NEGATIVO, es.ONE))
        text = "más una negativa"
        self.assertEqual(es.realise(phrase, gender="feminine"), text)
        self.assertEqual(recognise(text, "es", menos_or_negativo="negativo"), (phrase,))
        self.assertFalse(recognise(text, "es", gender="standalone"))
        self.assertFalse(recognise(text, "es", menos_or_negativo="menos"))
        self.assertFalse(recognise("menos menos uno", "es", menos_or_negativo="negativo"))
        self.assertFalse(recognise("menos negativo uno", "es", gender="feminine"))
        for preference in ("menos", "negativo"):
            self.assertFalse(recognise("menos uno negativo", "es", menos_or_negativo=preference))

    def test_bad_signs_are_rejected_before_interpretation(self):
        for text in ("más", "positivo", "mas uno", "uno más", "positiva una", "uno positiva",
                     "una positivo", "más positivo uno positivo", "más menos", "menos uno negativa",
                     "uno positivo negativo", "positivo positivo uno", "mil más uno", "uno más dos",
                     "más cero", "cero positivo", "positivo cero", "cero negativa", "menos cero"):
            with self.subTest(text=text):
                self.assertEqual(recognise(text, "es"), ())
        for invalid in (es.Lexeme("cero"), es.PLUS, es.AND, es.SignPhrase(es.MINUS, es.ONE)):
            with self.assertRaises(ValueError):
                es.ModifiedNumeral(es.POSITIVO, invalid)
            with self.assertRaises(ValueError):
                es.NumeralPhrase(None, es.MIL, invalid)
        with self.assertRaises(ValueError):
            es.ModifiedNumeral(es.Lexeme("positiva"), es.ONE)
        with self.assertRaises(ValueError):
            next(es.generate(1, marker=es.PLUS, preposed=True))
        for marker in (es.PLUS, es.POSITIVO):
            with self.assertRaises(ValueError):
                next(es.generate(-1, negative=marker))
