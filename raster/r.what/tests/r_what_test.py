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


@pytest.mark.parametrize("from_stdin", [False, True])
def test_long_coordinate(session_tools, from_stdin):
    """A coordinate longer than 256 characters is not cut or overflowed"""
    east = "0.5" + "0" * 300
    if from_stdin:
        result = session_tools.run_cmd(
            ["r.what", "map=rows_raster"], input=f"{east} 4.5\n"
        )
    else:
        result = session_tools.r_what(map="rows_raster", coordinates=(east, 4.5))
    assert result.text == f"{east}|4.5||1"
