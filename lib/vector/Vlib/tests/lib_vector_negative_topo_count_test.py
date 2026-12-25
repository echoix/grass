# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Test of reading a topology file with a negative number of elements"""

import os
import struct
from pathlib import Path

import grass.script as gs
from grass.exceptions import CalledModuleError
from grass.tools import Tools

# Position of the number of nodes in the header, see dig_Wr_Plus_head().
N_NODES_OFFSET = 58


def test_negative_node_count_does_not_crash(tmp_path: Path) -> None:
    """Reading may fail with an error, but must not end with a signal"""
    project = tmp_path / "test"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(n=4, s=0, w=0, e=4, res=1)
        tools.v_in_region(output="region")
        topo = project / "PERMANENT" / "vector" / "region" / "topo"
        data = bytearray(topo.read_bytes())
        # A file written by GRASS uses the byte order of the machine.
        data[N_NODES_OFFSET : N_NODES_OFFSET + 4] = struct.pack("=i", -1)
        topo.write_bytes(data)
        returncode = 0
        try:
            tools.v_out_ascii(input="region", format="wkt")
        except CalledModuleError as error:
            returncode = error.returncode
        # A negative return code means that a signal ended the tool.
        assert returncode >= 0
