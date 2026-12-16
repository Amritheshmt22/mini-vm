import contextlib
import io
import os
import tempfile
import unittest

from minivm.cli import main


def run_cli(argv):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def write(self, source):
        handle = tempfile.NamedTemporaryFile("w", suffix=".mvm", delete=False, encoding="utf-8")
        handle.write(source)
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def test_runs_a_program(self):
        path = self.write("print(2 + 2);")
        code, out, _ = run_cli([path])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "4")

    def test_disassemble(self):
        path = self.write("print(1);")
        code, out, _ = run_cli(["--disassemble", path])
        self.assertEqual(code, 0)
        self.assertIn("CONST", out)

    def test_parse_error_exits_2(self):
        path = self.write("print(1")
        code, _, err = run_cli([path])
        self.assertEqual(code, 2)
        self.assertIn("minivm:", err)

    def test_runtime_error_exits_1(self):
        path = self.write("print(1 / 0);")
        code, _, err = run_cli([path])
        self.assertEqual(code, 1)
        self.assertIn("runtime error", err)

    def test_missing_file_exits_2(self):
        code, _, err = run_cli(["/nonexistent/program.mvm"])
        self.assertEqual(code, 2)
        self.assertIn("minivm:", err)


if __name__ == "__main__":
    unittest.main()
