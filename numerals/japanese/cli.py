"""Japanese options for the multilingual command line."""

import argparse

from .._cli import Arguments, Converter, Options
from .phonemic import ANALYSES
from .realisation import CONTEXTS


def contexts():
    return ("number", *CONTEXTS)


def add_arguments(parser: argparse.ArgumentParser) -> tuple[argparse.Action, ...]:
    group = parser.add_argument_group("Japanese (-l ja)")
    return (
        group.add_argument("--kanji", action="store_true"),
        group.add_argument("--analysis", choices=(*ANALYSES, "all"),
                           help="select Japanese phonology with --parse"),
    )


def configure(args: Arguments) -> tuple[Converter, Options]:
    if args.analysis and not args.parse:
        raise ValueError("--analysis requires --parse")
    return int, {"kanji": args.kanji, "context": args.context, "analysis": args.analysis}
