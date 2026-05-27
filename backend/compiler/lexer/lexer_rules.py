from .token_types import TokenType

KEYWORDS = {
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,
    "for": "FOR",
    "print": "PRINT",
    "true": "TRUE",
    "false": "FALSE",
    # support both styles (examples use var; your current parser uses let)
    "let": TokenType.LET,
    "var": "VAR",
}