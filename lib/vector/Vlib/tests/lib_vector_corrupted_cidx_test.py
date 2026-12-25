# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of reading a corrupted category index file

A vector map in the native format is opened with a category index file (cidx)
which ends too early or announces more types than a field can hold. The
reader must refuse the file with an error.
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

# Number of types stored for each field of the category index.
MAX_TYPES = 7


def header(n_types):
    """Category index file up to the types of its only field"""
    data = bytes([1, 0, 1, 0, BYTE_ORDER])  # versions and byte order
    data += struct.pack(INT, 100)  # header size
    data += struct.pack(INT, 1)  # number of fields
    data += struct.pack(INT, 1)  # field number
    data += struct.pack(INT, 1)  # number of categories
    data += struct.pack(INT, 1)  # number of unique categories
    data += struct.pack(INT, n_types)
    for _ in range(n_types):
        data += struct.pack(INT, 1) + struct.pack(INT, 1)  # type and count
    return data


def complete_file(n_types):
    """Category index file which is wrong at most in its number of types"""
    data = header(n_types)
    size = len(data) + 4  # the offset of the categories ends the header
    data += struct.pack(INT, size)
    data = data[:5] + struct.pack(INT, size) + data[9:]  # header size
    data += struct.pack(INT, 3) + struct.pack(INT, 1) * 2  # category, type, id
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


@pytest.mark.parametrize("n_types", [0, 1, MAX_TYPES])
def test_file_without_offset_of_field_is_refused(tools_and_cidx, n_types):
    """Reading the offset of the categories of a field must not fail silently"""
    tools, cidx = tools_and_cidx
    with open(cidx, "wb") as file:
        file.write(header(n_types))
    with pytest.raises(CalledModuleError, match="category index"):
        tools.v_extract(input="points", output="extracted")


def test_as_many_types_as_a_field_can_hold_are_read(tools_and_cidx):
    """The file used to test the limit is otherwise readable"""
    tools, cidx = tools_and_cidx
    with open(cidx, "wb") as file:
        file.write(complete_file(MAX_TYPES))
    tools.v_extract(input="points", output="extracted")


def test_more_types_than_a_field_can_hold_are_refused(tools_and_cidx):
    """The types do not fit into the field structure"""
    tools, cidx = tools_and_cidx
    with open(cidx, "wb") as file:
        file.write(complete_file(MAX_TYPES + 1))
    with pytest.raises(CalledModuleError, match="category index"):
        tools.v_extract(input="points", output="extracted")
