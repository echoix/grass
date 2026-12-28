# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test v.distance from areas with more centroids than areas"""

import io
import os

import grass.script as gs
from grass.tools import Tools


def test_area_with_many_centroids(tmp_path):
    """The categories of all centroids overran the array sized by areas"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        centroids = "".join(f"C 1 1\n{x}.5 50\n1 {x + 1}\n" for x in range(90))
        tools.v_in_ascii(
            input=io.StringIO("B 5\n0 0\n100 0\n100 100\n0 100\n0 0\n" + centroids),
            output="areas",
            format="standard",
            flags="n",
        )
        tools.v_in_ascii(input=io.StringIO("200|50\n"), output="points")

        text = tools.v_distance(
            flags="p", from_="areas", from_type="area", to="points", upload="dist"
        ).text

    assert len(text.splitlines()) == 1 + 90
