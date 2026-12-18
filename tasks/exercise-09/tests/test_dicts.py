import os
import math
import ast
import pytest
from types import GenericAlias, UnionType
from typing import Callable, Optional, Iterable, Iterator, Type, TypeAliasType, Any, get_type_hints, get_origin, TypeVar, get_args, Union
import dataclasses
import _hopper_harness as harness
from unittest.mock import patch
import copy
import inspect
SUBMISSION = os.environ["SUBMISSION"]

pfad = os.path.join(os.environ["SUBMISSION"], "dicts.py")

# helper functions
def check_annot(function: Callable, expected: list[Type], ret=None):
    annots = function.__annotations__
    return_type = annots.get("return", None)
    param_annots = [v for k, v in annots.items() if k not in ("self", "return")]
    if len(param_annots) != len(expected):
        return False
    for a, e in zip(param_annots, expected):
        if not types_are_equivalent(a, e):
            return False

    return types_are_equivalent(ret, return_type)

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
def test_ex3_dicts_no_top_level_stmts():
    assert check_no_top_level_stmts(), "dicts.py contains disallowed top-level statements"

def test_ex3a_by_age():
    from dicts import by_age
    persons = {"Alex": (20, 170), "Kim": (20, 183), "Robin": (17, 180), "Mika": (18, 175), "Peter": (24, 180), "Leo": (26, 191), "Nicole": (24, 170)}
    assert by_age(persons) == {20: {'Kim', 'Alex'}, 17: {'Robin'}, 18: {'Mika'}, 24: {"Peter", "Nicole"}, 26: {"Leo"}}, "by_age() failed on full dataset"
    assert by_age({"Alex": (20, 170), "Kim": (20, 183)}) == {20: {'Kim', 'Alex'}}, "by_age() failed grouping same age"
    assert by_age({}) == {}, "by_age() failed on empty dict"
    assert by_age({"Robin": (17, 180), "Mika": (18, 175)}) == {17: {'Robin'}, 18: {'Mika'}}, "by_age() failed on distinct ages"

def test_ex3a_by_age_annot():
    from dicts import by_age
    assert check_annot(by_age, [dict[str, tuple[int, int]]], dict[int, set[str]]), "by_age type annotations mismatch"

def test_ex3b_same_height():
    from dicts import same_height
    persons = {"Alex": (20, 170), "Kim": (20, 183), "Robin": (17, 180), "Mika": (18, 175), "Peter": (24, 180), "Leo": (26, 191), "Nicole": (24, 170)}
    assert same_height(persons), "same_height() expected True on full dataset"
    persons = {"Alex": (20, 170), "Kim": (20, 183), "Robin": (17, 180), "Mika": (18, 175), "Peter": (24, 181), "Leo": (26, 191), "Nicole": (24, 169)}
    assert not same_height(persons), "same_height() expected False on dataset with distinct heights"
    assert same_height({"Robin": (17, 175), "Mika": (18, 175)}), "same_height() expected True for matching heights"
    assert not same_height({}), "same_height() expected False on empty dict"

def test_ex3b_same_height_annot():
    from dicts import same_height
    assert check_annot(same_height, [dict[str, tuple[int, int]]], bool), "same_height type annotations mismatch"
