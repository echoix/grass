# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of r3.in.ascii"""

import os
from collections.abc import Iterator
from io import StringIO
from pathlib import Path

import pytest

import grass.script as gs
from grass.tools import Tools
from grass.tools.session_tools import ToolError

HEADER = """version: grass7
order: nsbt
north: 2
south: 0
east: 2
west: 0
top: 1
bottom: 0
rows: 2
cols: 2
levels: 1
"""


@pytest.fixture
def session_tools(tmp_path: Path) -> Iterator[Tools]:
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        yield Tools(session=session)


def import_values(tools: Tools, values: str, **kwargs: bool) -> None:
    tools.r3_in_ascii(input=StringIO(HEADER + values), output="imported", **kwargs)


def test_failed_import_keeps_existing_map(session_tools: Tools) -> None:
    """A failed import with overwrite does not replace the map with a partial one"""
    import_values(session_tools, "1 2\n3 4\n")

    with pytest.raises(ToolError, match="read failed"):
        import_values(session_tools, "5 6\n7 x\n", overwrite=True)

    info = session_tools.r3_info(map="imported", flags="r", format="shell").keyval
    assert (info["min"], info["max"]) == (1, 4)


def test_failed_import_creates_no_map(session_tools: Tools) -> None:
    with pytest.raises(ToolError, match="read failed"):
        import_values(session_tools, "1 2\n3 x\n")

    assert not session_tools.g_list(type="raster_3d", format="json").json


def test_failed_import_leaves_no_temporary_files(
    session_tools: Tools, tmp_path: Path
) -> None:
    """Neither the data file nor the tile cache file is left behind"""
    # Read from a file: the copy which r3.in.ascii makes of standard input
    # is a temporary file which Windows does not delete.
    ascii_file = tmp_path / "input.txt"
    ascii_file.write_text(HEADER + "1 2\n3 x\n")

    with pytest.raises(ToolError, match="read failed"):
        session_tools.r3_in_ascii(input=ascii_file, output="imported")

    temporary = tmp_path / "project" / "PERMANENT" / ".tmp"
    assert not [path for path in temporary.rglob("*") if path.is_file()]
