"""Cardinal lexemes and expressions."""


class Lexeme:
    """A lexical unit."""


class CardinalLexeme(Lexeme):
    """A lexeme in the category of cardinals."""


class CardinalExpression:
    """A complete cardinal expression."""


class SimpleCardinalLexeme(CardinalLexeme, CardinalExpression):
    """A morphologically simple cardinal that can stand alone."""


class ScaleLexeme(CardinalLexeme):
    """A cardinal lexeme that requires a multiplier."""
