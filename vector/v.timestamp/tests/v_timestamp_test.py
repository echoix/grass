# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of v.timestamp with maps from another mapset"""

import os
from collections.abc import Iterator
from io import StringIO
from pathlib import Path

import pytest

import grass.script as gs
from grass.tools import ToolError, Tools


@pytest.fixture
def tools(tmp_path: Path) -> Iterator[Tools]:
    """Tools in a mapset with a vector which also exists in PERMANENT

    The two vectors have different timestamps.
    """
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.v_in_ascii(input=StringIO("0|0\n"), output="roads")
        tools.v_timestamp(map="roads", date="1 jan 2000")
        tools.g_mapset(mapset="other", flags="c")
        tools.v_in_ascii(input=StringIO("0|0\n"), output="roads")
        tools.v_timestamp(map="roads", date="2 feb 2002")
        yield tools


def test_read_from_another_mapset(tools: Tools) -> None:
    assert tools.v_timestamp(map="roads@PERMANENT").text == "1 Jan 2000"


@pytest.mark.parametrize("date", ["none", "3 mar 2003"])
def test_modify_in_another_mapset_is_refused(tools: Tools, date: str) -> None:
    """Neither the given map nor the same-named current one is modified"""
    with pytest.raises(ToolError, match="not found in current mapset"):
        tools.v_timestamp(map="roads@PERMANENT", date=date)

    assert tools.v_timestamp(map="roads@PERMANENT").text == "1 Jan 2000"
    assert tools.v_timestamp(map="roads@other").text == "2 Feb 2002"


def test_modify_with_current_mapset_in_name(tools: Tools) -> None:
    tools.v_timestamp(map="roads@other", date="4 apr 2004")
    assert tools.v_timestamp(map="roads").text == "4 Apr 2004"
