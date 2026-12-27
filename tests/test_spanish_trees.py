"""Compare Spanish agreement trees with the original flat grammar."""

import random
import unittest
from dataclasses import FrozenInstanceError

from numerals import parse_all, recognise
from numerals import spanish as es


def lexical(n, *, millardo=False, negative=es.MINUS):
    return next(es.generate(n, millardo=millardo, negative=negative))


class Agreement(unittest.TestCase):
    def test_same_lexeme_in_two_roles(self):
        tree = lexical(21_021)
        self.assertIs(tree.pre_head, tree.post_head)
        self.assertIsInstance(tree, es.LexicalTree)
        self.assertIsInstance(tree, es.UnsignedNumeral)
        for gender, left, first, last in [
            ("standalone", "masculine", "veintiún", "veintiuno"),
            ("masculine", "masculine", "veintiún", "veintiún"),
            ("feminine", "feminine", "veintiuna", "veintiuna"),
        ]:
            with self.subTest(gender=gender):
                items = es.agree(tree, gender=gender)
                self.assertEqual(items, es.NumeralPhrase(
                    es.Occurrence(tree.pre_head, left), es.Occurrence(es.MIL),
                    es.Occurrence(tree.post_head, gender)))
                words = es.inflect_tree(items)
                self.assertEqual(words.pre_head.form, first)
                self.assertEqual(words.post_head.form, last)
                self.assertEqual(es.orthography(es.linearise_forms(words)), f"{first} mil {last}")
        with self.assertRaises(FrozenInstanceError):
            items.head = None
        with self.assertRaises(ValueError):
            es.agree(tree, gender="other")

    def test_agreement_scope_with_identical_subtrees(self):
        tree = lexical(21_021_021_021)
        self.assertEqual(tree.pre_head, tree.post_head)
        items = es.agree(tree, gender="feminine")
        self.assertEqual(items.pre_head.pre_head.gender, "masculine")
        self.assertEqual(items.pre_head.post_head.gender, "masculine")
        self.assertEqual(items.post_head.pre_head.gender, "feminine")
        self.assertEqual(items.post_head.post_head.gender, "feminine")
        self.assertTrue(items.head.plural)
        forms = es.inflect_tree(items)
        self.assertEqual(es.orthography(es.linearise_forms(forms.pre_head)), "veintiún mil veintiún")
        self.assertEqual(es.orthography(es.linearise_forms(forms.post_head)), "veintiuna mil veintiuna")
        text = "veintiún mil veintiún millones veintiuna mil veintiuna"
        self.assertEqual(es.orthography(es.linearise_forms(forms)), text)
        result, = parse_all(text, "es", gender="feminine")
        self.assertEqual(result.lexical_tree, tree)
        for wrong in (text.replace("veintiún", "veintiuna", 1), text.replace("veintiuna", "veintiún", 1),
                      text.replace("millones", "millón")):
            self.assertFalse(recognise(wrong, "es", gender="feminine"))
        trace = list(es.explain(items))
        self.assertIn("pre_head.head mil within head millón", trace[0])
        self.assertIn("post_head.head mil within outer context", trace[4])
        self.assertIn("post_head.post_head  veintiuno  feminine  (outer context)", trace)

    def test_explain_local_controllers(self):
        self.assertEqual(list(es.explain(es.agree(lexical(100_101)))), [
            "pre_head  ciento  masculine  (no local post-head dependent)",
            "head  mil  invariant",
            "post_head.head  ciento  standalone  (local post-head dependent)",
            "post_head.post_head  uno  standalone  (outer context)",
        ])
        trace = list(es.explain(es.agree(lexical(-2_000_031, negative=es.NEGATIVO), gender="feminine")))
        self.assertEqual(trace, [
            "adjective  negativo  feminine  (outer context)",
            "head.pre_head  dos  masculine  (head.head millón)",
            "head.head  millón  plural  (from head.pre_head)",
            "head.post_head.tens  treinta  standalone  (fixed)",
            "head.post_head.units  uno  feminine  (outer context)",
        ])

    def test_hundreds_inherit_the_local_gender(self):
        items = es.agree(lexical(221_021_221_021), gender="feminine")
        forms = es.inflect_tree(items)
        self.assertEqual(forms.pre_head.pre_head.head.form, "doscientos")
        self.assertEqual(forms.post_head.pre_head.head.form, "doscientas")
        self.assertIsNone(forms.post_head.pre_head.pre_head)

    def test_only_a_local_post_head_makes_ciento_continue(self):
        items = es.agree(lexical(100_101))
        self.assertEqual(items.pre_head.lexeme, items.post_head.head.lexeme)
        self.assertFalse(items.pre_head.continuing)
        self.assertTrue(items.post_head.head.continuing)
        forms = es.inflect_tree(items)
        self.assertEqual(forms.pre_head.reason, "exact hundred")
        self.assertEqual(forms.post_head.head.reason, "")
        self.assertEqual(es.orthography(es.linearise_forms(forms)), "cien mil ciento uno")
        for n, text in [(100, "cien"), (101_100, "ciento un mil cien"),
                        (100_000_100, "cien millones cien")]:
            words = es.inflect_tree(es.agree(lexical(n)))
            self.assertEqual(es.orthography(es.linearise_forms(words)), text)

    def test_whole_pre_head_selects_scale_number(self):
        for n, millardo, plural, text in [
            (2_000, False, False, "dos mil"),
            (10**6, False, False, "un millón"),
            (21 * 10**6, False, True, "veintiún millones"),
            (101 * 10**6, False, True, "ciento un millones"),
            (10**9, False, True, "mil millones"),
            (10**9, True, False, "un millardo"),
            (2 * 10**9, True, True, "dos millardos"),
            (2 * 10**12, False, True, "dos billones"),
        ]:
            with self.subTest(n=n, millardo=millardo):
                items = es.agree(lexical(n, millardo=millardo))
                self.assertEqual(items.head.plural, plural)
                forms = es.inflect_tree(items)
                self.assertEqual(forms.head.reason, "plural scale noun" if plural else "")
                self.assertEqual(es.orthography(es.linearise_forms(forms)), text)

    def test_ordering_supplies_y_and_places_the_sign(self):
        for marker, text in [(es.MINUS, "menos mil treinta y una"),
                             (es.NEGATIVO, "mil treinta y una negativa")]:
            tree = lexical(-1031, negative=marker)
            words = es.inflect_tree(es.agree(tree, gender="feminine"))
            body = words.complement if marker == es.MINUS else words.head
            self.assertIsNone(body.pre_head)
            self.assertIsInstance(body.post_head, es.TensCompound)
            self.assertEqual(body.post_head.units.form, "una")
            self.assertEqual(es.orthography(es.linearise_forms(words)), text)


