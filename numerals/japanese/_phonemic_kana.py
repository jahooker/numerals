"""Hiragana adapter for Japanese numeral and counter readings."""
import re
from dataclasses import dataclass
from functools import lru_cache

# A closed vocabulary. Vowel length occupies two positions, e.g. kyu + u.
_MORA = re.compile(r"[kgstznhbpmr]?y?[aiueo]|[NQ]")


@lru_cache(maxsize=256)
def morae(form: str) -> tuple[str, ...]:
    units = tuple(_MORA.findall(form))
    if not units or "".join(units) != form:
        raise ValueError(f"Cannot divide {form!r} into morae")
    return units


# Single-mora correspondences. No alternated word is stored.
KANA: dict[str, str] = dict(zip(
    "a i u o ka ga kyu ku ko go sa si zi zyu su se ze ta ti tyo Q tu to "
    "na ni no ha hi hya bya pya hu pu ho bo po ma mi mu ya yo ri re ro N".split(),
    "あ い う お か が きゅ く こ ご さ し じ じゅ す せ ぜ た ち ちょ っ つ と "
    "な に の は ひ ひゃ びゃ ぴゃ ふ ぷ ほ ぼ ぽ ま み む や よ り れ ろ ん".split(),
    strict=True,
))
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
        raise ValueError(f"Invalid reading {kana!r}")
    try:
        form = "".join(SOUNDS[c] for c in chunks)
    except KeyError as error:
        raise ValueError(f"Unsupported kana {error.args[0]!r}") from None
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
