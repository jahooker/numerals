# Parse words back into trees

[Quick start](../README.md) · [Generation](generation.md) · [English](english.md) · [Spanish](spanish.md) · [Japanese](japanese.md)

[Generation](generation.md) starts with a value and chooses a way to express it.
Parsing starts with a complete expression and asks which analyses could
have produced it. Different trees can have the same value, and different
readings can share a spelling. The parser preserves those distinctions.

## Recognise a phrase

For *fifteen hundred*, the English grammar identifies *hundred* as the
head and *fifteen* as its modifier. `recognise` returns a tuple of distinct
phrases, preserving the structure even when several phrases share a value.

```pycon
>>> from numerals import english, recognise
>>> phrase, = recognise("fifteen hundred", "en")
>>> phrase
NumeralPhrase(pre_head=CardinalLexeme(lemma='fifteen'), head=Lexeme(lemma='hundred'), post_head=None)
>>> english.realise(phrase)
'fifteen hundred'

```

The [English interpreter](../numerals/interpretation/english.py) assigns
multiplication to this construction. The decimal expansion of *fifteen*
belongs to the arithmetic notation. In the phrase it is a single lexeme.

```pycon
>>> from numerals import evaluate, formula
>>> from numerals.interpretation.english import interpret
>>> expression = interpret(phrase)
>>> formula(expression), evaluate(expression)
('((1 × 10) + 5) × 100', 1500)

```

English recognition preserves an explicit *positive*, *plus*, *negative*
or *minus*. In *negative fifteen hundredth*, the ordinal ending appears on *hundred*.
The `OrdinalPhrase` includes the sign in its base. `recognise` preserves
that structure, while `parse` gives the same arithmetic expression for
the ordinal and its base.

```pycon
>>> from numerals import parse
>>> base, = recognise("negative fifteen hundred", "en")
>>> ordinal, = recognise("negative fifteen hundredth", "en")
>>> ordinal == english.OrdinalPhrase(base)
True
>>> english.realise(ordinal)
'negative fifteen hundredth'
>>> parse("negative fifteen hundredth", "en") == parse("negative fifteen hundred", "en")
True

```

`recognise` checks structure and spelling. `parse_all` also checks
constraints on the value. In Japanese, 十三月 has a numeral followed by
the month counter, but the calendar context permits only months 1 to 12.

```pycon
>>> from numerals import parse_all
>>> month, = recognise("十三月", "ja", context="month")
>>> month.numeral.kanji, month.counter.kanji
('十三', '月')
>>> parse_all("十三月", "ja", context="month")
()

```

## Recover the arithmetic structure

Use `--parse` with a language and one or more complete expressions. Quote each expression containing spaces.

```sh
python3 -m numerals --parse -l en "fifteen hundred" "one thousand five hundred"
```

```text
1500 = ((1 × 10) + 5) × 100
1500 = (1 × 1000) + (5 × 100)
```

The first speaker counts hundreds. The second adds five hundreds to one thousand. Both expressions denote 1,500, so converting to an integer and calling `compose` would lose the speaker's choice. `parse` returns an immutable expression. Call `evaluate` when you want its value.

```pycon
>>> from numerals import ES, as_hundreds, compose, evaluate, formula, spell
>>> from numerals.parsing import parse, parse_all, ParseError
>>> hundreds = parse("fifteen hundred", "en")
>>> thousands = parse("one thousand five hundred", "en")
>>> hundreds == as_hundreds(thousands)
True
>>> evaluate(hundreds) == evaluate(thousands) == 1500
True
>>> spell(hundreds, "en")
'fifteen hundred'
>>> formula(parse("mil millones", "es"))
'(1 × 1000) × 1000000'
>>> formula(parse("un millardo", "es"))
'1 × 1000000000'

```

## Resolve ambiguity

A single spelling can have two readings. Japanese 十 can express ordinary ten or ten things. Both readings have the same arithmetic tree.

```pycon
>>> [a.hiragana for a in parse_all("十", "ja")]
['じゅう', 'とお']
>>> parse("十", "ja")
Mul(left=Atom(value=1), right=Atom(value=10))
>>> [a.hiragana for a in parse_all("十", "ja", context="things")]
['とお']
>>> a, = parse_all("さんぜんろっぴゃくはち", "ja")
>>> a.value, a.kanji, a.lexemes
(3608, '三千六百八', ('さん', 'せん', 'ろく', 'ひゃく', 'はち'))

```

