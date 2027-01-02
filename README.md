# Numerals

How do English speakers form cardinal expressions?

## Documentation

[Cardinals](docs/cardinals.md) introduces the English cardinal lexemes
and shows how `AdditivePhrase` and `MultiplicativePhrase` combine
to form *two thousand and twenty six*.

## Working through the examples

Open a Python prompt in the repository root with `python3`.
The examples use the [local package](numerals/__init__.py) and the Python standard library.

The examples also serve as tests.
Run them from the repository root with

```sh
python3 -m doctest docs/*.md
```

## Python version support

The code targets Python 3.11 and later.
See the [style guide](docs/style.md) for development conventions.
