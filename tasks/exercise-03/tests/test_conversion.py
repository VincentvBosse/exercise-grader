import os
import math
import ast
from types import GenericAlias
from typing import Callable, Optional, Iterable, Iterator, Type, TypeAliasType, Any, get_type_hints, get_origin, TypeVar, get_args
SUBMISSION = os.environ["SUBMISSION"]

pfad = os.path.join(os.environ["SUBMISSION"], "conversion.py")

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
def test_ex1_conversion_no_top_level_stmts():
    assert check_no_top_level_stmts()

def test_ex1a_radius_to_circumference_annot():
    from conversion import radius_to_circumference
    assert check_annot(radius_to_circumference, [float], float), "wrong type annotation in radius_to_circumference"

def test_ex1a_radius_to_circumference():
    from conversion import radius_to_circumference
    res = radius_to_circumference(1.0)
    expected = 6.283185307179586
    assert math.isclose(res, expected), f"wrong result for radius_to_circumference(1.0). expected: {expected}, got: {res}"
    res = radius_to_circumference(0.0)
    expected = 0.0
    assert math.isclose(res, expected), f"wrong result for radius_to_circumference(0). expected: {expected}, got: {res}"
    res = radius_to_circumference(1.5)
    expected = 9.42477796076938
    assert math.isclose(res, expected), f"wrong result for radius_to_circumference(1.5). expected: {expected}, got: {res}"
    res = radius_to_circumference(110)
    expected = 691.1503837897545
    assert math.isclose(res, expected), f"wrong result for radius_to_circumference(110). expected: {expected}, got: {res}"

def test_ex1a_circumference_to_radius_annot():
    from conversion import circumference_to_radius
    assert check_annot(circumference_to_radius, [float], float), "wrong type annotation in circumference_to_radius"

def test_ex1a_circumference_to_radius():
    from conversion import circumference_to_radius
    val = 2 * math.pi
    res = circumference_to_radius(val)
    expected = 1.0
    assert math.isclose(res, expected), f"wrong result for circumference_to_radius({val}). expected: {expected}, got: {res}"
    val = 4 * math.pi
    res = circumference_to_radius(val)
    expected = 2.0
    assert math.isclose(res, expected), f"wrong result for circumference_to_radius({val}). expected: {expected}, got: {res}"
    val = 42
    res = circumference_to_radius(val)
    expected = 6.684507609859605
    assert math.isclose(res, expected), f"wrong result for circumference_to_radius({val}). expected: {expected}, got: {res}"
    val = 0
    res = circumference_to_radius(val)
    expected = 0.0
    assert math.isclose(res, expected), f"wrong result for circumference_to_radius({val}). expected: {expected}, got: {res}"

def test_ex1a_radius_to_area_annot():
    from conversion import radius_to_area
    assert check_annot(radius_to_area, [float], float), f"wrong type annotation in radius_to_area"

def test_ex1a_radius_to_area():
    from conversion import radius_to_area
    val = 2.0
    res = radius_to_area(val)
    expected = 12.566370614359172
    assert math.isclose(res, expected), f"wrong result for radius_to_area({val}). expected: {expected}, got: {res}"
    val = 0.0
    res = radius_to_area(val)
    expected = 0.0
    assert math.isclose(res, expected), f"wrong result for radius_to_area({val}). expected: {expected}, got: {res}"
    val = math.pi
    res = radius_to_area(val)
    expected = 31.006276680299816
    assert math.isclose(res, expected), f"wrong result for radius_to_area({val}). expected: {expected}, got: {res}"
    val = 6.7
    res = radius_to_area(val)
    expected = 141.0260942196458
    assert math.isclose(res, expected), f"wrong result for radius_to_area({val}). expected: {expected}, got: {res}"
    
def test_ex1a_area_to_radius_annot():
    from conversion import area_to_radius
    assert check_annot(area_to_radius, [float], float), f"wrong type annotation in area_to_radius"

def test_ex1a_area_to_radius():
    from conversion import area_to_radius
    val = 4 * math.pi
    res = area_to_radius(val)
    expected = 2.0
    assert math.isclose(res, expected), f"wrong result for area_to_radius({val}). expected: {expected}, got: {res}"
    val = 8 * math.pi
    res = area_to_radius(val)
    expected = 2.8284271247461903
    assert math.isclose(res, expected), f"wrong result for area_to_radius({val}). expected: {expected}, got: {res}"
    val = 8
    res = area_to_radius(val)
    expected = 1.5957691216057308
    assert math.isclose(res, expected), f"wrong result for area_to_radius({val}). expected: {expected}, got: {res}"
    val = 0
    res = area_to_radius(val)
    expected = 0.0
    assert math.isclose(res, expected), f"wrong result for area_to_radius({val}). expected: {expected}, got: {res}"

def test_ex1b_circumference_to_area_annot():
    from conversion import circumference_to_area
    assert check_annot(circumference_to_area, [float], float), f"wrong type annotation in circumference_to_area"

def test_ex1b_circumference_to_area():
    from conversion import circumference_to_area
    val = 2 * math.pi
    res = circumference_to_area(val)
    expected = 3.141592653589793
    assert math.isclose(res, expected), f"wrong result for circumference_to_area({val}). expected: {expected}, got: {res}"
    val = math.pi
    res = circumference_to_area(val)
    expected = 0.7853981633974483
    assert math.isclose(res, expected), f"wrong result for circumference_to_area({val}). expected: {expected}, got: {res}"
    val = 0
    res = circumference_to_area(val)
    expected = 0.0
    assert math.isclose(res, expected), f"wrong result for circumference_to_area({val}). expected: {expected}, got: {res}"
    val = 4
    res = circumference_to_area(val)
    expected = 1.2732395447351628
    assert math.isclose(res, expected), f"wrong result for circumference_to_area({val}). expected: {expected}, got: {res}"


def test_ex1b_area_to_circumference_annot():
    from conversion import area_to_circumference
    assert check_annot(area_to_circumference, [float], float), f"wrong type annotation in area_to_circumference"

def test_ex1b_area_to_circumference():
    from conversion import area_to_circumference
    val = math.pi
    res = area_to_circumference(val)
    expected = 6.283185307179586
    assert math.isclose(res, expected), f"wrong result for area_to_circumference({val}). expected: {expected}, got: {res}"
    val = 0
    res = area_to_circumference(val)
    expected = 0.0
    assert math.isclose(res, expected), f"wrong result for area_to_circumference({val}). expected: {expected}, got: {res}"
    val = 1
    res = area_to_circumference(val)
    expected = 3.5449077018110318
    assert math.isclose(res, expected), f"wrong result for area_to_circumference({val}). expected: {expected}, got: {res}"
    val = 12.565
    res = area_to_circumference(val)
    expected = 12.565685288491949
    assert math.isclose(res, expected), f"wrong result for area_to_circumference({val}). expected: {expected}, got: {res}"
