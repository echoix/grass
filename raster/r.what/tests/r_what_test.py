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


def test_json_value_outside_integer_range(session_tools):
    """A floating point value too large for an integer is not reported as null"""
    session_tools.r_mapcalc(expression="big = 10000000000.0")
    result = session_tools.r_what(map="big", coordinates=(0.5, 0.5), format="json")
    assert result[0]["big"]["value"] == 10000000000


def test_json_infinite_value_is_null(session_tools):
    """JSON has no infinity, so the cell is reported as null"""
    session_tools.r_mapcalc(expression="infinite = exp(1000.0)")
    result = session_tools.r_what(
        map="infinite", coordinates=(0.5, 0.5), format="json", flags="fr"
    )
    assert result[0]["infinite"] == {"value": None, "label": None, "color": None}
