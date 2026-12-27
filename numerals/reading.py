"""Number readings, their ordered values and their decimal notation."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import TypeAlias, TypeVar

from .expressions import Add, Atom, Expr, Half, Mul, Neg, Pos, evaluate, formula


def _check_unsigned(tree: Expr) -> None:
    """Even a sign hidden inside a positive-valued expression is invalid here."""
    if isinstance(tree, (Neg, Pos)):
        raise ValueError("a sign cannot occur inside a number sequence")
    if isinstance(tree, Half):
        raise ValueError("halves cannot occur inside a positional reading")
    if isinstance(tree, (Add, Mul)):
        _check_unsigned(tree.left)
        _check_unsigned(tree.right)
    elif not isinstance(tree, Atom):
        raise TypeError("expected an arithmetic expression")


@dataclass(frozen=True)
class NumberSequence:
    """An ordered sequence of unsigned readings. Nested groups keep their boundaries."""

    parts: tuple[Reading, ...]

    def __post_init__(self):
        if not isinstance(self.parts, tuple) or not all(isinstance(p, Reading) for p in self.parts):
            raise TypeError("expected a tuple of readings")
        if len(self.parts) < 2:
            raise ValueError("a sequence requires at least two parts")
        for part in self.parts:
            if isinstance(part, Expr):
                _check_unsigned(part)


Reading = Expr | NumberSequence
ReadingValue: TypeAlias = int | tuple["ReadingValue", ...]
ReadingPreference = Callable[[Reading], int]


def sequence(*parts: Reading) -> Reading:
    """A single group is already a reading. Never flatten a nested group."""
    if len(parts) == 1:
        if not isinstance(parts[0], Reading):
            raise TypeError("expected a reading")
        return parts[0]
    return NumberSequence(parts)


def interpret_reading(reading: Reading) -> ReadingValue:
    """Interpret arithmetic within each group and preserve the grouping itself."""
    if isinstance(reading, NumberSequence):
        return tuple(map(interpret_reading, reading.parts))
    return evaluate(reading)


def digits(reading: Reading) -> str:
    """Render a reading in decimal notation. Different groupings can look alike."""
    def render(value: ReadingValue) -> str:
        if isinstance(value, tuple):
            return "".join(map(render, value))
        return str(value)

    return render(interpret_reading(reading))


def describe(reading: Reading) -> str:
    """Show the ordered values of a sequence or the formula of a cardinal."""
    def show(value: ReadingValue) -> str:
        if isinstance(value, tuple):
            return "⟨" + ", ".join(map(show, value)) + "⟩"
        return str(value)

    if isinstance(reading, NumberSequence):
        return show(interpret_reading(reading))
    return formula(reading)


def decimal_string(text: str) -> None:
    if not isinstance(text, str):
        raise TypeError("expected a digit string")
    if not text.isascii() or not text.isdecimal():
        raise ValueError("expected a nonempty string of decimal digits")


S = TypeVar("S", str, list[str])


def bunches(xs: S, *, step: int, start: int = 0) -> Iterator[S]:
    """Take an optional first group, then successive groups from the left."""
    if step <= 0 or start < 0:
        raise ValueError("step must be positive and start must be nonnegative")
    if start:
        yield xs[:start]
    for i in range(start, len(xs), step):
        yield xs[i:i + step]


def digit_reading(text: str) -> Reading:
    decimal_string(text)
    return sequence(*(Atom(int(d)) for d in text))


def grouped_reading(text: str, cardinal: Callable[[int], Expr], *,
                    step: int, start: int = 0) -> Reading:
    """Keep each group's leading zeros and read any remaining suffix as a cardinal."""
    decimal_string(text)

    def group(chunk: str) -> Reading:
        suffix = chunk.lstrip("0")
        if not suffix:
            return digit_reading(chunk)
        zeros = (Atom(0),) * (len(chunk) - len(suffix))
        return sequence(*zeros, cardinal(int(suffix)))

    return sequence(*(group(chunk) for chunk in bunches(text, step=step, start=start)))
