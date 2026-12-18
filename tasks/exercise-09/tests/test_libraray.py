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

pfad = os.path.join(os.environ["SUBMISSION"], "library.py")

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
def test_ex2_times_no_top_level_stmts():
    assert check_no_top_level_stmts(), "library.py contains disallowed top-level statements"

def test_ex2a_Book_field_annot():
    from library import Book
    assert all(item in Book.__annotations__ for item in {'title': dataclasses.InitVar[str], 
                                                         'author': dataclasses.InitVar[str], 
                                                         "isbn": dataclasses.InitVar[str], 
                                                         "total_copies": dataclasses.InitVar[int], 
                                                         "_Book__title" : str, 
                                                         "_Book__author": str, 
                                                         "_Book__isbn": int, 
                                                         "_Book__total_copies": int, 
                                                         "_Book__available": int}), "Book dataclass annotations mismatch"
    # make sure init is False for relevant fields
    dc_fields = {f.name: f for f in dataclasses.fields(Book)}
    assert "_Book__title" in dc_fields, "missing _Book__title dataclass field"
    assert dc_fields["_Book__title"].init is False, "_Book__title must have init=False"
    assert "_Book__author" in dc_fields, "missing _Book__author dataclass field"
    assert dc_fields["_Book__author"].init is False, "_Book__author must have init=False"
    assert "_Book__isbn" in dc_fields, "missing _Book__isbn dataclass field"
    assert dc_fields["_Book__isbn"].init is False, "_Book__isbn must have init=False"
    assert "_Book__total_copies" in dc_fields, "missing _Book__total_copies dataclass field"
    assert dc_fields["_Book__total_copies"].init is False, "_Book__total_copies must have init=False"
    assert "_Book__available" in dc_fields, "missing _Book__available dataclass field"
    assert dc_fields["_Book__available"].init is False, "_Book__available must have init=False"

def test_ex2a_Book_invariant_asserts():
    from library import Book
    with pytest.raises(AssertionError):
        Book("", "Franz Kafka", "9783161484100", 2)
    with pytest.raises(AssertionError):
        Book("Der Process", "", "9783161484100", 2)
    with pytest.raises(AssertionError):
        Book("Der Process", "Franz Kafka", "A783161484100", 2)
    with pytest.raises(AssertionError):
        Book("Der Process", "Franz Kafka", "783161484100", 2)
    with pytest.raises(AssertionError):
        Book("Der Process", "Franz Kafka", "", 2)
    with pytest.raises(AssertionError):
        Book("Der Process", "Franz Kafka", "9783161484100", -1)
    # this should work without raising anything
    b = Book("Der Process", "Franz Kafka", "9783161484100", 2)

def test_ex2a_Book_post_init_annot():
    from library import Book
    assert check_annot(Book.__post_init__, [str, str, str, int]), "Book.__post_init__ type annotations mismatch"

def test_ex2a_Book_get_title_author_isbn():
    from library import Book
    b = Book("Der Process", "Franz Kafka", "9783161484100", 2)
    assert b.get_title() == "Der Process", "get_title() returned unexpected value"
    assert b.get_author() == "Franz Kafka", "get_author() returned unexpected value"
    assert b.get_isbn() == "9783161484100", "get_isbn() returned unexpected value"

def test_ex2a_Book_lend_return_copy_get_available():
    from library import Book
    b = Book("Der Process", "Franz Kafka", "9783161484100", 2)
    assert b.get_available() == 2, "initial available copies mismatch"
    b.lend()
    assert b.get_available() == 1, "available copies after first lend() mismatch"
    b.lend()
    with pytest.raises(AssertionError):
        b.lend()
    b.return_copy()
    b.return_copy()
    assert b.get_available() == 2, "available copies after return_copy() mismatch"
    with pytest.raises(AssertionError):
        b.return_copy()

def test_ex2a_Book_method_annotations():
    from library import Book
    assert check_annot(Book.get_title, [], str), "Book.get_title type annotations mismatch"
    assert check_annot(Book.get_author, [], str), "Book.get_author type annotations mismatch"
    assert check_annot(Book.get_isbn, [], str), "Book.get_isbn type annotations mismatch"
    assert check_annot(Book.get_total_copies, [], int), "Book.get_total_copies type annotations mismatch"
    assert check_annot(Book.get_available, [], int), "Book.get_available type annotations mismatch"
    assert check_annot(Book.lend, []), "Book.lend type annotations mismatch"
    assert check_annot(Book.return_copy, []), "Book.return_copy type annotations mismatch"

def test_ex2b_Library_fields_annot():
    from library import Library, Book
    assert all(item in Library.__annotations__ for item in {"_Library__books": list[Book], "_Library__loans": list[tuple[Book, str]]}), "Library dataclass annotations mismatch"
    # make sure init is False and default factory for relevant fields
    dc_fields = {f.name: f for f in dataclasses.fields(Library)}
    assert "_Library__books" in dc_fields, "missing _Library__books dataclass field"
    assert dc_fields["_Library__books"].init is False, "_Library__books must have init=False"
    assert dc_fields["_Library__books"].default_factory == list, "_Library__books default_factory must be list"
    assert "_Library__loans" in dc_fields, "missing _Library__loans dataclass field"
    assert dc_fields["_Library__loans"].init is False, "_Library__loans must have init=False"
    assert dc_fields["_Library__loans"].default_factory == list, "_Library__loans default_factory must be list"

def test_ex2b_Library_methods():
    from library import Library, Book
    b = Book("Der Process", "Franz Kafka", "9783161484100", 2)
    lib = Library()
    # true if adding was successfull
    assert lib.add_book(b), "add_book() failed for new book"
    # cant add if isbn is already in use
    assert not lib.add_book(b), "add_book() should reject duplicate ISBN"
    assert b.get_available() == 2, "available copies changed on failed add_book()"
    assert lib.borrow("9783161484100", "Alice"), "borrow() failed for Alice"
    assert b.get_available() == 1, "available copies after Alice borrow() mismatch"
    assert lib.borrow("9783161484100", "Bob"), "borrow() failed for Bob"
    assert b.get_available() == 0, "available copies after Bob borrow() mismatch"
    assert not lib.borrow("9783161484100", "Hanz"), "borrow() should fail when no copies available"
    assert b.get_available() == 0, "available copies changed on failed borrow()"
    assert lib.return_book("9783161484100", "Bob"), "return_book() failed for Bob"
    assert b.get_available() == 1, "available copies after Bob return_book() mismatch"
    assert lib.return_book("9783161484100", "Alice"), "return_book() failed for Alice"
    assert not lib.return_book("9783161484100", "Alice"), "return_book() should reject duplicate return"
    assert b.get_available() == 2, "available copies after returns mismatch"
    assert not lib.return_book("9783161484100", "Hanz"), "return_book() should fail for non-borrower"
    assert not lib.borrow("9783161484101", "Alice"), "borrow() should fail for unknown ISBN"

def test_ex2b_Library_add_book_annot():
    from library import Library, Book
    assert check_annot(Library.add_book, [Book], bool), "Library.add_book type annotations mismatch"

def test_ex2b_Library_find_book_annot():
    from library import Library, Book
    assert check_annot(Library.find_book, [str], Optional[Book]), "Library.find_book type annotations mismatch"

def test_ex2b_Library_borrow_annot():
    from library import Library
    assert check_annot(Library.borrow, [str, str], bool), "Library.borrow type annotations mismatch"

def test_ex2b_Library_return_book_annot():
    from library import Library
    assert check_annot(Library.return_book, [str, str], bool), "Library.return_book type annotations mismatch"