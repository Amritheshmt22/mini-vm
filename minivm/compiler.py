"""Compile the AST to a flat list of bytecode instructions.

The target is a stack machine: an instruction pushes and pops values instead of
naming registers. That makes code generation almost mechanical - compiling a
binary operator is "compile the left, compile the right, emit the operator" -
and it is why the VM below is short enough to read.

Instructions are `(opcode, argument)` tuples. Jump arguments are absolute
instruction indexes, patched once the target is known.

Two things here are worth more than they look:

* `and` / `or` compile to jumps, not to boolean opcodes, so they short-circuit.
  `x != 0 and 10 / x > 1` is safe because the right side never runs when the
  left is false.
* Variables resolve at compile time to either a global name or a local slot.
  A name that was never declared is a compile error, not a runtime surprise.
"""
from dataclasses import dataclass, field

from .ast import (
    Assign, BinOp, Block, Bool, Call, ExprStmt, FnDef, If, Let, Num, Print,
    Program as AstProgram, Return, Str, UnaryOp, Var, While,
)


class CompileError(Exception):
    pass


BINARY_OPS = {
    "+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV", "%": "MOD",
    "==": "EQ", "!=": "NE", "<": "LT", "<=": "LE", ">": "GT", ">=": "GE",
}


@dataclass
class Function:
    name: str
    params: list[str]
    code: list[tuple[str, object]]
    local_names: list[str] = field(default_factory=list)


@dataclass
class Bytecode:
    code: list[tuple[str, object]]
    constants: list
    functions: dict[str, Function]
    globals: set[str]


