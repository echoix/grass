# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of v.report with units=percent"""

import os
from collections.abc import Iterator
from io import StringIO

import pytest

import grass.script as gs
from grass.tools import Tools


@pytest.fixture(scope="module")
def tools(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Tools]:
    """Session with a map whose table has a category without a feature."""
    project = tmp_path_factory.mktemp("v_report_percent") / "project"
    gs.create_project(project, epsg="3358")
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.v_in_ascii(
            input=StringIO("L 2 1\n0 0\n10 0\n1 2\nL 2 1\n0 1\n30 1\n1 3\n"),
            output="lines",
            format="standard",
            flags="n",
        )
        tools.v_db_addtable(map="lines", columns="name text")
        tools.db_execute(sql="INSERT INTO lines (cat, name) VALUES (1, 'no feature')")
        tools.v_in_ascii(input=StringIO("0|0\n"), output="point")
        yield tools


def test_percent_with_category_without_feature(tools: Tools) -> None:
    """Each percentage stays in the row of its own category."""
    result = tools.v_report(map="lines", option="length", units="percent")
    assert result.text.splitlines()[1:] == ["2||25.0", "3||75.0"]


def test_percent_of_zero_total(tools: Tools) -> None:
    """A total of zero gives zero percent instead of a division error."""
    result = tools.v_report(map="point", option="length", units="percent", flags="c")
    assert result.text.split("|")[-1] == "0.0"
