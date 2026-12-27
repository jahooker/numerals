"""English readings of decimal notation and years."""

import unittest
from itertools import product

from numerals import (
    EN,
    Add,
    AmbiguousNumeralError,
    Atom,
    Expr,
    Half,
    Mul,
    Neg,
    NumberSequence,
    ParseError,
    Pos,
    ReadingAnalysis,
    analyse,
    compose,
    decompositions,
    digits,
    english,
    evaluate,
    interpret_reading,
    parse,
    parse_all,
    parse_all_readings,
    parse_reading,
    prefer_dozens,
    prefer_gross,
    prefer_hundreds,
    prefer_myriad,
    prefer_score,
    prefer_sequence,
    prefer_year,
    readings,
    select,
    sequence,
    spell,
)
from numerals.english import Scale, Writer, minus


class DecimalReadings(unittest.TestCase):
    def test_cardinal_and_digit_zero(self):
        self.assertEqual(spell(0, "en"), "zero")
        self.assertEqual(spell("0", "en"), "oh")
        self.assertEqual(spell("2012", "en"), "two oh one two")
        self.assertEqual(spell(2012, "en", context="digits"), "two oh one two")
        self.assertEqual(analyse("01", "en").reading, NumberSequence((Atom(0), Atom(1))))

    def test_single_zero_is_contextual(self):
        zero = Atom(0)
        self.assertEqual(spell(zero, "en"), "zero")
        for context, word in [("number", "zero"), ("year", "zero"),
                              ("digits", "oh"), ("pairs", "oh")]:
            with self.subTest(context=context):
                self.assertEqual(list(readings(0, "en", context=context)), [zero])
                self.assertEqual(spell(zero, "en", context=context), word)
                self.assertEqual(english.lexicalise(zero, context=context), english.Lexeme(word))
                result, = parse_all_readings(word, "en", context=context)
                self.assertEqual(result.reading, zero)
                self.assertEqual(result.lexemes, (word,))
                self.assertEqual(result.text, word)
                other = "oh" if word == "zero" else "zero"
                self.assertEqual(parse_all_readings(other, "en", context=context), ())

    def test_digit_names_belong_to_the_writer_and_context(self):
        writer = Writer()
        writer.digit_names.update({"0": "nought", "1": "ace"})
        self.assertEqual(writer.spell("0"), "nought")
        self.assertEqual(writer.phonenumberlike("0"), "nought")
        self.assertEqual(writer.bunched("0", step=2), "nought")
        self.assertEqual(writer.digitwise(0), "zero")
        self.assertEqual(writer.spell("01"), "nought ace")
        self.assertEqual(writer.spell("01", context="pairs"), "nought one")
        self.assertEqual(writer.spell("01", context="year"), "nought one")
        self.assertEqual(writer.spell(0, context="year"), "zero")
        self.assertEqual(writer.spell(101, context="year"), "one nought one")
        self.assertEqual(writer.spell(101), "one hundred and one")

    def test_same_digits_different_values(self):
        examples = [
            ("two thousand and twelve", 2012),
            ("twenty twelve", (20, 12)),
            ("two oh one two", (2, 0, 1, 2)),
        ]
        for words, value in examples:
            with self.subTest(words=words):
                result, = parse_all_readings(words, "en")
                self.assertEqual(result.value, value)
                self.assertEqual(interpret_reading(result.reading), value)
                self.assertEqual(result.digits, "2012")

    def test_same_sequence_in_two_contexts(self):
        year = analyse("2012", "en", context="year")
        pairs = analyse("2012", "en", context="pairs")
        self.assertEqual(year, pairs)
        self.assertIsInstance(year.lexical_tree, english.SequencePhrase)
        self.assertIsInstance(year.reading, NumberSequence)
        self.assertEqual(year.value, (20, 12))
        with self.assertRaises(TypeError):
            evaluate(year.reading)

    def test_order_and_arithmetic_within_groups(self):
        first = sequence(Add(Atom(2), Atom(3)), Atom(0))
        second = sequence(Atom(5), Atom(0))
        self.assertNotEqual(first, second)
        self.assertEqual(interpret_reading(first), (5, 0))
        self.assertEqual(interpret_reading(second), (5, 0))
        self.assertEqual(interpret_reading(sequence(Atom(0), first)), (0, (5, 0)))
        self.assertEqual(interpret_reading(Neg(Atom(2))), -2)

    def test_nineteen_oh_one(self):
        result = analyse("1901", "en", context="pairs")
        self.assertIsInstance(result, ReadingAnalysis)
        self.assertEqual(result.reading, NumberSequence((
            compose(19, EN),
            NumberSequence((Atom(0), Atom(1))),
        )))
        self.assertEqual(result.lexical_tree, english.SequencePhrase((
            english.Lexeme("nineteen"),
            english.SequencePhrase((english.Lexeme("oh"), english.Lexeme("one"))),
        )))
        self.assertEqual(result.lexemes, ("nineteen", "oh", "one"))
        self.assertEqual(result.text, "nineteen oh one")
        self.assertEqual(result.digits, "1901")
        self.assertEqual(result.value, (19, (0, 1)))
        self.assertIn("⟨19, ⟨0, 1⟩⟩", result.explain())

    def test_group_boundaries(self):
        self.assertEqual(spell("004405", "en", context="pairs"), "oh oh forty-four oh five")
        self.assertEqual(spell("201", "en", context="pairs"), "twenty one")
        self.assertEqual(spell("21", "en", context="pairs"), "twenty-one")
        reading = NumberSequence((compose(101, EN), Atom(2)))
        self.assertEqual(spell(reading, "en"), "one hundred and one two")

    def test_every_reading_preserves_the_input(self):
        for length in range(1, 5):
            for chars in product("012", repeat=length):
                text = "".join(chars)
                for context in ("digits", "pairs", "year"):
                    choices = list(readings(text, "en", context=context))
                    self.assertTrue(choices)
                    for choice in choices:
                        self.assertEqual(digits(choice), text)
                        result = analyse(choice, "en", context=context)
                        self.assertEqual(result.reading, choice)
                        self.assertIn(result, parse_all_readings(result.text, "en"))
                        self.assertEqual(parse_reading(result.text, "en", context=context), choice)

    def test_invalid_sources(self):
        for source in ("", " 1", "-1", "+1", "１２", "1.0", "1_2"):
            for context in ("digits", "pairs", "year"):
                with self.subTest(source=source, context=context), self.assertRaises(ValueError):
                    spell(source, "en", context=context)
        for source in (True, 1.5, None):
            with self.assertRaises(TypeError):
                spell(source, "en", context="digits")
        for source, context in [(-1, "pairs"), (10000, "year"), (1, "unknown")]:
            with self.assertRaises(ValueError):
                spell(source, "en", context=context)
        with self.assertRaises(TypeError):
            spell("001", "en", context="number")
        for option in ({"ordinal": True}, {"inverted": True}, {"preference": prefer_hundreds}):
            with self.assertRaises(ValueError):
                spell(2012, "en", context="year", **option)

    def test_sequence_preserves_nesting_and_collapses_single_groups(self):
        pair = NumberSequence((Atom(0), Atom(1)))
        self.assertIs(sequence(pair), pair)
        self.assertEqual(sequence(Atom(0), pair), NumberSequence((Atom(0), pair)))
        self.assertNotEqual(sequence(Atom(0), pair), sequence(Atom(0), Atom(0), Atom(1)))
        for context in ("digits", "pairs", "year"):
            self.assertEqual(list(readings("01", "en", context=context)), [pair])
        self.assertEqual(list(readings("21", "en", context="pairs")), [compose(21, EN)])

    def test_explicit_cardinals_must_fit_their_positions(self):
        for context, limit in (("digits", 10), ("pairs", 100), ("year", 10_000)):
            for tree in (compose(limit, EN), Pos(Atom(0)), Neg(Atom(1))):
                with self.subTest(context=context, tree=tree), self.assertRaises(ValueError):
                    spell(tree, "en", context=context)

    def test_explicit_groupings_must_match_the_requested_context(self):
        contexts = ("digits", "pairs", "year")
        for source, target in product(contexts, repeat=2):
            with self.subTest(source=source, target=target):
                reading = parse_reading("oh oh one", "en", context=source)
                if source == target:
                    self.assertIs(analyse(reading, "en", context=target).reading, reading)
                else:
                    with self.assertRaises(ValueError):
                        spell(reading, "en", context=target)
                    with self.assertRaises(ValueError):
                        english.lexicalise(reading, context=target)

    def test_explicit_sequences_reject_incompatible_widths_and_alignment(self):
        writer = Writer()
        for words, source, target in [
            ("twenty twelve", "year", "digits"),
            ("twenty twelve", "pairs", "number"),
            ("twenty twelve", "pairs", "things"),
            ("one two", "digits", "pairs"),
            ("one two", "digits", "year"),
            ("one twelve", "year", "pairs"),
            ("twenty one", "pairs", "year"),
            ("twelve thirty-four five", "pairs", "year"),
        ]:
            with self.subTest(words=words, target=target):
                reading = parse_reading(words, "en", context=source)
                with self.assertRaises(ValueError):
                    writer.analyse_reading(reading, context=target)
                self.assertEqual(writer.spell(reading), words)

    def test_explicit_sequences_can_share_contexts(self):
        for words, contexts in [
            ("oh one", ("digits", "pairs", "year")),
            ("twenty twelve", ("pairs", "year")),
            ("nineteen oh one", ("pairs", "year")),
            ("oh oh forty-four oh five", ("pairs",)),
        ]:
            reading = parse_reading(words, "en")
            for context in contexts:
                with self.subTest(words=words, context=context):
                    result = analyse(reading, "en", context=context)
                    self.assertIs(result.reading, reading)
                    self.assertEqual(result.text, words)
                    self.assertEqual(parse_reading(result.text, "en", context=context), reading)

    def test_unavailable_structured_readings(self):
        for code in ("es", "ja"):
            with self.subTest(language=code), self.assertRaises(ValueError):
                readings("0012", code, context="digits")

    def test_invalid_readings(self):
        for parts in ((), (Atom(1),), (sequence(Atom(0), Atom(1)),)):
            with self.assertRaises(ValueError):
                NumberSequence(parts)
        with self.assertRaises(ValueError):
            sequence()
        with self.assertRaises(TypeError):
            sequence("1")
        with self.assertRaises(TypeError):
            NumberSequence([Atom(1), Atom(2)])
        with self.assertRaises(TypeError):
            NumberSequence((Atom(1), 2))
        for part in (Neg(Atom(1)), Neg(Atom(0)), Pos(Atom(0)), Add(Atom(2), Neg(Atom(1))),
                     Mul(Atom(2), Pos(Atom(1))), Half(Atom(100))):
            with self.assertRaises(ValueError):
                NumberSequence((Atom(1), part))
        with self.assertRaises(ValueError):
            spell(NumberSequence((Add(Atom(7), Atom(4)), Atom(1))), "en")
        with self.assertRaises(ValueError):
            spell(Atom(0), "en", context="unknown")

    def test_arithmetic_parser_is_unchanged(self):
        self.assertFalse(list(parse_all("nineteen oh one", "en")))
        self.assertFalse(list(parse_all("twenty twelve", "en")))
        self.assertFalse(parse_all("twenty one", "en"))
        self.assertEqual(parse("twenty-one", "en"), compose(21, EN))


