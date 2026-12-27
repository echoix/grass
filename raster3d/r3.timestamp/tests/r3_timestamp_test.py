# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of r3.timestamp"""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

import grass.script as gs
from grass.tools import ToolError, Tools


@pytest.fixture
def other_mapset_tools(tmp_path: Path) -> Iterator[Tools]:
    """Tools in a mapset other than the one of the timestamped 3D raster"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.r3_mapcalc(expression="volume = 1")
        tools.r3_timestamp(map="volume", date="1 jan 2000")
        tools.g_mapset(mapset="other", flags="c")
        yield tools


@pytest.mark.parametrize("date", ["none", "3 mar 2003"])
def test_modify_in_another_mapset_is_refused(
    other_mapset_tools: Tools, date: str
) -> None:
    with pytest.raises(ToolError, match="is not in the current mapset"):
        other_mapset_tools.r3_timestamp(map="volume@PERMANENT", date=date)

    result = other_mapset_tools.r3_timestamp(map="volume@PERMANENT")
    assert result.text == "1 Jan 2000"


def test_modify_with_current_mapset_in_name(other_mapset_tools: Tools) -> None:
    other_mapset_tools.r3_mapcalc(expression="volume = 1")
    other_mapset_tools.r3_timestamp(map="volume@other", date="4 apr 2004")
    assert other_mapset_tools.r3_timestamp(map="volume").text == "4 Apr 2004"
    other_mapset_tools.r3_timestamp(map="volume@other", date="none")
    with pytest.raises(ToolError):
        other_mapset_tools.r3_timestamp(map="volume")
