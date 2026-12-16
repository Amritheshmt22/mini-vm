"""Tokenizer for the mini-vm language.

The language is small on purpose: let, if/else, while, fn/return, print,
arithmetic, comparisons and booleans. Everything here exists to give the
compiler something real to compile.
"""
from dataclasses import dataclass

KEYWORDS = {
    "let", "if", "else", "while", "fn", "return", "print",
    "true", "false", "and", "or", "not",
}

# Longest first, so "==" wins over "=".
OPERATORS = ["==", "!=", "<=", ">=", "=", "<", ">", "+", "-", "*", "/", "%"]
PUNCTUATION = {",": "COMMA", "(": "LPAREN", ")": "RPAREN",
               "{": "LBRACE", "}": "RBRACE", ";": "SEMI"}


class LexError(Exception):
    pass


@dataclass(frozen=True)
class Token:
    kind: str   # NUMBER, STRING, IDENT, KEYWORD, OP, COMMA, ... EOF
    value: str
    pos: int


def tokenize(source: str) -> list[Token]:
    tokens: list[Token] = []
    i = 0
    n = len(source)

    while i < n:
        ch = source[i]

        if ch in " \t\r\n":
            i += 1
            continue

        # // line comment
        if source.startswith("//", i):
            while i < n and source[i] != "\n":
                i += 1
            continue

        if ch == '"':
            start = i
            i += 1
            out = []
            while True:
                if i >= n:
                    raise LexError(f"unterminated string at {start}")
                if source[i] == '"':
                    i += 1
                    break
                if source[i] == "\\" and i + 1 < n:
                    escape = source[i + 1]
                    out.append({"n": "\n", "t": "\t", '"': '"', "\\": "\\"}.get(escape, escape))
                    i += 2
                    continue
                out.append(source[i])
                i += 1
            tokens.append(Token("STRING", "".join(out), start))
            continue

        if ch.isdigit():
            start = i
            while i < n and source[i].isdigit():
                i += 1
            if i < n and source[i] == "." and i + 1 < n and source[i + 1].isdigit():
                i += 1
                while i < n and source[i].isdigit():
                    i += 1
            tokens.append(Token("NUMBER", source[start:i], start))
            continue

        if ch.isalpha() or ch == "_":
            start = i
            while i < n and (source[i].isalnum() or source[i] == "_"):
                i += 1
            word = source[start:i]
            kind = "KEYWORD" if word in KEYWORDS else "IDENT"
            tokens.append(Token(kind, word, start))
            continue

        for op in OPERATORS:
            if source.startswith(op, i):
                tokens.append(Token("OP", op, i))
                i += len(op)
                break
        else:
            if ch in PUNCTUATION:
                tokens.append(Token(PUNCTUATION[ch], ch, i))
                i += 1
            else:
                raise LexError(f"unexpected character {ch!r} at {i}")

    tokens.append(Token("EOF", "", n))
    return tokens
