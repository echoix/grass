# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test of v.distance with a deleted feature in a map whose topology was not rebuilt"""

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
DELETE_THIRD_POINT = """
import grass.lib.vector as libvect
from grass.pygrass.vector import VectorTopo

points = VectorTopo("points")
points.open("rw")
libvect.Vect_set_category_index_update(points.c_mapinfo)
libvect.Vect_delete_line(points.c_mapinfo, 3)
points.close(build=False)
"""


@pytest.fixture
def session(tmp_path: Path) -> Iterator[gs.setup.SessionHandle]:
    """Session with four points, the third of which is deleted"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(n=10, s=0, e=100, w=0, res=1)
        tools.v_in_ascii(input=StringIO("1|1\n11|1\n31|1\n61|1\n"), output="points")
        tools.v_db_addtable(map="points", columns="value double precision")
        tools.v_db_update(map="points", column="value", query_column="cat")
        subprocess.run(
            [sys.executable, "-c", DELETE_THIRD_POINT], env=session.env, check=True
        )
        yield session


def test_deleted_point_is_not_read(session: gs.setup.SessionHandle) -> None:
    """Reading the deleted point gave a warning and the category of another one"""
    tools = Tools(session=session)
    tools.v_in_ascii(input=StringIO("0|0\n"), output="target")

    process = gs.start_command(
        "v.distance",
        flags="p",
        from_="points",
        to="target",
        upload="dist",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=session.env,
    )
    _, errors = process.communicate()

    assert process.returncode == 0
    assert "dead feature" not in errors
