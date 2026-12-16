"""The virtual machine: a stack, a call stack, and a loop over instructions.

The machine has one operand stack and a stack of frames. Each frame holds its
own instruction pointer and its own locals, which is exactly what makes
recursion work: a recursive call pushes a new frame with fresh locals, and
returning pops it and hands the result back to the caller's stack.

Instruction set (all arguments are optional):

    CONST k          push constants[k]
    LOAD_GLOBAL n    push globals[n]
    STORE_GLOBAL n   pop into globals[n]
    LOAD_LOCAL i     push frame.locals[i]
    STORE_LOCAL i    pop into frame.locals[i]
    POP              discard the top of the stack
    DUP              duplicate the top of the stack
    ADD SUB MUL DIV MOD NEG NOT
    EQ NE LT LE GT GE
    JUMP t           jump to instruction t
    JUMP_IF_FALSE t  pop; jump when the value is false
    JUMP_IF_TRUE t   pop; jump when the value is true
    CALL (name, n)   call name with n arguments popped from the stack
    RETURN           pop a value, leave the frame, push the value for the caller
    PRINT            pop a value and print it
    HALT             stop
"""
from dataclasses import dataclass

from .compiler import Bytecode


class VMError(Exception):
    pass


@dataclass
class Frame:
    name: str
    code: list[tuple[str, object]]
    ip: int = 0
    locals: list | None = None

    def __post_init__(self):
        if self.locals is None:
            self.locals = []


MAX_FRAMES = 1000
MAX_STEPS = 5_000_000


def format_value(value) -> str:
    if value is None:
        return "null"  # a function with no return statement yields null
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def run(bytecode: Bytecode, trace: bool = False) -> list[str]:
    """Execute a compiled program and return everything it printed."""
    stack: list = []
    globals_: dict = {}
    frames = [Frame("<main>", bytecode.code)]
    output: list[str] = []
    steps = 0

    def pop() -> object:
        if not stack:
            raise VMError("stack underflow")
        return stack.pop()

    def number(value, opcode: str):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise VMError(f"{opcode} needs numbers, got {format_value(value)!r}")
        return value

    while frames:
        frame = frames[-1]
        if frame.ip >= len(frame.code):
            raise VMError(f"ran off the end of {frame.name}()")
        opcode, argument = frame.code[frame.ip]
        frame.ip += 1
        steps += 1
        if steps > MAX_STEPS:
            raise VMError("step limit exceeded (infinite loop?)")
        if trace:
            output.append(f"  {frame.name}:{frame.ip - 1:3d} {opcode} {argument if argument is not None else ''}")

        if opcode == "CONST":
            stack.append(bytecode.constants[argument])
        elif opcode == "LOAD_GLOBAL":
            if argument not in globals_:
                raise VMError(f"global {argument!r} is not set")
            stack.append(globals_[argument])
        elif opcode == "STORE_GLOBAL":
            globals_[argument] = pop()
        elif opcode == "LOAD_LOCAL":
            if argument >= len(frame.locals):
                raise VMError(f"local slot {argument} is empty in {frame.name}()")
            stack.append(frame.locals[argument])
        elif opcode == "STORE_LOCAL":
            value = pop()
            while len(frame.locals) <= argument:
                frame.locals.append(None)
            frame.locals[argument] = value
        elif opcode == "POP":
            pop()
        elif opcode == "DUP":
            if not stack:
                raise VMError("stack underflow")
            stack.append(stack[-1])
        elif opcode in ("ADD", "SUB", "MUL", "DIV", "MOD"):
            right = number(pop(), opcode)
            left = number(pop(), opcode)
            if opcode == "ADD":
                stack.append(left + right)
            elif opcode == "SUB":
                stack.append(left - right)
            elif opcode == "MUL":
                stack.append(left * right)
            elif opcode == "DIV":
                if right == 0:
                    raise VMError("division by zero")
                stack.append(left / right)
            else:
                if right == 0:
                    raise VMError("modulo by zero")
                stack.append(left % right)
        elif opcode == "NEG":
            stack.append(-number(pop(), "NEG"))
        elif opcode == "NOT":
            stack.append(not truthy(pop()))
        elif opcode in ("EQ", "NE", "LT", "LE", "GT", "GE"):
            right = pop()
            left = pop()
            stack.append(_compare(opcode, left, right))
        elif opcode == "JUMP":
            frame.ip = argument
        elif opcode == "JUMP_IF_FALSE":
            if not truthy(pop()):
                frame.ip = argument
        elif opcode == "JUMP_IF_TRUE":
            if truthy(pop()):
                frame.ip = argument
        elif opcode == "CALL":
            name, arg_count = argument
            function = bytecode.functions.get(name)
            if function is None:
                raise VMError(f"call to undefined function {name!r}")
            if arg_count != len(function.params):
                raise VMError(f"{name}() takes {len(function.params)} argument(s), got {arg_count}")
            args = [pop() for _ in range(arg_count)]
            args.reverse()
            if len(frames) >= MAX_FRAMES:
                raise VMError("call stack overflow (recursion too deep?)")
            frames.append(Frame(name, function.code, locals=list(args)))
        elif opcode == "RETURN":
            value = pop()
            frames.pop()
            if frames:
                stack.append(value)
            else:
                stack.append(value)
        elif opcode == "PRINT":
            output.append(format_value(pop()))
        elif opcode == "HALT":
            frames.clear()
        else:
            raise VMError(f"unknown instruction {opcode!r}")

    return output


def truthy(value) -> bool:
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return len(value) > 0
    return True


def _compare(opcode: str, left, right) -> bool:
    numeric = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (left, right))
    if opcode == "EQ":
        return left == right if numeric else left == right
    if opcode == "NE":
        return left != right
    if not numeric:
        if not (isinstance(left, str) and isinstance(right, str)):
            raise VMError(f"cannot compare {format_value(left)!r} with {format_value(right)!r}")
    if opcode == "LT":
        return left < right
    if opcode == "LE":
        return left <= right
    if opcode == "GT":
        return left > right
    return left >= right
