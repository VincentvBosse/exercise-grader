import os
import math
import ast
from types import GenericAlias
from typing import Callable, Optional, Iterable, Iterator, Type, TypeAliasType, Any, get_type_hints, get_origin, TypeVar, get_args
import _hopper_harness as harness
from unittest.mock import patch
import copy
SUBMISSION = os.environ["SUBMISSION"]

pfad = os.path.join(os.environ["SUBMISSION"], "snake.py")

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

def check_no_sideeffects(f: Callable, *args) -> bool:
    args_copy = tuple(copy.deepcopy(a) for a in args)
    f(*args)
    return args == args_copy

# tests
def test_snake_no_top_level_stmts():
    assert check_no_top_level_stmts()

def test_ex1a_Vec2D():
    from snake import Vec2D
    v = Vec2D(12, 57)
    assert v.x == 12, "Vec2D x coordinate is wrong"
    assert v.y == 57, "Vec2D y coordinate is wrong"
    assert Vec2D.__annotations__ == {"x": int, "y": int}, "Vec2D has wrong type annotations"

def test_ex1a_add_vecs_annot():
    from snake import Vec2D, add_vecs
    func = add_vecs
    assert check_annot(func, [Vec2D, Vec2D], Vec2D), f"wrong annotation in {func.__name__}"

def test_ex1a_add_vecs():
    from snake import Vec2D, add_vecs
    func = add_vecs
    x1, x2 = Vec2D(43, 10), Vec2D(-4, 20)
    res = func(x1, x2)
    expected = Vec2D(39, 30)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    assert check_no_sideeffects(func, x1, x2), f"{func.__name__} had sideeffects on input objects!"