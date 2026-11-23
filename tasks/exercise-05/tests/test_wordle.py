import os
import math
import ast
from types import GenericAlias
from typing import Callable, Optional, Iterable, Iterator, Type, TypeAliasType, Any, get_type_hints, get_origin, TypeVar, get_args
import _hopper_harness as harness
from unittest.mock import patch
SUBMISSION = os.environ["SUBMISSION"]

pfad = os.path.join(os.environ["SUBMISSION"], "wordle.py")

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

def random_word(s: str):
    def inner():
        return s
    return inner

# tests
def test_ex3_wordle_no_top_level_stmts():
    assert check_no_top_level_stmts()

def test_ex3a_next_guess_annot():
    from wordle import next_guess
    func = next_guess
    assert check_annot(func, [int], str), f"wrong annotation in {func.__name__}"

def test_ex3a_next_guess():
    from wordle import next_guess
    func = next_guess
    x1 = 6
    text = "pflaume\nbanane\nbananen\nkürbis\n"
    res, out = harness.run_callable(
        next_guess,
        x1,
        stdin_text=text,
        )
    expected = "KÜRBIS"
    expected_stdout = "Nächster Tipp: Ihr Wort hat nicht die geforderte Länge 6!\nNächster Tipp: Ihr Wort enthält mehrfach vorkommende Buchstaben!\nNächster Tipp: Ihr Wort hat nicht die geforderte Länge 6!\nNächster Tipp: "
    assert res == expected, f"wrong result for {func.__name__}({x1}) with input text {text}. expected: {expected}, got: {res}"
    harness.assert_lines(expected_stdout, out)
    x1 = 3
    text = "ast\n"
    res, out = harness.run_callable(
        next_guess,
        x1,
        stdin_text=text,
        )
    expected = "AST"
    expected_stdout = "Nächster Tipp: "
    assert res == expected, f"wrong result for {func.__name__}({x1}) with input text {text}. expected: {expected}, got: {res}"
    harness.assert_lines(expected_stdout, out)

def test_ex3b_analyze_guess_annot():
    from wordle import analyze_guess
    func = analyze_guess
    assert check_annot(func, [str, str], str), f"wrong annotation in {func.__name__}"

def test_ex3b_analyze_guess():
    from wordle import analyze_guess
    func = analyze_guess
    x1 = "RAUM"
    x2 = "KAUM"
    res = func(x1, x2)
    expected = ".AUM"
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1 = "MAUER"
    x2 = "LAMPE"
    res = func(x1, x2)
    expected = "mA.e."
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1 = "PAUSE"
    x2 = "OLIVE"
    res = func(x1, x2)
    expected = "....E"
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1 = "WELT"
    x2 = "RAUM"
    res = func(x1, x2)
    expected = "...."
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1 = "A"
    x2 = "B"
    res = func(x1, x2)
    expected = "."
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1 = ""
    x2 = ""
    res = func(x1, x2)
    expected = ""
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"
    x1 = "KAUM"
    x2 = "KAUM"
    res = func(x1, x2)
    expected = "KAUM"
    assert res == expected, f"wrong result for {func.__name__}({x1}, {x2}). expected: {expected}, got: {res}"

def test_ex3c_wordle():
    from wordle import wordle
    with patch("wordle.random_word", random_word("FAHRT")):
        text = "pause\npflaume\nlager\ntraum\nfahrt\n"
        _, out = harness.run_callable(wordle, stdin_text=text)
        expected_stdout = "Das gesuchte Wort hat 5 Buchstaben!\nNächster Tipp: > .A...\nNächster Tipp: Ihr Wort hat nicht die geforderte Länge 5!\nNächster Tipp: > .A..r\nNächster Tipp: > tra..\nNächster Tipp: Glückwunsch, Sie haben das Wort \"FAHRT\" erraten! :)\n"
        harness.assert_lines(expected_stdout, out)

    with patch("wordle.random_word", random_word("BLICKE")):
        text = "blicke"
        _, out = harness.run_callable(wordle, stdin_text=text)
        expected_stdout = "Das gesuchte Wort hat 6 Buchstaben!\nNächster Tipp: Glückwunsch, Sie haben das Wort \"BLICKE\" erraten! :)\n"