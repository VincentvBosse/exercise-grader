import os
import math
import ast
from types import GenericAlias, UnionType
from typing import Callable, Optional, Iterable, Iterator, Type, TypeAliasType, Any, get_type_hints, get_origin, TypeVar, get_args, Union
import _hopper_harness as harness
from unittest.mock import patch
import copy
import inspect
SUBMISSION = os.environ["SUBMISSION"]

pfad = os.path.join(os.environ["SUBMISSION"], "trees.py")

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

def _unwrap_alias(tp):
    while isinstance(tp, TypeAliasType):
        tp = tp.__value__
    return tp

def _normalize_origin(origin):
    if origin is UnionType or origin is Union:
        return Union
    return origin

def types_are_equivalent(actual, expected) -> bool:
    actual = _unwrap_alias(actual)
    expected = _unwrap_alias(expected)

    if isinstance(actual, TypeVar) and isinstance(expected, TypeVar):
        return True

    actual_origin = _normalize_origin(get_origin(actual))
    expected_origin = _normalize_origin(get_origin(expected))

    if actual_origin is None and expected_origin is None:
        return actual == expected

    if actual_origin != expected_origin:
        return False

    actual_args = get_args(actual)
    expected_args = get_args(expected)

    if len(actual_args) != len(expected_args):
        return False

    if actual_origin is Union:
        # Match each expected union member to a distinct actual member
        remaining = list(actual_args)
        for exp_arg in expected_args:
            match_idx = next(
                (i for i, act_arg in enumerate(remaining) if types_are_equivalent(act_arg, exp_arg)),
                None,
            )
            if match_idx is None:
                return False
            remaining.pop(match_idx)
        return True

    return all(types_are_equivalent(a, e) for a, e in zip(actual_args, expected_args))

def check_function_used(f: Callable, name: str) -> bool:
    source = inspect.getsource(f)
    if source.startswith(4 * " "):
        source = "\n".join(l[4:] for l in source.split("\n"))
    return name in [c.func.id for c in ast.walk(ast.parse(source)) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)]

def check_pattern_matching_used(f: Callable) -> bool:
    source = inspect.getsource(f)
    tree = ast.parse(source)
    return any(isinstance(node, ast.Match) for node in ast.walk(tree))

# tests
def test_ex1_trees_no_top_level_stmts():
    assert check_no_top_level_stmts()

def test_ex1a_replace_at_annot():
    from trees import BTree, replace_at
    func = replace_at
    assert len(func.__type_params__) == 1, f"{func.__name__} has the wrong amount of type parameters in annotation"
    T = func.__type_params__[0]
    assert check_annot(func, [BTree[T], BTree[T], T], BTree[T]), f"wrong annotation in {func.__name__}"

def test_ex1a_replace_at():
    from trees import Node, replace_at
    func = replace_at
    x1 = Node(1, Node(2, Node(3)), Node(2))
    x2 = Node(9)
    x3 = 2
    expected = Node(1, Node(9), Node(9))
    res = func(x1, x2, x3)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}, {x3}). expected: {expected}, got: {res}"
    x1 = Node(1, Node(2, Node(3)), Node(2))
    x2 = Node(9)
    x3 = 2
    assert check_no_sideeffects(func, x1, x2, x3), f"{func.__name__} had sideeffects on argument objects!"
    x1 = None
    x2 = Node(9)
    x3 = 2
    expected = None
    res = func(x1, x2, x3)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}, {x3}). expected: {expected}, got: {res}"
    x1 = Node(1, Node(2, Node(3)), Node(2))
    x2 = Node(9)
    x3 = 1
    expected = Node(9)
    res = func(x1, x2, x3)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}, {x3}). expected: {expected}, got: {res}"
    x1 = Node(1, Node(2, Node(3)), Node(2))
    x2 = None
    x3 = 2
    expected = Node(1)
    res = func(x1, x2, x3)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}, {x3}). expected: {expected}, got: {res}"
    x1 = Node(1, Node(2, Node(3)), Node(2))
    x2 = None
    x3 = 1
    expected = None
    res = func(x1, x2, x3)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}, {x3}). expected: {expected}, got: {res}"
    x1 = Node(1, Node(2, Node(3)), Node(2))
    x2 = None
    x3 = 3
    expected = Node(1, Node(2), Node(2))
    res = func(x1, x2, x3)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}, {x3}). expected: {expected}, got: {res}"

def test_ex1a_replace_at_recursion_used():
    from trees import replace_at
    func = replace_at
    to_use = "replace_at"
    assert check_function_used(func, to_use), f"{func.__name__} does not use function {to_use}"

def test_ex1a_replace_at_patternmatching_used():
    from trees import replace_at
    func = replace_at
    assert check_pattern_matching_used(func), f"{func.__name__} does not use pattern matching"

def test_ex1b_is_mirror_annot():
    from trees import BTree, is_mirror
    func = is_mirror
    assert len(func.__type_params__) == 1, f"{func.__name__} has the wrong amount of type parameters in annotation"
    T = func.__type_params__[0]
    assert check_annot(func, [BTree[T], BTree[T]], bool), f"wrong annotation in {func.__name__}"

def test_ex1b_is_mirror_recursion_used():
    from trees import is_mirror
    func = is_mirror
    to_use = "is_mirror"
    assert check_function_used(func, to_use), f"{func.__name__} does not use function {to_use}"

def test_ex1b_is_mirror_patternmatching_used():
    from trees import is_mirror
    func = is_mirror
    assert check_pattern_matching_used(func), f"{func.__name__} does not use pattern matching"

def test_ex1b_is_mirror():
    from trees import Node, is_mirror
    func = is_mirror
    x1 = Node(1, Node(2), Node(3, Node(4, Node(5)), Node(6)))
    x2 = Node(1, Node(3, Node(6), Node(4, None, Node(5))), Node(2))
    expected = True
    res = func(x1, x2)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1 = Node(1, Node(2), Node(3, Node(4, Node(5)), Node(6)))
    x2 = Node(1, Node(2), Node(3, Node(4, Node(5)), Node(6)))
    expected = False
    res = func(x1, x2)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1 = Node(1)
    x2 = Node(1)
    expected = True
    res = func(x1, x2)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1 = Node("its")
    x2 = Node("different")
    expected = False
    res = func(x1, x2)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"