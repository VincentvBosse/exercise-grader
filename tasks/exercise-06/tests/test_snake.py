import os
import math
import ast
from types import GenericAlias, UnionType
from typing import Callable, Optional, Iterable, Iterator, Type, TypeAliasType, Any, get_type_hints, get_origin, TypeVar, get_args, Union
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
    assert check_no_sideeffects(func, x1, x2), f"{func.__name__} had sideeffects on argument objects!"
    x1, x2 = Vec2D(-1, 0), Vec2D(-4, 20)
    res = func(x1, x2)
    expected = Vec2D(-5, 20)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"

def test_ex1b_Snake():
    from snake import Vec2D, Snake
    s = Snake([Vec2D(2, 0), Vec2D(2, 1), Vec2D(2, 2)], Vec2D(0, 1), True, 4)
    assert s.positions == [Vec2D(2, 0), Vec2D(2, 1), Vec2D(2, 2)], "Snake.positions wrong"
    assert s.direction == Vec2D(0, 1), "Snake.direction wrong"
    assert s.alive == True, "Snake.alive wrong"
    assert s.grow == 4, "Snake.grow wrong"
    assert Snake.__annotations__ == {"positions": list[Vec2D], "direction": Vec2D, "alive": bool, "grow": int}, "Snake has wrong type annotations"

def test_ex1c_grow_positions_annot():
    from snake import Vec2D, grow_positions
    func = grow_positions
    assert check_annot(func, [list[Vec2D], Vec2D], list[Vec2D]), f"wrong annotation in {func.__name__}"

def test_ex1c_grow_positions():
    from snake import Vec2D, grow_positions
    func = grow_positions
    x1, x2 = [Vec2D(2, 2), Vec2D(2, 1), Vec2D(2, 0)], Vec2D(0, 1)
    res = grow_positions(x1, x2)
    expected = [Vec2D(2, 3), Vec2D(2, 2), Vec2D(2, 1), Vec2D(2, 0)]
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    assert check_no_sideeffects(func, x1, x2), f"{func.__name__} had sideeffects on argument objects!"

def test_ex1c_move_snake_annot():
    from snake import Snake, move_snake
    func = move_snake
    assert check_annot(func, [Snake], Snake), f"wrong annotation in {func.__name__}"

def test_ex1c_move_snake():
    from snake import Snake, Vec2D, move_snake
    func = move_snake
    x1 = Snake([Vec2D(0, 0)], Vec2D(1, 0), True, 1)
    res = func(x1)
    expected = Snake([Vec2D(1, 0), Vec2D(0, 0)], Vec2D(1, 0), True, 0)
    assert res == expected, f"wrong result for {func.__name__}({x1}). expected: {expected}, got: {res}"
    x1 = Snake([Vec2D(1, 0), Vec2D(0, 0)], Vec2D(1, 0), True, 0)
    res = func(x1)
    expected = Snake([Vec2D(2, 0), Vec2D(1, 0)], Vec2D(1, 0), True, 0)
    assert res == expected, f"wrong result for {func.__name__}({x1}). expected: {expected}, got: {res}"
    x1 = Snake([Vec2D(0, 0)], Vec2D(1, 0), True, 1)
    assert check_no_sideeffects(func, x1), f"{func.__name__} had sideeffects on argument objects!"
    x1 = Snake([Vec2D(0, 0)], Vec2D(1, 0), False, 1)
    res = func(x1)
    expected = Snake([Vec2D(0, 0)], Vec2D(1, 0), False, 1)
    assert res == expected, f"wrong result for {func.__name__}({x1}). expected: {expected}, got: {res}"

def test_ex1d_change_direction_annot():
    from snake import change_direction, Vec2D
    func = change_direction
    assert check_annot(func, [Vec2D, Vec2D], Vec2D), f"wrong annotation in {func.__name__}"

def test_ex1d_change_direction():
    from snake import change_direction, Vec2D
    func = change_direction
    x1, x2 = Vec2D(1, 0), Vec2D(0, -1)
    res = func(x1, x2)
    expected = Vec2D(0, -1)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = Vec2D(1, 0), Vec2D(0, 1)
    res = func(x1, x2)
    expected = Vec2D(0, 1)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = Vec2D(1, 0), Vec2D(-1, 0)
    res = func(x1, x2)
    expected = Vec2D(1, 0)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = Vec2D(1, 0), Vec2D(1, 0)
    res = func(x1, x2)
    expected = Vec2D(1, 0)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"

def test_ex1d_turn_snake_annot():
    from snake import Snake, Vec2D, turn_snake
    func = turn_snake
    assert check_annot(func, [Snake, Vec2D], Snake), f"wrong annotation in {func.__name__}"

def test_ex1d_turn_snake():
    from snake import Snake, Vec2D, turn_snake
    func = turn_snake
    x1, x2 = Snake([Vec2D(1, 0), Vec2D(0, 0)], Vec2D(1, 0), True, 2), Vec2D(0, 1)
    res = func(x1, x2)
    expected = Snake([Vec2D(1, 0), Vec2D(0, 0)], Vec2D(0, 1), True, 2)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = Snake([Vec2D(1, 0), Vec2D(0, 0)], Vec2D(1, 0), True, 2), Vec2D(0, 1)
    assert check_no_sideeffects(func, x1, x2), f"{func.__name__} had sideeffects on argument objects!"
    x1, x2 = Snake([Vec2D(1, 0), Vec2D(0, 0)], Vec2D(1, 0), True, 2), Vec2D(-1, 0)
    res = func(x1, x2)
    expected = Snake([Vec2D(1, 0), Vec2D(0, 0)], Vec2D(1, 0), True, 2)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1, x2 = Snake([Vec2D(1, 0), Vec2D(0, 0)], Vec2D(1, 0), False, 2), Vec2D(0, 1)
    res = func(x1, x2)
    expected = Snake([Vec2D(1, 0), Vec2D(0, 0)], Vec2D(1, 0), False, 2)
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"

