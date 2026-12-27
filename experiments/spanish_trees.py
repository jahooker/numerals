"""Show which parts of a Spanish numeral control its agreement."""

import argparse

from numerals.spanish import (
    GENDERS,
    MINUS,
    NEGATIVO,
    agree,
    explain,
    generate,
    inflect_tree,
    linearise_forms,
    orthography,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("n", type=int, nargs="?", default=21_021)
    parser.add_argument("--gender", choices=GENDERS, default="standalone")
    parser.add_argument("--millardo", action="store_true")
    parser.add_argument("--negativo", action="store_true")
    args = parser.parse_args()
    tree = next(generate(args.n, millardo=args.millardo, negative=NEGATIVO if args.negativo else MINUS))
    occurrences = agree(tree, gender=args.gender)
    print(*explain(occurrences), sep="\n")
    print(orthography(linearise_forms(inflect_tree(occurrences))))


if __name__ == "__main__":
    main()
