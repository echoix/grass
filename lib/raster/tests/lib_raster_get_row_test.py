# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test reading compressed raster rows with corrupted data"""

from pathlib import Path

import pytest

from grass.exceptions import CalledModuleError
from grass.tools import Tools


def make_raster(session, name):
    """Create a raster and return the path to its data file and row offsets

    The data file of a compressed raster starts with one byte with the size of
    an offset, followed by one big-endian offset for the start of each row and
    one for the end of the last row.
    """
    tools = Tools(session=session)
    tools.g_region(n=20, s=0, e=20, w=0, rows=20, cols=20)
    tools.r_mapcalc(expression=f"{name} = row() + col()")
    path = Path(tools.g_findfile(file=name, element="cell", format="json")["file"])
    data = bytearray(path.read_bytes())
    width = data[0]
    offsets = [
        int.from_bytes(data[1 + i * width : 1 + (i + 1) * width], "big")
        for i in range(2)
    ]
    return path, data, width, offsets


def test_row_with_invalid_byte_count(session):
    """A byte count larger than the cell size is an error, not a crash"""
    # Progress output would get mixed into the error message being matched.
    tools = Tools(session=session, superquiet=True)
    path, data, _width, offsets = make_raster(session, "bad_byte_count")
    data[offsets[0]] = 255
    path.write_bytes(data)
    with pytest.raises(CalledModuleError, match="Invalid byte count"):
        tools.r_univar(map="bad_byte_count")


def test_row_larger_than_expected(session):
    """A row longer than the uncompressed row is an error, not a buffer overflow"""
    # Progress output would get mixed into the error message being matched.
    tools = Tools(session=session, superquiet=True)
    path, data, width, _offsets = make_raster(session, "long_row")
    # Make the first row extend to the end of the file, over all other rows.
    data[1 + width : 1 + 2 * width] = len(data).to_bytes(width, "big")
    path.write_bytes(data)
    # With one thread, row 0 is read first. Row 1 now has an invalid offset,
    # which a thread reading it first would report instead.
    with pytest.raises(CalledModuleError, match="larger than expected"):
        tools.r_univar(map="long_row", nprocs=1)
