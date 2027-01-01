# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of v.kernel"""

import io
import shutil
import subprocess
import sys

import pytest

from grass.tools import Tools, ToolError

POINTS = """\
0|0
10|0
20|0
30|0
"""

NETWORK = """\
VERTI:
L  2 1
 -10 0
 40 0
 1 1
"""


@pytest.fixture
def tools(xy_dataset_session):
    """Tools with points on a straight line network"""
    tools = Tools(session=xy_dataset_session)
    tools.g_region(n=50, s=-50, w=-50, e=50, res=1)
    tools.v_in_ascii(input=io.StringIO(POINTS), output="points")
    tools.v_in_ascii(input=io.StringIO(NETWORK), output="network", format="standard")
    return tools


def list_map_names(tools, map_type):
    return sorted(item["name"] for item in tools.g_list(type=map_type, format="json"))


def test_optimal_radius_without_output(tools):
    """The -q flag runs without an output name and writes no map"""
    tools.v_kernel(input="points", radius=100, flags="q")
    assert list_map_names(tools, "raster") == []


def test_optimal_radius_ignores_existing_output(tools):
    """The -q flag does not overwrite or reject an existing output map"""
    tools.r_mapcalc(expression="dens = 1")
    tools.v_kernel(input="points", output="dens", radius=100, flags="q")
    assert list_map_names(tools, "raster") == ["dens"]


def test_optimal_radius_on_network_without_output(tools):
    """The -q flag runs in network mode without a net_output name"""
    tools.v_kernel(input="points", net="network", radius=100, flags="q")
    assert list_map_names(tools, "vector") == ["network", "points"]


def test_output_required_without_q_flag(tools):
    """Without the -q flag, an output map name is still required"""
    with pytest.raises(ToolError):
        tools.v_kernel(input="points", radius=100)


@pytest.mark.parametrize("net", [None, "network"])
def test_deleted_point_is_not_read(tools, xy_dataset_session, net) -> None:
    """A point deleted without rebuilding topology is skipped"""
    # No tool deletes without rebuilding, but the library does.
    script = """
import grass.lib.vector as libvect
from grass.pygrass.vector import VectorTopo

points = VectorTopo("points")
points.open("rw")
libvect.Vect_set_category_index_update(points.c_mapinfo)
libvect.Vect_delete_line(points.c_mapinfo, 1)
points.close(build=False)
"""
    env = xy_dataset_session.env
    subprocess.run([sys.executable, "-c", script], env=env, check=True)
    # With env=, Windows does not search the PATH of the session.
    v_kernel = shutil.which("v.kernel", path=env["PATH"])
    result = subprocess.run(
        [v_kernel, "-q", "input=points", "radius=100", "--verbose"]
        + ([f"net={net}"] if net else []),
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    # The network mode takes the number from topology, which the library
    # does not update in memory on deletion.
    if not net:
        assert "Number of input points: 3." in result.stderr
