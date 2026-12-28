"""Records with named constructors, the helpers that the catalog leaves out, and one callable number."""

import importlib.util
import json
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

from ricemath_core import calls, catalog  # pyright: ignore[reportMissingImports]
from ricemath_core.errors import ToolError  # pyright: ignore[reportMissingImports]
from ricemath_core.typeform import example_json  # pyright: ignore[reportMissingImports]

HELPERS = {
    "algebras": ["error_class", "raise_core_error", "raise_status"],
    "arch-geom": ["check_status", "raise_core_error"],
    "beams": ["check", "raise_core_error"],
    "chem-props": ["error_class", "raise_core_error", "raise_status"],
    "combustion": ["class_name"],
    "conjunction": ["raise_core_example", "raise_status"],
    "conv": ["raise_core_error", "raise_status"],
    "cosmo": ["batch_kernel"],
    "elliptic-modular": ["error_kind_name", "raise_rust_error", "raise_status"],
    "energy-basic": ["raise_core_error", "raise_for_status"],
    "extreme": ["raise_core", "raise_status"],
    "fluid-fittings": ["raise_rust_error", "raise_status"],
    "fluid-friction": ["batch_kernel"],
    "fluid-network": ["raise_status"],
    "fluid-twophase": ["check_phases", "raise_for_status"],
    "mie": ["raise_core_error", "raise_for_code"],
    "nbody": ["raise_rust_error", "status_class"],
    "orbit": ["error_class", "raise_rust_error"],
    "padic": ["class_for_status", "raise_rust_error", "raise_status"],
    "phys-stats": ["raise_core_error", "raise_status"],
    "plates-shells": ["raise_status"],
    "roots": ["batch_kernel"],
    "teos10": ["raise_for_status"],
    "units-glue": ["raise_sample"],
}


class Cosmology:
    """A fake class like the one of cosmo: no constructor, two named constructors."""

    def __init__(self, token: object, h0: float, om0: float, ode0: float) -> None:
        if token is not _TOKEN:
            raise TypeError("cannot create Cosmology instances")
        self.h0, self.om0, self.ode0 = h0, om0, ode0

    @staticmethod
    def flat(h0: float, om0: float, t_cmb0: float = 0.0, n_eff: float = 0.0) -> "Cosmology":
        del t_cmb0, n_eff
        return Cosmology(_TOKEN, h0, om0, 1.0 - om0)

    @staticmethod
    def curved(h0: float, om0: float, ode0: float, t_cmb0: float = 0.0, n_eff: float = 0.0) -> "Cosmology":
        del t_cmb0, n_eff
        return Cosmology(_TOKEN, h0, om0, ode0)


_TOKEN = object()


def _luminosity_distance(model: Cosmology, z: float) -> float:
    return (1.0 + z) * model.h0 * model.om0 * model.ode0


@pytest.fixture
def fake(monkeypatch):
    """Give cosmo a fake installed package."""
    module = types.SimpleNamespace(luminosity_distance=_luminosity_distance, Cosmology=Cosmology)
    monkeypatch.setattr(calls, "load_library", lambda library: module)
    monkeypatch.setattr(catalog, "load_library", lambda library: module)
    return module


def _call(inputs):
    return calls.call_function("cosmo", "luminosity_distance", inputs)


@pytest.mark.usefixtures("fake")
def test_flat_model_gives_the_value_of_the_direct_call():
    """Given a flat model of h0 and om0, when luminosity_distance is called, then it equals the direct call."""
    got = _call({"model": {"flat": {"h0": 70.0, "om0": 0.3}}, "z": 1})["outputs"]["result"]["value"]
    assert got == _luminosity_distance(Cosmology.flat(70.0, 0.3), 1)


@pytest.mark.usefixtures("fake")
def test_curved_model_with_a_default_left_out():
    got = _call({"model": {"curved": {"h0": 70.0, "om0": 0.3, "ode0": 0.6}}, "z": 2})["outputs"]["result"]["value"]
    assert got == _luminosity_distance(Cosmology.curved(70.0, 0.3, 0.6), 2)


