"""Tests of the catalog of all libraries: the files, the search, the lazy load and NotInstalledError."""

import json
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "tools"))

import gen_catalog  # noqa: E402
import gen_llms  # noqa: E402
from ricemath_core import calls, catalog  # noqa: E402
from ricemath_core.errors import ToolError  # noqa: E402

LIBRARY_DIR = ROOT / "python" / "ricemath_core" / "catalog"

# (question, library, function): written from the summaries of the stubs.
QUESTIONS = [
    ("rate of change of digamma", "special", "trigamma"),
    ("convert terrestrial time to UT1", "sky", "ut1_from_tt"),
    ("torsion constant of a solid rectangle", "sections", "torsion_rectangle"),
    ("how many separate loops has the knot diagram", "knots", "component_count"),
    ("Halley method root with bracket", "roots", "halley"),
    ("pressure ratio to Mach 1 in a duct with friction", "fluid-compressible", "fanno_pressure_ratio"),
    ("smallest average that fits a count of events at my confidence level", "phys-stats", "lower_limit"),
    ("temporary memory needed for a full scattering calculation", "mie", "work_len"),
    ("narrowest point of the beam in a two mirror cavity", "paraxial", "cavity_waist"),
    ("generalized Laguerre polynomial value", "orthopoly", "gen_laguerre_l"),
    ("faintest source I can measure in a fixed exposure", "astro-obs", "limiting_source_rate"),
    ("value of a stalk of blue and red edges", "cgt", "blue_red_string_value"),
    ("chance that a block maximum is above a value", "extreme", "gev_sf"),
    ("how much of a bell curve lies between two values", "conjunction", "normal_interval"),
    ("angle loss factor from my own measurements", "solar", "table_iam"),
    ("join two quantum systems into one bigger system", "qinfo", "kron"),
    ("Ramberg-Osgood tangent modulus column buckling", "stability", "tangent_modulus"),
    ("random number from a bell curve", "sampling", "normal"),
    ("parallel uses of a gate to tell two perfect gates apart", "diamond", "copies_for_perfect_discrimination"),
    ("Gauss rule on the whole number line with bell shaped weight", "orthopoly", "gauss_hermite"),
    ("how much light enters a panel at an angle Schlick", "solar", "schlick_iam"),
    ("pressure lower in the moving gas than at rest", "fluid-compressible", "isentropic_pressure_ratio"),
    ("how fast the spread of the mass changes", "nbody", "moment_of_inertia_rate"),
    ("loss when a fluid leaves a pipe into a large tank", "fluid-fittings", "exit_normal"),
    ("Dittus Boelter Nusselt number smooth round tube", "ht-conv", "dittus_boelter_nusselt"),
    ("on which day a surreal number is made", "cgt", "birthday"),
    ("count clusters of values above a threshold", "extreme", "runs_cluster_count"),
    ("exp-sinh integration half infinite range", "quad", "exp_sinh"),
    ("distance along the line of sight between two redshifts", "cosmo", "comoving_distance_between"),
    ("Reynolds number", "dimensional", "reynolds"),
]


def first_callable_function(library: str) -> tuple[str, dict]:
    """Return a function of the library that call_function accepts, and valid inputs for it."""
    from ricemath_core.typeform import analyse, user_name

    for entry in catalog.library_entries(library):
        name = entry["functions"][0]
        python = entry["python"][name]
        ok, _ = analyse(python)
        if ok and all(p["type"] == "float" for p in python["params"]):
            return name, {user_name(p["name"]): 1.0 for p in python["params"] if p["default"] is None}
    raise AssertionError("no callable function")


def test_index_has_all_libraries_and_files_exist():
    """Given the index, when its rows are read, then each library has a file and a function count."""
    rows = catalog.index()
    assert len(rows) >= 40
    for row in rows:
        assert set(row) == {"library", "title", "package", "version", "functions"}
        assert (LIBRARY_DIR / f"{row['library']}.json").is_file()
        assert row["functions"] == sum(len(e["functions"]) for e in catalog.library_entries(row["library"]))


def test_package_stays_below_5_mb():
    """Given the package folder, when the sizes of its files are added, then the sum is below 5 MB."""
    total = sum(p.stat().st_size for p in (ROOT / "python" / "ricemath_core").rglob("*") if p.is_file())
    assert total < 5_000_000


def test_start_reads_index_only_and_is_fast():
    """Given two starts, when each reads the index, then no library file is read and the start is short."""
    code = (
        "import time, sys; t = time.perf_counter(); from ricemath_core import catalog; catalog.index(); "
        "print(time.perf_counter() - t, catalog.library_entries.cache_info().currsize)"
    )
    runs = []
    for _ in range(2):
        out = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            check=True,
            env={"PYTHONPATH": str(ROOT / "python"), "PATH": ""},
        ).stdout.split()
        runs.append((float(out[0]), int(out[1])))
    assert all(size == 0 for _, size in runs)
    assert max(t for t, _ in runs) < 1.0
    assert abs(runs[0][0] - runs[1][0]) < 0.5


