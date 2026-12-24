# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test of i.pansharpen on input which is not 8-bit"""

import os

import pytest

import grass.script as gs
from grass.tools import Tools


@pytest.fixture
def session_tools(tmp_path):
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(rows=10, cols=10)
        for name in ("ms1", "ms2", "ms3", "pan"):
            tools.r_mapcalc(expression=f"{name} = 100 * row() + col()")
        yield tools


@pytest.mark.parametrize("flags", ["s", "sr"])
def test_rescaling_of_11_bit_input(session_tools, flags):
    """The ranges passed to r.rescale are valid integers"""
    session_tools.i_pansharpen(
        red="ms3",
        green="ms2",
        blue="ms1",
        pan="pan",
        output="sharp",
        method="brovey",
        bitdepth=11,
        flags=flags,
    )
    assert session_tools.r_info(map="sharp_red", format="json")["cells"] == 100
