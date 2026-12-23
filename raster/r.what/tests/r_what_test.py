# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

import os
from io import StringIO

import pytest

import grass.script as gs
from grass.tools import Tools


@pytest.mark.parametrize("cache", [1, 500])
def test_points_site_name_is_empty(tmp_path, cache):
    """Vector points have no label, so site_name must not expose heap garbage"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(rows=1, cols=1)
        tools.r_mapcalc(expression="one = 1")
        tools.v_in_ascii(input=StringIO("0.5|0.5\n0.25|0.25\n"), output="points")
        # Make glibc fill allocated memory with non-zero bytes.
        session.env["MALLOC_PERTURB_"] = "1"
        plain = tools.r_what(map="one", points="points", cache=cache)
        json = tools.r_what(map="one", points="points", cache=cache, format="json")

    # The third column is site_name.
    assert plain.text == "0.5|0.5||1\n0.25|0.25||1"
    assert [point["site_name"] for point in json] == ["", ""]


def test_points_without_category(session_tools):
    """A point without a category is reported with -1, not another category"""
    # Three points where only the second one has a category.
    points = "P 1 0\n0.5 4.5\nP 1 1\n1.5 3.5\n1 7\nP 1 0\n2.5 2.5\n"
    session_tools.v_in_ascii(
        input=StringIO(points), output="points", format="standard", flags="n"
    )
    result = session_tools.r_what(map="rows_raster", points="points", flags="v")
    assert result.text == "-1|0.5|4.5||1\n7|1.5|3.5||2\n-1|2.5|2.5||3"
    result = session_tools.r_what(
        map="rows_raster", points="points", flags="v", format="json"
    )
    assert [point["cat"] for point in result] == [None, 7, None]


def test_json_infinite_value_is_null(session_tools):
    """JSON has no infinity, so the value is null instead of missing"""
    session_tools.r_mapcalc(expression="infinite = exp(1000.0)")
    result = session_tools.r_what(map="infinite", coordinates=(0.5, 0.5), format="json")
    assert result[0]["infinite"]["value"] is None
