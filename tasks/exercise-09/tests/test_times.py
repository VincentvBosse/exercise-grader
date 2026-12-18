import os
import math
import ast
from types import GenericAlias, UnionType
from typing import Callable, Optional, Iterable, Iterator, Type, TypeAliasType, Any, get_type_hints, get_origin, TypeVar, get_args, Union
import dataclasses
import _hopper_harness as harness
from unittest.mock import patch
import copy
import inspect
SUBMISSION = os.environ["SUBMISSION"]

pfad = os.path.join(os.environ["SUBMISSION"], "times.py")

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
def test_ex1_times_no_top_level_stmts():
    assert check_no_top_level_stmts(), "times.py contains disallowed top-level statements"

def test_ex1a_Time():
    from times import Time
    t1 = Time(12, 23)
    t2 = Time(64, 181)
    assert t1.get_hours() == 12, "Time(12, 23) get_hours() failed"
    assert t1.get_minutes() == 23, "Time(12, 23) get_minutes() failed"
    assert t2.get_hours() == 19, "Time(64, 181) get_hours() wrap-around failed"
    assert t2.get_minutes() == 1, "Time(64, 181) get_minutes() wrap-around failed"
    t2.set_hours(23)
    assert t2.get_hours() == 23, "set_hours(23) get_hours() failed"
    assert t2.get_minutes() == 1, "set_hours(23) altered minutes"
    t2.set_minutes(185)
    assert t2.get_hours() == 2, "set_minutes(185) hour wrap-around failed"
    assert t2.get_minutes() == 5, "set_minutes(185) minute wrap-around failed"

def test_ex1a_Time_field_annot():
    from times import Time
    assert all(item in Time.__annotations__ for item in {'hours': dataclasses.InitVar[int], 'minutes': dataclasses.InitVar[int], "_Time__time" : int}), "Time dataclass annotations mismatch"
    # check private __time is init=false
    dc_fields = {f.name: f for f in dataclasses.fields(Time)}
    assert "_Time__time" in dc_fields, "missing _Time__time dataclass field"
    assert dc_fields["_Time__time"].init is False, "_Time__time must have init=False"

def test_ex1b_Time_comparisons():
    from times import Time
    assert Time(25, 0) == Time(1, 0), "__eq__ failed for wrapped times"
    assert Time(9, 50) < Time(10, 5), "__lt__ failed"
    assert not Time(10, 5) > Time(10, 20), "__gt__ failed (expected False)"
    assert Time(25, 0) <= Time(1, 0), "__le__ failed for equal/wrapped times"
    assert Time(10, 20) >= Time(10, 5), "__ge__ failed"
    assert Time(11, 20) > Time(10, 20), "__gt__ failed"

def test_ex1b_Time_comparisons_eq_annot():
    from times import Time
    assert check_annot(Time.__eq__, [Time], bool), "Time.__eq__ type annotations mismatch"

def test_ex1b_Time_comparisons_lt_annot():
    from times import Time
    assert check_annot(Time.__lt__, [Time], bool), "Time.__lt__ type annotations mismatch"

def test_ex1b_Time_comparisons_le_annot():
    from times import Time
    assert check_annot(Time.__le__, [Time], bool), "Time.__le__ type annotations mismatch"

def test_ex1b_Time_comparisons_gt_annot():
    from times import Time
    assert check_annot(Time.__gt__, [Time], bool), "Time.__gt__ type annotations mismatch"

def test_ex1b_Time_comparisons_ge_annot():
    from times import Time
    assert check_annot(Time.__ge__, [Time], bool), "Time.__ge__ type annotations mismatch"

def test_ex1c_Time_arithmetic():
    from times import Time
    assert Time(0, 10) + Time(0, 22) == Time(0, 32), "__add__ failed for simple sum"
    assert Time(12, 34) + Time(12, 32) == Time(1, 6), "__add__ failed with day wrap-around"
    assert Time(10, 34) - Time(12, 44) == Time(21, 50), "__sub__ failed with underflow wrap-around"
    assert Time(25, 50) + Time(0, 20) == Time(2, 10), "__add__ failed with pre-wrapped operand"
    assert Time(1, 0) - Time(0, 30) == Time(0, 30), "__sub__ failed for simple difference"

def test_ex1c_Time_arithmetic_add_annot():
    from times import Time
    assert check_annot(Time.__add__, [Time], Time), "Time.__add__ type annotations mismatch"

def test_ex1c_Time_arithmetic_sub_annot():
    from times import Time
    assert check_annot(Time.__sub__, [Time], Time), "Time.__sub__ type annotations mismatch"

def test_ex1d_str_repr():
    from times import Time
    assert str(Time(7, 5)) == "07:05", "__str__ formatting failed for Time(7, 5)"
    assert str(Time(13, 45)) == "13:45", "__str__ formatting failed for Time(13, 45)"
    assert str(Time(30, 30)) == "06:30", "__str__ formatting failed for wrapped Time(30, 30)"
    assert str(Time(23, 65)) == "00:05", "__str__ formatting failed for overflow Time(23, 65)"#