- `parse_all` returns a tuple of distinct [analyses](../numerals/analysis.py). Identical analyses collapse to one, as when Spanish *dos* gives no clue to gender. Use `--explain` to see every analysis on the command line.
- `parse` requires exactly one distinct tree. If the analyses disagree on structure, it raises `AmbiguousNumeralError` with the alternatives in `.analyses`. Equal values alone cannot resolve that disagreement.
- If no reading fits, `parse_all` returns `()` and `parse` raises `ParseError`, a subclass of `ValueError`. Invalid options raise errors even when using `parse_all`.

Omitted options are inferred. Supply the same options as for `spell` to narrow the search. A tree records arithmetic, so pass the grammatical options again to reproduce a particular form, or use the analysis's `.text`.

```pycon
>>> tree = parse("negative twenty-first", "en")
>>> spell(tree, "en", ordinal=True)
'minus twenty-first'
>>> parse("one and twenty", "en") == parse("twenty-one", "en")
True
>>> parse("veintiún mil veintiuno", "es") == compose(21_021, ES)
True
>>> parse_all("veintiuna", "es", gender="masculine")
()
>>> parse_all("one hundred five", "en")
()
>>> parse_all("さんせん", "ja")
()
>>> parse("uno millón", "es")
Traceback (most recent call last):
    ...
numerals.parsing.ParseError: invalid es numeral for the requested grammar: 'uno millón'

```

```sh
python3 -m numerals --parse -l es --explain "veintiún mil veintiuno"
python3 -m numerals --parse -l ja --explain 十
python3 -m numerals --parse -l ja --context age はたち 二十一歳
```

## Parse English readings

`parse` always returns an arithmetic expression. Use `parse_reading` when
you need the grouping of a digit string or year. It returns a `Reading`
that you can pass straight to `digits`, `analyse` or `spell`.

```pycon
>>> from numerals import EN, Atom, digits, parse_all_readings, parse_reading, sequence
>>> year = parse_reading("nineteen oh one", "en", context="year")
>>> digits(year), spell(year, "en")
('1901', 'nineteen oh one')
>>> year.parts[1] == sequence(Atom(0), Atom(1))
True
>>> digits(parse_reading("twenty twelve", "en"))
'2012'
>>> digits(parse_reading("oh oh forty-four oh five", "en", context="pairs"))
'004405'
>>> [digits(parse_reading(s, "en", context="pairs")) for s in ("twenty one", "twenty-one")]
['201', '21']

```

A hyphen joins the tens and units of one cardinal. A space in *twenty one*
separates the groups 20 and 1. The English grammar recognises individual digit
names and two-digit cardinals. It groups them from the left for pairs
and from the right for years. The interpreter then assigns a value to
each group. The parser never has to reconstruct a decimal string.
Whole cardinals keep their original arithmetic trees, including the
distinction between *fifteen hundred* and *one thousand five hundred*.

Without a context, `parse_all_readings` tries `number` (ordinary cardinals),
`digits`, `pairs` and `year`. It returns one `ReadingAnalysis` per distinct
tree. For *twenty-one*, the single pair and the ordinary cardinal give
the same tree. For *oh oh one*, three different trees yield the same digits.

```pycon
>>> from numerals.reading import describe
>>> parse_reading("twenty-one", "en") == compose(21, EN)
True
>>> for a in parse_all_readings("oh oh one", "en"):
...     print(a.digits, describe(a.reading))
001 ⟨0, 0, 1⟩
001 ⟨⟨0, 0⟩, 1⟩
001 ⟨0, ⟨0, 1⟩⟩
>>> describe(parse_reading("oh oh one", "en", context="year"))
'⟨0, ⟨0, 1⟩⟩'
>>> parse_all_readings("twenty one", "en", context="year")
()

```

`parse_reading` raises `AmbiguousNumeralError` with the alternatives in
`.analyses` if several trees fit, or `ParseError` if none does. Supply a
context to disambiguate the grouping. Use the arithmetic parser for
ordinals and inverted word order.

To reproduce a particular pronunciation, keep the analysis or pass the
context back to `spell`. The tree alone cannot distinguish *oh* from *zero*.

```pycon
>>> oh, = parse_all_readings("oh", "en")
>>> oh.reading == parse_reading("zero", "en") == Atom(0)
True
>>> oh.text, spell(oh.reading, "en"), spell(oh.reading, "en", context="digits")
('oh', 'zero', 'oh')
>>> parse_all_readings("oh", "en", context="year")
()

```

