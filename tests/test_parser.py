import unittest

from minivm.ast import Assign, BinOp, Call, FnDef, If, Let, Print, Return, Var, While
from minivm.parser import ParseError, parse


class ParserTests(unittest.TestCase):
    def test_let(self):
        program = parse("let x = 1;")
        self.assertIsInstance(program.statements[0], Let)

    def test_precedence(self):
        program = parse("let x = 1 + 2 * 3;")
        value = program.statements[0].value
        self.assertEqual(value.op, "+")
        self.assertEqual(value.right.op, "*")

    def test_parentheses_override(self):
        program = parse("let x = (1 + 2) * 3;")
        self.assertEqual(program.statements[0].value.op, "*")
        self.assertEqual(program.statements[0].value.left.op, "+")

    def test_comparison_binds_looser_than_arithmetic(self):
        program = parse("let x = 1 + 2 < 4;")
        self.assertEqual(program.statements[0].value.op, "<")

    def test_logical_precedence(self):
        program = parse("let x = a or b and c;")
        value = program.statements[0].value
        self.assertEqual(value.op, "or")
        self.assertEqual(value.right.op, "and")

    def test_assignment(self):
        program = parse("x = 2;")
        self.assertIsInstance(program.statements[0], Assign)

    def test_print_and_call(self):
        program = parse("print(f(1, 2));")
        statement = program.statements[0]
        self.assertIsInstance(statement, Print)
        self.assertIsInstance(statement.value, Call)
        self.assertEqual(len(statement.value.args), 2)

    def test_if_else(self):
        program = parse("if (x > 1) { print(1); } else { print(2); }")
        statement = program.statements[0]
        self.assertIsInstance(statement, If)
        self.assertIsNotNone(statement.otherwise)

    def test_while(self):
        self.assertIsInstance(parse("while (x < 3) { x = x + 1; }").statements[0], While)

    def test_function_definition(self):
        program = parse("fn add(a, b) { return a + b; }")
        statement = program.statements[0]
        self.assertIsInstance(statement, FnDef)
        self.assertEqual(statement.params, ("a", "b"))
        self.assertIsInstance(statement.body.statements[0], Return)

    def test_bare_return(self):
        program = parse("fn f() { return; }")
        self.assertIsNone(program.statements[0].body.statements[0].value)

    def test_errors(self):
        for source in ["let x = ;", "print(1", "fn () {}", "if x > 1 { }", "let = 5;", "while (1) {"]:
            with self.assertRaises(ParseError, msg=source):
                parse(source)


if __name__ == "__main__":
    unittest.main()
