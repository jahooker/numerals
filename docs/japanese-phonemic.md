# Japanese phonemic realisation

Generation and recognition share one analysis. Syncope is a working
hypothesis for forms such as 六百. Agreement with known readings alone
cannot tell us whether speakers represent 六 with a final vowel.

The [Japanese grammar](japanese.md) supplies a `Tree[Lexeme]`.
`realise_tree` gives its default `Tree[WordForm]` and `realise_trees`
yields all pronunciations of that lexical choice. The phrase classes and
the grammatical relations are the same at both stages.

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

The traversal can identify the neighbour without flattening the phrase.
The two boundaries in [六百本](japanese.md#do-the-changes-in-六百本-need-to-be-ordered)
both see the original 百. Its onset and ending are selected independently.
The display of `.steps` shows the onset first by convention.

## Syncope and assimilation

In 六百 the final vowel of `roku` is lost, leaving `rok`. At the same
boundary the onset of `hyaku` becomes `p`. The exposed stop assimilates
to that onset. We write the first half of the resulting geminate as `Q`,
giving `roQ` + `pyaku` (ろっぴゃく). The unit `N` represents the moraic
nasal and `y` the palatal glide. This is an internal notation distinct from IPA.

The rules use lexical identity to decide whether a boundary licenses
gemination. 六 ends in `ku`, as does 億, yet 六本 is ろっぽん and 一億本
is いちおくほん in this grammar. Only the licensed pairs undergo syncope.

十 requires a separate account. Shortening `zyuu` leaves no final stop,
so the rule copies the following onset. Before 本 we allow either `zyu`
or `zi` as the shortened form.

```pycon
>>> ten, = ja.generate(10, context="long_objects")
>>> for t in ja.realise_trees(ten):
...     print([form for _, form in t.numeral.head.steps], ph.hiragana(t))
['zyu', 'zyup', 'zyuQ'] じゅっぽん
['zi', 'zip', 'ziQ'] じっぽん

```

## Recovering a pronunciation

The parser indexes possible forms of a numeral and its counter, including
units affected at both ends. It rebuilds a lexical tree, applies the same
phonology as the writer and checks the complete input. For example,
ぴゃっぽん is a possible ending, but the preceding multiplier must license
the onset of ぴゃっ.

```pycon
>>> from numerals import parse, parse_all, recognise
>>> readings = parse_all("六百本", "ja")
>>> for a in readings:
...     print(a.hiragana, [w.phonemes for w in a.realised_tree.words])
ろっぴゃっぽん ['roQ', 'pyaQ', 'poN']
ろっぴゃくほん ['roQ', 'pyaku', 'hoN']
>>> len(recognise("六百本", "ja")), len(recognise("七本", "ja"))
(1, 2)
>>> full, = parse_all("ろっぴゃくほん", "ja")
>>> full.realised_tree == readings[1].realised_tree
True
>>> parse("六百本", "ja") == parse("ろっぴゃっぽん", "ja") == full.tree
True
>>> parse_all("ろっひゃっぽん", "ja")
()

```

`recognise` counts distinct lexical trees. 七本 has two choices for 七,
whereas 六百本 has one lexical tree with two pronunciations. `parse_all`
keeps each reading and `parse` requires one distinct arithmetic expression.
Each result carries its own `.realised_tree`. This replaces the experimental
`.derivations` collection and the analysis selector.

The [original experiment](https://github.com/jahooker/numerals/tree/2d524d988675cb85d7628b379a021d65280b8dd3)
preserves the comparison with mora replacement and epenthesis.

## Inspect and test

```sh
python3 -m numerals.japanese.phonemic 600 --context long_objects
python3 -m numerals -l ja --parse --explain 六百本
python3 -m unittest tests.generation.test_japanese_phonemic tests.test_japanese_inverse
python3 -m doctest docs/japanese-phonemic.md
python3 -m tests.generation.test_japanese_phonemic
python3 -m tests.test_japanese_inverse
```

The last two commands run extended checks. The first compares the tree and
flat interfaces, source identities and mora counts. The second checks all
generated readings against parsing in both scripts, including alternatives
and the corresponding realised trees.
