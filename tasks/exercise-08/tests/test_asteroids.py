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

pfad = os.path.join(os.environ["SUBMISSION"], "asteroids.py")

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
def test_ex1_asteroids_no_top_level_stmts():
    assert check_no_top_level_stmts()

def test_ex1a_Vec2D():
    from asteroids import Vec2D
    v = Vec2D(12, 57)
    assert v.x == 12, "Vec2D x coordinate is wrong"
    assert v.y == 57, "Vec2D y coordinate is wrong"
    assert Vec2D.__annotations__ == {"x": float, "y": float}, "Vec2D has wrong type annotations"

def  test_ex1a_Vec2D_add_annot():
    from asteroids import Vec2D
    func = Vec2D.add
    assert check_annot(func, [Vec2D], Vec2D), f"wrong annotation in {func.__name__}"

def test_ex1a_Vec2D_add():
    from asteroids import Vec2D
    name = "Vec2D.add"
    v1 = Vec2D(2, 5)
    v2 = Vec2D(4, 2)
    expect = Vec2D(6, 7)
    res = v1.add(v2)
    assert res == expect, f"{name} wrong. Expected: {expect} got: {res}"
    assert v1 == Vec2D(2, 5), f"{name} changed the self object"
    assert v2 == Vec2D(4, 2), f"{name} changed the argument object"

def  test_ex1a_Vec2D_sub_annot():
    from asteroids import Vec2D
    func = Vec2D.sub
    assert check_annot(func, [Vec2D], Vec2D), f"wrong annotation in {func.__name__}"

def test_ex1a_Vec2D_sub():
    from asteroids import Vec2D
    name = "Vec2D.sub"
    v1 = Vec2D(2, 5)
    v2 = Vec2D(4, 2)
    expect = Vec2D(-2, 3)
    res = v1.sub(v2)
    assert res == expect, f"{name} wrong. Expected: {expect} got: {res}"
    assert v1 == Vec2D(2, 5), f"{name} changed the self object"
    assert v2 == Vec2D(4, 2), f"{name} changed the argument object"

def  test_ex1a_Vec2D_mul_annot():
    from asteroids import Vec2D
    func = Vec2D.mul
    assert check_annot(func, [float], Vec2D), f"wrong annotation in {func.__name__}"

def test_ex1a_Vec2D_mul():
    from asteroids import Vec2D
    name = "Vec2D.mul"
    v1 = Vec2D(2, 5)
    expect = Vec2D(-2, -5)
    res = v1.mul(-1)
    assert res == expect, f"{name} wrong. Expected: {expect} got: {res}"
    assert v1 == Vec2D(2, 5), f"{name} changed the self object"

def  test_ex1a_Vec2D_abs_annot():
    from asteroids import Vec2D
    func = Vec2D.abs
    assert check_annot(func, [], float), f"wrong annotation in {func.__name__}"

def test_ex1a_Vec2D_abs():
    from asteroids import Vec2D
    name = "Vec2D.abs"
    v1 = Vec2D(2, 5)
    expect = 5.385164807134504
    res = v1.abs()
    assert math.isclose(res, expect), f"{name} wrong. Expected: {expect} got: {res}"
    assert v1 == Vec2D(2, 5), f"{name} changed the self object"

def  test_ex1a_Vec2D_to_tuple_annot():
    from asteroids import Vec2D
    func = Vec2D.to_tuple
    assert check_annot(func, [], tuple[float, float]), f"wrong annotation in {func.__name__}"

def test_ex1a_Vec2D_to_tuple():
    from asteroids import Vec2D
    name = "Vec2D.to_tuple"
    v1 = Vec2D(2, 5)
    expect = (2, 5)
    res = v1.to_tuple()
    assert res == expect, f"{name} wrong. Expected: {expect} got: {res}"
    assert v1 == Vec2D(2, 5), f"{name} changed the self object"

