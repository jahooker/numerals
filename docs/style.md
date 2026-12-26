# Style guide

## Python

Develop for the latest stable Python.
Use syntax and standard library APIs
that work on the [oldest supported version](../README.md#python-version-support)
in the converters, tests and examples.

## Code

- Use [semantic line breaks](https://sembr.org/).
- Write declarative code---as opposed to imperative.

## Typing & type checking

- Type check with [ty](https://docs.astral.sh/ty/).
- From the repository root, run `ty check`.
- Config: [ty.toml](../ty.toml).
- Use `Optional[T]`---as opposed to `T | None`.

## Linting

- Lint with [Ruff](https://docs.astral.sh/ruff/).
- Config: [ruff.toml]
