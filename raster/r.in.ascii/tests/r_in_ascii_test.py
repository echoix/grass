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


@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("a" * 100 + ": 1", "longer than 99 characters"),
        ("north: " + "9" * 100, "longer than 99 characters"),
        ("north:" + " " * 1016 + "4299000", "line is too long"),
    ],
    ids=["long_label", "long_value", "long_line"],
)
def test_overlong_header_line_is_rejected(session, line, message):
    """A header line, label or value which would be cut is rejected."""
    tools = Tools(session=session, errors="ignore", consistent_return_value=True)
    tools.g_region(n=3, s=0, e=3, w=0, rows=3, cols=3)
    text = f"{line}\nnorth: 3\nsouth: 0\neast: 3\nwest: 0\nrows: 3\ncols: 3\n"
    text += "1 2 3\n" * 3

    result = tools.r_in_ascii(input=io.StringIO(text), output="ascii", type="CELL")

    assert result.returncode != 0
    assert message in result.stderr


def test_longest_header_value_is_accepted(session):
    """A header value of 99 characters is read in full."""
    tools = Tools(session=session)
    tools.g_region(n=3, s=0, e=3, w=0, rows=3, cols=3)
    north = "3".rjust(99, "0")
    text = f"north: {north}\nsouth: 0\neast: 3\nwest: 0\nrows: 3\ncols: 3\n"
    text += "1 2 3\n" * 3

    tools.r_in_ascii(input=io.StringIO(text), output="ascii_long", type="CELL")

    assert tools.r_info(map="ascii_long", format="json")["north"] == 3
