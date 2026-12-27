# Grammatical trees and Spanish agreement

Consider 21,021,021,021. The same numeral, 21,021, occurs on both sides
of *millón*. When counting feminine nouns, why do we get *veintiún mil
veintiún* on one side and *veintiuna mil veintiuna* on the other?

## Inspect the two occurrences

The [Spanish grammar](../numerals/spanish/syntax.py) uses a type parameter
for the material at the leaves. The branches record the grammatical roles.
At the lexical stage the two dependents of *millón* are identical.

```pycon
>>> from numerals import spanish as es
>>> phrase = next(es.generate(21_021_021_021))
>>> phrase.head.lemma
'millón'
>>> phrase.pre_head == phrase.post_head
True

```

[Agreement](../numerals/spanish/realisation.py) passes a local context down
the tree. The masculine scale noun *millón* controls its pre-head dependent.
Its post-head dependent inherits the feminine context of the whole phrase.
Each *mil* occurs within one of those two domains.

```pycon
>>> items = es.agree(phrase, gender="feminine")
>>> items.pre_head.post_head.gender, items.post_head.post_head.gender
('masculine', 'feminine')
>>> print(*es.explain(items), sep="\n")
pre_head.pre_head  veintiuno  masculine  (pre_head.head mil within head millón)
pre_head.head  mil  invariant
pre_head.post_head  veintiuno  masculine  (head millón)
head  millón  plural  (from pre_head)
post_head.pre_head  veintiuno  feminine  (post_head.head mil within outer context)
post_head.head  mil  invariant
post_head.post_head  veintiuno  feminine  (outer context)

```

The paths in the trace follow the attributes of the tree.
The trace includes invariant words and records why *millón* is plural.
Run `python3 -m experiments.spanish_trees 21021021021 --gender feminine`
to see it alongside the complete phrase.

## Inflect before choosing word order

Each occurrence now carries enough information for `inflect_one`.
An inflected subtree can be read in isolation without losing the agreement
it acquired in the larger phrase.

```pycon
>>> forms = es.inflect_tree(items)
>>> forms == es.map_tree(es.inflect_one, items)
True
>>> es.orthography(es.linearise_forms(forms.pre_head))
'veintiún mil veintiún'
>>> es.orthography(es.linearise_forms(forms.post_head))
'veintiuna mil veintiuna'
>>> es.orthography(es.linearise_forms(forms))
'veintiún mil veintiún millones veintiuna mil veintiuna'
>>> es.realise(phrase.pre_head)
'veintiún mil veintiuno'

```

The last call starts again from the lexical subtree in a standalone context.
That explains the final *veintiuno*.

| Spanish tree | Leaves | What each leaf records |
| --- | --- | --- |
| `Tree[Lexeme]` | `Lexeme` | Dictionary entry |
| `Tree[Occurrence]` | `Occurrence` | Lexeme, gender, local continuation and plurality |
| `Tree[WordForm]` | `WordForm` | Lexeme, spelling and reason for any change |

`map_tree` visits each leaf position independently. It preserves absent
dependents, recursive signs and the position specified for a sign adjective.
Linearisation inserts *y* and puts the adjective in the chosen position.
The original tuple functions still give the same ordered forms.

```pycon
>>> signed = next(es.generate(-31, negative=es.NEGATIVO))
>>> items = es.agree(signed, gender="feminine")
>>> forms = es.inflect_tree(items)
>>> es.map_tree(lambda word: word.lexeme, forms) == signed
True
>>> words = es.linearise_forms(forms)
>>> words == es.inflect(es.linearise(signed, gender="feminine"))
True
>>> es.orthography(words)
'treinta y una negativa'

```

## Where the languages differ

The [Japanese grammar](japanese-phonemic.md) also preserves the tree while
changing its leaves. Its sound rules inspect neighbouring constituents.
In 二十一歳 the counter 歳 meets the final 一 of 二十一 before linearisation.
[English](english.md) chooses an order before inflecting the last word of
an ordinal. Each language defines its own permitted constructions.

Arithmetic expressions have a separate role. Spanish *veintiuno* is a
single lexeme even though its arithmetic interpretation contains a product
and a sum. See [Spanish phrase structure](spanish-linguistic-structure.md)
for the distinction between interpretation and realisation.