On the command line, `--parse` uses the arithmetic grammar by default.
Select an English reading context to display the digits and grouping.

```sh
python3 -m numerals --parse -l en --context digits "oh oh one"
python3 -m numerals --parse -l en --context pairs "twenty one" "twenty-one"
python3 -m numerals --parse -l en --context year --explain "nineteen oh one" "twenty twelve"
```

## How the parser works

[The shared parser](../numerals/parsing/__init__.py) normalises the input and asks the selected language to recognise a complete numeral.

[English](../numerals/english/parsing.py) recovers the cardinal lemma of a final ordinal and tries the permissible word orders. Both *twenty-one* and *one and twenty* give the same `TensCompound`. The parser splits larger phrases at their highest scale head. The position of a head limits which pre-head dependents it allows. *Fifteen hundred* can be a complete count, but a nested *hundred* in this grammar takes a single digit. This rules out *fifteen hundred thousand* before [interpretation](../numerals/interpretation/english.py).

```pycon
>>> from numerals import english, parse_all
>>> result, = parse_all("fifteen hundred", "en")
>>> result.lexical_tree
NumeralPhrase(pre_head=CardinalLexeme(lemma='fifteen'), head=Lexeme(lemma='hundred'), post_head=None)
>>> english.interpret(result.lexical_tree) == result.tree
True

```

In *a dozen* and *one dozen*, the pre-head dependent has two possible forms.
The arithmetic tree preserves the grouping. The lexical tree preserves
the speaker's choice of words.
The counting context accepts both *twelve* and *a dozen* regardless of
which one the writer would choose.

```pycon
>>> parse("a dozen", "en") == parse("one dozen", "en")
True
>>> [formula(parse(s, "en", context="things")) for s in ("twelve", "a dozen")]
['(1 × 10) + 2', '1 × 12']
>>> order, = parse_all("one dozen", "en")
>>> spell(order.tree, "en"), english.realise(order.lexical_tree)
('a dozen', 'one dozen')

```

In *a dozen and a half*, the final half takes its unit from *a dozen*.
In *one and a half dozen*, the whole and the half both precede *dozen*.
Use the lexical tree to recover the original wording.

```pycon
>>> order, = parse_all("one and a half dozen", "en")
>>> order.tree == parse("a dozen and a half", "en")
True
>>> formula(order.tree)
'(1 × 12) + (12 ÷ 2)'
>>> spell(order.tree, "en"), english.realise(order.lexical_tree)
('a dozen and a half', 'one and a half dozen')

```

For *half a dozen* the parser recovers a single halving operation.
In *two and a half thousand*, *thousand* occurs once in the phrase
and supplies the unit for both parts of the arithmetic expression.

```pycon
>>> formula(parse("half a dozen", "en"))
'12 ÷ 2'
>>> tree = parse("two and a half thousand", "en", context="number")
>>> formula(tree), evaluate(tree), spell(tree, "en")
('(2 × 1000) + (1000 ÷ 2)', 2500, 'two and a half thousand')

```

[Spanish](../numerals/spanish/parsing.py) looks up the lexeme behind each
inflected word. *Cien* and *ciento* both recover *ciento*. The parser builds
a phrase with no pre-head dependent for bare *mil*. In *mil millones* that
whole phrase is the pre-head dependent of *millón*. Only the [interpretation](../numerals/interpretation/spanish.py)
supplies the implicit one.

[Japanese](../numerals/japanese/parsing.py) segments kanji and kana using
the lexicon and the existing sound rules. In ろっぴゃく, ろっ recovers 六
and ぴゃく recovers 百. The grammar combines them into a phrase headed by
百. It checks the position of 一, which appears before 千 in 一千万 and
stays silent in 千. The segmenter tries all matching prefixes within the
four available four-digit groups. The [phonemic realiser](japanese-phonemic.md)
checks every pronunciation. For instance, 六百本 yields two readings of one
lexical tree, while ろっぴゃくほん selects only the uncontracted ending.

