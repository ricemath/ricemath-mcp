"""Make sample.db for the table tests and for docs/data-sources.md. Usage: make_sample_db.py DIRECTORY."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

PIPE_ROWS = [
    (1, 50.0, 2.0, 998.0, 0.001),
    (2, 100.0, 1.5, 998.0, 0.001),
    (3, 25.0, 3.0, 1000.0, 0.0012),
]
READINGS = [20.1, 20.3, None, 19.9, 20.2, None, 20.0]


def make_sample_db(folder: Path) -> Path:
    """Write sample.db in the folder and return its path."""
    path = Path(folder) / "sample.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE pipe (id INTEGER, diameter_mm REAL, velocity REAL, density REAL, viscosity REAL)")
    con.executemany("INSERT INTO pipe VALUES (?,?,?,?,?)", PIPE_ROWS)
    con.execute("CREATE TABLE thermometer (id INTEGER, reading REAL)")
    con.executemany("INSERT INTO thermometer VALUES (?,?)", list(enumerate(READINGS, 1)))
    con.commit()
    con.close()
    return path


if __name__ == "__main__":
    print(make_sample_db(Path(sys.argv[1])))
