# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test of building a network graph from a map with a deleted line"""

import os
import subprocess
import sys
from collections.abc import Iterator
from io import StringIO
from pathlib import Path

import pytest

import grass.script as gs
from grass.tools import Tools

# No tool deletes without rebuilding topology, but the library does.
DELETE_SECOND_LINE = """
import grass.lib.vector as libvect
from grass.pygrass.vector import VectorTopo

network = VectorTopo("network")
network.open("rw")
libvect.Vect_set_category_index_update(network.c_mapinfo)
libvect.Vect_delete_line(network.c_mapinfo, 2)
network.close(build=False)
"""


@pytest.fixture
def session(tmp_path: Path) -> Iterator[gs.setup.SessionHandle]:
    """Session with a network of three lines, the second of which is deleted"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.v_in_ascii(
            input=StringIO(
                "L 2 1\n0 0\n10 0\n1 1\nL 2 1\n0 0\n5 5\n1 2\nL 2 1\n10 0\n20 0\n1 3\n"
            ),
            output="network",
            format="standard",
            flags="n",
        )
        subprocess.run(
            [sys.executable, "-c", DELETE_SECOND_LINE], env=session.env, check=True
        )
        yield session


def test_shortest_path(session: gs.setup.SessionHandle, tmp_path: Path) -> None:
    tools = Tools(session=session)
    points = tmp_path / "points.txt"
    points.write_text("1 0 0 20 0\n")

    tools.v_net_path(input="network", output="path", file=points)

    length = tools.v_to_db(map="path", option="length", flags="pc", format="json")
    assert length["totals"]["length"] == 20
