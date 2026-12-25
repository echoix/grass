# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of v.kernel"""

import io
import struct
import subprocess
import sys
from pathlib import Path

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


# Position of the number of points in the topology file header, see
# dig_Wr_Plus_head().
N_POINTS_OFFSET = 86


@pytest.mark.parametrize("net", [None, "network"])
@pytest.mark.parametrize("header_count", [1, 1000])
def test_wrong_point_count_in_topology(
    tools, xy_dataset_session, header_count, net
) -> None:
    """The points are read even if their number in topology is wrong"""
    env = tools.g_gisenv
    topo = Path(
        env(get="GISDBASE").text,
        env(get="LOCATION_NAME").text,
        env(get="MAPSET").text,
        "vector",
        "points",
        "topo",
    )
    data = bytearray(topo.read_bytes())
    # A file written by GRASS uses the byte order of the machine.
    data[N_POINTS_OFFSET : N_POINTS_OFFSET + 4] = struct.pack("=i", header_count)
    topo.write_bytes(data)
    tools.v_kernel(input="points", net=net, radius=100, flags="q")


def test_deleted_point_is_not_read(tools, xy_dataset_session) -> None:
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
    result = subprocess.run(
        ["v.kernel", "-q", "input=points", "radius=100", "--verbose"],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "Number of input points: 3." in result.stderr
