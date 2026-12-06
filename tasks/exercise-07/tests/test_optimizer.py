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

pfad = os.path.join(os.environ["SUBMISSION"], "optimizer.py")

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
def test_ex2_optimizer_no_top_level_stmts():
    assert check_no_top_level_stmts()

def test_ex2a_node_to_str_annot():
    from optimizer import Node, node_to_str
    func = node_to_str
    assert check_annot(func, [Node], str), f"wrong annotation in {func.__name__}"

def test_ex2a_node_to_str_recursion_used():
    from optimizer import node_to_str
    func = node_to_str
    to_use = "node_to_str"
    assert check_function_used(func, to_use), f"{func.__name__} does not use function {to_use}"

def test_ex2a_node_to_str_patternmatching_used():
    from optimizer import node_to_str
    func = node_to_str
    assert check_pattern_matching_used(func), f"{func.__name__} does not use pattern matching"

def test_ex2a_node_to_str():
    from optimizer import node_to_str, Op, Val, Var, OpSym
    func = node_to_str
    x1 = Op(OpSym.ADD, Op(OpSym.MUL, Val(2), Var('x')), Val(5))
    expected = '((2 * x) + 5)'
    res = func(x1)
    assert res == expected, f"wrong result for {func.__name__}({x1}). expected: {expected}, got: {res}"
    x1 = Var('x')
    expected = 'x'
    res = func(x1)
    assert res == expected, f"wrong result for {func.__name__}({x1}). expected: {expected}, got: {res}"
    x1 = Val(2)
    expected = '2'
    res = func(x1)
    assert res == expected, f"wrong result for {func.__name__}({x1}). expected: {expected}, got: {res}"

def test_ex2b_optimize_step_annot():
    from optimizer import Node, optimize_step
    func = optimize_step
    assert check_annot(func, [Node], Optional[Node]), f"wrong annotation in {func.__name__}"

def test_ex2b_optimize_step_patternmatching_used():
    from optimizer import optimize_step
    func = optimize_step
    assert check_pattern_matching_used(func), f"{func.__name__} does not use pattern matching"

def test_ex2b_optimize_step():
    from optimizer import optimize_step, Node, Op, Val, Var, OpSym
    func = optimize_step
    x1 = Op(OpSym.MUL, Val(5), Val(3))
    expected = Val(15)
    res = func(x1)
    assert res == expected, f"wrong result for {func.__name__}({x1}). expected: {expected}, got: {res}"
    x1 = Op(OpSym.ADD, Val(5), Val(1))
    expected = Val(6)
    res = func(x1)
    assert res == expected, f"wrong result for {func.__name__}({x1}). expected: {expected}, got: {res}"
    x1 = Op(OpSym.ADD, Var("x"), Var("x"))
    expected = Op(OpSym.MUL, Val(2), Var('x'))
    res = func(x1)
    assert res == expected, f"wrong result for {func.__name__}({x1}). expected: {expected}, got: {res}"
    x1 = Op(OpSym.ADD, Op(OpSym.MUL, Val(3), Var('x')), Op(OpSym.MUL, Val(3), Var('x')))
    expected = Op(OpSym.MUL, Val(2), Op(OpSym.MUL, Val(3), Var('x')))
    res = func(x1)
    assert res == expected, f"wrong result for {func.__name__}({x1}). expected: {expected}, got: {res}"
    x1 = Op(OpSym.ADD, Op(OpSym.MUL, Val(2), Val(3)), Op(OpSym.MUL, Val(3), Val(2)))
    expected = Op(OpSym.ADD, Val(6), Op(OpSym.MUL, Val(3), Val(2)))
    res = func(x1)
    assert res == expected, f"wrong result for {func.__name__}({x1}). expected: {expected}, got: {res}"
    x1 = Op(OpSym.ADD, Val(6), Op(OpSym.MUL, Val(3), Val(2)))
    expected = Op(OpSym.ADD, Val(6), Val(6))
    res = func(x1)
    assert res == expected, f"wrong result for {func.__name__}({x1}). expected: {expected}, got: {res}"
    x1 = Op(OpSym.ADD, Val(6), Val(6))
    expected = Val(12)
    res = func(x1)
    assert res == expected, f"wrong result for {func.__name__}({x1}). expected: {expected}, got: {res}"
    x1 = Val(12)
    expected = None
    res = func(x1)
    assert res == expected, f"wrong result for {func.__name__}({x1}). expected: {expected}, got: {res}"

def test_ex2c_optimize_annot():
    from optimizer import Node, optimize
    func = optimize
    assert check_annot(func, [Node], list[Node]), f"wrong annotation in {func.__name__}"

def test_ex2c_optimize():
    from optimizer import optimize, Node, Op, Val, Var, OpSym
    func = optimize
    x1 = Op(OpSym.ADD, Op(OpSym.ADD, Var('x'), Var('x')), Op(OpSym.ADD, Var('x'), Var('x')))
    expected = [
        Op(OpSym.ADD, Op(OpSym.ADD, Var('x'), Var('x')), Op(OpSym.ADD, Var('x'), Var('x'))), 
        Op(OpSym.MUL, Val(2), Op(OpSym.ADD, Var('x'), Var('x'))), 
        Op(OpSym.MUL, Val(2), Op(OpSym.MUL, Val(2), Var('x'))), 
        Op(OpSym.MUL, Op(OpSym.MUL, Val(2), Val(2)), Var('x')), 
        Op(OpSym.MUL, Val(4), Var('x'))
    ]
    res = func(x1)
    assert res == expected, f"wrong result for {func.__name__}({x1}). expected: {expected}, got: {res}"
    x1 = Op(OpSym.ADD, Op(OpSym.MUL, Val(2), Val(3)), Op(OpSym.MUL, Val(3), Val(2)))
    expected = [
        Op(OpSym.ADD, Op(OpSym.MUL, Val(2), Val(3)), Op(OpSym.MUL, Val(3), Val(2))), 
        Op(OpSym.ADD, Val(6), Op(OpSym.MUL, Val(3), Val(2))), 
        Op(OpSym.ADD, Val(6), Val(6)), 
        Val(12)
    ]
    res = func(x1)
    assert res == expected, f"wrong result for {func.__name__}({x1}). expected: {expected}, got: {res}"

def test_ex2d_repl_functions_used():
    from optimizer import repl
    func = repl
    to_use = "parse"
    assert check_function_used(func, to_use), f"{func.__name__} does not use function {to_use}"
    to_use = "optimize"
    assert check_function_used(func, to_use), f"{func.__name__} does not use function {to_use}"
    to_use = "node_to_str"
    assert check_function_used(func, to_use), f"{func.__name__} does not use function {to_use}"

def test_ex2d_repl():
    from optimizer import repl
    text = "(x + x) + (x + x)\nquit\n"
    _, out = harness.run_callable(repl, stdin_text=text)
    expected_stdout= "> = ((x + x) + (x + x))\n= (2 * (x + x))\n= (2 * (2 * x))\n= ((2 * 2) * x)\n= (4 * x)\n\n> Good bye!\n"
    harness.assert_lines(out, expected_stdout)
    text = "5 ( 23\nquit\n"
    _, out = harness.run_callable(repl, stdin_text=text)
    expected_stdout= "> Invalid expression\n\n> Good bye!\n"
    harness.assert_lines(out, expected_stdout)
    text = "quit\n"
    _, out = harness.run_callable(repl, stdin_text=text)
    expected_stdout= "> Good bye!\n"
    harness.assert_lines(out, expected_stdout)
