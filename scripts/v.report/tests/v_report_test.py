# SPDX-FileCopyrightText: GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Behavior tests for v.report."""

import io
import math
import os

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


# Two areas: cat 1 is a 3x3 square (9 m2) and cat 2 is a 5x2 rectangle
# (10 m2). The smaller one is listed first, so the descending sort test has
# to reorder the rows, and 9 and 10 compared as text would not do that.
AREAS_ASCII = """\
ORGANIZATION: GRASS Test
DIGIT DATE: today
DIGIT NAME: test
MAP NAME: areas
MAP DATE: today
MAP SCALE: 1
OTHER INFO:
ZONE: 0
MAP THRESH: 0.500000
VERTI:
B 5
 0 0
 3 0
 3 3
 0 3
 0 0
C 1 1
 1.5 1.5
 1 1
B 5
 20 0
 25 0
 25 2
 20 2
 20 0
C 1 1
 22.5 1
 1 2
"""


@pytest.fixture(scope="module")
def areas_session(tmp_path_factory):
    """Session with two areas of different sizes, with and without an attribute table"""
    project = tmp_path_factory.mktemp("v_report") / "test"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as grass_session:
        tools = Tools(session=grass_session)
        tools.v_in_ascii(
            input=io.StringIO(AREAS_ASCII), output="areas", format="standard"
        )
        tools.v_db_addtable(map="areas", columns="name varchar(10)")
        tools.v_db_update(map="areas", column="name", value="small", where="cat = 1")
        tools.v_db_update(map="areas", column="name", value="large", where="cat = 2")
        tools.v_in_ascii(
            input=io.StringIO(AREAS_ASCII),
            output="areas_no_table",
            format="standard",
            flags="t",
        )
        yield grass_session


def report(session, **kwargs):
    """Run v.report and return its output as a list of lines"""
    tools = Tools(session=session)
    return tools.v_report(**kwargs).stdout.splitlines()


def test_area_hectares_with_table(areas_session):
    """Table columns are followed by the computed area, in hectares"""
    lines = report(areas_session, map="areas", option="area", units="hectares")
    assert lines[0] == "cat|name|area"
    rows = [line.split("|") for line in lines[1:]]
    assert [row[:2] for row in rows] == [["1", "small"], ["2", "large"]]
    assert [float(row[2]) for row in rows] == pytest.approx([0.0009, 0.001])


def test_sort_descending(areas_session):
    """Rows are ordered by the computed value when sort is given"""
    lines = report(
        areas_session,
        map="areas",
        option="area",
        units="meters",
        sort="desc",
        flags="c",
    )
    assert [line.split("|")[0] for line in lines] == ["2", "1"]


def test_percent(areas_session):
    """Percent is each area's share of the total area"""
    lines = report(
        areas_session, map="areas", option="area", units="percent", flags="c"
    )
    rows = [line.split("|") for line in lines]
    assert [row[:2] for row in rows] == [["1", "small"], ["2", "large"]]
    assert [float(row[-1]) for row in rows] == pytest.approx([900 / 19, 1000 / 19])


def test_coordinates(areas_session):
    """The coor option reports the centroid coordinates"""
    lines = report(areas_session, map="areas", option="coor", flags="c")
    rows = [line.split("|") for line in lines]
    coordinates = [float(v) for row in rows for v in row[2:]]
    assert coordinates == pytest.approx([1.5, 1.5, 0, 22.5, 1, 0])


def test_map_without_table(areas_session):
    """Without a table, the category is the only leading column"""
    lines = report(areas_session, map="areas_no_table", option="area", units="hectares")
    assert lines[0] == "cat|area"
    rows = [line.split("|") for line in lines[1:]]
    assert [row[0] for row in rows] == ["1", "2"]
    assert [float(row[1]) for row in rows] == pytest.approx([0.0009, 0.001])


def test_percent_without_table(areas_session):
    """Percent also works when the map has no table"""
    lines = report(
        areas_session, map="areas_no_table", option="area", units="percent", flags="c"
    )
    rows = [line.split("|") for line in lines]
    assert [row[0] for row in rows] == ["1", "2"]
    assert [float(row[1]) for row in rows] == pytest.approx([900 / 19, 1000 / 19])


def test_separator(areas_session):
    """The separator option is applied to the header and the rows"""
    lines = report(
        areas_session, map="areas", option="area", units="hectares", separator="comma"
    )
    assert lines[0] == "cat,name,area"
    assert lines[1].startswith("1,small,")