class ReadingParser(unittest.TestCase):
    def test_cardinal_phrases_keep_their_signs_and_structure(self):
        for text in ("plus zero", "minus zero", "negative two", "minus negative two",
                     "half a thousand", "two and a half thousand"):
            with self.subTest(text=text):
                result, = parse_all_readings(text, "en")
                cardinal, = parse_all(text, "en")
                self.assertEqual(result.lexical_tree, cardinal.lexical_tree)
                self.assertEqual(result.reading, cardinal.tree)
                self.assertEqual(parse_all_readings(text, "en", context="year"), ())


    def test_shared_year_and_pair_trees_appear_once(self):
        for words, source in [("  NINETEEN  oh\nOne ", "1901"), ("twenty twelve", "2012")]:
            expected = analyse(source, "en", context="pairs")
            self.assertEqual(parse_all_readings(words, "en"), (expected,))
            self.assertEqual(parse_reading(words, "en"), expected.reading)
            for context in ("year", "pairs"):
                self.assertEqual(parse_reading(words, "en", context=context), expected.reading)

    def test_hyphens_and_padding(self):
        for words, source in [("twenty one", "201"), ("twenty-one", "21"),
                              ("oh oh forty-four oh five", "004405"), ("oh oh oh", "000")]:
            reading = parse_reading(words, "en", context="pairs")
            self.assertEqual(digits(reading), source)
            self.assertEqual(spell(reading, "en"), words)
        self.assertEqual(parse_reading("zero", "en"), Atom(0))
        self.assertEqual(parse_reading("oh", "en"), Atom(0))

    def test_same_digits_different_boundaries(self):
        # 0 | 0 | 1, 00 | 1 and 0 | 01 all sound alike.
        words = "oh oh one"
        choices = parse_all_readings(words, "en")
        self.assertEqual(len(choices), 3)
        self.assertEqual({a.digits for a in choices}, {"001"})
        self.assertEqual({a.value for a in choices}, {(0, 0, 1), ((0, 0), 1), (0, (0, 1))})
        with self.assertRaises(AmbiguousNumeralError) as caught:
            parse_reading(words, "en")
        self.assertEqual(caught.exception.analyses, choices)
        for context in ("digits", "pairs", "year"):
            expected = analyse("001", "en", context=context)
            self.assertIn(expected, choices)
            self.assertEqual(parse_reading(words, "en", context=context), expected.reading)

    def test_only_distinct_structures_count_as_ambiguity(self):
        for words, tree in [("one", Atom(1)), ("twenty-one", compose(21, EN)),
                            ("oh one", sequence(Atom(0), Atom(1))),
                            ("negative one", Neg(Atom(1)))]:
            self.assertEqual(parse_reading(words, "en"), tree)
            self.assertEqual(len(parse_all_readings(words, "en")), 1)
        one, zero = Atom(1), Atom(0)
        self.assertEqual({a.reading for a in parse_all_readings("one oh one", "en")},
                         {sequence(one, zero, one), sequence(one, sequence(zero, one))})

    def test_every_year_construction_including_non_default_choices(self):
        for source in ("0", "0012", "101", "1900", "1901", "2000", "2012", "9999"):
            for reading in readings(source, "en", context="year"):
                words = spell(reading, "en")
                self.assertEqual(parse_reading(words, "en", context="year"), reading)

    def test_reject_unlicensed_phrases_and_alignments(self):
        for context, phrases in [
            (None, ["", "  ", "2012", "oh-zero", "twenty--one", "one and twenty",
                    "twenty-first", "negative oh one", "nineteen zero one", "oh cats"]),
            ("number", ["twenty twelve", "oh"]),
            ("digits", ["zero", "twelve", "oh twenty-one"]),
            ("pairs", ["zero", "one two", "one oh one", "one hundred", "one twelve"]),
            ("year", ["oh", "twenty one", "negative one", "ten thousand",
                      "oh oh oh oh oh", "twenty twelve three"]),
        ]:
            for words in phrases:
                with self.subTest(words=words, context=context):
                    self.assertEqual(parse_all_readings(words, "en", context=context), ())
                    with self.assertRaises(ParseError):
                        parse_reading(words, "en", context=context)

    def test_pair_and_year_alignment(self):
        for context, words, value in [
            ("pairs", "twenty one", (20, 1)),
            ("year", "two oh one", (2, (0, 1))),
            ("pairs", "oh one oh two three", ((0, 1), (0, 2), 3)),
            ("year", "oh twelve", (0, 12)),
        ]:
            with self.subTest(context=context, words=words):
                result, = parse_all_readings(words, "en", context=context)
                self.assertEqual(result.value, value)
        for words in ("one oh two", "oh twelve", "one twenty-one", "oh oh one two"):
            self.assertFalse(parse_all_readings(words, "en", context="pairs"))

    def test_invalid_arguments(self):
        with self.assertRaises(TypeError):
            parse_reading(1, "en")
        with self.assertRaises(TypeError):
            parse_all_readings("", "en", context=False)
        with self.assertRaises(ValueError):
            parse_all_readings("", "en", context="age")
        for language in ("es", "ja", "fr"):
            with self.assertRaises(ValueError):
                parse_reading("one", language)