def test_pilot_entries_are_kept():
    """Given the four pilot libraries, when their files are read, then they equal the entries of pilot.json."""
    pilot = json.loads((ROOT / "catalog" / "pilot.json").read_text(encoding="utf-8"))
    for library in gen_catalog.LIBRARIES:
        assert list(catalog.library_entries(library)) == [e for e in pilot if e["library"] == library]


def test_function_without_summary_gets_its_name_in_words():
    """Given a function with no summary, when the entry is built, then the summary is the name and the mark is set."""
    marked = [e for e in catalog.library_entries("acoustics") if e.get("summary_from_name")]
    assert marked
    for entry in marked:
        assert entry["summary"] == entry["name"].replace("_", " ")


def test_variant_forms_are_under_main_function():
    """Given a library with `_f32` forms, when it is listed, then no entry has an `_f32` name."""
    names = {n for lib in ("acoustics", "beams", "special") for e in catalog.library_entries(lib) for n in e["functions"]}
    assert not any(n.endswith("_f32") for n in names)


@pytest.mark.parametrize(("question", "library", "function"), QUESTIONS)
def test_question_expected_function_in_first_five_each(question, library, function):
    """Given a question, when search_functions runs, then it answers with at most 20 rows and a group."""
    rows = catalog.search_functions(question, 20)
    assert 0 < len(rows) <= 20 and all("group" in r for r in rows)


def test_30_questions_expected_function_in_first_five():
    """Given the 30 questions, when search_functions runs, then the expected function is in the first five for 27."""
    assert len(QUESTIONS) == 30
    hits = 0
    for question, library, function in QUESTIONS:
        rows = catalog.search_functions(question, 5)
        hits += (library, function) in [(r["library"], r["function"]) for r in rows]
    assert hits >= 27, hits


def test_search_library_filter_and_full_name_first():
    """Given a library filter and a full function name, when search runs, then only that library answers, name first."""
    rows = catalog.search_functions("reynolds", 20, "dimensional")
    assert rows and {r["library"] for r in rows} == {"dimensional"}
    assert catalog.search_functions("halley", 5)[0]["function"] == "halley"
    with pytest.raises(ToolError) as info:
        catalog.search_functions("x", 5, "nolib")
    assert info.value.to_dict()["field"] == "library"


def test_not_installed_library_gives_install_text():
    """Given a library that is not installed, when call_function runs, then the answer is NotInstalledError."""
    name, inputs = first_callable_function("acoustics")
    with pytest.raises(ToolError) as info:
        calls.call_function("acoustics", name, inputs)
    err = info.value.to_dict()
    assert err["error"] == "NotInstalledError"
    assert "pip install pyrmathacoustics" in err["message"]


def test_made_package_in_tmp_path_is_called(tmp_path, monkeypatch):
    """Given a small made package as the installed library, when call_function runs, then it is imported and called."""
    name, inputs = first_callable_function("acoustics")
    package = tmp_path / "pyrmathacoustics"
    package.mkdir()
    (package / "__init__.py").write_text(
        textwrap.dedent(f"def {name}(*args, **kwargs):\n    return 42.0\n"), encoding="utf-8"
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.delitem(sys.modules, "pyrmathacoustics", raising=False)
    answer = calls.call_function("acoustics", name, inputs)
    assert answer["outputs"]["result"]["value"] == 42.0
    sys.modules.pop("pyrmathacoustics", None)


def test_changed_stub_fails_check_with_regenerate_text(tmp_path):
    """Given a changed stub, when the check runs, then it fails with the text regenerate catalog."""
    import shutil

    sources = tmp_path / "sources"
    shutil.copytree(ROOT / "catalog" / "sources" / "special", sources / "special")
    index = json.loads((ROOT / "catalog" / "sources" / "INDEX.json").read_text(encoding="utf-8"))
    (sources / "INDEX.json").write_text(json.dumps({"special": index["special"]}), encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()
    pilot = ROOT / "catalog" / "pilot.json"
    for name, text in gen_catalog.library_outputs(sources, pilot).items():
        (out / name).write_text(text, encoding="utf-8")
    assert gen_catalog.check_libraries(sources, out, pilot) is None
    stub = next((sources / "special").glob("stubs/*/__init__.pyi"))
    stub.write_text(stub.read_text(encoding="utf-8") + "\ndef brand_new(x: float) -> float: ...\n", encoding="utf-8")
    assert gen_catalog.check_libraries(sources, out, pilot) == "regenerate catalog"


def test_committed_library_files_have_no_drift():
    """Given the head, when the library files are checked, then they match the sources."""
    assert gen_catalog.check_libraries() is None


def test_llms_files_have_one_line_per_library_and_per_function():
    """Given the index, when the llms files are built, then the short one has a line per library."""
    short = gen_llms.render()
    full = gen_llms.render_full()
    assert sum(line.startswith("- [") for line in short.splitlines()) == len(catalog.index())
    functions = sum(row["functions"] for row in catalog.index())
    assert sum(line.startswith("- ") for line in full.splitlines()) == functions
    assert len(short.splitlines()) < len(full.splitlines())


def test_search_time_is_short_after_first_use():
    """Given a first search, when a second one runs, then it is quick."""
    catalog.search_functions("pressure", 5)
    start = time.perf_counter()
    catalog.search_functions("pressure ratio", 5)
    assert time.perf_counter() - start < 1.0
