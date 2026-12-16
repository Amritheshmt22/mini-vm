import unittest

import minivm
from minivm.vm import VMError, run


def out(source):
    return minivm.run_source(source)


class VmTests(unittest.TestCase):
    def test_arithmetic(self):
        self.assertEqual(out("print(2 + 3 * 4);"), ["14"])
        self.assertEqual(out("print(10 - 3 - 2);"), ["5"])
        self.assertEqual(out("print(7 / 2);"), ["3.5"])
        self.assertEqual(out("print(7 % 3);"), ["1"])

    def test_unary_minus(self):
        self.assertEqual(out("print(-5 + 2);"), ["-3"])

    def test_comparisons_and_booleans(self):
        self.assertEqual(out("print(1 < 2); print(2 < 1); print(1 == 1);"), ["true", "false", "true"])
        self.assertEqual(out("print(not true);"), ["false"])

    def test_strings(self):
        self.assertEqual(out('print("hello");'), ["hello"])
        self.assertEqual(out('print("a" == "a");'), ["true"])

    def test_if_else(self):
        self.assertEqual(out("if (1 > 2) { print(1); } else { print(2); }"), ["2"])

    def test_while_loop(self):
        self.assertEqual(
            out("let i = 0; let total = 0; while (i < 5) { total = total + i; i = i + 1; } print(total);"),
            ["10"],
        )

    def test_function_and_recursion(self):
        self.assertEqual(out("fn f(n) { if (n <= 1) { return 1; } return n * f(n - 1); } print(f(5));"), ["120"])

    def test_function_without_return_yields_null(self):
        self.assertEqual(out("fn f() { let x = 1; } print(f());"), ["null"])

    def test_short_circuit_avoids_division_by_zero(self):
        self.assertEqual(out("let x = 0; print(x != 0 and 10 / x > 1);"), ["false"])
        self.assertEqual(out("let x = 0; print(x == 0 or 10 / x > 1);"), ["true"])

    def test_division_by_zero_is_a_runtime_error(self):
        with self.assertRaises(VMError):
            out("print(1 / 0);")

    def test_infinite_loop_hits_the_step_limit(self):
        with self.assertRaises(VMError):
            out("while (true) { let x = 1; }")

    def test_deep_recursion_is_reported_not_crashed(self):
        with self.assertRaises(VMError):
            out("fn f(n) { return f(n + 1); } print(f(1));")

    def test_examples_run(self):
        import pathlib
        root = pathlib.Path(__file__).resolve().parents[1]
        fizz = minivm.run_source((root / "examples" / "fizzbuzz.mvm").read_text())
        self.assertEqual(fizz[:5], ["1", "2", "Fizz", "4", "Buzz"])
        self.assertEqual(len(fizz), 20)

        primes = minivm.run_source((root / "examples" / "primes.mvm").read_text())
        self.assertEqual(primes[-1], "15")  # 15 primes below 50

    def test_trace_mode_records_instructions(self):
        bytecode = minivm.compile_source("print(1);")
        traced = run(bytecode, trace=True)
        self.assertTrue(any("CONST" in line for line in traced))


if __name__ == "__main__":
    unittest.main()
