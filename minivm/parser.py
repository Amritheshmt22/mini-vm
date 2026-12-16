"""Recursive-descent parser: tokens -> AST.

Precedence, loosest first: or, and, not, comparison, + -, * / %, unary -,
call/postfix, primary. One function per level keeps the grammar visible in the
code, which matters more than cleverness in a parser this size.
"""
from .ast import (
    Assign, BinOp, Block, Bool, Call, ExprStmt, FnDef, If, Let, Num, Print,
    Program, Return, Str, UnaryOp, Var, While,
)
from .lexer import Token, tokenize


class ParseError(Exception):
    pass


COMPARISONS = {"==", "!=", "<", "<=", ">", ">="}


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    # --- helpers -----------------------------------------------------------

    @property
    def current(self) -> Token:
        return self.tokens[self.pos]

    def advance(self) -> Token:
        token = self.tokens[self.pos]
        if token.kind != "EOF":
            self.pos += 1
        return token

    def at(self, kind: str, value: str | None = None) -> bool:
        token = self.current
        return token.kind == kind and (value is None or token.value == value)

    def at_keyword(self, word: str) -> bool:
        return self.current.kind == "KEYWORD" and self.current.value == word

    def eat(self, kind: str, value: str | None = None) -> bool:
        if self.at(kind, value):
            self.advance()
            return True
        return False

    def eat_keyword(self, word: str) -> bool:
        if self.at_keyword(word):
            self.advance()
            return True
        return False

    def expect(self, kind: str, value: str | None = None) -> Token:
        if not self.at(kind, value):
            found = self.current.value or "end of input"
            wanted = value or kind
            raise ParseError(f"expected {wanted!r}, found {found!r} at {self.current.pos}")
        return self.advance()

    def expect_keyword(self, word: str) -> None:
        if not self.eat_keyword(word):
            found = self.current.value or "end of input"
            raise ParseError(f"expected {word!r}, found {found!r} at {self.current.pos}")

    # --- statements --------------------------------------------------------

    def parse_program(self) -> Program:
        statements = []
        while not self.at("EOF"):
            statements.append(self.parse_statement())
        return Program(tuple(statements))

    def parse_statement(self):
        if self.eat_keyword("let"):
            name = self.expect("IDENT").value
            self.expect("OP", "=")
            value = self.parse_expression()
            self.expect("SEMI")
            return Let(name, value)
        if self.eat_keyword("print"):
            self.expect("LPAREN")
            value = self.parse_expression()
            self.expect("RPAREN")
            self.expect("SEMI")
            return Print(value)
        if self.eat_keyword("if"):
            self.expect("LPAREN")
            condition = self.parse_expression()
            self.expect("RPAREN")
            then = self.parse_block()
            otherwise = self.parse_block() if self.eat_keyword("else") else None
            return If(condition, then, otherwise)
        if self.eat_keyword("while"):
            self.expect("LPAREN")
            condition = self.parse_expression()
            self.expect("RPAREN")
            return While(condition, self.parse_block())
        if self.eat_keyword("fn"):
            name = self.expect("IDENT").value
            self.expect("LPAREN")
            params = []
            if not self.at("RPAREN"):
                params.append(self.expect("IDENT").value)
                while self.eat("COMMA"):
                    params.append(self.expect("IDENT").value)
            self.expect("RPAREN")
            return FnDef(name, tuple(params), self.parse_block())
        if self.eat_keyword("return"):
            if self.at("SEMI"):
                self.advance()
                return Return(None)
            value = self.parse_expression()
            self.expect("SEMI")
            return Return(value)
        if self.at("LBRACE"):
            return self.parse_block()

        # Assignment or a bare expression statement.
        start = self.pos
        if self.at("IDENT") and self.tokens[self.pos + 1].kind == "OP" \
                and self.tokens[self.pos + 1].value == "=":
            name = self.advance().value
            self.advance()  # =
            value = self.parse_expression()
            self.expect("SEMI")
            return Assign(name, value)
        self.pos = start
        value = self.parse_expression()
        self.expect("SEMI")
        return ExprStmt(value)

    def parse_block(self) -> Block:
        self.expect("LBRACE")
        statements = []
        while not self.at("RBRACE"):
            if self.at("EOF"):
                raise ParseError("unterminated block: missing '}'")
            statements.append(self.parse_statement())
        self.expect("RBRACE")
        return Block(tuple(statements))

    # --- expressions -------------------------------------------------------

    def parse_expression(self):
        return self.parse_or()

    def parse_or(self):
        node = self.parse_and()
        while self.eat_keyword("or"):
            node = BinOp("or", node, self.parse_and())
        return node

    def parse_and(self):
        node = self.parse_not()
        while self.eat_keyword("and"):
            node = BinOp("and", node, self.parse_not())
        return node

    def parse_not(self):
        if self.eat_keyword("not"):
            return UnaryOp("not", self.parse_not())
        return self.parse_comparison()

    def parse_comparison(self):
        node = self.parse_additive()
        while self.current.kind == "OP" and self.current.value in COMPARISONS:
            op = self.advance().value
            node = BinOp(op, node, self.parse_additive())
        return node

    def parse_additive(self):
        node = self.parse_multiplicative()
        while self.current.kind == "OP" and self.current.value in ("+", "-"):
            op = self.advance().value
            node = BinOp(op, node, self.parse_multiplicative())
        return node

    def parse_multiplicative(self):
        node = self.parse_unary()
        while self.current.kind == "OP" and self.current.value in ("*", "/", "%"):
            op = self.advance().value
            node = BinOp(op, node, self.parse_unary())
        return node

    def parse_unary(self):
        if self.current.kind == "OP" and self.current.value == "-":
            self.advance()
            return UnaryOp("-", self.parse_unary())
        return self.parse_primary()

    def parse_primary(self):
        token = self.current

        if token.kind == "NUMBER":
            self.advance()
            text = token.value
            return Num(float(text) if "." in text else int(text))
        if token.kind == "STRING":
            self.advance()
            return Str(token.value)
        if self.eat_keyword("true"):
            return Bool(True)
        if self.eat_keyword("false"):
            return Bool(False)
        if token.kind == "LPAREN":
            self.advance()
            node = self.parse_expression()
            self.expect("RPAREN")
            return node
        if token.kind == "IDENT":
            name = self.advance().value
            if self.at("LPAREN"):
                self.advance()
                args = []
                if not self.at("RPAREN"):
                    args.append(self.parse_expression())
                    while self.eat("COMMA"):
                        args.append(self.parse_expression())
                self.expect("RPAREN")
                return Call(name, tuple(args))
            return Var(name)

        found = token.value or "end of input"
        raise ParseError(f"expected an expression, found {found!r} at {token.pos}")


def parse(source: str) -> Program:
    return Parser(tokenize(source)).parse_program()