class Compiler:
    def __init__(self):
        self.constants: list = []
        self.functions: dict[str, Function] = {}
        self.globals: set[str] = set()
        self.code: list[tuple[str, object]] = []
        self.locals: list[str] | None = None   # set while compiling a function
        self.function_name = "<main>"

    # --- emit helpers ------------------------------------------------------

    def emit(self, opcode: str, argument=None) -> int:
        self.code.append((opcode, argument))
        return len(self.code) - 1

    def constant(self, value) -> int:
        # Reuse an identical constant instead of growing the pool.
        for index, existing in enumerate(self.constants):
            if type(existing) is type(value) and existing == value:
                return index
        self.constants.append(value)
        return len(self.constants) - 1

    def patch(self, index: int, target: int) -> None:
        opcode, _ = self.code[index]
        self.code[index] = (opcode, target)

    def here(self) -> int:
        return len(self.code)

    # --- top level ---------------------------------------------------------

    def compile(self, program: AstProgram) -> Bytecode:
        for statement in program.statements:
            self.compile_statement(statement)
        self.emit("HALT")
        return Bytecode(self.code, self.constants, self.functions, self.globals)

    def compile_function(self, node: FnDef) -> None:
        if node.name in self.functions:
            raise CompileError(f"function {node.name!r} is already defined")

        # Register the name before compiling the body, so the body can call
        # itself: recursion has to be visible from inside the function.
        function = Function(node.name, list(node.params), [], [])
        self.functions[node.name] = function

        # Compile the body into a fresh instruction stream and local scope.
        saved_code, saved_locals = self.code, self.locals
        self.code = []
        self.locals = list(node.params)
        self.function_name = node.name

        self.compile_statement(node.body)
        self.emit("CONST", self.constant(None))
        self.emit("RETURN")

        function.code = self.code
        function.local_names = self.locals
        self.code, self.locals = saved_code, saved_locals
        self.function_name = "<main>"

    # --- statements --------------------------------------------------------

    def compile_statement(self, node) -> None:
        if isinstance(node, Let):
            self.compile_expression(node.value)
            self.store(node.name, declaring=True)
            return

        if isinstance(node, Assign):
            self.compile_expression(node.value)
            self.store(node.name, declaring=False)
            return

        if isinstance(node, Print):
            self.compile_expression(node.value)
            self.emit("PRINT")
            return

        if isinstance(node, ExprStmt):
            self.compile_expression(node.value)
            self.emit("POP")
            return

        if isinstance(node, Block):
            for statement in node.statements:
                self.compile_statement(statement)
            return

        if isinstance(node, If):
            self.compile_expression(node.condition)
            jump_else = self.emit("JUMP_IF_FALSE", None)
            self.compile_statement(node.then)
            if node.otherwise is not None:
                jump_end = self.emit("JUMP", None)
                self.patch(jump_else, self.here())
                self.compile_statement(node.otherwise)
                self.patch(jump_end, self.here())
            else:
                self.patch(jump_else, self.here())
            return

        if isinstance(node, While):
            top = self.here()
            self.compile_expression(node.condition)
            jump_out = self.emit("JUMP_IF_FALSE", None)
            self.compile_statement(node.body)
            self.emit("JUMP", top)
            self.patch(jump_out, self.here())
            return

        if isinstance(node, FnDef):
            self.compile_function(node)
            return

        if isinstance(node, Return):
            if node.value is None:
                self.emit("CONST", self.constant(None))
            else:
                self.compile_expression(node.value)
            self.emit("RETURN")
            return

        raise CompileError(f"cannot compile statement {type(node).__name__}")

    def store(self, name: str, declaring: bool) -> None:
        if self.locals is not None:
            if name in self.locals:
                self.emit("STORE_LOCAL", self.locals.index(name))
                return
            if declaring:
                self.locals.append(name)
                self.emit("STORE_LOCAL", len(self.locals) - 1)
                return
            if name in self.globals:
                self.emit("STORE_GLOBAL", name)
                return
            raise CompileError(f"assignment to undeclared variable {name!r} in {self.function_name}()")

        if declaring or name in self.globals:
            self.globals.add(name)
            self.emit("STORE_GLOBAL", name)
            return
        raise CompileError(f"assignment to undeclared variable {name!r}")

    # --- expressions -------------------------------------------------------

    def compile_expression(self, node) -> None:
        if isinstance(node, Num):
            self.emit("CONST", self.constant(node.value))
            return

        if isinstance(node, Str):
            self.emit("CONST", self.constant(node.value))
            return

        if isinstance(node, Bool):
            self.emit("CONST", self.constant(node.value))
            return

        if isinstance(node, Var):
            if self.locals is not None and node.name in self.locals:
                self.emit("LOAD_LOCAL", self.locals.index(node.name))
                return
            if node.name in self.globals:
                self.emit("LOAD_GLOBAL", node.name)
                return
            raise CompileError(f"undefined variable {node.name!r} in {self.function_name}()")

        if isinstance(node, BinOp):
            if node.op in ("and", "or"):
                # Short-circuit: keep the left value on the stack and only
                # evaluate the right side when it can change the answer.
                self.compile_expression(node.left)
                self.emit("DUP")
                jump = self.emit("JUMP_IF_FALSE" if node.op == "and" else "JUMP_IF_TRUE", None)
                self.emit("POP")
                self.compile_expression(node.right)
                self.patch(jump, self.here())
                return

            self.compile_expression(node.left)
            self.compile_expression(node.right)
            opcode = BINARY_OPS.get(node.op)
            if opcode is None:
                raise CompileError(f"unknown operator {node.op!r}")
            self.emit(opcode)
            return

        if isinstance(node, UnaryOp):
            self.compile_expression(node.operand)
            self.emit("NEG" if node.op == "-" else "NOT")
            return

        if isinstance(node, Call):
            if node.name not in self.functions:
                raise CompileError(f"call to undefined function {node.name!r}")
            for argument in node.args:
                self.compile_expression(argument)
            self.emit("CALL", (node.name, len(node.args)))
            return

        raise CompileError(f"cannot compile expression {type(node).__name__}")


def compile_program(program: AstProgram) -> Bytecode:
    return Compiler().compile(program)


def disassemble(bytecode: Bytecode) -> str:
    """Human-readable listing, the same shape as `javap` or CPython's dis."""
    lines = ["== <main> =="]
    for index, (opcode, argument) in enumerate(bytecode.code):
        if opcode == "CONST":
            shown = f"{argument:<4} ; {bytecode.constants[argument]!r}"
        elif argument is None:
            shown = ""
        else:
            shown = str(argument)
        lines.append(f"{index:4d}  {opcode:<16} {shown}")

    for function in bytecode.functions.values():
        params = ", ".join(function.params)
        lines.append(f"\n== {function.name}({params}) ==")
        for index, (opcode, argument) in enumerate(function.code):
            if opcode == "CONST":
                shown = f"{argument:<4} ; {bytecode.constants[argument]!r}"
            elif argument is None:
                shown = ""
            else:
                shown = str(argument)
            lines.append(f"{index:4d}  {opcode:<16} {shown}")
    return "\n".join(lines)
