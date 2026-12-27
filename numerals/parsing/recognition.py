"""A surface match keeps the grammatical structure and wording together."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Generic, Optional, TypeVar

Phrase = TypeVar("Phrase")
Word = TypeVar("Word")


@dataclass(frozen=True)
class Match(Generic[Phrase]):
    phrase: Phrase
    lexemes: tuple[str, ...]
    text: str
    changes: tuple[str, ...]


def split_signs(words: list[str], signs: Mapping[str, Word]) -> tuple[list[Word], list[str]]:
    """Take leading operators only. An adjective belongs to the innermost numeral."""
    prefix = []
    for word in words:
        if word not in signs:
            break
        prefix.append(signs[word])
    return prefix, words[len(prefix):]


def flags(value: Optional[bool], name: str) -> tuple[bool, ...]:
    if value is None:
        return False, True
    if not isinstance(value, bool):
        raise TypeError(f"{name} must be a boolean")
    return (value,)
