# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of r3.support"""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

import grass.script as gs
from grass.tools import ToolError, Tools


@pytest.fixture
def session_tools(tmp_path: Path) -> Iterator[Tools]:
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        yield Tools(session=session)


def test_copy_categories_from_3d_raster(session_tools: Tools, tmp_path: Path) -> None:
    """Categories are copied from a 3D raster, with no 2D raster of that name"""
    session_tools.r3_mapcalc(expression="source = 1")
    session_tools.r3_mapcalc(expression="target = 1")
    grid3 = tmp_path / "project" / "PERMANENT" / "grid3"
    # There is no tool to set categories of a 3D raster, so write the file.
    (grid3 / "source" / "cats").write_text(
        "# 1 categories\nTitle\n\n0.00 0.00 0.00 0.00\n1:forest\n"
    )

    session_tools.r3_support(map="target", raster="source")

    assert "1:forest" in (grid3 / "target" / "cats").read_text()


def test_failed_category_write_is_reported(
    session_tools: Tools, tmp_path: Path
) -> None:
    session_tools.r3_mapcalc(expression="source = 1")
    session_tools.r3_mapcalc(expression="target = 1")
    grid3 = tmp_path / "project" / "PERMANENT" / "grid3"
    (grid3 / "source" / "cats").write_text(
        "# 1 categories\nTitle\n\n0.00 0.00 0.00 0.00\n1:forest\n"
    )
    # A directory in the place of the file makes the write fail.
    (grid3 / "target" / "cats").unlink(missing_ok=True)
    (grid3 / "target" / "cats").mkdir()

    with pytest.raises(ToolError, match="Unable to write category file"):
        session_tools.r3_support(map="target", raster="source")
