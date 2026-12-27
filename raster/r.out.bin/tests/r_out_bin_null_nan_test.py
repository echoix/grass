# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of r.out.bin with null=nan"""

import math
import struct

import pytest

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


def test_floating_point_output_keeps_nan(tools, tmp_path):
    output = tmp_path / "a.bin"
    tools.r_out_bin(input="a", output=output, null="nan", flags="f")
    first, second = struct.unpack("=2f", output.read_bytes())
    assert first == 1
    assert math.isnan(second)
