# Realising Japanese word forms before linearisation

The Japanese generator and parser produce a `Tree[Lexeme]`. The optional
`numerals.japanese.phonemic` module builds a `Tree[WordForm]` with the same
constituents. The usual spelling and parsing paths still use the original
kana rules. This experiment targets Numerals revision `74105c8` and its
vocabulary. It includes all three analyses and supersedes the earlier
standalone phonemic tree patch.

## Start with two occurrences of 六

```pycon
>>> from numerals import japanese as ja
>>> from numerals.japanese import phonemic as ph
>>> lexical, = ja.generate(606)
>>> surface = ph.realise_tree(lexical)
>>> first, last = surface.pre_head, surface.post_head
>>> first.lexeme is last.lexeme is lexical.pre_head
True
>>> first.lexeme.kana, first.kana, last.kana
('ろく', 'ろっ', 'ろく')
>>> first.underlying, first.phonemes, last.phonemes
('roku', 'roQ', 'roku')
>>> first.steps
(('delete final vowel', 'rok'), ('assimilate stop', 'rop'), ('encode geminate', 'roQ'))
>>> type(lexical) is type(surface) is ja.NumeralPhrase
True
>>> ja.linearise is ph.linearise
True
>>> [w.kana for w in ja.linearise(lexical)]
['ろく', 'ひゃく', 'ろく']
>>> [w.phonemes for w in ja.linearise(surface)]
['roQ', 'pyaku', 'roku']
>>> ph.hiragana(surface), ph.mora_count(surface)
('ろっぴゃくろく', 6)

```

The two occurrences point to the same frozen Lexeme. The first multiplies
百 and the second belongs to the additive remainder. Each WordForm holds
its own underlying representation and local sequence of changes. Its final
phonemes are available directly on the leaf. The original tree still contains
the original readings and any selection notes.

## One syntax, two kinds of leaf

The only varying type parameter is the kind of leaf. It is constrained to
`Lexeme` or `WordForm`. Each recursive child uses the same parameter as its
parent. Both kinds of tree allow these constructors.

| Phrase | Children |
| --- | --- |
| `NumeralPhrase[T]` | Optional unsigned multiplier, head of type T, optional unsigned remainder |
| `CounterPhrase[T]` | Unsigned numeral, counter of type T |
| `NegativePhrase[T]` | Marker of type T, unsigned numeral |

An unsigned numeral is a single leaf or a NumeralPhrase. Counter and
negative phrases cannot be used as its children. Whole words like はたち
are leaves in both representations. The shared lineariser has the type
`linearise(tree: Tree[T]) -> tuple[T, ...]`. Call it only when you want the
ordered leaves. Realisation needs the structure and rejects a flat Selection.

At runtime, check the concrete class, e.g. `isinstance(tree, ja.NumeralPhrase)`.
The aliases `LexicalTree` and `RealisedTree` are type annotations containing
parameterised generics and are unsuitable for `isinstance`. Inspect a leaf
to identify the stage. Each frozen phrase checks its immediate children
when constructed, so an accidental mixture of lexical and realised leaves
fails without scanning the whole tree.

```pycon
>>> lexical, = ja.generate(44, context="people")
>>> surface = ph.realise_tree(lexical)
>>> type(surface) is type(lexical) is ja.CounterPhrase
True
>>> surface.kanji, surface.note == lexical.note
('四十四人', True)
>>> [w.lexeme.kana for w in surface.words]
['よん', 'じゅう', 'よ', 'にん']

```

## How a counter reaches an embedded word

```pycon
>>> lexical, = ja.generate(21, context="age")
>>> age = ph.realise_tree(lexical)
>>> age.numeral.post_head.lexeme is lexical.numeral.post_head
True
>>> age.numeral.head.phonemes, age.numeral.post_head.phonemes, age.counter.phonemes
('zyuu', 'iQ', 'sai')
>>> ph.hiragana(age)
'にじゅういっさい'

```

The recursive function takes a numeral and an optional following word. It
returns a realised subtree and the following word with any onset changes.

* A multiplier receives its head as its following word. This allows 六
  to change the initial consonant of 百.
* A numeral with no remainder lets its head meet the external neighbour.
  In 三十歳 this puts 十 in contact with 歳.
* With a remainder, the head finishes without an external neighbour.
  The remainder receives that neighbour. In 二十一歳 this puts 一 in
  contact with 歳. No rule links the additive 十 and 一.
* A counter supplies the external neighbour. A negative marker creates no
  additional contact.

The traversal knows which constituent will be pronounced last. It requires
no flattened list, boundary indices or search back through a completed tree.
Each head acquires its initial changes before its final edge is resolved.
This matters for a root such as /hyak/, which can first become /pyak/ and
then receive a final /u/.

## Compare the three hypotheses

```pycon
>>> lexical, = ja.generate(600)
>>> for model in ph.ANALYSES:
...     six, hundred = ph.linearise(ph.realise_tree(lexical, analysis=model))
...     print(model, six.underlying, hundred.underlying, six.phonemes, hundred.phonemes)
replacement roku hyaku roQ pyaku
syncope roku hyaku roQ pyaku
epenthesis rok hyak roQ pyaku

```

* **Replacement** substitutes Q for one complete final mora.
* **Syncope** is the default. With the existing citation forms it makes
  /roku/ → /rok/ → /rop/ explicit. The initial consonant of /hyaku/ has
  already changed to /p/. The matching pair is then encoded as Q + p.
