"""Build the package ricemath (folder python-name/) offline and check its metadata.

It uses no network. The build needs setuptools in the Python that runs it, or in python3 of the system.
"""

import shutil
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _builder() -> str:
    """Return a Python command that has setuptools and wheel."""
    for cand in (sys.executable, shutil.which("python3") or "", "/usr/bin/python3"):
        if (
            cand
            and subprocess.run([cand, "-c", "import setuptools, wheel"], capture_output=True, check=False).returncode
            == 0
        ):
            return cand
    raise SystemExit("FAILED: no Python with setuptools and wheel to build python-name/")


def problems(root: Path) -> list[str]:
    """Return the list of faults of python-name/ against python/; empty when it is right."""
    out: list[str] = []
    name = tomllib.loads((root / "python-name" / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    main = tomllib.loads((root / "python" / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    if name["name"] != "ricemath":
        out.append("name is not ricemath")
    if name["version"] != main["version"]:
        out.append("version differs from python/pyproject.toml")
    if name["dependencies"] != [f"{main['name']}=={main['version']}"]:
        out.append("the only dependency must be the package of python/ with the same version")
    if name.get("scripts") != {"ricemath": "ricemath_core.cli:entry"}:
        out.append("the command ricemath is missing")
    if sorted(p.name for p in (root / "python-name").iterdir()) != ["README.md", "pyproject.toml"]:
        out.append("python-name/ must hold only pyproject.toml and README.md")
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "src"
        shutil.copytree(root / "python-name", src)
        dist = Path(tmp) / "dist"
        cmd = [
            _builder(),
            "-m",
            "pip",
            "wheel",
            "--no-build-isolation",
            "--no-deps",
            "--no-index",
            "-w",
            str(dist),
            str(src),
        ]
        run = subprocess.run(cmd, capture_output=True, text=True, check=False)
        wheels = list(dist.glob("*.whl"))
        if run.returncode or len(wheels) != 1:
            return out + ["the wheel does not build: " + run.stderr[-400:]]
        with zipfile.ZipFile(wheels[0]) as z:
            names = z.namelist()
            meta = next(z.read(n).decode() for n in names if n.endswith("METADATA"))
            entry = next(z.read(n).decode() for n in names if n.endswith("entry_points.txt"))
        if any(n.endswith((".py", ".so", ".json")) for n in names):
            out.append("the wheel holds code or data files")
        requires = [line for line in meta.splitlines() if line.startswith("Requires-Dist:")]
        if requires != [f"Requires-Dist: {main['name']}=={main['version']}"]:
            out.append(f"wheel dependencies are wrong: {requires}")
        if "ricemath = ricemath_core.cli:entry" not in entry:
            out.append("wheel has no command ricemath")
    return out


def main() -> int:
    """Print each fault and return 1, or return 0."""
    found = problems(ROOT)
    for item in found:
        print(f"python-name: {item}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
