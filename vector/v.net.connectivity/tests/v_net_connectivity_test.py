# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test v.net.connectivity with sets connected by a line"""

import os
from io import StringIO
from pathlib import Path

import grass.script as gs
from grass.tools import Tools


def test_directly_connected_sets(tmp_path: Path) -> None:
    """Only the node of the other path is written, no point for the line"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        # A line between the two sets and a second path through (1, 1).
        tools.v_in_ascii(
            input=StringIO(
                "L 2 1\n0 0\n2 0\n1 1\nL 2 1\n0 0\n1 1\n1 2\n"
                "L 2 1\n1 1\n2 0\n1 3\nP 1 1\n0 0\n2 1\nP 1 1\n2 0\n2 2\n"
            ),
            output="network",
            format="standard",
            flags="n",
        )

        tools.v_net_connectivity(
            input="network", output="cut", set1_cats="1", set2_cats="2"
        )

        # The points have no category, so all layers have to be written.
        points = tools.v_out_ascii(
            input="cut", format="standard", layer="-1", output="-"
        ).text
        records = points.split("VERTI:\n")[1].split("\n")
        assert [r.split() for r in records if r] == [["P", "1"], ["1", "1"]]
