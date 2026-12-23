# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test integer arithmetic of r.fill.dir"""

import numpy as np


def test_nested_pit_with_negative_elevation(session_tools):
    """A nested pit below zero must be filled to the wall, not to INT_MAX"""
    session_tools.g_region(n=13, s=0, w=0, e=13, res=1)
    # A pit surrounded by a rim inside a larger basin, all of it negative.
    elevation = np.full((13, 13), -70)
    elevation[1:12, 1:12] = -100
    elevation[4:9, 4:9] = -90
    elevation[5:8, 5:8] = -99
    session_tools.r_mapcalc_simple(expression="int(A)", a=elevation, output="dem")

    session_tools.r_fill_dir(input="dem", output="filled", direction="direction")

    info = session_tools.r_info(map="filled", format="json", flags="r")
    assert (info["min"], info["max"]) == (-70, -70)
