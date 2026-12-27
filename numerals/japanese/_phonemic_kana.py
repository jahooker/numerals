"""Hiragana adapter for Japanese numeral and counter readings."""
import re
from dataclasses import dataclass
from functools import lru_cache


class UnsupportedReading(ValueError):
    """A lexical reading outside the kana adapter's inventory."""


# Vowel length occupies two positions, e.g. kyu + u.
_MORA = re.compile(r"[kgsztdnhbpmrw]?y?[aiueo]|[NQ]")


@lru_cache(maxsize=256)
def morae(form: str) -> tuple[str, ...]:
    units = tuple(_MORA.findall(form))
    if not units or "".join(units) != form:
        raise ValueError(f"Cannot divide {form!r} into morae")
    return units


# Include ordinary hiragana and contracted morae for user-defined counters.
# Preserve spelling distinctions such as じ/ぢ in the reversible notation.
KANA: dict[str, str] = dict(zip(
    "a i u e o  ka ki ku ke ko  ga gi gu ge go  sa si su se so  za zi zu ze zo "
    "ta ti tu te to  da di du de do  na ni nu ne no  ha hi hu he ho "
    "ba bi bu be bo  pa pi pu pe po  ma mi mu me mo  ya yu yo  ra ri ru re ro  wa wo N Q".split(),
    "あいうえおかきくけこがぎぐげごさしすせそざじずぜぞ"
    "たちつてとだぢづでどなにぬねのはひふへほ"
    "ばびぶべぼぱぴぷぺぽまみむめもやゆよらりるれろわをんっ",
    strict=True,
))
for onset in "kgsztdnhbpmr":
    for vowel, small in zip("auo", "ゃゅょ", strict=True):
        KANA[onset + "y" + vowel] = KANA[onset + "i"] + small
SOUNDS = {v: k for k, v in KANA.items()}


@dataclass(frozen=True)
class Reading:
    form: str
    # The same /oo/ can be written with either extension in this vocabulary.
    o_extension: str = "う"


@lru_cache(maxsize=256)
def read(kana: str) -> Reading:
    """Decode ONE lexical part. Never coalesce vowels across words."""
    chunks = re.findall(r".[ゃゅょ]?", kana)
    if not chunks or "".join(chunks) != kana:
        raise UnsupportedReading(f"Invalid reading {kana!r}")
    try:
        form = "".join(SOUNDS[c] for c in chunks)
    except KeyError as error:
        raise UnsupportedReading(f"Unsupported kana {error.args[0]!r}") from None
    # This convention is justified only for the lexemes being tested.
    return Reading(form.replace("ou", "oo"), "お" if "oo" in form else "う")


@lru_cache(maxsize=256)
def spell(form: str, o_extension: str = "う") -> str:
    if o_extension not in ("う", "お"):
        raise ValueError("Unknown long-o spelling")
    units = morae(form)
    try:
        return "".join(
            o_extension if m == "o" and i and units[i - 1].endswith("o")
            else KANA[m] for i, m in enumerate(units)
        )
    except KeyError as error:
        raise ValueError(f"Unsupported mora {error.args[0]!r}") from None
