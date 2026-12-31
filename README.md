# Numerals

How do English speakers form cardinal expressions?
We start with the simple lexemes ONE to TWELVE.
We derive THIRTEEN to NINETEEN by suffixing *-teen*
and TWENTY to NINETY by suffixing *-ty*.

## Documentation

[Cardinals](docs/cardinals.md) introduces `CardinalLexeme`, `TeenLexeme` and `TensLexeme`.

## Working through the examples

Open a Python prompt in the repository root with `python3`.
The examples use the [local package](numerals/__init__.py) and the Python standard library.

The examples also serve as tests.
Run them from the repository root with

```sh
python3 -m doctest docs/*.md
```

## Python version support

The code and examples target Python 3.10 and later.
See the [style guide](docs/style.md) for development conventions.
