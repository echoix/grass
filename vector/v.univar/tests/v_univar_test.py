# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test of v.univar with a deleted feature in a map whose topology was not rebuilt"""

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


@pytest.mark.parametrize("flags", ["", "d"])
def test_deleted_point_is_not_counted(
    session: gs.setup.SessionHandle, flags: str
) -> None:
    """Statistics are the same as after rebuilding the topology"""
    tools = Tools(session=session)

    def statistics() -> dict:
        return tools.v_univar(
            map="points", column="value", type="point", format="json", flags=flags
        ).json

    result = statistics()
    tools.v_build(map="points")

    assert result == statistics()
