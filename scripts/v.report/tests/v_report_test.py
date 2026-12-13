# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of v.report"""

import io
import os

import pytest

import grass.script as gs
from grass.exceptions import CalledModuleError
from grass.tools import Tools

# Two areas: cat 1 is a 10x10 square (100 m2) and cat 2 is a 20x10
# rectangle (200 m2). The smaller one is listed first, so the descending
# sort test has to reorder the rows.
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
 10 0
 10 10
 0 10
 0 0
C 1 1
 5 5
 1 1
B 5
 20 0
 40 0
 40 10
 20 10
 20 0
C 1 1
 30 5
 1 2
"""


@pytest.fixture(scope="module")
def session(tmp_path_factory):
    """Session with two areas, with and without an attribute table"""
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


def test_area_hectares_with_table(session):
    """Table columns are followed by the computed area, in hectares"""
    lines = report(session, map="areas", option="area", units="hectares")
    assert lines[0] == "cat|name|area"
    rows = [line.split("|") for line in lines[1:]]
    assert [row[:2] for row in rows] == [["1", "small"], ["2", "large"]]
    assert [float(row[2]) for row in rows] == pytest.approx([0.01, 0.02])


def test_no_header(session):
    """The -c flag omits the header line"""
    lines = report(session, map="areas", option="area", units="hectares", flags="c")
    assert len(lines) == 2
    assert lines[0].startswith("1|small|")


def test_sort_descending(session):
    """Rows are ordered by the computed value when sort is given"""
    lines = report(
        session, map="areas", option="area", units="hectares", sort="desc", flags="c"
    )
    assert [line.split("|")[0] for line in lines] == ["2", "1"]


def test_percent(session):
    """Percent is each area's share of the total area"""
    lines = report(session, map="areas", option="area", units="percent", flags="c")
    percents = [float(line.split("|")[-1]) for line in lines]
    assert percents == pytest.approx([100 / 3, 200 / 3])


def test_coordinates(session):
    """The coor option reports the centroid coordinates"""
    lines = report(session, map="areas", option="coor", flags="c")
    rows = [line.split("|") for line in lines]
    coordinates = [float(v) for row in rows for v in row[2:]]
    assert coordinates == pytest.approx([5, 5, 0, 30, 5, 0])


def test_map_without_table(session):
    """Without a table, the category is the only leading column"""
    lines = report(session, map="areas_no_table", option="area", units="hectares")
    assert lines[0] == "cat|area"
    rows = [line.split("|") for line in lines[1:]]
    assert [row[0] for row in rows] == ["1", "2"]
    assert [float(row[1]) for row in rows] == pytest.approx([0.01, 0.02])


def test_percent_without_table(session):
    """Percent also works when the map has no table"""
    lines = report(
        session, map="areas_no_table", option="area", units="percent", flags="c"
    )
    rows = [line.split("|") for line in lines]
    assert [row[0] for row in rows] == ["1", "2"]
    assert [float(row[1]) for row in rows] == pytest.approx([100 / 3, 200 / 3])


def test_separator(session):
    """The separator option is applied to the header and the rows"""
    lines = report(
        session, map="areas", option="area", units="hectares", separator="comma"
    )
    assert lines[0] == "cat,name,area"
    assert lines[1].startswith("1,small,")


def test_missing_map(session):
    """A map which does not exist is a fatal error"""
    tools = Tools(session=session)
    with pytest.raises(CalledModuleError):
        tools.v_report(map="does_not_exist", option="area")
