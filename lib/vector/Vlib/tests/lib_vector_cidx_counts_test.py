# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of reading a category index file with an impossible number of categories

A vector map in the native format is opened with a category index file (cidx)
which announces many more categories than its size allows. The reader must
refuse the file with an error instead of allocating memory for them.
"""

import io
import os
import struct
import sys

import pytest

import grass.script as gs
from grass.exceptions import CalledModuleError
from grass.tools import Tools

# Support files are written in the byte order of the machine.
BYTE_ORDER = 0 if sys.byteorder == "little" else 1
INT = "<i" if sys.byteorder == "little" else ">i"


def cidx_with_categories(n_cats, n_fields=1):
    """Category index file with one field which has n_cats categories"""
    data = bytes([1, 0, 1, 0, BYTE_ORDER])  # versions and byte order
    data += struct.pack(INT, 100)  # header size
    data += struct.pack(INT, n_fields)  # number of fields
    data += struct.pack(INT, 1)  # field number
    data += struct.pack(INT, n_cats)
    data += struct.pack(INT, 1)  # number of unique categories
    data += struct.pack(INT, 0)  # number of types
    data += struct.pack(INT, 100)  # offset of the categories
    return data


@pytest.fixture
def tools_and_cidx(tmp_path):
    """Tools with the point map named points and the path of its cidx file"""
    project = tmp_path / "test"
    gs.create_project(project)
    with (
        gs.setup.init(project, env=os.environ.copy()) as session,
        Tools(session=session) as tools,
    ):
        tools.g_region(n=4, s=0, w=0, e=4, res=1)
        tools.v_in_ascii(
            input=io.StringIO("1.5|1.5|3\n"),
            output="points",
            format="point",
            cat=3,
            flags="t",
        )
        gisdbase = tools.g_gisenv(get="GISDBASE").text
        project_name = tools.g_gisenv(get="LOCATION_NAME").text
        mapset = tools.g_gisenv(get="MAPSET").text
        yield tools, f"{gisdbase}/{project_name}/{mapset}/vector/points/cidx"


@pytest.mark.parametrize("n_cats", [-1, 10**9])
def test_more_categories_than_bytes_are_refused(tools_and_cidx, n_cats):
    """The number of categories is checked against the file size"""
    tools, cidx = tools_and_cidx
    with open(cidx, "wb") as file:
        file.write(cidx_with_categories(n_cats))
    with pytest.raises(CalledModuleError, match="category index"):
        tools.v_extract(input="points", output="extracted")


def test_negative_number_of_fields_is_refused(tools_and_cidx):
    """The number of fields must not be negative"""
    tools, cidx = tools_and_cidx
    with open(cidx, "wb") as file:
        file.write(cidx_with_categories(1, n_fields=-1))
    with pytest.raises(CalledModuleError, match="category index"):
        tools.v_extract(input="points", output="extracted")
