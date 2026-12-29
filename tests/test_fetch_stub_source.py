"""Tests of the stub source form in tools/fetch_sources.py. Small wheels in tmp_path, no network."""

import ast
import importlib.util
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


_EXISTING = importlib.util.spec_from_file_location(
    "test_fetch_sources", Path(__file__).resolve().parent / "test_fetch_sources.py"
)
assert _EXISTING is not None
assert _EXISTING.loader is not None
_existing = importlib.util.module_from_spec(_EXISTING)
_EXISTING.loader.exec_module(_existing)
make_wheel = _existing.make_wheel  # reuse the wheel builder of test_fetch_sources.py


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


@pytest.mark.parametrize(
    ("files", "message"),
    [
        ({"pkg/__init__.py": b"def f(x: int) -> int:\n    return x\n"}, "no .pyi file in the wheel"),
        ({"pkg/py.typed": b"", "pkg/_x.py": b"x = 1\n"}, "no typed .py module"),
        ({"pkg/__init__.py": b"def f(:\n", "pkg/py.typed": b""}, "does not parse"),
    ],
    ids=["neither-form", "only-private-modules", "unparsable-source"],
)
def test_unusable_wheel_fails_and_is_not_run(files, message):
    """Given a wheel with no usable stub source, the tool fails with a clear message and runs nothing."""
    with pytest.raises(fetch.FetchError, match=message):
        fetch.extract_stubs(make_wheel(files))


def test_private_import_signatures_and_aliases_are_read_without_execution() -> None:
    """Given private imports, when a wheel is read, then signatures survive three hops."""
    wheel = make_wheel(
        {
            "pkg/py.typed": b"",
            "pkg/__init__.py": (
                b"from ._api import transform as nufft1, missing, deep, cycle\n"
                b'__all__ = ["nufft1", "missing", "deep", "cycle"]\n'
            ),
            "pkg/_api.py": (b'raise RuntimeError("must not run")\nfrom ._two import transform, deep, cycle\n'),
            "pkg/_two.py": b"from ._three import transform, deep\nfrom ._api import cycle\n",
            "pkg/_three.py": (
                b"from ._four import deep\n"
                b"def transform(x: Sequence[complex], n: int = 4, *, eps: float = 1e-6) -> list[complex]:\n"
                b'    """Transform values.\n\n    More details.\n    """\n'
                b'    raise RuntimeError("must not run")\n'
            ),
            "pkg/_four.py": b"def deep() -> int: return 1\n",
        }
    )
    files, source = fetch.extract_stubs(wheel)
    assert source == "source" and list(files) == ["pkg/__init__.pyi"]
    text = files["pkg/__init__.pyi"].decode()
    assert "def nufft1(x: Sequence[complex], n: int=4, *, eps: float=1e-06) -> list[complex]:" in text
    assert "'Transform values.'" in text
    for name in ("missing", "deep", "cycle"):
        assert f"# {name}: not defined in this module" in text


def test_private_export_is_catalogued_and_called(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Given a nufft shaped wheel, when catalogued, then its typed export can be called."""
    import types

    from ricemath_core import calls, catalog  # pyright: ignore[reportMissingImports]

    spec = importlib.util.spec_from_file_location("nufft_gen", Path("tools/gen_catalog.py"))
    assert spec and spec.loader
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    wheel = make_wheel(
        {
            "pyrmathnufft/py.typed": b"",
            "pyrmathnufft/__init__.py": b'from ._api import transform as nufft1\n__all__ = ["nufft1"]\n',
            "pyrmathnufft/_api.py": (
                b"def transform(values: Sequence[complex], scale: int = 2) -> list[complex]:\n"
                b'    """Transform values."""\n    raise RuntimeError("never execute source")\n'
            ),
        }
    )
    files, _ = fetch.extract_stubs(wheel)
    stub = tmp_path / "__init__.pyi"
    stub.write_bytes(files["pyrmathnufft/__init__.pyi"])
    entry = gen.stub_entries("nufft", stub)[0]
    python = entry["python"]["nufft1"]
    assert python["params"] == [
        {"name": "values", "type": "Sequence[complex]", "default": None},
        {"name": "scale", "type": "int", "default": "2"},
    ]

    def nufft1(values: list[complex], scale: int = 2) -> list[complex]:
        """Stand in for the installed library without reconstructing its mathematics."""
        return values * scale

    monkeypatch.setattr(calls, "load_library", lambda name: types.SimpleNamespace(nufft1=nufft1))
    monkeypatch.setattr(catalog, "_installed_has", lambda *args: True)
    monkeypatch.setattr(catalog, "find_function", lambda *args: {"entry": entry, "python": python})
    answer = calls.call_function("nufft", "nufft1", {"values": [{"re": 1, "im": 2}]})
    assert answer["outputs"]["result"]["value"] == [{"re": z.real, "im": z.imag} for z in nufft1([1 + 2j])]
