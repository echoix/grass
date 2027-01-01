# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test reading long lines of coordinates from standard input"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import pytest

import grass.script as gs
from grass.exceptions import CalledModuleError
from grass.tools import Tools

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path


@pytest.fixture(scope="module")
def tools(tmp_path_factory: pytest.TempPathFactory) -> Generator[Tools]:
    """Session with a raster map"""
    project: Path = tmp_path_factory.mktemp("r_what") / "test"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(n=1, s=0, e=1, w=0, res=1)
        tools.r_mapcalc(expression="ones = 1")
        yield tools


def test_long_line_is_an_error(tools: Tools) -> None:
    """A line which does not fit the buffer is not read as two points"""
    line = "0.5 0.5 " + "a" * 1100 + "\n"

    with pytest.raises(CalledModuleError, match="too long"):
        tools.run_cmd(["r.what", "map=ones"], input=line)


def test_last_line_without_newline(tools: Tools) -> None:
    """A final line does not need a newline"""
    result = tools.run_cmd(["r.what", "map=ones"], input="0.5 0.5")

    assert result.text == "0.5|0.5||1"


@pytest.mark.parametrize("end", ["", "\n"])
def test_line_which_just_fits(tools: Tools, end: str) -> None:
    """A line of 1023 characters is accepted, with or without a newline"""
    line = "0.5" + " " * 1017 + "0.5" + end

    result = tools.run_cmd(["r.what", "map=ones"], input=line)

    assert result.text == "0.5|0.5||1"
