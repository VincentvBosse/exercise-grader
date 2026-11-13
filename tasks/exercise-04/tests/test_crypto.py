import os
import math
import ast
from types import GenericAlias
from typing import Callable, Optional, Iterable, Iterator, Type, TypeAliasType, Any, get_type_hints, get_origin, TypeVar, get_args
SUBMISSION = os.environ["SUBMISSION"]

pfad = os.path.join(os.environ["SUBMISSION"], "crypto.py")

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
def test_ex3_crypto_no_top_level_stmts():
    assert check_no_top_level_stmts()

def test_ex3a_encode_char_annot():
    from crypto import encode_char
    func = encode_char
    assert check_annot(func, [str, str], str), f"wrong annotation in {func.__name__}"

def test_ex3a_encode_char():
    from crypto import encode_char
    func = encode_char
    x1, x2 = "A", "A"
    res = func(x1, x2)
    expected = 'A'
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = "A", "L"
    res = func(x1, x2)
    expected = 'L'
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = "T", "M"
    res = func(x1, x2)
    expected = 'F'
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = "Z", "B"
    res = func(x1, x2)
    expected = 'A'
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = "Z", "Z"
    res = func(x1, x2)
    expected = 'Y'
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = "V", "B"
    res = func(x1, x2)
    expected = 'W'
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"

def test_ex3b_encode_message_annot():
    from crypto import encode_message
    func = encode_message
    assert check_annot(func, [str, str], str), f"wrong annotation in {func.__name__}"

def test_ex3b_encode_message():
    from crypto import encode_message
    func = encode_message
    x1, x2 = "", "LEMON"
    res = func(x1, x2)
    expected = ""
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = "ATTACKATDAWN", "LEMON"
    res = func(x1, x2)
    expected = "LXFOPVEFRNHR"
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = "HELLOWORLD", "ABC"
    res = func(x1, x2)
    expected = "HFNLPYOSND"
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = "PROGRAMMINGIS", "FUN"
    res = func(x1, x2)
    expected = "ULBLLNRGVSAVX"
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = "SHORT", "THISISAVERYLONGKEY"
    res = func(x1, x2)
    expected = "LOWJB"
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"