def test_ex1b_dataclasses():
    import asteroids
    color = (0, 0, 0)
    o = asteroids.GameObject(position=asteroids.Vec2D(1.0, 1.0), radius=2, alive=True, color=color)
    u = asteroids.GameObject(asteroids.Vec2D(1.0, 1.0), 2, True, color)
    assert o == u, f"GameObject mismatch. o: {o}, u: {u} not equal"
    o = asteroids.StaticObject(position=asteroids.Vec2D(1.0, 1.0), radius=2, alive=True, color=color, rotation=3.0)
    u = asteroids.StaticObject(asteroids.Vec2D(1.0, 1.0), 2, True, color, 3.0)
    assert o == u, f"StaticObject mismatch. o: {o}, u: {u} not equal"
    o = asteroids.Projectile(position=asteroids.Vec2D(1.0, 1.0), radius=2, alive=True, color=color, speed=3.0)
    u = asteroids.Projectile(asteroids.Vec2D(1.0, 1.0), 2, True, color, 3.0)
    assert o == u, f"Projectile mismatch. o: {o}, u: {u} not equal"
    o = asteroids.Item(position=asteroids.Vec2D(1.0, 1.0), radius=2, alive=True, color=color, rotation=3.0, amount=3)
    u = asteroids.Item(asteroids.Vec2D(1.0, 1.0), 2, True, color, 3.0, 3)
    assert o == u, f"Item mismatch. o: {o}, u: {u} not equal"
    o = asteroids.Ammunition(position=asteroids.Vec2D(1.0, 1.0), radius=2, alive=True, color=color, rotation=3.0, amount=3)
    u = asteroids.Ammunition(asteroids.Vec2D(1.0, 1.0), 2, True, color, 3.0, 3)
    assert o == u, f"Ammunition mismatch. o: {o}, u: {u} not equal"
    o = asteroids.Health(position=asteroids.Vec2D(1.0, 1.0), radius=2, alive=True, color=color, rotation=3.0, amount=3)
    u = asteroids.Health(asteroids.Vec2D(1.0, 1.0), 2, True, color, 3.0, 3)
    assert o == u, f"Health mismatch. o: {o}, u: {u} not equal"
    o = asteroids.Ship(position=asteroids.Vec2D(1.0, 1.0), radius=2, alive=True, color=color, shots=3, hp=100)
    u = asteroids.Ship(asteroids.Vec2D(1.0, 1.0), 2, True, color, 3, 100)
    assert o == u, f"Ship mismatch. o: {o}, u: {u} not equal"
    o = asteroids.Asteroid(position=asteroids.Vec2D(1.0, 1.0), radius=2, alive=True, color=color, rotation=3.0, special=True)
    u = asteroids.Asteroid(asteroids.Vec2D(1.0, 1.0), 2, True, color, 3.0, True)
    assert o == u, f"Ship mismatch. o: {o}, u: {u} not equal"

def test_ex1b_dataclasses_inheritance_and_types():
    import asteroids
    # inheritance
    assert asteroids.GameObject.__mro__ == (asteroids.GameObject, object)
    assert asteroids.Projectile.__mro__ == (asteroids.Projectile, asteroids.GameObject, object)
    assert asteroids.StaticObject.__mro__ == (asteroids.StaticObject, asteroids.GameObject, object)
    assert asteroids.Item.__mro__ == (asteroids.Item, asteroids.StaticObject, asteroids.GameObject, object)
    assert asteroids.Health.__mro__ == (asteroids.Health, asteroids.Item, asteroids.StaticObject, asteroids.GameObject, object)
    assert asteroids.Ammunition.__mro__ == (asteroids.Ammunition, asteroids.Item, asteroids.StaticObject, asteroids.GameObject, object)
    assert asteroids.Ship.__mro__ == (asteroids.Ship, asteroids.GameObject, object)
    assert asteroids.Asteroid.__mro__ == (asteroids.Asteroid, asteroids.StaticObject, asteroids.GameObject, object)
    # membervariable types
    assert asteroids.GameObject.__annotations__ == {"position": asteroids.Vec2D, "radius": int, "alive": bool, "color": tuple[int, int, int]}
    assert asteroids.Projectile.__annotations__ == {"speed": float}
    assert asteroids.StaticObject.__annotations__ == {"rotation": float}
    assert asteroids.Item.__annotations__ == {"amount": int}
    assert asteroids.Health.__annotations__ == {}
    assert asteroids.Ammunition.__annotations__ == {}
    assert asteroids.Asteroid.__annotations__ == {"special": bool, "randomshape": list[float]}

def test_ex1d_GameObject_update_annot():
    from asteroids import GameObject
    func = GameObject.update
    assert check_annot(func, [int, int, float]), f"wrong annotation in {func.__name__}"