def flat_occurrences(tree, gender):
    """Original flat traversal, independent of the agreement tree used by es.linearise."""
    match tree:
        case es.Lexeme():
            return (es.Occurrence(tree, gender),)
        case es.SignPhrase(sign, complement):
            return (es.Occurrence(sign), *flat_occurrences(complement, gender))
        case es.ModifiedNumeral(adjective, head):
            words = flat_occurrences(head, gender)
            if tree.preposed:
                return (es.Occurrence(adjective), *words)
            return (*words, es.Occurrence(adjective, gender))
        case es.TensCompound(tens, units):
            return (es.Occurrence(tens), es.Occurrence(es.AND), es.Occurrence(units, gender))
        case es.NumeralPhrase(pre_head, head, post_head):
            if pre_head is None:
                phrase = (es.Occurrence(head, gender, continuing=post_head is not None),)
            else:
                local = "feminine" if head == es.MIL and gender == "feminine" else "masculine"
                plural = pre_head != es.ONE and (head.plural_form is not None or head in es.PLURALS)
                phrase = (*flat_occurrences(pre_head, local), es.Occurrence(head, plural=plural))
            return phrase if post_head is None else (*phrase, *flat_occurrences(post_head, gender))
        case _:
            raise TypeError("expected a Spanish lexical tree")


