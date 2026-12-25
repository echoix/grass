# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of reading a corrupted topology file

A vector map in the native format is opened with counts in its topology file
(topo) changed to values which a valid file can never contain. The reader
must refuse the file with an error instead of allocating memory from, or
reading with, those values.
"""

import os
import struct
import sys

import pytest

import grass.script as gs
from grass.exceptions import CalledModuleError
from grass.tools import Tools

# Support files are written in the byte order of the machine.
INT = "<i" if sys.byteorder == "little" else ">i"

# Positions in the topology file header, see dig_Wr_Plus_head().
N_NODES_OFFSET = 58
NODE_OFFSET_OFFSET = 110


@pytest.fixture
def topo(tmp_path):
    """Path of the topology file of the vector map region, with tools"""
    project = tmp_path / "test"
    gs.create_project(project)
    with (
        gs.setup.init(project, env=os.environ.copy()) as session,
        Tools(session=session) as tools,
    ):
        tools.g_region(n=4, s=0, w=0, e=4, res=1)
        tools.v_in_region(output="region")
        gisdbase = tools.g_gisenv(get="GISDBASE").text
        project_name = tools.g_gisenv(get="LOCATION_NAME").text
        mapset = tools.g_gisenv(get="MAPSET").text
        path = f"{gisdbase}/{project_name}/{mapset}/vector/region/topo"
        yield tools, path


def patch(path, offset, value):
    """Overwrite the integer at an offset of a file"""
    with open(path, "r+b") as file:
        file.seek(offset)
        file.write(struct.pack(INT, value))


def test_more_nodes_than_bytes_is_refused(topo):
    """The number of nodes in the header is checked against the file size"""
    tools, path = topo
    patch(path, N_NODES_OFFSET, 2**31 - 1)
    with pytest.raises(CalledModuleError, match="topology"):
        tools.v_extract(input="region", output="extracted")


def test_node_with_negative_line_count_is_refused(topo):
    """The number of lines of a node must not be negative"""
    tools, path = topo
    with open(path, "rb") as file:
        file.seek(NODE_OFFSET_OFFSET)
        (node_offset,) = struct.unpack(INT, file.read(4))
    patch(path, node_offset, -1)
    with pytest.raises(CalledModuleError, match="topology"):
        tools.v_extract(input="region", output="extracted")
