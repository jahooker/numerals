# Style guide

## Python version

Develop for the [Python versions supported by Numerals](../README.md#python-version-support).

## Code

- In general, follow [PEP 8](https://pep8.org/).
- Use [semantic line breaks](https://sembr.org/).
- Prefer declarative code to imperative code.

## Typing & type checking

- Type check with [ty](https://docs.astral.sh/ty/).
- From the repository root, run `ty check`.
- Config: [ty.toml](../ty.toml).
- Use `Optional[T]` rather than `T | None`.

## Linting

- Lint with [Ruff](https://docs.astral.sh/ruff/).
- Config: [ruff.toml](../ruff.toml).
