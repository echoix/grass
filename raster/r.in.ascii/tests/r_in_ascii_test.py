# SPDX-License-Identifier: GPL-2.0-or-later
import io
import os

import pytest

import grass.script as gs
from grass.tools import Tools

INPUT_FROM_STDIN = """north: 4299000.00
south: 4247000.00
east: 528000.00
west: 500000.00
rows: 10
cols: 15
null: -9999

1 2 3 4 5 6 7 8 9 10 11 12 13 14 15
1 2 3 4 5 6 7 8 9 10 11 12 13 14 15
1 2 3 4 5 6 7 8 9 10 11 12 13 14 15
1 2 3 4 5 6 7 8 9 10 11 12 13 14 15
1 2 3 4 5 6 7 8 9 10 11 12 13 14 15
1 2 3 4 5 6 7 8 9 10 11 12 13 14 15
1 2 3 4 5 6 7 8 9 10 11 12 13 14 15
1 2 3 4 5 6 7 8 9 10 11 12 13 14 15
1 2 3 4 5 6 7 8 9 10 11 12 13 14 15
1 2 3 4 5 6 7 8 9 10 11 12 13 14 15"""

INPUT_FROM_FILE = """north: 220542
south: 220528
east: 638492
west: 638478
rows: 7
cols: 7
3 2 5 3 5 3 4
1 4 5 5 5 * 4
2 1 * 3 5 5 2
4 2 4 4 4 5 4
4 4 2 * 5 2 4
1 2 1 1 2 2 2
5 4 1 2 3 4 2
"""


@pytest.fixture
def session(tmp_path):
    """An isolated GRASS session with no maps."""
    project = tmp_path / "r_in_ascii_project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        yield session


def test_read_ascii_from_stdin(session):
    """Load an ASCII grid from stdin; the declared null= value matches no cell."""
    tools = Tools(session=session)
    tools.g_region(
        n=4299000.00, s=4247000.00, e=528000.00, w=500000.00, rows=10, cols=15
    )

    tools.r_in_ascii(input=io.StringIO(INPUT_FROM_STDIN), output="ascii", type="CELL")

    info = tools.r_info(map="ascii", format="json")
    assert info["min"] == 1
    assert info["max"] == 15

    univar = tools.r_univar(map="ascii", format="json")
    assert univar["null_cells"] == 0


def test_read_ascii_with_null_character(session):
    """A bare * marks a cell as NULL (three cells here)."""
    tools = Tools(session=session)
    tools.g_region(n=220542, s=220528, e=638492, w=638478, rows=7, cols=7)

    tools.r_in_ascii(input=io.StringIO(INPUT_FROM_FILE), output="ascii", type="CELL")

    info = tools.r_info(map="ascii", format="json")
    assert info["min"] == 1
    assert info["max"] == 5

    univar = tools.r_univar(map="ascii", format="json")
    assert univar["null_cells"] == 3


@pytest.mark.parametrize(("last_value", "datatype"), [("1", "CELL"), ("1.5", "DCELL")])
def test_type_detection_in_large_file(session, tmp_path, last_value, datatype):
    """Without a type, detect it from data longer than the 8192-byte scan buffer."""
    values = ["1"] * 10000
    values[-1] = last_value
    ascii_file = tmp_path / "grid.txt"
    ascii_file.write_text(
        "north: 100\nsouth: 0\neast: 100\nwest: 0\nrows: 100\ncols: 100\n"
        + " ".join(values)
        + "\n"
    )
    tools = Tools(session=session)

    tools.r_in_ascii(input=ascii_file, output="ascii")

    info = tools.r_info(map="ascii", format="json")
    assert info["datatype"] == datatype


@pytest.mark.parametrize("cols", [695, 700, 705, 715, 720, 725])
def test_type_detection_ignores_header(session, cols):
    """A decimal point in the header does not make an integer grid DCELL."""
    text = f"north: 1.5\nsouth: 0.5\neast: {cols}.5\nwest: 0.5\nrows: 1\ncols: {cols}\n"
    text += "1 " * cols + "\n"
    tools = Tools(session=session)

    tools.r_in_ascii(input=io.StringIO(text), output="ascii")

    assert tools.r_info(map="ascii", format="json")["datatype"] == "CELL"


@pytest.mark.parametrize(
    ("value", "datatype"),
    [("1e-3", "DCELL"), ("25E-1", "DCELL"), ("2E5", "CELL"), ("-3e+2", "CELL")],
)
def test_type_detection_of_exponent(session, value, datatype):
    """Only a negative exponent gives a value which needs floating point"""
    tools = Tools(session=session)
    text = f"north: 1\nsouth: 0\neast: 2\nwest: 0\nrows: 1\ncols: 2\n1 {value}\n"

    tools.r_in_ascii(input=io.StringIO(text), output="ascii")

    assert tools.r_info(map="ascii", format="json")["datatype"] == datatype
