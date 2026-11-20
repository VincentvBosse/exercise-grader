import os
import math
import ast
from types import GenericAlias
from typing import Callable, Optional, Iterable, Iterator, Type, TypeAliasType, Any, get_type_hints, get_origin, TypeVar, get_args
SUBMISSION = os.environ["SUBMISSION"]

pfad = os.path.join(os.environ["SUBMISSION"], "overcooked.py")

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
def test_ex1_overcooked_no_top_level_stmts():
    assert check_no_top_level_stmts()

def test_ex1_mixable_annot():
    from overcooked import mixable
    func = mixable
    assert check_annot(func, [list[tuple[str, list[str]]], list[str]], list[str]), f"wrong annotation in {func.__name__}"

def test_ex1_mixable_sheet_example():
    from overcooked import mixable
    func = mixable
    recipes = [
                ("Daiquiri", ["Rum", "Limette", "Zucker"]),
                ("Mojito", ["Rum", "Limette", "Zucker", "Minze", "Soda"]),
                ("Whiskey Sour", ["Whiskey", "Zitrone", "Zucker"]),
                ("Tequila Sour", ["Tequila", "Zitrone", "Zucker"]),
                ("Moscow Mule", ["Vodka", "Limette", "Ginger ale"]),
                ("Munich Mule", ["Gin", "Limette", "Ginger ale"]),
                ("Cuba Libre", ["Rum", "Coke"])
            ]
    x1, x2 = recipes, []
    res = func(x1, x2)
    expected = []
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = [], ["Orangensaft"]
    res = func(x1, x2)
    expected = []
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = recipes, ["Rum", "Whiskey", "Limette", "Zucker", "Coke", "Zitrone"]
    res = func(x1, x2)
    expected = ['Daiquiri', 'Whiskey Sour', 'Cuba Libre']
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = recipes, ["Rum", "Vodka", "Limette", "Zucker", "Ginger ale"]
    res = func(x1, x2)
    expected = ['Daiquiri', 'Moscow Mule']
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"

def test_ex1_mixable():
    from overcooked import mixable
    func = mixable
    recipes = [
                ("foo", ["a"]),
                ("bar", ["a", "b", "c", "d", "e", "f"]),
                ("ham", ["c", "f"]),
                ("spam", ["d", "g", "h"])
            ]
    x1, x2 = recipes, []
    res = func(x1, x2)
    expected = []
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = recipes, ["g", "f", "d"]
    res = func(x1, x2)
    expected = []
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = recipes, ["a"]
    res = func(x1, x2)
    expected = ["foo"]
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = recipes, ["a", "b", "c", "d", "e", "f"]
    res = func(x1, x2)
    expected = ["foo", "bar", "ham"]
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = recipes, ["b", "a", "f", "c", "e", "d"]
    res = func(x1, x2)
    expected = ["foo", "bar", "ham"]
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = recipes, ["g", "a", "d", "h"]
    res = func(x1, x2)
    expected = ["foo", "spam"]
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