* **Epenthesis** supplies consonant-final roots for 一, 八, 六, 百 and 億.
  The first two take /i/ and the others /u/ when a vowel is required.
  The final /k/ of 六 in 600 assimilates, whereas the final /k/ of 百
  acquires /u/. In 6,000 the /k/ of 六 also needs /u/.

For 十, shortening /zyuu/ leaves no stop to assimilate. Both segmental
analyses copy the next onset in licensed contexts. This is an explicit
modelling choice. The three models agree on the output without settling
which underlying representation speakers use.

Q represents the first half of a geminate, N the moraic nasal, and y the
palatal glide. This transcription is not IPA. The small kana adapter reads
the already selected citation spelling and preserves long-o spelling
information for forms such as とお and ちょう. The rules operate on segments.
The lexical identities used for 三, 四, 分, 百 and 千 are independent of
how their readings are written.

Gemination is restricted to multiplication and counter attachment. In
this vocabulary /ti/ and /zyuu/ allow it before /h, s, t/, and /ku/ before
/h/. Consonant-final inputs use /t/ and /k/ respectively. These conditions
are fitted to the readings generated by the existing grammar. They do not
establish a general rule for arbitrary counters or alternative pronunciations.

## Recovering a tree from a reading

```pycon
>>> from numerals import parse, parse_all, recognise
>>> reading, = parse_all("ろっぴゃく", "ja", analysis="all")
>>> reading.value, reading.lexemes
(600, ('ろく', 'ひゃく'))
>>> for d in reading.derivations:
...     six = d.tree.pre_head
...     assert six.lexeme is reading.lexical_tree.pre_head
...     print(d.analysis, " → ".join((six.underlying, *(s for _, s in six.steps))))
replacement roku → roQ
syncope roku → rok → rop → roQ
epenthesis rok → rop → roQ
>>> parse_all("ろくぴゃく", "ja", analysis="all")
()

```

The inverse problem is underdetermined. For example, っ alone does not
tell us what preceded it in the lexicon. Recognition proceeds in three steps.

1. Compile a small index of possible surface parts from the lexicon,
   unit heads and counter endings using the requested phonology. For
   example, ろっ can suggest 六 and ぴゃく can suggest 百. Cache these
   inventories independently of the particular number being parsed.
2. Segment the input and reconstruct a `Tree[Lexeme]` using the existing
   rules for implicit 一, scale order, whole words, counters and negation.
   Recovering the constituent structure tells us which words interact.
3. For each requested model, realise that tree recursively as a
   `Tree[WordForm]`. For kana, require the complete resulting reading to
   match the normalised input. For kanji, check the spelling and group
   the derived pronunciations separately. A model must account for the
   entire reading. A mixture of fragments from different models cannot pass.

This reuses the forward phonology without generating a list of possible
integers or implementing three more sets of sound changes in reverse.
The cost is one realisation per candidate per selected model, and the
returned derivations keep their word-form trees. The segmentation step
is deliberately permissive. In ろくぴゃく both pieces exist but none of the
three models derives that combination at the multiplicative boundary.

```pycon
>>> readings = parse_all("十", "ja", analysis="all")
>>> sorted((r.hiragana, len(r.derivations)) for r in readings)
[('じゅう', 3), ('とお', 3)]
>>> len(recognise("十", "ja", analysis="all"))
2
>>> parse("十", "ja", analysis="all") == readings[0].tree == readings[1].tree
True
>>> single, = parse_all("六百", "ja", analysis="syncope")
>>> single.derivations[0].tree.head.phonemes
'pyaku'

```

* `recognise` returns distinct lexical trees before interpretation and
  range checks. For instance, 十三月 has the shape of a month expression.
* `parse_all` returns valid readings. Each has an arithmetic `.tree`,
  a `.lexical_tree` and a tuple of compatible `.derivations`. 十三月 has
  no valid month reading. 十 has two readings if the context is open.
* `parse` requires a unique arithmetic expression. Both readings of 十
  denote the same expression, so it succeeds.

Use `analysis="replacement"`, `"syncope"`, `"epenthesis"` or `"all"`.
Omitting the option uses the existing kana realiser and leaves the
derivations empty. The experimental adapter covers the repository's
vocabulary. New counter readings using unfamiliar morae may need additional
correspondences. Matching the existing output tests the implementation.
It cannot tell us which phonological representation speakers use.

## Run from the checkout root

```sh
python3 -m numerals.japanese.phonemic 606
python3 -m numerals.japanese.phonemic 21 --context age --analysis syncope
python3 -m unittest -v tests.generation.test_japanese_phonemic
python3 -m doctest docs/japanese-phonemic.md
python3 -m tests.generation.test_japanese_phonemic
```

The last command runs the extended generation comparison. It checks 64,125 inputs
for each analysis, including numbers below 10,000, large-unit multiples,
all finite small contexts, ages and people through 9,999, selected extremes
and seeded large values. During tree construction it blocks both names for the shared
lineariser, the reference realiser and kana output. It then verifies the
phrase class and note at each node, kanji spelling, source lexeme identity,
ordered kana parts and mora totals. The quick tests also
check intermediate phonemic forms and the positions of changed leaves.

Run the inverse examples and tests separately.

```sh
python3 -m numerals -l ja --parse --explain --analysis all ろっぴゃく
python3 -m unittest -v tests.test_japanese_inverse
python3 -m tests.test_japanese_inverse
```

The last command parses the same 64,125 cases twice, once from the
original kana realiser's output and once from kanji, with the context
specified. It checks the arithmetic expression, lexical tree, spellings
and all three derivations against forward generation. The unit tests
also cover open contexts, ambiguous readings, invalid combinations,
and a simulated disagreement between models.