def test_ex1d_GameObject_update():
    import asteroids
    color = (0, 0, 0)
    def check_bounds(o):
        o.update(10, 10, 0.0)
        assert o.alive
        o.update(5, 10, 0.0)
        assert not o.alive
        o.alive = True
        o.update(10, 5, 0.0)
        assert not o.alive
        o.alive = True
        o.position.x = 0
        o.update(10, 10, 0.0)
        assert o.alive
        o.position.x = -1
        o.update(10, 10, 0.0)
        assert not o.alive

    o = asteroids.GameObject(position=asteroids.Vec2D(5.0, 5.0), radius=2, alive=True, color=color)
    check_bounds(o)
    o = asteroids.StaticObject(position=asteroids.Vec2D(5.0, 5.0), radius=2, alive=True, color=color, rotation=3.0)
    check_bounds(o)
    o = asteroids.Projectile(position=asteroids.Vec2D(5.0, 5.0), radius=2, alive=True, color=color, speed=3.0)
    check_bounds(o)
    o = asteroids.Item(position=asteroids.Vec2D(5.0, 5.0), radius=2, alive=True, color=color, rotation=3.0, amount=3)
    check_bounds(o)
    o = asteroids.Ammunition(position=asteroids.Vec2D(5.0, 5.0), radius=2, alive=True, color=color, rotation=3.0, amount=3)
    check_bounds(o)
    o = asteroids.Health(position=asteroids.Vec2D(5.0, 5.0), radius=2, alive=True, color=color, rotation=3.0, amount=3)
    check_bounds(o)
    o = asteroids.Ship(position=asteroids.Vec2D(5.0, 5.0), radius=2, alive=True, color=color, shots=3, hp=5)
    check_bounds(o)
    o = asteroids.Asteroid(position=asteroids.Vec2D(5.0, 5.0), radius=2, alive=True, color=color, rotation=3.0, special=True)
    check_bounds(o)

def test_ex1d_Projectile_update_annot():
    from asteroids import Projectile
    func = Projectile.update
    assert check_annot(func, [int, int, float]), f"wrong annotation in {func.__name__}"

def test_ex1d_Projectile_update():
    import asteroids
    color = (0, 0, 0)
    p = asteroids.Projectile(position=asteroids.Vec2D(1.0, 5.0), radius=2, alive=True, color=color, speed=3.0)
    assert p.position == asteroids.Vec2D(1.0, 5.0)
    p.update(10, 10, 1.0)
    assert p.position == asteroids.Vec2D(1.0, 2.0)
    p.update(10, 10, 1 / 3)
    assert p.position == asteroids.Vec2D(1.0, 1.0)
    func = asteroids.Projectile.update
    to_use = "super"
    assert check_function_used(func, to_use), f"{func.__name__} does not use function {to_use}"

def test_ex1d_StaticObject_update_annot():
    from asteroids import StaticObject
    func = StaticObject.update
    assert check_annot(func, [int, int, float]), f"wrong annotation in {func.__name__}"

def test_ex1d_StaticObject_update():
    import asteroids
    color = (0, 0, 0)
    def check_static(o):
        assert o.position == asteroids.Vec2D(5.0, 5.0)
        assert math.isclose(o.rotation, 3.0)
        o.update(10, 10, 1.0)
        assert o.position == asteroids.Vec2D(5.0, 6.0)
        assert math.isclose(o.rotation, 3.5)
        o.update(10, 10, 2.0)
        assert o.position == asteroids.Vec2D(5.0, 8.0)
        assert math.isclose(o.rotation, 4.5)
    o = asteroids.StaticObject(position=asteroids.Vec2D(5.0, 5.0), radius=2, alive=True, color=color, rotation=3.0)
    check_static(o)
    o = asteroids.Item(position=asteroids.Vec2D(5.0, 5.0), radius=2, alive=True, color=color, rotation=3.0, amount=3)
    check_static(o)
    o = asteroids.Ammunition(position=asteroids.Vec2D(5.0, 5.0), radius=2, alive=True, color=color, rotation=3.0, amount=3)
    check_static(o)
    o = asteroids.Health(position=asteroids.Vec2D(5.0, 5.0), radius=2, alive=True, color=color, rotation=3.0, amount=3)
    check_static(o)
    o = asteroids.Asteroid(position=asteroids.Vec2D(5.0, 5.0), radius=2, alive=True, color=color, rotation=3.0, special=True)
    check_static(o)
    func = asteroids.StaticObject.update
    to_use = "super"
    assert check_function_used(func, to_use), f"{func.__name__} does not use function {to_use}"

def test_ex1d_Ship_update():
    import asteroids
    color = (0, 0, 0)
    o = asteroids.Ship(position=asteroids.Vec2D(5.0, 5.0), radius=2, alive=True, color=color, shots=3, hp=5)
    assert o.alive
    o.update(10, 10, 1.0)
    assert o.alive
    o.hp = 0
    o.update(10, 10, 1.0)
    assert not o.alive
    func = asteroids.Ship.update
    to_use = "super"
    assert check_function_used(func, to_use), f"{func.__name__} does not use function {to_use}"

def test_ex1d_Ship_update_annot():
    from asteroids import Ship
    func = Ship.update
    assert check_annot(func, [int, int, float]), f"wrong annotation in {func.__name__}"

