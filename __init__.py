"""mini-vm: a bytecode compiler and stack machine for a small language.

    >>> import minivm
    >>> minivm.run_source('let x = 6 * 7; print(x);')
    ['42']
"""
from .compiler import CompileError, Bytecode, compile_program, disassemble
from .lexer import LexError
from .parser import ParseError, parse
from .vm import VMError, run

__all__ = [
    "compile_source", "run_source", "disassemble", "parse",
    "LexError", "ParseError", "CompileError", "VMError", "Bytecode", "run",
]


def compile_source(source: str) -> Bytecode:
    """Source text -> bytecode."""
    return compile_program(parse(source))


def run_source(source: str) -> list[str]:
    """Compile and run, returning the printed lines."""
    return run(compile_source(source))