def test_ex1e_collision_annot():
    from snake import Snake, Vec2D, collision
    func = collision
    assert check_annot(func, [Snake, int, int], bool), f"wrong annotation in {func.__name__}"

def test_ex1e_collision():
    from snake import Snake, Vec2D, collision
    func = collision
    x1, x2, x3 = Snake([Vec2D(9, 9)], Vec2D(1, 0), True, 0), 10, 10
    res = func(x1, x2, x3)
    expected = False
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}, {x3}). expected: {expected}, got: {res}"
    x1, x2, x3 = Snake([Vec2D(9, 9)], Vec2D(1, 0), True, 0), 9, 10
    res = func(x1, x2, x3)
    expected = True
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}, {x3}). expected: {expected}, got: {res}"
    x1, x2, x3 = Snake([Vec2D(9, 9)], Vec2D(1, 0), True, 0), 10, 10
    assert check_no_sideeffects(func, x1, x2, x3), f"{func.__name__} had sideeffects on argument objects!"
    x1, x2, x3 = Snake([Vec2D(1, 1), Vec2D(0, 1), Vec2D(0, 0), Vec2D(1, 0), Vec2D(1, 1), Vec2D(1, 2)], Vec2D(1, 0), True, 0), 10, 10
    res = func(x1, x2, x3)
    expected = True
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}, {x3}). expected: {expected}, got: {res}"

def test_ex1f_Snack():
    from snake import Snack, Vec2D
    snack = Snack(Vec2D(4, 2), 3)
    assert snack.position == Vec2D(4, 2), "Snack.position is wrong"
    assert snack.energy == 3, "Snack.energy is wrong"
    assert Snack.__annotations__ == {"position": Vec2D, "energy": int}, "Snack has wrong annotations"

def test_ex1f_Bomb():
    from snake import Bomb, Vec2D
    bomb = Bomb(Vec2D(7, 2), 60)
    assert bomb.position == Vec2D(7, 2), "Bomb.position is wrong"
    assert bomb.expires_in == 60, "Bomb.energy is wrong"
    assert Bomb.__annotations__ == {"position": Vec2D, "expires_in": int}, "Bomb has wrong annotations"

def test_ex1f_Item():
    from snake import Item, Snack, Bomb
    type CorrectItem = Snack | Bomb
    assert types_are_equivalent(Item, CorrectItem)

def test_ex1g_pick_items_annot():
    from snake import Snake, Item, pick_items
    func = pick_items
    assert check_annot(func, [list[Item], Snake], tuple[list[Item], Snake]), f"wrong annotation in {func.__name__}"

def test_ex1g_pick_items():
    from snake import Vec2D, Snake, Item, Snack, Bomb, pick_items
    func = pick_items
    # collect 2 items, no bomb
    x1 = [Snack(Vec2D(4, 2), 2), Bomb(Vec2D(1, 3), 600), Snack(Vec2D(4, 2), 3)]
    x2 = Snake([Vec2D(4, 2)], Vec2D(1, 0), True, 1)
    remaining, updated_snake = func(x1, x2)
    assert set(remaining) == set([Bomb(Vec2D(1, 3), 600)]), f"wrong result for {func.__name__}({x1}, {x2}). expected: {set([Bomb(Vec2D(1, 3), 600)])}, got: {set(remaining)} for remaining items"
    assert updated_snake.grow == 6, f"wrong result for {func.__name__}({x1}, {x2}). expected: {6}, got: {updated_snake.grow} for snake.grow"
    assert updated_snake.alive == True, f"wrong result for {func.__name__}({x1}, {x2}). expected: {True}, got: {updated_snake.alive} for snake.alive"
    # same setup, no sideeffects
    x1 = [Snack(Vec2D(4, 2), 2), Bomb(Vec2D(1, 3), 600), Snack(Vec2D(4, 2), 3)]
    x2 = Snake([Vec2D(4, 2)], Vec2D(1, 0), True, 1)
    assert check_no_sideeffects(func, x1, x2)
    # blow up
    x1 = [Snack(Vec2D(4, 2), 2), Bomb(Vec2D(1, 3), 600), Snack(Vec2D(4, 2), 3)]
    x2 = Snake([Vec2D(1, 3)], Vec2D(1, 0), True, 1)
    remaining, updated_snake = func(x1, x2)
    assert set(remaining) == set(), f"wrong result for {func.__name__}({x1}, {x2}). expected: {set()}, got: {set(remaining)} for remaining items"
    assert updated_snake.alive == False, f"wrong result for {func.__name__}({x1}, {x2}). expected: {False}, got: {updated_snake.alive} for snake.alive"
    # bomb expired
    x1 = [Snack(Vec2D(4, 2), 2), Bomb(Vec2D(1, 3), 0), Snack(Vec2D(4, 2), 3)]
    x2 = Snake([Vec2D(1, 3)], Vec2D(1, 0), True, 1)
    remaining, updated_snake = func(x1, x2)
    assert set(remaining) == set([Snack(Vec2D(4, 2), 2), Snack(Vec2D(4, 2), 3)]), f"wrong result for {func.__name__}({x1}, {x2}). expected: {set([Snack(Vec2D(4, 2), 2), Snack(Vec2D(4, 2), 3)])}, got: {set(remaining)} for remaining items"
    assert updated_snake.alive == True, f"wrong result for {func.__name__}({x1}, {x2}). expected: {True}, got: {updated_snake.alive} for snake.alive"