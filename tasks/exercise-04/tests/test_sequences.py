import os
import math
import ast
from types import GenericAlias
from typing import Callable, Optional, Iterable, Iterator, Type, TypeAliasType, Any, get_type_hints, get_origin, TypeVar, get_args
SUBMISSION = os.environ["SUBMISSION"]

pfad = os.path.join(os.environ["SUBMISSION"], "sequences.py")

# helper functions
def resolve_type_alias(t: Type) -> Type:
    while isinstance(t, TypeAliasType | GenericAlias) and hasattr(t, "__value__"):
        if isinstance(t, TypeAliasType):
            t = t.__value__
        elif isinstance(t, GenericAlias):
            t = t.__value__[*t.__args__]
    return t

def check_annot(function: Callable, expected: list[Type], ret=None):
    actual = function.__annotations__
    if "self" in actual:
        del actual["self"]
    return_type = actual["return"] if "return" in actual else None
    actual = list(actual.values())[:-1] if "return" in actual else list(actual.values())
    for a, e in zip(actual, expected):
        a = resolve_type_alias(a)
        e = resolve_type_alias(e)
        if a != e:
            return False
    return resolve_type_alias(ret) == resolve_type_alias(return_type)

def check_no_top_level_stmts() -> bool:
    with open(pfad, 'r') as f:
            tree = ast.parse(f.read())
    for node in tree.body:
        # allow imports
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        # allow definitions
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        # allow docstrings
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            continue
        # allow type aliases
        elif hasattr(ast, "TypeAlias") and isinstance(node, ast.TypeAlias):
            continue
        # allow __name__ check
        elif isinstance(node, ast.If):
            test = node.test
            if isinstance(test, ast.Compare):
                # Check left side is `__name__`
                left = test.left
                is_name = isinstance(left, ast.Name) and left.id == "__name__"
                
                if is_name and len(test.ops) == 1 and isinstance(test.ops[0], ast.Eq):
                    comp = test.comparators[0]
                    if isinstance(comp, ast.Constant) and comp.value == "__main__":
                        continue
        # everything else is forbidden
        else:
            return False
    return True

# tests
def test_ex1_sequences_no_top_level_stmts():
    assert check_no_top_level_stmts()

def test_ex1a_filter_range_annot():
    from sequences import filter_range
    func = filter_range
    assert check_annot(func, [list[int], int, int], list[int]), f"wrong annotation in {func.__name__}"

def test_ex1a_filter_range():
    from sequences import filter_range
    func = filter_range
    val, x1, x2 = [], 0, 5
    res = func(val, x1, x2)
    expected = []
    assert res == expected, f"wrong result for {func.__name__}({val}, {x1}, {x2}). expected: {expected}, got: {res}"
    val, x1, x2 = [-3, -1, 42, 2, 5, 2, 7], -1, 6
    res = func(val, x1, x2)
    expected = [-1, 2, 5, 2]
    assert res == expected, f"wrong result for {func.__name__}({val}, {x1}, {x2}). expected: {expected}, got: {res}"
    val, x1, x2 = [1, 2, 2, 3], 2, 2
    res = func(val, x1, x2)
    expected = [2, 2]
    assert res == expected, f"wrong result for {func.__name__}({val}, {x1}, {x2}). expected: {expected}, got: {res}"
    val, x1, x2 = [1, 2, 3], 4, 6
    res = func(val, x1, x2)
    expected = []
    assert res == expected, f"wrong result for {func.__name__}({val}, {x1}, {x2}). expected: {expected}, got: {res}"
    val, x1, x2 = [6, 1, 2, 3, -5, 4, 4, 6], 4, 6
    res = func(val, x1, x2)
    expected = [6, 4, 4, 6]
    assert res == expected, f"wrong result for {func.__name__}({val}, {x1}, {x2}). expected: {expected}, got: {res}"

def test_ex1b_dot_product_annot():
    from sequences import dot_product
    func = dot_product
    assert check_annot(func, [tuple[int, ...], tuple[int, ...]], int), f"wrong annotation in {func.__name__}"

def test_ex1b_dot_product():
    from sequences import dot_product
    func = dot_product
    x1, x2 = (1, 2, 3), (4, 5, 6)
    res = func(x1, x2)
    expected = 32
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = (1, 2, 3), (4, 5, 6)
    res = func(x2, x1)
    expected = 32
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = (1, 2), (3, 4)
    res = func(x1, x2)
    expected = 11
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = (-2, 0, 3), (4, 5, -1)
    res = func(x1, x2)
    expected = -11
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = (), ()
    res = func(x1, x2)
    expected = 0
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = (1, 0), (0, 1)
    res = func(x1, x2)
    expected = 0
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"