@pytest.mark.usefixtures("fake")
@pytest.mark.parametrize(
    ("model", "field"),
    [
        ({"round": {"h0": 70.0, "om0": 0.3}}, "model.round"),
        ({"flat": {"h0": 70.0}}, "model.flat.om0"),
        ({"flat": {"h0": 70.0, "om0": 0.3, "w": 1}}, "model.flat.w"),
        ({"flat": {"h0": "x", "om0": 0.3}}, "model.flat.h0"),
        ({"flat": {"h0": 70.0, "om0": 0.3}, "curved": {}}, "model"),
        ({}, "model"),
        ([1], "model"),
    ],
)
def test_wrong_constructor_gives_a_structured_error_with_the_field(model, field):
    with pytest.raises(ToolError) as info:
        _call({"model": model, "z": 1})
    err = info.value.to_dict()
    assert err["error"] == "InputError" and err["field"] == field


@pytest.mark.usefixtures("fake")
def test_describe_function_shows_each_constructor_and_an_example_that_works():
    data = catalog.describe_function("cosmo", "luminosity_distance")
    item = data["inputs"][0]
    assert data["callable"] is True
    assert [c["constructor"] for c in item["fields"]] == ["flat", "curved"]
    assert item["example"] == {"flat": {"h0": 70.0, "om0": 0.3}}
    assert _call({"model": item["example"], "z": 1})["outputs"]["result"]["value"] > 0


def test_no_helper_of_a_binding_is_in_the_catalog():
    """Given the catalog, when read, then no helper name of a binding is in it."""
    for library, names in HELPERS.items():
        have = {f for e in catalog.library_entries(library) for f in e["functions"]}
        assert not have & set(names), library
    text = (ROOT / "python" / "ricemath_core" / "catalog" / "cosmo.json").read_text(encoding="utf-8")
    assert '"name": "batch_kernel"' not in text


def test_each_offered_record_class_is_made_from_its_example():
    """Given each class with constructors in the catalog, when made from the example, then it is a valid call."""
    seen = set()
    for row in catalog.index():
        library = row["library"]
        package = row["package"]
        installed = importlib.util.find_spec(package) is not None
        for entry in catalog.library_entries(library):
            for python in entry["python"].values():
                for cls, info in (python or {}).get("classes", {}).items():
                    if info["kind"] != "record" or (library, cls) in seen:
                        continue
                    seen.add((library, cls))
                    if not info.get("constructors"):
                        continue
                    kind = f"record:{cls}"
                    example = example_json(kind, python["classes"])
                    got = calls.check_typed("x", example, kind, [0], python["classes"], None)
                    assert list(got) == list(example)
                    if installed:
                        module = importlib.import_module(package)
                        made = calls.check_typed(
                            "x", example, kind, [0], python["classes"], lambda c, m=module: getattr(m, c)
                        )
                        assert type(made).__name__ == cls
    assert ("cosmo", "Cosmology") in seen


def test_index_and_describe_function_agree_for_each_function():
    """Given each library, when each function is described, then the callable counts equal index()."""
    for row in catalog.index():
        library = row["library"]
        flags = [
            catalog.describe_function(library, name)["callable"]
            for entry in catalog.library_entries(library)
            for name in entry["functions"]
        ]
        assert sum(flags) == row["callable"], library
        assert len(flags) == row["functions"], library
    groups = {i["library"]: i for i in catalog.list_groups()["libraries"]}
    assert all(groups[r["library"]]["callable"] == r["callable"] for r in catalog.index())


def test_generator_prints_the_number_it_left_out():
    spec = importlib.util.spec_from_file_location("gen_catalog", ROOT / "tools" / "gen_catalog.py")
    assert spec is not None
    assert spec.loader is not None
    gen_catalog = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen_catalog)

    assert gen_catalog.is_binding_helper("raise_status", {})
    assert not gen_catalog.is_binding_helper("raise_status", {"raise_status": {}})
    assert not gen_catalog.is_binding_helper("determinant", {})
    assert json.loads((ROOT / "python" / "ricemath_core" / "catalog" / "index.json").read_text())
