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
        # Enough centroids for the overrun to leave the heap and crash.
        centroids = "".join(
            f"C 1 1\n{(x + 0.5) / 40} 50\n1 {x + 1}\n" for x in range(4000)
        )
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

    lines = text.splitlines()
    assert len(lines) == 1 + 4000
    # Only the first centroid is attached to the area.
    assert lines[1:3] == ["1|100", "2|null"]
