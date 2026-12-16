# mini-vm

A compiler and a virtual machine for a small language, written in Python with no
dependencies: lexer, parser, bytecode compiler, disassembler and a stack machine
that runs the result. About 1,100 lines and 53 tests.

```
$ python3 -m minivm examples/fizzbuzz.mvm | head -5
1
2
Fizz
4
Buzz

$ python3 -m minivm --disassemble examples/fib.mvm | head -8
== <main> ==
   0  CONST            3    ; 0
   1  STORE_GLOBAL     i
   2  LOAD_GLOBAL      i
   3  CONST            4    ; 12
   4  LE
   5  JUMP_IF_FALSE    14
   6  LOAD_GLOBAL      i
   7  CALL             ('fib', 1)
```

## What it does

The language is small but not a toy - it has the things that make a compiler
interesting to build:

```c
let total = 0;
let i = 1;
while (i <= 5) {
    total = total + i;
    i = i + 1;
}
print(total);                       // 15

fn fact(n) {
    if (n <= 1) { return 1; }
    return n * fact(n - 1);         // recursion, through real call frames
}
print(fact(6));                     // 720
```

- Statements: `let`, assignment, `print`, `if`/`else`, `while`, blocks,
  `fn` definitions with parameters, `return`.
- Expressions: numbers, strings, `true`/`false`, arithmetic with `+ - * / %`,
  comparisons `== != < <= > >=`, `and`/`or`/`not`, unary minus, calls, groups.
- Two variable kinds: globals at the top level, locals (parameters and `let`
  inside a function) in slots.
- Three ways to run it: execute, `--disassemble` to see the bytecode, `--trace`
  to watch every instruction as it executes.

## How it works

```
source ──lexer──▶ tokens ──parser──▶ AST ──compiler──▶ bytecode ──VM──▶ output
```

**A stack machine, not a register machine.** Instructions push and pop values
rather than naming registers. Compiling `a + b * c` becomes "load a, load b,
load c, MUL, ADD" with no register allocation at all - which is exactly why the
compiler is readable and why real interpreters (CPython, the JVM, WebAssembly)
start here.

**Compile-time name resolution.** Every variable becomes either
`LOAD_GLOBAL name` or `LOAD_LOCAL slot`. A name that was never declared fails at
compile time with a clear message instead of blowing up mid-run.

**Short-circuit `and`/`or` compile to jumps.** `x != 0 and 10 / x > 1` never
divides by zero because the right side is skipped when the left is false:

```
LOAD_GLOBAL x    CONST 0     NE
DUP
JUMP_IF_FALSE end      ; false: leave the false on the stack and skip
POP
LOAD_GLOBAL x    CONST 10    DIV   ; only runs when x != 0
...
end:
```

**Call frames are what make recursion work.** A call pushes a frame holding its
own instruction pointer and its own locals array; `return` pops the frame and
pushes the result onto the caller's operand stack. `fact(6)` is six frames deep
at its deepest point, each with its own `n`.

**Jumps are patched, not guessed.** The compiler emits a jump with no target,
compiles the block, and then fills in the target once it knows where the block
ended. That is why `if`/`else` needs two jumps (one to skip the else, one to
jump over it) and `while` needs one back-edge.

## Key files

| File | What is inside |
| --- | --- |
| `minivm/lexer.py` | Tokens: keywords, identifiers, numbers, strings with escapes, `//` comments, longest-match operators. |
| `minivm/ast.py` | One dataclass per construct. |
| `minivm/parser.py` | Recursive descent, one function per precedence level. |
| `minivm/compiler.py` | AST to bytecode, constant pooling, jump patching, short-circuit lowering, the disassembler. |
| `minivm/vm.py` | The machine: operand stack, call frames, the instruction loop, runtime errors. |
| `minivm/cli.py` | Run / `--disassemble` / `--trace`, with distinct exit codes for compile and runtime errors. |
| `examples/fizzbuzz.mvm` | Modulo and nested `if`/`else`. |
| `examples/fib.mvm` | Recursion. |
| `examples/primes.mvm` | Loops, early `return`, booleans. |
| `tests/` | 53 tests across lexer, parser, compiler, VM and CLI. |

## How to run

Needs Python 3.10+. Nothing to install.

```bash
python3 -m minivm examples/fizzbuzz.mvm
python3 -m minivm examples/primes.mvm
python3 -m minivm --disassemble examples/fib.mvm
python3 -m minivm --trace examples/fib.mvm | head -20
echo 'print(6 * 7);' | python3 -m minivm -

python3 -m unittest discover -s tests -t .
```

Exit codes: `0` success, `1` runtime error (division by zero, step limit, stack
overflow), `2` compile error (bad syntax, undefined variable).

## What I learned

- **A stack machine makes code generation almost mechanical.** No register
  allocation means each expression compiles to its children followed by one
  opcode. The interesting work moves to scoping, jumps and calls - which is
  where the bugs actually were.
- **Recursion needs the function visible before its body compiles.** My first
  compiler registered a function only after compiling it, so `fact` could not
  call itself: "undefined function 'fact'". Registering a placeholder first
  fixed it, and the test for it is two lines.
- **Short-circuit evaluation is a code-generation decision, not a runtime one.**
  Emitting `AND`/`OR` opcodes would have been easier and wrong: `10 / x` would
  run even when `x` is zero. Jumps plus `DUP`/`POP` give the right semantics for
  about six lines of compiler code.
- **Two jumps for `if`/`else`, one back-edge for `while`.** Drawing the control
  flow on paper before writing the emitter saved more time than it cost.
- **Exit codes and error messages are part of the language.** "undefined
  variable 'nope' in <main>()" beats a Python traceback from inside the VM.

## Limits and next steps

- No arrays, maps, or string concatenation; no `for` loops; no closures (a
  function cannot capture a surrounding local).
- Numbers are Python ints/floats, so there is no fixed-width integer overflow to
  think about - a real VM would define its numeric tower.
- No garbage collector, because values live on the stack and in frames; a heap
  would make one necessary.
- The compiler does no optimisation beyond constant pooling. No constant
  folding, no dead-code elimination, no jump threading.
- Next steps: constant folding (it is a small peephole pass over the bytecode),
  a `for` loop, arrays with bounds checks, and a bytecode serialisation format
  so a program can be compiled once and shipped.

## AI assistance

Built with an AI pair programmer (Instinct) writing code, tests and this README
alongside me. The design decisions, the debugging (the recursion-registration
bug above) and running the suite were done in the same session. Treat it as
AI-assisted work, not purely hand-written code.
