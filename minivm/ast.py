"""AST node types, one dataclass per construct."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Num:
    value: float


@dataclass(frozen=True)
class Str:
    value: str


@dataclass(frozen=True)
class Bool:
    value: bool


@dataclass(frozen=True)
class Var:
    name: str


@dataclass(frozen=True)
class Let:
    name: str
    value: object


@dataclass(frozen=True)
class Assign:
    name: str
    value: object


@dataclass(frozen=True)
class BinOp:
    op: str
    left: object
    right: object


@dataclass(frozen=True)
class UnaryOp:
    op: str
    operand: object


@dataclass(frozen=True)
class Print:
    value: object


@dataclass(frozen=True)
class ExprStmt:
    value: object


@dataclass(frozen=True)
class If:
    condition: object
    then: object
    otherwise: object | None


@dataclass(frozen=True)
class While:
    condition: object
    body: object


@dataclass(frozen=True)
class Block:
    statements: tuple


@dataclass(frozen=True)
class FnDef:
    name: str
    params: tuple
    body: object


@dataclass(frozen=True)
class Return:
    value: object | None


@dataclass(frozen=True)
class Call:
    name: str
    args: tuple


@dataclass(frozen=True)
class Program:
    statements: tuple
