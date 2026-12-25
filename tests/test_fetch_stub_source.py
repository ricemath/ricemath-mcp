"""Tests of the stub source form in tools/fetch_sources.py. Small wheels in tmp_path, no network."""

import ast
import importlib.util
import io
import zipfile
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "fetch_sources_stub", Path(__file__).resolve().parent.parent / "tools" / "fetch_sources.py"
)
assert SPEC is not None
assert SPEC.loader is not None
fetch = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fetch)

TYPED_SRC = b'''"""Demo package."""

__all__ = ["area", "Shape", "PI_LIKE"]

PI_LIKE = 3.14


def area(width: float, height: float = 2.0, *, scale=1) -> float:
    """Return the area.

    More text here.
    """
    return width * height * scale


def helper(x):
    """Not exported."""
    return x


class Shape(object):
    """A shape with a size."""

    def __init__(self, size: int = 3):
        self.size = size

    def grow(self, by: int) -> int:
        """Grow the shape."""
        return self.size + by

    def _hidden(self):
        return None
'''


def make_wheel(files: dict[str, bytes]) -> bytes:
    """Build a wheel in memory."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return buf.getvalue()


def test_typed_source_gives_parseable_stub_with_public_names():
    """Given a wheel with py.typed and typed source, the stub parses and lists each public name."""
    wheel = make_wheel(
        {
            "pyrmathdemo/__init__.py": TYPED_SRC,
            "pyrmathdemo/py.typed": b"",
        }
    )
    files, source = fetch.extract_stubs(wheel)
    assert source == "source"
    assert list(files) == ["pyrmathdemo/__init__.pyi"]
    text = files["pyrmathdemo/__init__.pyi"].decode("utf-8")
    tree = ast.parse(text)  # the stub must parse
    names = {n.name for n in tree.body if isinstance(n, ast.FunctionDef | ast.ClassDef)}
    assert names == {"area", "Shape"}  # __all__ decides; helper is not exported
    assert "def area(width: float, height: float=2.0, *, scale=1) -> float:" in text
    assert "'Return the area.'" in text
    assert "PI_LIKE = ..." in text
    assert "def helper" not in text
    assert "def _hidden" not in text
    assert "def __init__(self, size: int=3):" in text
    assert "def grow(self, by: int) -> int:" in text


def test_function_without_return_type_gets_none_invented():
    """Given a function with no return annotation, the stub writes no return type."""
    src = b"def f(a: int, b=2):\n    return a\n"
    wheel = make_wheel({"pkg/__init__.py": src, "pkg/py.typed": b""})
    files, _ = fetch.extract_stubs(wheel)
    text = files["pkg/__init__.pyi"].decode("utf-8")
    assert "def f(a: int, b=2):" in text
    assert "->" not in text


def test_stub_text_is_the_same_on_two_runs():
    """Given the same source, two runs give the same bytes."""
    first = fetch.stub_text(TYPED_SRC, "pkg/__init__.py")
    second = fetch.stub_text(TYPED_SRC, "pkg/__init__.py")
    assert first == second


def test_private_modules_are_skipped():
    """Given a private module _impl.py, no stub is written for it."""
    wheel = make_wheel(
        {
            "pkg/__init__.py": b"def g(x: int) -> int:\n    return x\n",
            "pkg/_impl.py": b"def hidden() -> int:\n    return 1\n",
            "pkg/py.typed": b"",
        }
    )
    files, _ = fetch.extract_stubs(wheel)
    assert sorted(files) == ["pkg/__init__.pyi"]


def test_wheel_with_pyi_keeps_pyi_form():
    """Given a wheel with a .pyi file, the pyi form is used."""
    wheel = make_wheel({"pkg/__init__.pyi": b"def f() -> int: ...\n", "pkg/py.typed": b""})
    files, source = fetch.extract_stubs(wheel)
    assert source == "pyi"
    assert "pkg/__init__.pyi" in files


def test_wheel_with_neither_form_fails_with_present_message():
    """Given a wheel with no .pyi file and no py.typed, the tool fails with the present message."""
    wheel = make_wheel({"pkg/__init__.py": b"def f(x: int) -> int:\n    return x\n"})
    with pytest.raises(fetch.FetchError, match="no .pyi file in the wheel"):
        fetch.extract_stubs(wheel)


def test_py_typed_without_source_fails():
    """Given py.typed but only private modules, the tool refuses with a clear message."""
    wheel = make_wheel({"pkg/py.typed": b"", "pkg/_x.py": b"x = 1\n"})
    with pytest.raises(fetch.FetchError, match="no typed .py module"):
        fetch.extract_stubs(wheel)


def test_bad_python_source_fails():
    """Given typed source that does not parse, the tool fails and does not run it."""
    wheel = make_wheel({"pkg/__init__.py": b"def f(:\n", "pkg/py.typed": b""})
    with pytest.raises(fetch.FetchError, match="does not parse"):
        fetch.extract_stubs(wheel)
