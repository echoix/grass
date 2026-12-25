# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of reading a corrupted spatial index file

A vector map in the native format is opened with a value in the header of its
spatial index file (sidx) changed to one which a valid file can never contain.
The reader must refuse the file with an error instead of using that value.
"""

import os
import sys

import pytest

import grass.script as gs
from grass.exceptions import CalledModuleError
from grass.tools import Tools

# Positions in the spatial index header, see dig_Wr_spidx_head().
SIDX_NDIMS_OFFSET = 11
SIDX_NODECARD_OFFSET = 17
SIDX_LEAFCARD_OFFSET = 21
SIDX_NODE_ROOTLEVEL_OFFSET = 41
SIDX_LINE_ROOTLEVEL_OFFSET = 57
SIDX_AREA_ROOTLEVEL_OFFSET = 73
SIDX_ISLE_ROOTLEVEL_OFFSET = 89


def overwrite_sidx(tools: Tools, position: int, data: bytes) -> None:
    """Change bytes of the spatial index file of the map region"""
    gisdbase = tools.g_gisenv(get="GISDBASE").text
    project = tools.g_gisenv(get="LOCATION_NAME").text
    mapset = tools.g_gisenv(get="MAPSET").text
    sidx = f"{gisdbase}/{project}/{mapset}/vector/region/sidx"
    with open(sidx, "r+b") as file:
        file.seek(position)
        file.write(data)


@pytest.fixture
def tools(tmp_path):
    """Tools with a vector map named region"""
    project = tmp_path / "test"
    gs.create_project(project)
    with (
        gs.setup.init(project, env=os.environ.copy()) as session,
        Tools(session=session) as tools,
    ):
        tools.g_region(n=4, s=0, w=0, e=4, res=1)
        tools.v_in_region(output="region")
        yield tools


@pytest.mark.parametrize(
    ("position", "value"),
    [
        (SIDX_NODECARD_OFFSET, 8),
        (SIDX_NODECARD_OFFSET, 10),
        (SIDX_LEAFCARD_OFFSET, 8),
        (SIDX_LEAFCARD_OFFSET, 10),
        (SIDX_NODE_ROOTLEVEL_OFFSET, -1),
        (SIDX_NODE_ROOTLEVEL_OFFSET, 20),
        (SIDX_LINE_ROOTLEVEL_OFFSET, 20),
        (SIDX_AREA_ROOTLEVEL_OFFSET, 20),
        (SIDX_ISLE_ROOTLEVEL_OFFSET, 20),
    ],
)
def test_sidx_with_invalid_tree_size_is_refused(
    tools: Tools, position: int, value: int
) -> None:
    """The node capacities and the tree depth must fit the reader's arrays"""
    # A file written by GRASS uses the byte order of the machine.
    overwrite_sidx(tools, position, value.to_bytes(4, sys.byteorder, signed=True))
    with pytest.raises(CalledModuleError, match="Invalid tree size"):
        tools.v_edit(map="region", tool="select", cats=1)


@pytest.mark.parametrize("ndims", [0, 1, 4, 255])
def test_sidx_with_invalid_dimensions_is_refused(tools: Tools, ndims: int) -> None:
    """The trees are only allocated for 2 or 3 dimensions"""
    overwrite_sidx(tools, SIDX_NDIMS_OFFSET, bytes([ndims]))
    with pytest.raises(CalledModuleError, match="Invalid tree size"):
        tools.v_edit(map="region", tool="select", cats=1)
