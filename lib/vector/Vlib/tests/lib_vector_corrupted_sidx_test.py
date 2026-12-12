# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of reading a corrupted spatial index file

A vector map in the native format is opened with the offset size in the
header of its spatial index file (sidx) changed to a value which a valid file
can never contain. The reader must refuse the file with an error instead of
reading with that value.
"""

import os

import pytest

import grass.script as gs
from grass.exceptions import CalledModuleError
from grass.tools import Tools

# Position of the offset size in the spatial index header, see
# dig_Wr_spidx_head().
SIDX_OFF_T_SIZE_OFFSET = 5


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


def test_sidx_with_invalid_offset_size_is_refused(tools):
    """The offset size can only be 4 or 8"""
    gisdbase = tools.g_gisenv(get="GISDBASE").text
    project = tools.g_gisenv(get="LOCATION_NAME").text
    mapset = tools.g_gisenv(get="MAPSET").text
    sidx = f"{gisdbase}/{project}/{mapset}/vector/region/sidx"
    with open(sidx, "r+b") as file:
        file.seek(SIDX_OFF_T_SIZE_OFFSET)
        file.write(b"\x00")
    with pytest.raises(CalledModuleError, match="Invalid offset size"):
        # Editing opens the map for update, which reads the spatial index.
        tools.v_edit(map="region", tool="select", cats=1)
