# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of r.out.bin with null=nan"""

import math
import struct

import numpy as np
import pytest

import grass.script.array as garray
from grass.exceptions import CalledModuleError


@pytest.fixture
def tools(session_tools):
    session_tools.g_region(n=1, s=0, e=2, w=0, res=1)
    session_tools.r_mapcalc(expression="a = if(col() == 1, 1, null())", overwrite=True)
    return session_tools


@pytest.mark.parametrize("null", ["nan", "inf"])
def test_integer_output_is_rejected(tools, tmp_path, null):
    output = tmp_path / "a.bin"
    with pytest.raises(CalledModuleError, match="requires floating point output"):
        tools.r_out_bin(input="a", output=output, null=null)
    assert not output.exists()


def test_integer_output_of_floating_point_map_is_rejected(tools, tmp_path):
    tools.r_mapcalc(expression="d = if(col() == 1, 1.5, null())", overwrite=True)

    with pytest.raises(CalledModuleError, match="requires floating point output"):
        tools.r_out_bin(input="d", output=tmp_path / "d.bin", null="nan", flags="i")


def test_array_of_integer_map_is_rejected(tools, session_in_mapset):
    """A CELL map gives an integer array, which cannot hold NaN"""
    with pytest.raises(CalledModuleError):
        garray.array("a", null=np.nan, env=session_in_mapset.env)


def test_floating_point_output_keeps_nan(tools, tmp_path):
    output = tmp_path / "a.bin"
    tools.r_out_bin(input="a", output=output, null="nan", flags="f")
    first, second = struct.unpack("=2f", output.read_bytes())
    assert first == 1
    assert math.isnan(second)
