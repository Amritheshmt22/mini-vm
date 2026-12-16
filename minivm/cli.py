"""Command line: python3 -m minivm program.mvm [--disassemble] [--trace]

The three modes exist because they are the three questions you ask about a
compiler: what does this program print, what did it compile to, and what is it
doing right now.
"""
import argparse
import sys

from .compiler import CompileError, compile_program, disassemble
from .lexer import LexError
from .parser import ParseError, parse
from .vm import VMError, run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="minivm", description="Run a mini-vm program.")
    parser.add_argument("path", help="program file, or - to read stdin")
    parser.add_argument("--disassemble", action="store_true", help="print the bytecode instead of running it")
    parser.add_argument("--trace", action="store_true", help="print each instruction as it executes")
    args = parser.parse_args(argv)

    if args.path == "-":
        source = sys.stdin.read()
    else:
        try:
            with open(args.path, encoding="utf-8") as handle:
                source = handle.read()
        except OSError as err:
            print(f"minivm: {err}", file=sys.stderr)
            return 2

    try:
        bytecode = compile_program(parse(source))
    except (LexError, ParseError, CompileError) as err:
        print(f"minivm: {err}", file=sys.stderr)
        return 2

    if args.disassemble:
        print(disassemble(bytecode))
        return 0

    try:
        for line in run(bytecode, trace=args.trace):
            print(line)
    except VMError as err:
        print(f"minivm: runtime error: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
