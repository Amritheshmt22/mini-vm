import unittest

from minivm.compiler import CompileError, compile_program, disassemble
from minivm.parser import parse


def opcodes(source):
    return [opcode for opcode, _ in compile_program(parse(source)).code]


class CompilerTests(unittest.TestCase):
    def test_arithmetic_compiles_to_operators(self):
        codes = opcodes("print(1 + 2 * 3);")
        self.assertIn("ADD", codes)
        self.assertIn("MUL", codes)
        self.assertIn("PRINT", codes)

    def test_constants_are_shared(self):
        bytecode = compile_program(parse("print(7); print(7); print(7);"))
        self.assertEqual(bytecode.constants.count(7), 1)

    def test_if_uses_a_conditional_jump(self):
        self.assertIn("JUMP_IF_FALSE", opcodes("if (1 < 2) { print(1); }"))

    def test_if_else_has_both_jumps(self):
        codes = opcodes("if (1 < 2) { print(1); } else { print(2); }")
        self.assertIn("JUMP_IF_FALSE", codes)
        self.assertIn("JUMP", codes)

    def test_while_loops_backwards(self):
        codes = opcodes("let i = 0; while (i < 3) { i = i + 1; }")
        self.assertIn("JUMP", codes)
        self.assertIn("JUMP_IF_FALSE", codes)

    def test_short_circuit_uses_jumps_not_and_opcode(self):
        codes = opcodes("print(true and false);")
        self.assertNotIn("AND", codes)
        self.assertIn("DUP", codes)
        self.assertIn("JUMP_IF_FALSE", codes)

    def test_functions_are_compiled_separately(self):
        bytecode = compile_program(parse("fn add(a, b) { return a + b; } print(add(1, 2));"))
        self.assertIn("add", bytecode.functions)
        self.assertEqual(bytecode.functions["add"].params, ["a", "b"])
        self.assertIn("RETURN", [opcode for opcode, _ in bytecode.functions["add"].code])

    def test_locals_use_slots(self):
        bytecode = compile_program(parse("fn f(a) { let b = a + 1; return b; } print(f(1));"))
        codes = [opcode for opcode, _ in bytecode.functions["f"].code]
        self.assertIn("LOAD_LOCAL", codes)
        self.assertIn("STORE_LOCAL", codes)
        self.assertNotIn("LOAD_GLOBAL", codes)

    def test_globals_use_names(self):
        codes = opcodes("let g = 1; print(g);")
        self.assertIn("STORE_GLOBAL", codes)
        self.assertIn("LOAD_GLOBAL", codes)

    def test_undefined_variable_is_a_compile_error(self):
        with self.assertRaises(CompileError):
            compile_program(parse("print(nope);"))

    def test_assignment_to_undeclared_variable_is_an_error(self):
        with self.assertRaises(CompileError):
            compile_program(parse("x = 1;"))

    def test_undefined_function_is_an_error(self):
        with self.assertRaises(CompileError):
            compile_program(parse("print(nope(1));"))

    def test_duplicate_function_is_an_error(self):
        with self.assertRaises(CompileError):
            compile_program(parse("fn f() { return 1; } fn f() { return 2; } print(f());"))

    def test_disassembly_lists_instructions(self):
        text = disassemble(compile_program(parse("print(1);")))
        self.assertIn("CONST", text)
        self.assertIn("PRINT", text)
        self.assertIn("HALT", text)


if __name__ == "__main__":
    unittest.main()