class CountingGroups(unittest.TestCase):
    def test_whole_scores_and_myriads(self):
        for unit, preference, examples in [
            (20, prefer_score, [(1, "a score"), (3, "three score"), (21, "twenty-one score")]),
            (10_000, prefer_myriad, [(1, "a myriad"), (2, "two myriads"), (21, "twenty-one myriads")]),
        ]:
            writer = Writer(preference=preference)
            for count, words in examples:
                n = count * unit
                with self.subTest(n=n):
                    result = writer.analyse(n, context="things")
                    self.assertEqual(result.text, words)
                    self.assertEqual(result.tree, Mul(compose(count, EN), Atom(unit)))
                    self.assertEqual(english.lexicalise(result.tree), result.lexical_tree)
                    self.assertEqual(spell(result.tree, "en"), words)
                    self.assertEqual(writer.analyse_reading(result.tree).text, words)
                    self.assertEqual(writer.spell(n), spell(n, "en"))
                    self.assertEqual(spell(n, "en", context="things"), spell(n, "en"))
                    with self.assertRaises(ValueError):
                        spell(result.tree, "en", context="number")
            for n in (0, unit // 2, unit - 1):
                self.assertEqual(writer.spell(n, context="things"), spell(n, "en"))
                self.assertFalse(any(map(preference, decompositions(n, "en", context="things"))))
        self.assertEqual(spell(10_001, "en", context="things", preference=prefer_myriad), "ten thousand and one")

    def test_scores_with_a_remainder(self):
        writer = Writer(preference=prefer_score)
        for n, words in [(21, "a score and one"), (39, "a score and nineteen"),
                         (42, "two score and two"), (87, "four score and seven"),
                         (99, "four score and nineteen"), (100, "five score"),
                         (431, "twenty-one score and eleven")]:
            with self.subTest(n=n):
                result = writer.analyse(n, context="things")
                self.assertEqual(result.text, words)
                self.assertEqual(result.value, n)
                self.assertEqual(english.lexicalise(result.tree), result.lexical_tree)
                self.assertEqual(spell(result.tree, "en"), words)
                self.assertEqual(writer.spell(n), spell(n, "en"))
                self.assertEqual(spell(n, "en", context="things"), spell(n, "en"))
                with self.assertRaises(ValueError):
                    spell(result.tree, "en", context="number")
        self.assertEqual(writer.analyse(87, context="things").tree,
                         Add(Mul(Atom(4), Atom(20)), Atom(7)))

    def test_fusing_score_changes_only_the_spelling(self):
        writer = Writer(preference=prefer_score, fuse_score=True)
        for n, text in [(20, "a score"), (21, "a score and one"), (80, "fourscore"),
                        (87, "fourscore and seven"), (240, "twelvescore"), (431, "twenty-onescore and eleven"),
                        (2000, "one hundredscore")]:
            with self.subTest(n=n):
                spaced = analyse(n, "en", context="things", preference=prefer_score)
                joined = writer.analyse(n, context="things")
                self.assertEqual(joined.text, text)
                self.assertEqual(joined.lexemes, spaced.lexemes)
                self.assertEqual(joined.tree, spaced.tree)
                self.assertEqual(joined.lexical_tree, spaced.lexical_tree)
                self.assertEqual(spell(spaced.tree, "en", fuse_score=True), text)
                self.assertEqual(english.realise(joined.lexical_tree), spaced.text)
                self.assertEqual(english.realise(joined.lexical_tree, fuse_score=True), text)
        self.assertEqual(spell(87, "en", context="things", fuse_score=True), "eighty-seven")
        self.assertEqual(writer.spell(87), "eighty-seven")
        custom = Writer(preference=prefer_score, fuse_score=True, two_part_strategy=Writer.tens_last)
        self.assertEqual(custom.spell(431, context="things"), "one and twentyscore and eleven")
        with self.assertRaises(TypeError):
            Writer(fuse_score="yes")

    def test_overlapping_counting_units(self):
        self.assertEqual(spell(60, "en", context="things", preference=prefer_dozens), "five dozen")
        self.assertEqual(spell(60, "en", context="things", preference=prefer_score), "three score")
        self.assertEqual(spell(10_000, "en", context="things", preference=prefer_score), "five hundred score")
        self.assertEqual(spell(10_000, "en", context="things", preference=prefer_myriad), "a myriad")

    def test_a_gross_and_twelve_dozen_are_distinct_readings(self):
        ordinary, dozens, scores, gross = decompositions(144, "en", context="things")
        self.assertEqual(ordinary, compose(144, EN))
        self.assertEqual(dozens, Mul(compose(12, EN), Atom(12)))
        self.assertEqual(scores, Add(Mul(Atom(7), Atom(20)), Atom(4)))
        self.assertEqual(gross, Mul(Atom(1), Atom(144)))
        self.assertEqual(spell(144, "en", context="things"), "one hundred and forty-four")
        self.assertEqual(spell(144, "en", context="things", preference=prefer_dozens), "twelve dozen")
        self.assertEqual(spell(144, "en", context="things", preference=prefer_gross), "a gross")
        self.assertEqual(spell(dozens, "en", preference=prefer_gross), "twelve dozen")
        self.assertEqual(spell(gross, "en"), "a gross")
        with self.assertRaises(ValueError):
            spell(gross, "en", context="number")

    def test_gross_groups_only_the_entire_count_in_whole_units(self):
        writer = Writer(preference=prefer_gross)
        for count, words in [(1, "a gross"), (2, "two gross"), (12, "twelve gross"),
                             (21, "twenty-one gross"), (144, "one hundred and forty-four gross")]:
            n = count * 144
            with self.subTest(n=n):
                result = writer.analyse(n, context="things")
                self.assertEqual(result.text, words)
                self.assertEqual(result.tree, Mul(compose(count, EN), Atom(144)))
                self.assertEqual(english.lexicalise(result.tree), result.lexical_tree)
                self.assertEqual(spell(result.tree, "en"), words)
                self.assertEqual(writer.spell(n), spell(n, "en"))
        for n in (0, 12, 72, 143, 145, 216, 1144):
            self.assertEqual(writer.spell(n, context="things"), spell(n, "en"))
            self.assertFalse(any(map(prefer_gross, decompositions(n, "en", context="things"))))

    def test_speakers_can_rank_the_same_count_differently(self):
        ordinary, grouped = decompositions(12, "en", context="things")
        self.assertEqual(ordinary, compose(12, EN))
        self.assertEqual(list(readings(12, "en", context="things")),
                         [ordinary, grouped])
        self.assertEqual(spell(12, "en", context="things"), "twelve")
        self.assertEqual(spell(12, "en", context="things", preference=lambda tree: 0), "twelve")
        self.assertEqual(spell(12, "en", context="things", preference=prefer_dozens), "a dozen")
        self.assertEqual(spell(12, "en", preference=prefer_dozens), "twelve")
        self.assertEqual(spell(ordinary, "en", context="things", preference=prefer_dozens), "twelve")
        self.assertEqual(spell(grouped, "en", context="things", preference=self.fail), "a dozen")
        with self.assertRaises(ValueError):
            spell(grouped, "en", context="number")

    def test_grouping_is_local_to_the_count(self):
        writer = Writer(preference=prefer_dozens)
        for total, words in [(6, "half a dozen"), (12, "a dozen"), (18, "a dozen and a half"),
                             (24, "two dozen"), (30, "two and a half dozen"),
                             (42, "three and a half dozen"), (144, "twelve dozen"),
                             (150, "twelve and a half dozen"), (252, "twenty-one dozen"),
                             (258, "twenty-one and a half dozen"), (1200, "one hundred dozen")]:
            result = writer.analyse(total, context="things")
            self.assertEqual(result.text, words)
            self.assertEqual(result.value, total)
            self.assertEqual(result.lexical_tree.head, english.DOZEN)
            self.assertEqual(english.interpret(result.lexical_tree), result.tree)
            self.assertIn(result.tree, readings(total, "en", context="things"))
            self.assertEqual(spell(result.tree, "en"), words)
        self.assertEqual(writer.spell(12), "twelve")
        self.assertEqual(writer.spell(12, ordinal=True), "twelfth")
        self.assertEqual(writer.spell(112), "one hundred and twelve")
        self.assertEqual(writer.spell(1200), "one thousand two hundred")
        self.assertEqual(writer.spell("12", context="pairs"), "twelve")
        self.assertEqual(writer.spell(2012, context="year"), "twenty twelve")

    def test_other_counts_retain_the_ordinary_choices_with_prefer_dozens(self):
        for n in (0, 13, 25, 29, 31, 106, 112, 118, 1213):
            with self.subTest(n=n):
                choices = decompositions(n, "en", context="things")
                self.assertEqual([t for t in choices if not prefer_score(t)], list(decompositions(n, "en")))
                self.assertEqual(spell(n, "en", context="things", preference=prefer_dozens),
                                 spell(n, "en"))
        with self.assertRaises(ValueError):
            spell(12, "en", context="things", ordinal=True)
        with self.assertRaises(ValueError):
            spell(-12, "en", context="things")


class Years(unittest.TestCase):
    def test_same_year_different_readings(self):
        ordinary, hundreds, pairs = readings(2012, "en", context="year")
        self.assertEqual([ordinary, hundreds], list(decompositions(2012, "en")))
        self.assertEqual(pairs, NumberSequence((compose(20, EN), compose(12, EN))))
        self.assertEqual([spell(r, "en") for r in (ordinary, hundreds, pairs)],
                         ["two thousand and twelve", "twenty hundred and twelve", "twenty twelve"])
        self.assertEqual(spell(2012, "en"), "two thousand and twelve")
        self.assertEqual(spell(2012, "en", context="year"), "twenty twelve")
        self.assertEqual(list(readings(2012, "en")), [ordinary, hundreds])

    def test_defaults_and_alignment(self):
        for year, expected in [(0, "zero"), (12, "twelve"), (101, "one oh one"),
                               (1900, "nineteen hundred"), (1901, "nineteen oh one"),
                               (2000, "two thousand"), ("0012", "oh oh twelve")]:
            self.assertEqual(spell(year, "en", context="year"), expected)
            choice = select(readings(year, "en", context="year"), prefer_year)
            self.assertEqual(spell(choice, "en"), expected)

    def test_speaker_ranks_only_available_readings(self):
        def favour_hundreds(reading):
            return isinstance(reading, Expr) and prefer_hundreds(reading)

        self.assertEqual(spell(2012, "en", context="year", reading_preference=favour_hundreds),
                         "twenty hundred and twelve")
        self.assertEqual(spell(2012, "en", context="year", reading_preference=lambda r: 0),
                         "two thousand and twelve")
        self.assertEqual(spell(2000, "en", context="year", reading_preference=prefer_sequence),
                         "twenty oh oh")
        explicit = next(readings(2012, "en", context="year"))
        for source in (explicit, 12):
            spell(source, "en", context="year", reading_preference=self.fail)

    def test_writer_strategies(self):
        writer = Writer(two_part_strategy=Writer.tens_last, reading_preference=prefer_sequence,
                        negative_strategy=minus, preference=prefer_hundreds)
        writer.digit_names = writer.digit_names | {"0": "nought"}
        self.assertEqual(writer.yearlike(2000), "twenty nought nought")
        self.assertEqual(writer.phonenumberlike("001"), "nought nought one")
        self.assertEqual(writer.digitwise(101), "one zero one")
        self.assertEqual(writer.bunched("-0021", step=2), "minus nought nought one and twenty")
        self.assertEqual(writer.bunched("15002000", step=4), "fifteen hundred twenty hundred")

    def test_writer_uses_the_same_scale_names_for_years_and_groups(self):
        class Custom(Scale):
            @classmethod
            def relevant_vocabulary(cls, n):
                if n >= 1000:
                    return {1000: "K"}
                return {100: "H" if n < 500 else "hundred"}

        writer = Writer(two_part_strategy=Writer.tens_first, scale=Custom)
        self.assertEqual(writer.yearlike(1900), "one thousand and nine hundred")
        self.assertEqual(writer.bunched("100500", step=3), "one hundred five hundred")

    def test_year_can_be_grouped_without_a_hundred_unit(self):
        class ThousandsOnly(Scale):
            @classmethod
            def vocabulary(cls):
                return {1000: "K"}

        writer = Writer(two_part_strategy=Writer.tens_first, scale=ThousandsOnly,
                        reading_preference=self.fail)
        self.assertEqual(writer.yearlike(1901), "nineteen oh one")
        with self.assertRaises(ValueError):
            writer.cardinal(1901)
