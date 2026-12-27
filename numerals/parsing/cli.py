"""Display the analyses or distinct trees of complete numeral expressions."""

import argparse

from .._cli import Arguments, Options
from ..expressions import evaluate, formula
from . import parse_all, parse_all_readings


def run(args: Arguments, parser: argparse.ArgumentParser, options: Options) -> None:
    assert args.language is not None
    if args.language == "en":
        from ..english.syntax import DIGIT_CONTEXTS
        from ..reading import describe

        if args.context in DIGIT_CONTEXTS:
            for text in args.numbers:
                readings = parse_all_readings(text, "en", context=args.context)
                if not readings:
                    parser.error(f"invalid en reading: {text!r}")
                for reading in readings:
                    print(f"en  {reading.explain()}\n" if args.explain else
                          f"{reading.digits}  {describe(reading.reading)}")
            return
    for text in args.numbers:
        try:
            matches = parse_all(text, args.language, **options)
        except ValueError as error:
            parser.error(str(error))
        if not matches:
            parser.error(f"invalid {args.language} numeral: {text!r}")
        if args.explain:
            for result in matches:
                print(f"{args.language}  {result.explain()}\n")
        else:
            for tree in dict.fromkeys(a.tree for a in matches):
                print(f"{evaluate(tree)} = {formula(tree)}")
