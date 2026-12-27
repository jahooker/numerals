# Spanish numeral structure, interpretation and realisation

In *veintiún mil veintiuno*, the pre-head and post-head dependents of *mil* are
both the lexeme *veintiuno*. Their positions explain why only the first
occurrence shortens. With a feminine noun, the same phrase gives
*veintiuna mil veintiuna*. Its denotation stays 21,021.

```pycon
>>> from numerals import spanish
>>> twenty_one = spanish.Lexeme("veintiuno")
>>> phrase = spanish.NumeralPhrase(twenty_one, spanish.MIL, twenty_one)
>>> spanish.realise(phrase)
'veintiún mil veintiuno'
>>> spanish.realise(phrase, gender="feminine")
'veintiuna mil veintiuna'
>>> spanish.denote(phrase)
21021

```

## Follow the phrase through the code

[Generation](../numerals/spanish/generation.py) and
[parsing](../numerals/spanish/parsing.py) arrive at the same
[constituents](../numerals/spanish/syntax.py) from different starting points.

```pycon
>>> from numerals import parse_all
>>> result, = parse_all("veintiún mil veintiuno", "es")
>>> result.lexical_tree == phrase == next(spanish.generate(21_021))
True
>>> result.tree == spanish.interpret(phrase)
True

```

[Realisation](../numerals/spanish/realisation.py) assigns agreement to each
occurrence. It can write the phrase without constructing an arithmetic tree.
[Semantics](../numerals/interpretation/spanish.py) interprets the phrase as 21 × 1,000 + 21. It needs no gender or spelling rules.

The lexicon treats *quinientos* as a single word. In *quinientos treinta
y uno*, that word contributes 500 and its post-head dependent contributes 31. The decimal
notation for 500 says nothing about how many words the speaker used.

## Compare two ways to say a billion

```pycon
>>> from numerals import formula
>>> for p in spanish.generate(10**9):
...     print(spanish.realise(p), "→", formula(spanish.interpret(p)))
mil millones → (1 × 1000) × 1000000
un millardo → 1 × 1000000000

```

The [writer](../numerals/writers/spanish.py) can rank these alternatives.
When using a [custom scale](spanish.md#choose-a-scale), pass the same
scale to `generate` and `interpret` so the two agree on the meaning of
each head.

## What can we recover from +5?

Begin with the wording. In Mexico's [*Nuestros saberes*, p. 101][sep],
both *más cinco* and *cinco positivo* are readings of +5.
A [Dewey University worksheet from Puerto Rico][dewey] also uses *positivo cinco*
and *negativo cinco*. This establishes that the order occurs.
It tells us little about its frequency or regional distribution.

[sep]: https://conocetuslibros.sep.gob.mx/storage/recursos/braile-primaria_2/Lx8SeaOqya-6to%20grado_Nuestros%20Saberes_Formato%20accesible.pdf#page=127
[dewey]: https://dewey.edu/wp-content/uploads/2015/06/Inverso-Aditivo-y-Valor-Absoluto.pdf#page=1

### Keep the wording until interpretation

```pycon
>>> from numerals import parse, recognise, spanish as es
>>> five = next(es.generate(5))
>>> phrases = (five, es.SignPhrase(es.PLUS, five), es.ModifiedNumeral(es.POSITIVO, five),
...            es.ModifiedNumeral(es.POSITIVO, five, preposed=True))
>>> texts = [es.realise(p) for p in phrases]
>>> texts
['cinco', 'más cinco', 'cinco positivo', 'positivo cinco']
>>> all(recognise(t, "es") == (p,) for t, p in zip(texts, phrases))
True
>>> len(set(phrases)), len({parse(t, "es") for t in texts})
(4, 2)
>>> es.spell(parse("cinco positivo", "es"))
'más cinco'
>>> es.spell(es.denote(phrases[2]))
'cinco'

```

The four phrases yield two expressions, `Atom(5)` and `Pos(Atom(5))`.
Both evaluate to 5. The writer gives *más cinco* for the explicit plus
and *cinco* for the integer.
To reproduce the wording, keep the result of `recognise` or the
`lexical_tree` from `parse_all`, along with the agreement context.

* In *más cinco*, the operator heads a `SignPhrase`.
  In both orders of *cinco positivo*, the numeral heads a `ModifiedNumeral`.
  The adjective's position is recorded separately from its grammatical role.
* Recognition collects initial *más* and *menos* operators, then looks for
  one optional adjective before or after the unsigned magnitude.
  It restores the operators from right to left and checks agreement
  by rendering the whole phrase.
  The `menos_or_negativo` filter applies to each negative marker.
  Leave it unset to accept a mixture such as *menos dos negativo*.
* Both *más* and *positivo* wrap their operand in one `Pos`.
  Both *menos* and *negativo* wrap the magnitude in one `Neg`.
  The original grouping survives.

### Which noun controls agreement?

[RAE and ASALE][rae] classify cardinals used to name numbers as masculine nouns.
Thus *cinco positivo* names one number, regardless of its value.
Compare *una positiva* in [a discussion of two electric charges][uv].
Here *una* picks out one *carga*. The adjective describes the charge.
The example illustrates feminine agreement without establishing a standalone reading of +1.

[rae]: https://temporalweb.asale.org/ortograf%C3%ADa/ortograf%C3%ADa-de-los-numerales-cardinales
[uv]: https://www.uv.es/cantarer/em/r4.pdf#page=1

```pycon
>>> signed = es.ModifiedNumeral(es.POSITIVO, es.ONE)
>>> es.realise(signed), es.realise(signed, gender="feminine")
('uno positivo', 'una positiva')
>>> result, = parse_all("una positiva", "es", gender="feminine")
>>> result.lexical_tree == signed, result.lexemes
(True, ('uno', 'positivo'))
>>> result.changes
('uno → una (feminine agreement)', 'positivo → positiva (feminine agreement)')
>>> recognise("una positiva", "es", gender="standalone")
()
>>> es.realise(es.SignPhrase(es.PLUS, es.ONE), gender="feminine")
'más una'

```

This follows the existing *negativo/negativa* convention.
It models agreement in gender only. An unrestricted parser tries all contexts.
Use `gender="standalone"` for a list of mathematical number names.
A generated string such as *doscientas veintiuna positiva* is a prediction
of this simplified convention. It lacks support here as a natural reading of +221.
For actual plural charges, *dos cargas positivas*, the noun controls both
gender and number. Modelling that construction would require a noun phrase.
