# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Test of v.what.rast3 with a wrong number of points in topology"""

import io
import os
import struct
from pathlib import Path

import grass.script as gs
from grass.tools import Tools

# Position of the number of points in the topology file header, see
# dig_Wr_Plus_head().
N_POINTS_OFFSET = 86


def test_too_small_point_count_in_topology(tmp_path: Path) -> None:
    """All points are read even if topology announces fewer of them"""
    project = tmp_path / "test"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(n=10, s=0, w=0, e=10, t=1, b=0, res=1, res3=1)
        tools.r3_mapcalc(expression="volume = 5.0")
        points = "".join(f"{i % 10}.5|{i % 10}.5|0.5\n" for i in range(1000))
        tools.v_in_ascii(input=io.StringIO(points), output="points", z=3, flags="z")
        tools.v_db_addtable(map="points", columns="value double precision")
        topo = project / "PERMANENT" / "vector" / "points" / "topo"
        data = bytearray(topo.read_bytes())
        # A file written by GRASS uses the byte order of the machine.
        data[N_POINTS_OFFSET : N_POINTS_OFFSET + 4] = struct.pack("=i", 1)
        topo.write_bytes(data)
        tools.v_what_rast3(map="points", raster3d="volume", column="value")
        values = tools.v_db_select(map="points", columns="value", flags="c")
        assert values.text.split() == ["5"] * 1000