class Parity(unittest.TestCase):
    def check_tree(self, tree, gender):
        flat = flat_occurrences(tree, gender)
        items = es.agree(tree, gender=gender)
        forms = es.inflect_tree(items)
        # Removing annotations must reconstruct the precise input at both stages.
        self.assertEqual(es.map_tree(lambda item: item.lexeme, items), tree)
        self.assertEqual(es.map_tree(lambda word: word.lexeme, forms), tree)
        self.assertEqual(es.linearise(tree, gender=gender), flat)
        self.assertEqual(es.linearise_forms(forms), es.inflect(flat))

    def test_small_numbers_and_scale_boundaries(self):
        values = set(range(1000)) | {21_021, 31_031, 100_101, 221_021_221_021, max(es.ES) * 10**6 - 1}
        for scale in es.SCALE:
            for q in (1, 2, 21, 100, 101):
                values.update((q * scale - 1, q * scale, q * scale + 1))
        for n in sorted(values):
            for tree in es.generate(n):
                for gender in es.GENDERS:
                    with self.subTest(n=n, gender=gender, tree=tree):
                        self.check_tree(tree, gender)

    def test_seeded_sample_across_supported_magnitudes(self):
        rng = random.Random(21_021)
        for i in range(1800):
            n = rng.randrange(10**rng.randrange(1, 79))
            tree = lexical(n if i % 2 else -n, millardo=rng.choice((True, False)),
                           negative=rng.choice((es.MINUS, es.NEGATIVO)))
            gender = rng.choice(es.GENDERS)
            with self.subTest(i=i, n=n, gender=gender):
                self.check_tree(tree, gender)

    def test_both_negative_orders(self):
        for n in (-1, -31, -100_101, -21_031_021_031):
            for marker in (es.MINUS, es.NEGATIVO):
                for gender in es.GENDERS:
                    with self.subTest(n=n, marker=marker, gender=gender):
                        self.check_tree(lexical(n, negative=marker), gender)

    def test_recursive_signs_and_adjective_position(self):
        for adjective in (es.POSITIVO, es.NEGATIVO):
            for preposed in (False, True):
                for head in (es.ZERO, lexical(31), lexical(21_021)):
                    modified = es.ModifiedNumeral(adjective, head, preposed=preposed)
                    tree = es.SignPhrase(es.PLUS, es.SignPhrase(es.MINUS, modified))
                    for gender in es.GENDERS:
                        if preposed and gender != "standalone":
                            with self.assertRaises(ValueError):
                                es.agree(tree, gender=gender)
                            continue
                        self.check_tree(tree, gender)
                        self.assertIn(tree, recognise(es.realise(tree, gender=gender), "es", gender=gender))

    def test_custom_scale_noun(self):
        head = es.Lexeme("grupo", plural_form="grupos")
        tree = es.NumeralPhrase(lexical(21), head, es.ONE)
        self.check_tree(tree, "feminine")
        self.assertEqual(es.realise(tree, gender="feminine"), "veintiún grupos una")
        self.assertIn("head  grupo  plural  (from pre_head)", es.explain(es.agree(tree)))


class Structure(unittest.TestCase):
    def test_mapping_visits_each_position_and_preserves_the_tree(self):
        tree = lexical(21_021)
        leaves = []

        def visit(word):
            leaves.append(word)
            return es.Occurrence(word)

        items = es.map_tree(visit, tree)
        self.assertEqual(leaves, [tree.pre_head, es.MIL, tree.post_head])
        self.assertIsNot(items.pre_head, items.post_head)
        self.assertEqual(es.map_tree(es.inflect_one, items), es.inflect_tree(items))
        self.assertEqual(es.map_tree(lambda item: item.lexeme, items), tree)

    def test_mapping_cannot_remove_or_insert_a_constituent(self):
        for invalid in (None, lexical(31)):
            with self.assertRaises(TypeError):
                es.map_tree(lambda word: invalid if word == es.ONE else word, lexical(1001))

    def test_reject_mixed_stages_and_illegal_constituents(self):
        items = es.agree(lexical(31))
        with self.assertRaises(TypeError):
            es.NumeralPhrase(items, es.MIL)
        with self.assertRaises(TypeError):
            es.TensCompound(items.tens, es.ONE)
        with self.assertRaises(ValueError):
            es.NumeralPhrase(es.Occurrence(es.ONE), es.Occurrence(es.MIL))
        with self.assertRaises(ValueError):
            es.ModifiedNumeral(es.Occurrence(es.NEGATIVO), es.agree(lexical(-2)))
        with self.assertRaises(TypeError):
            es.inflect_tree(lexical(31))
        with self.assertRaises(TypeError):
            es.linearise_forms(items)
        with self.assertRaises(TypeError):
            es.agree(items)
        with self.assertRaises(TypeError):
            list(es.explain(lexical(31)))
