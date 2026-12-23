# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

import os
import subprocess
import sys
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


def test_invalid_coordinates_are_shown_in_warning(session_in_mapset):
    """The warning about invalid coordinates= shows the input"""
    tools = Tools(session=session_in_mapset, consistent_return_value=True)
    result = tools.r_what(map="rows_raster", coordinates="nan,20")
    assert "line 1: nan 20" in result.stderr


@pytest.mark.skipif(sys.platform.startswith("win"), reason="No pseudo-terminal")
def test_invalid_coordinates_are_shown_from_terminal(session_in_mapset):
    """The warning shows the input also when the standard input is a terminal"""
    leader, follower = os.openpty()
    try:
        result = subprocess.run(
            ["r.what", "map=rows_raster", "coordinates=nan,20"],
            stdin=follower,
            env=session_in_mapset.env,
            capture_output=True,
            text=True,
            check=True,
        )
    finally:
        os.close(leader)
        os.close(follower)
    assert "line 1: nan 20" in result.stderr
