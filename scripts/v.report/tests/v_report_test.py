# SPDX-FileCopyrightText: GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Behavior tests for v.report."""

import math
import os
from collections.abc import Iterator
from io import StringIO

import pytest

import grass.script as gs
from grass.tools import ToolError, Tools


def test_area_with_table(session):
    """Area report includes attribute columns and area values for all grid cells."""
    tools = Tools(session=session)
    lines = tools.v_report(map="grid", option="area").text.strip().splitlines()

    assert lines[0].split("|") == ["cat", "row", "col", "rown", "coln", "area"]
    assert len(lines) == 5
    for row in lines[1:]:
        fields = row.split("|")
        assert len(fields) == 6
        assert float(fields[-1]) == pytest.approx(2500.0)


def test_area_percent_and_no_header(session):
    """Percent units and -c flag omit the header and compute equal shares."""
    tools = Tools(session=session)
    lines = (
        tools.v_report(
            map="grid",
            option="area",
            units="percent",
            flags="c",
        )
        .text.strip()
        .splitlines()
    )

    assert len(lines) == 4
    assert not lines[0].startswith("cat|")
    for row in lines:
        assert float(row.split("|")[-1]) == pytest.approx(25.0)


def test_points_coor_without_table(session):
    """Coordinate report works on a vector map without an attribute table."""
    tools = Tools(session=session)
    lines = tools.v_report(map="points", option="coor").text.strip().splitlines()

    assert lines[0].split("|") == ["cat", "x", "y", "z"]
    assert len(lines) == 3

    rows = [row.split("|") for row in lines[1:]]
    assert int(rows[0][0]) == 1
    assert float(rows[0][1]) == pytest.approx(10.0)
    assert float(rows[0][2]) == pytest.approx(20.0)
    assert int(rows[1][0]) == 2
    assert float(rows[1][1]) == pytest.approx(30.0)
    assert float(rows[1][2]) == pytest.approx(40.0)


def test_line_length_without_table(session):
    """Length report works on a line map without an attribute table."""
    tools = Tools(session=session)
    lines = tools.v_report(map="line", option="length").text.strip().splitlines()

    assert lines[0].split("|") == ["cat", "length"]
    assert len(lines) == 2
    fields = lines[1].split("|")
    assert int(fields[0]) == 1
    assert float(fields[1]) == pytest.approx(math.sqrt(2.0) * 100.0, rel=1e-6)


def test_missing_vector_map_fails(session):
    """Reporting on a nonexistent vector map raises ToolError."""
    tools = Tools(session=session)
    with pytest.raises(ToolError):
        tools.v_report(map="nonexistent_map", option="area")


def test_missing_key_column_fails(session):
    """Reporting fails cleanly when the connected table lacks the key column."""
    tools = Tools(session=session)
    tools.g_copy(vector=("grid", "grid_bad_key"))
    tools.v_db_connect(
        map="grid_bad_key",
        table="grid_bad_key",
        key="row",
        flags="o",
    )
    tools.db_execute(sql='ALTER TABLE grid_bad_key DROP COLUMN "row"')
    with pytest.raises(ToolError, match="no key column"):
        tools.v_report(map="grid_bad_key", option="area")


@pytest.mark.parametrize(
    ("vector_map", "option"),
    [("grid", "area"), ("points", "coor")],
)
def test_no_resource_warnings_in_subprocess(session, vector_map, option):
    """Subprocess execution emits no ResourceWarning for table or tableless maps."""
    env = {**session.env, "PYTHONWARNINGS": "always::ResourceWarning"}
    tools = Tools(env=env, capture_stderr=True)
    result = tools.v_report(map=vector_map, option=option)
    assert "ResourceWarning" not in (result.stderr or "")


@pytest.fixture(scope="module")
def percent_tools(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Tools]:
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


def test_percent_with_category_without_feature(percent_tools: Tools) -> None:
    """Each percentage stays in the row of its own category."""
    result = percent_tools.v_report(map="lines", option="length", units="percent")
    assert result.text.splitlines()[1:] == ["2||25.0", "3||75.0"]


def test_percent_of_zero_total(percent_tools: Tools) -> None:
    """A total of zero gives zero percent instead of a division error."""
    result = percent_tools.v_report(
        map="point", option="length", units="percent", flags="c"
    )
    assert result.text.split("|")[-1] == "0.0"


def test_percent_with_feature_without_record(percent_tools: Tools) -> None:
    """A feature without a table record keeps its percentage with -d"""
    percent_tools.g_copy(vector="lines,unrecorded")
    percent_tools.db_execute(sql="DELETE FROM unrecorded WHERE cat = 2")

    result = percent_tools.v_report(
        map="unrecorded", option="length", units="percent", flags="d"
    )

    assert sorted(result.text.splitlines()[1:]) == ["2||25.0", "3||75.0"]
