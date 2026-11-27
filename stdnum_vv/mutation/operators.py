"""Mutation operators on Python ASTs (first-order mutants).

Pure functions: they take source code and return mutated source code, so
they can be unit-tested without running any test suite.

Operators
  AOR  arithmetic operator replacement   (+ <-> -, * -> +, % -> //, ** -> *)
  ROR  relational operator replacement   (== <-> !=, < <-> <=, > <-> >=, in <-> not in)
  LCR  logical connector replacement     (and <-> or)
  UOD  unary operator deletion           (not x -> x)
  CRP  constant replacement              (int k -> k+1 and k-1, str -> '')
  SDL  statement deletion                (raise ... -> pass)

Docstrings and bare string statements are never mutated, and functions named
in ``skip_functions`` (e.g. code that needs network access) are left alone.

How a mutant is identified: the mutator walks the tree in a fixed post-order
and numbers every mutation opportunity. Enumerating and applying use the same
walk, so mutant number *k* always refers to the same node.
"""

from __future__ import annotations

import ast
import copy
from dataclasses import dataclass
from enum import StrEnum


class Operator(StrEnum):
    AOR = 'AOR'
    ROR = 'ROR'
    LCR = 'LCR'
    UOD = 'UOD'
    CRP = 'CRP'
    SDL = 'SDL'


BINOP_SWAP: dict[type[ast.operator], type[ast.operator]] = {
    ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Add,
    ast.Mod: ast.FloorDiv, ast.Pow: ast.Mult,
}
CMP_SWAP: dict[type[ast.cmpop], type[ast.cmpop]] = {
    ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.LtE, ast.LtE: ast.Lt,
    ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.In: ast.NotIn, ast.NotIn: ast.In,
}


@dataclass(frozen=True)
class Mutant:
    module: str
    index: int
    line: int
    operator: Operator
    description: str


@dataclass(frozen=True)
class _Option:
    operator: Operator
    description: str
    replacement: object = None


def docstring_nodes(tree: ast.AST) -> set[int]:
    """ids of string constants that are docstrings or bare string statements."""
    return {id(node.value) for node in ast.walk(tree)
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)}


def options(node: ast.AST) -> list[_Option]:
    """All mutation options for one node (usually 0, 1 or 2)."""
    if isinstance(node, ast.BinOp) and type(node.op) in BINOP_SWAP:
        new = BINOP_SWAP[type(node.op)]
        return [_Option(Operator.AOR, f'{type(node.op).__name__} -> {new.__name__}', new)]
    if (isinstance(node, ast.Compare) and len(node.ops) == 1
            and type(node.ops[0]) in CMP_SWAP):
        new_cmp = CMP_SWAP[type(node.ops[0])]
        return [_Option(Operator.ROR, f'{type(node.ops[0]).__name__} -> {new_cmp.__name__}',
                        new_cmp)]
    if isinstance(node, ast.BoolOp):
        new_bool = ast.Or if isinstance(node.op, ast.And) else ast.And
        return [_Option(Operator.LCR, f'{type(node.op).__name__} -> {new_bool.__name__}',
                        new_bool)]
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return [_Option(Operator.UOD, 'not x -> x')]
    if isinstance(node, ast.Constant) and type(node.value) is int:
        k = node.value
        return [_Option(Operator.CRP, f'{k} -> {k + 1}', k + 1),
                _Option(Operator.CRP, f'{k} -> {k - 1}', k - 1)]
    if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value:
        return [_Option(Operator.CRP, f"{node.value!r} -> ''", '')]
    if isinstance(node, ast.Raise):
        return [_Option(Operator.SDL, 'raise -> pass')]
    return []


def _apply(node: ast.AST, option: _Option) -> ast.AST:
    match option.operator:
        case Operator.AOR | Operator.LCR:
            node.op = option.replacement()  # type: ignore[attr-defined,operator]
        case Operator.ROR:
            node.ops = [option.replacement()]  # type: ignore[attr-defined,operator]
        case Operator.UOD:
            return node.operand  # type: ignore[attr-defined,no-any-return]
        case Operator.CRP:
            node.value = option.replacement  # type: ignore[attr-defined]
        case Operator.SDL:
            return ast.copy_location(ast.Pass(), node)
    return node


class _Mutator(ast.NodeTransformer):
    """Numbers every mutation option; applies option ``target`` (or none)."""

    def __init__(self, skip_ids: set[int], skip_functions: frozenset[str],
                 target: int = -1) -> None:
        self.skip_ids = skip_ids
        self.skip_functions = skip_functions
        self.target = target
        self.found: list[tuple[int, Operator, str]] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:  # noqa: N802
        if node.name in self.skip_functions:
            return node
        return self.generic_visit(node)

    def generic_visit(self, node: ast.AST) -> ast.AST:
        node = super().generic_visit(node)
        if id(node) in self.skip_ids:
            return node
        for option in options(node):
            index = len(self.found)
            self.found.append((getattr(node, 'lineno', 0), option.operator, option.description))
            if index == self.target:
                return _apply(node, option)
        return node


def enumerate_mutants(source: str, module: str = '<module>',
                      skip_functions: frozenset[str] = frozenset()) -> list[Mutant]:
    tree = ast.parse(source)
    mutator = _Mutator(docstring_nodes(tree), skip_functions)
    mutator.visit(tree)
    return [Mutant(module, i, line, op, desc)
            for i, (line, op, desc) in enumerate(mutator.found)]


def render(source: str, mutant: Mutant | None = None,
           skip_functions: frozenset[str] = frozenset()) -> str:
    """Source of the mutant (or of the unmutated module, normalised by ast)."""
    tree = ast.parse(source)
    if mutant is not None:
        # skip ids must be computed on the SAME tree object that is visited
        tree = _Mutator(docstring_nodes(tree), skip_functions, mutant.index).visit(tree)
    return ast.unparse(ast.fix_missing_locations(copy.deepcopy(tree)))
