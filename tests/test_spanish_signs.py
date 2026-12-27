"""An arithmetic expression cannot tell us which words the speaker chose."""

import unittest

from numerals import Atom, Neg, Pos, parse, parse_all, recognise
from numerals import spanish as es


class SpanishSigns(unittest.TestCase):
    def test_wording_survives_recognition(self):
        five = es.Lexeme("cinco")
        bare = Atom(5)
        cases = {
            "cinco": (five, bare),
            "más cinco": (es.SignPhrase(es.PLUS, five), Pos(bare)),
            "cinco positivo": (es.ModifiedNumeral(es.POSITIVO, five), Pos(bare)),
            "positivo cinco": (es.ModifiedNumeral(es.POSITIVO, five, preposed=True), Pos(bare)),
            "menos cinco": (es.SignPhrase(es.MINUS, five), Neg(bare)),
            "cinco negativo": (es.ModifiedNumeral(es.NEGATIVO, five), Neg(bare)),
            "negativo cinco": (es.ModifiedNumeral(es.NEGATIVO, five, preposed=True), Neg(bare)),
        }
        self.assertEqual(len({phrase for phrase, _ in cases.values()}), len(cases))
        for text, (phrase, expected) in cases.items():
            with self.subTest(text=text):
                self.assertEqual(recognise(text, "es"), (phrase,))
                self.assertEqual(es.realise(phrase), text)
                self.assertEqual(parse(text, "es"), expected)
                self.assertEqual(es.interpret(phrase), expected)
        self.assertEqual(recognise("  MA\u0301S  CINCO ", "es"), (cases["más cinco"][0],))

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
        self.assertEqual(result.tree, Pos(Atom(1)))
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
                self.assertEqual(parse(text, "es"), Neg(tree) if marker in (es.MINUS, es.NEGATIVO) else Pos(tree))

    def test_no_regrouping_or_global_sign_preference(self):
        a, b = es.generate(10**9)
        self.assertNotEqual(es.interpret(a), es.interpret(b))
        for base in (a, b):
            phrase = es.SignPhrase(es.PLUS, base)
            text = es.realise(phrase)
            self.assertEqual(parse(text, "es", menos_or_negativo="negativo"), Pos(es.interpret(base)))
            self.assertEqual(recognise(text, "es"), (phrase,))
        self.assertFalse(recognise("más un millardo", "es", millardo=False))
        self.assertFalse(recognise("negativo cinco", "es", menos_or_negativo="menos"))
        self.assertEqual(es.spell(1), "uno")
        self.assertEqual(es.spell(-1), "menos uno")
        self.assertEqual(es.spell(-1, menos_or_negativo="negativo"), "uno negativo")

    def test_zero_obeys_adjective_position_and_agreement(self):
        for adjective, front, feminine in ((es.POSITIVO, "positivo cero", "cero positiva"),
                                           (es.NEGATIVO, "negativo cero", "cero negativa")):
            preposed, = es.generate(0, marker=adjective, preposed=True)
            self.assertEqual(es.realise(preposed), front)
            self.assertEqual(recognise(front, "es"), (preposed,))
            self.assertFalse(recognise(front, "es", gender="feminine"))
            final = es.ModifiedNumeral(adjective, es.ZERO)
            self.assertEqual(es.realise(final, gender="feminine"), feminine)
            self.assertEqual(recognise(feminine, "es", gender="feminine"), (final,))
            self.assertFalse(recognise(feminine, "es", gender="standalone"))
        self.assertFalse(recognise("menos cero", "es", menos_or_negativo="negativo"))
        self.assertFalse(recognise("cero negativo", "es", menos_or_negativo="menos"))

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
                     "cero más", "negativo menos cero", "cero negativo positivo", "cero mil", "mil cero"):
            with self.subTest(text=text):
                self.assertEqual(recognise(text, "es"), ())
        with self.assertRaises(ValueError):
            es.NumeralPhrase(None, es.MIL, es.ZERO)
        for invalid in (es.PLUS, es.AND, es.SignPhrase(es.MINUS, es.ONE)):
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
