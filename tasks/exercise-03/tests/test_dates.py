import os
import math
import ast
from types import GenericAlias
from typing import Callable, Optional, Iterable, Iterator, Type, TypeAliasType, Any, get_type_hints, get_origin, TypeVar, get_args
SUBMISSION = os.environ["SUBMISSION"]

pfad = os.path.join(os.environ["SUBMISSION"], "dates.py")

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
def test_ex2_dates_no_top_level_stmts():
    assert check_no_top_level_stmts()

def test_ex2a_is_leap_year_annot():
    from dates import is_leap_year
    assert check_annot(is_leap_year, [int], bool), "wrong type annotation in is_leap_year"

def test_ex2a_is_leap_year():
    from dates import is_leap_year
    val = 2024
    res = is_leap_year(val)
    expected = True
    assert res == expected, f"wrong result for is_leap_year({val}). expected: {expected}, got: {res}"
    val = 2023
    res = is_leap_year(val)
    expected = False
    assert res == expected, f"wrong result for is_leap_year({val}). expected: {expected}, got: {res}"
    val = 1900
    res = is_leap_year(val)
    expected = False
    assert res == expected, f"wrong result for is_leap_year({val}). expected: {expected}, got: {res}"
    val = 2000
    res = is_leap_year(val)
    expected = True
    assert res == expected, f"wrong result for is_leap_year({val}). expected: {expected}, got: {res}"
    val = 2001
    res = is_leap_year(val)
    expected = False
    assert res == expected, f"wrong result for is_leap_year({val}). expected: {expected}, got: {res}"
    val = 1600
    res = is_leap_year(val)
    expected = True
    assert res == expected, f"wrong result for is_leap_year({val}). expected: {expected}, got: {res}"

def test_ex2b_days_in_month_annot():
    from dates import days_in_month
    assert check_annot(days_in_month, [int, int], int), "wrong type annotation in days_in_month"

def test_ex2b_days_in_month():
    from dates import days_in_month
    v1, v2 = 2, 2024
    res = days_in_month(v1, v2)
    expected = 29
    assert res == expected, f"wrong result for days_in_month({v1}, {v2}). expected: {expected}, got: {res}"
    v1, v2 = 2, 2023
    res = days_in_month(v1, v2)
    expected = 28
    assert res == expected, f"wrong result for days_in_month({v1}, {v2}). expected: {expected}, got: {res}"
    v1, v2 = 1, 2026
    res = days_in_month(v1, v2)
    expected = 31
    assert res == expected, f"wrong result for days_in_month({v1}, {v2}). expected: {expected}, got: {res}"
    v1, v2 = 4, 2026
    res = days_in_month(v1, v2)
    expected = 30
    assert res == expected, f"wrong result for days_in_month({v1}, {v2}). expected: {expected}, got: {res}"
    v1, v2 = 12, 2026
    res = days_in_month(v1, v2)
    expected = 31
    assert res == expected, f"wrong result for days_in_month({v1}, {v2}). expected: {expected}, got: {res}"