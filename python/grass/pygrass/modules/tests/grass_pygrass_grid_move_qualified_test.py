# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test GridModule with move="""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import pytest

import grass.script as gs
from grass.pygrass.modules.grid import GridModule
from grass.tools import Tools

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path


@pytest.fixture
def tools(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[Tools]:
    """Session with an elevation raster in PERMANENT"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        # GridModule reads the session from os.environ.
        for name, value in session.env.items():
            monkeypatch.setenv(name, value)
        tools = Tools()
        tools.g_region(n=10, s=0, e=10, w=0, res=1)
        tools.r_mapcalc(expression="elevation = row()")
        yield tools


def test_move_qualified_input(tools: Tools, tmp_path: Path) -> None:
    """An input with a mapset name is read from its copy"""
    tools.g_mapset(flags="c", mapset="work")
    tools.g_region(n=10, s=0, e=10, w=0, res=1)
    grid = GridModule(
        "r.slope.aspect",
        elevation="elevation@PERMANENT",
        slope="slope",
        processes=2,
        move=str(tmp_path / "moved" / "project"),
    )

    grid.run()

    assert tools.r_univar(map="slope", format="json")["n"] > 0


def test_move_same_name_in_two_mapsets(tools: Tools, tmp_path: Path) -> None:
    """Copies of maps with the same name would replace each other"""
    tools.g_mapset(flags="c", mapset="work")
    tools.g_region(n=10, s=0, e=10, w=0, res=1)
    tools.r_mapcalc(expression="elevation = 100")

    with pytest.raises(ValueError, match="different mapsets"):
        GridModule(
            "r.mapcalc.simple",
            expression="A + B",
            a="elevation@PERMANENT",
            b="elevation@work",
            output="total",
            processes=2,
            move=str(tmp_path / "moved" / "project"),
        )