def test_ex1e_is_colliding():
    import asteroids
    color = (0, 0, 0)
    o1 = asteroids.GameObject(position=asteroids.Vec2D(0.0, 0.0), radius=2, alive=True, color=color)
    o2 = asteroids.GameObject(position=asteroids.Vec2D(4.0, 4.0), radius=3, alive=True, color=color)
    assert not o1.is_colliding(o2)
    o2.position.x = 1.0
    assert o1.is_colliding(o2)

def test_ex1e_is_colliding_annot():
    from asteroids import GameObject
    func = GameObject.is_colliding
    assert check_annot(func, [GameObject], bool), f"wrong annotation in {func.__name__}"

def test_ex1f_on_collisiom_annot():
    import asteroids
    func = asteroids.GameObject.on_collision
    assert check_annot(func, [asteroids.GameObject]), f"wrong annotation in {func.__name__}"
    func = asteroids.StaticObject.on_collision
    assert check_annot(func, [asteroids.GameObject]), f"wrong annotation in {func.__name__}"
    func = asteroids.Ship.on_collision
    assert check_annot(func, [asteroids.GameObject]), f"wrong annotation in {func.__name__}"
    func = asteroids.Projectile.on_collision
    assert check_annot(func, [asteroids.GameObject]), f"wrong annotation in {func.__name__}"
    func = asteroids.Asteroid.on_collision
    assert check_annot(func, [asteroids.GameObject]), f"wrong annotation in {func.__name__}"

def test_ex1f_on_collision():
    import asteroids
    color = (0, 0, 0)
    o1 = asteroids.GameObject(position=asteroids.Vec2D(0.0, 0.0), radius=2, alive=True, color=color)
    o2 = asteroids.GameObject(position=asteroids.Vec2D(1.0, 4.0), radius=3, alive=True, color=color)
    s1 = asteroids.StaticObject(position=asteroids.Vec2D(0.0, 0.0), radius=2, alive=True, color=color, rotation=3.0)
    ship = asteroids.Ship(position=asteroids.Vec2D(1.0, 0.0), radius=2, alive=True, color=color, shots=3, hp=5)
    proj = asteroids.Projectile(position=asteroids.Vec2D(0.0, 0.0), radius=2, alive=True, color=color, speed=1.0)
    as1 = asteroids.Asteroid(position=asteroids.Vec2D(0.0, 0.0), radius=2, alive=True, color=color, rotation=3.0, special=False)
    as2 = asteroids.Asteroid(position=asteroids.Vec2D(3.0, 0.0), radius=2, alive=True, color=color, rotation=3.0, special=False)
    assert o1.alive
    o1.on_collision(o2)
    assert o1.alive
    s1.on_collision(o2)
    assert not s1.alive
    proj.on_collision(ship)
    assert proj.alive
    proj.on_collision(o2)
    assert not proj.alive
    as1.on_collision(as2)
    assert as1.alive
    as1.on_collision(o1)
    assert not as1.alive

def test_ex1f_Ship_on_collision():
    import asteroids
    color = (0, 0, 0)
    ship = asteroids.Ship(position=asteroids.Vec2D(0.0, 0.0), radius=2, alive=True, color=color, shots=3, hp=100)
    asto = asteroids.Asteroid(position=asteroids.Vec2D(1.0, 0.0), radius=2, alive=True, color=color, rotation=3.0, special=False)
    health = asteroids.Health(position=asteroids.Vec2D(1.0, 0.0), radius=2, alive=True, color=color, rotation=3.0, amount=2)
    ammo = asteroids.Ammunition(position=asteroids.Vec2D(1.0, 0.0), radius=2, alive=True, color=color, rotation=3.0, amount=2)
    ship.on_collision(asto)
    assert ship.hp == 98
    ship.on_collision(health)
    assert ship.hp == 100
    ship.on_collision(ammo)
    assert ship.shots == 5

def test_ex1g_shoot_annot():
    from asteroids import Ship, Projectile
    func = Ship.shoot
    assert check_annot(func, [], Optional[Projectile]), f"wrong annotation in {func.__name__}"

def test_ex1g_shoot():
    import asteroids
    color = (0, 0, 0)
    ship = asteroids.Ship(position=asteroids.Vec2D(5.0, 5.0), radius=2, alive=True, color=color, shots=3, hp=100)
    p = ship.shoot()
    assert p.position == asteroids.Vec2D(5.0, 5.0)
    assert p.radius == 5
    assert math.isclose(p.speed, 3)
    assert p.alive
    assert ship.shots == 2
    ship.shots = 0
    p.update(10, 10, 1 / 3)
    assert math.isclose(p.position.y, 4.0)
    assert math.isclose(ship.position.y, 5.0)
    p = ship.shoot()
    assert p == None