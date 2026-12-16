import unittest

from minivm.lexer import LexError, tokenize


def kinds(source):
    return [(t.kind, t.value) for t in tokenize(source) if t.kind != "EOF"]


class LexerTests(unittest.TestCase):
    def test_let_statement(self):
        self.assertEqual(
            kinds("let x = 5;"),
            [("KEYWORD", "let"), ("IDENT", "x"), ("OP", "="), ("NUMBER", "5"), ("SEMI", ";")],
        )

    def test_numbers(self):
        self.assertEqual(kinds("1 2.5"), [("NUMBER", "1"), ("NUMBER", "2.5")])

    def test_strings_and_escapes(self):
        self.assertEqual(kinds(r'"hi\nthere"'), [("STRING", "hi\nthere")])
        self.assertEqual(kinds(r'"quote: \""'), [("STRING", 'quote: "')])

    def test_comments_are_skipped(self):
        self.assertEqual(kinds("1 // note\n2"), [("NUMBER", "1"), ("NUMBER", "2")])

    def test_two_character_operators(self):
        self.assertEqual(
            kinds("a == b != c <= d >= e"),
            [("IDENT", "a"), ("OP", "=="), ("IDENT", "b"), ("OP", "!="), ("IDENT", "c"),
             ("OP", "<="), ("IDENT", "d"), ("OP", ">="), ("IDENT", "e")],
        )

    def test_braces_and_parens(self):
        self.assertEqual(
            kinds("fn f(a){ }"),
            [("KEYWORD", "fn"), ("IDENT", "f"), ("LPAREN", "("), ("IDENT", "a"),
             ("RPAREN", ")"), ("LBRACE", "{"), ("RBRACE", "}")],
        )

    def test_unknown_character(self):
        with self.assertRaises(LexError):
            tokenize("let x = 5 $ 3;")

    def test_unterminated_string(self):
        with self.assertRaises(LexError):
            tokenize('print("oops);')


if __name__ == "__main__":
    unittest.main()
