# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Test of the numbers of primitives after loading a topology file"""

import io
import os
import struct
import subprocess
import sys
from pathlib import Path

import pytest

import grass.script as gs
from grass.tools import Tools

# Position of the number of points in the topology file header, see
# dig_Wr_Plus_head().
N_POINTS_OFFSET = 86

# No tool deletes without rebuilding topology, but the library does.
DELETE_FIRST_FEATURE = """
import grass.lib.vector as libvect
from grass.pygrass.vector import VectorTopo

points = VectorTopo("points")
points.open("rw")
libvect.Vect_set_category_index_update(points.c_mapinfo)
libvect.Vect_delete_line(points.c_mapinfo, 1)
points.close(build=False)
"""


@pytest.fixture
def session(tmp_path: Path):
    """Session with a map of three points"""
    project = tmp_path / "test"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        Tools(session=session).v_in_ascii(
            input=io.StringIO("1|1\n2|2\n3|3\n"), output="points"
        )
        yield session


# v.info reads the header only, so load the whole topology.
COUNT_POINTS = """
from grass.pygrass.vector import VectorTopo

with VectorTopo("points", mode="r") as points:
    print(points.number_of("points"))
"""


def number_of_points(session):
    result = subprocess.run(
        [sys.executable, "-c", COUNT_POINTS],
        env=session.env,
        check=True,
        capture_output=True,
        text=True,
    )
    return int(result.stdout)


@pytest.mark.parametrize("header_count", [1, 1000])
def test_wrong_count_in_header_is_not_used(session, tmp_path, header_count):
    """The points are counted when topology is loaded"""
    topo = tmp_path / "test" / "PERMANENT" / "vector" / "points" / "topo"
    data = bytearray(topo.read_bytes())
    # A file written by GRASS uses the byte order of the machine.
    data[N_POINTS_OFFSET : N_POINTS_OFFSET + 4] = struct.pack("=i", header_count)
    topo.write_bytes(data)
    assert number_of_points(session) == 3


def test_count_after_delete_without_build(session):
    """A deleted point is not counted"""
    subprocess.run(
        [sys.executable, "-c", DELETE_FIRST_FEATURE], env=session.env, check=True
    )
    assert number_of_points(session) == 2


def test_header_count_after_delete_without_build(session):
    """v.info reads the number from the header, without loading the lines"""
    subprocess.run(
        [sys.executable, "-c", DELETE_FIRST_FEATURE], env=session.env, check=True
    )
    assert Tools(session=session).v_info(map="points", format="json")["points"] == 2