The Japanese parser reads the current counter definitions on each call. You can
[add a counter](japanese.md#inspect-or-extend-the-model) after importing
`numerals`. If a whole word such as はたち shares a reading with another entry
or with a regular counter construction, `parse_all()` returns every matching
analysis. Use `parse()` when you expect a single tree.

Each phrase must reproduce the complete input. This checks *and*, hyphens, agreement and sound changes using the same rules as the writer.

Input is lowercased, normalised to Unicode NFC and stripped of excess whitespace. Accents, punctuation and word boundaries still matter. For example, the British grammar accepts *one hundred and five* and rejects *one hundred five*.

## Nested signs

In *menos negativo dos*, *menos* takes the whole of *negativo dos* as its
complement. The grammar allows an operator to take another operator or a
modified numeral. A polarity adjective requires an unsigned head.

```pycon
>>> from numerals import Atom, Neg, Pos, spanish as es
>>> two, = es.generate(2)
>>> inner = es.ModifiedNumeral(es.NEGATIVO, two, preposed=True)
>>> recognise("menos negativo dos", "es") == (es.SignPhrase(es.MINUS, inner),)
True
>>> recognise("negativo menos dos", "es")
()
>>> result, = parse_all("menos negativo dos", "es")
>>> result.tree == Neg(Neg(Atom(2))) == parse("minus negative two", "en")
True
>>> result.tree == parse("menos menos dos", "es") == parse("menos dos negativo", "es")
True
>>> es.realise(result.lexical_tree), es.spell(result.value)
('menos negativo dos', 'dos')

```

Each explicit sign contributes one operator to the arithmetic expression.
*Plus* and *positive* contribute `Pos`, while *minus* and *negative* contribute `Neg`.
Unary plus leaves the value of its operand unchanged, even if that value is negative.

```pycon
>>> mixed = parse("plus minus two", "en")
>>> mixed == parse("más negativo dos", "es") == Pos(Neg(Atom(2)))
True
>>> from numerals import evaluate, formula
>>> formula(mixed), evaluate(mixed)
('+−2', -2)

```

English defaults to *plus* for `Pos` and *minus* for `Neg`.
Spanish defaults to *más* and *menos* respectively.
To reproduce the wording, realise the recognised lexical tree.
Generating from an integer supplies at most one marker, so the list of readings stays finite.
As with other recursive trees, Python's recursion limit constrains how deeply signs can nest.

## Signed zero

Zero can take a sign or an adjective in both grammars.
Compare the phrase, its arithmetic expression and its integer value.

```pycon
>>> from numerals import english as en
>>> result, = parse_all("negative zero", "en")
>>> result.lexical_tree == en.ModifiedNumeral(en.NEGATIVE, en.ZERO)
True
>>> result.tree == Neg(Atom(0)) == parse("cero negativo", "es")
True
>>> en.realise(result.lexical_tree), en.spell(result.tree), en.spell(result.value)
('negative zero', 'minus zero', 'zero')
>>> parse("plus zero", "en") == parse("cero positivo", "es") == Pos(Atom(0))
True
>>> parse("zero", "en") == parse("cero", "es") == Atom(0)
True
>>> parse("menos negativo cero", "es") == Neg(Neg(Atom(0)))
True

```

All three expressions evaluate to the same integer, `0`.
To specify the wording, construct a phrase or pass a marker to the generator.

```pycon
>>> en.realise(next(en.generate(0, marker=en.PLUS)))
'plus zero'
>>> es.realise(next(es.generate(0, marker=es.NEGATIVO, preposed=True)))
'negativo cero'

```

The nonzero constraint on dependents inside compounds still excludes
*zero hundred* and *cero mil*.

## Scope and tests

The parser recognises complete arithmetic numerals. It does not extract
numbers from running prose. For *nineteen oh one* and similar sequences, use
[`parse_reading`](#parse-english-readings) or [generate a reading from digits](english.md#read-english-digit-strings-and-years).
English and Spanish recognition distinguish `SignPhrase` (*minus two*, *menos dos*)
from `ModifiedNumeral` (*negative two*, *dos negativo*).
Spanish also accepts *negativo dos* for a standalone number.
The recovered adjective position survives realisation.
The [Spanish examples](spanish-linguistic-structure.md) cover agreement and explicit positives.
Both grammars exclude repeated adjectives and binary arithmetic.

The [parsing tests](../tests/test_parsing.py) cover alternative decompositions,
invalid expressions, ambiguity and round trips. For a supported analysis
`a`, `parse_all(a.text, language)` should include `a`. When the input
determines a unique tree, `parse(a.text, language)` should recover `a.tree`.

Run these commands from the repository root.

```sh
python3 -m unittest -v tests.test_parsing
python3 -m doctest docs/parsing.md
```
