# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for r3.colors, which is built from the same code as r.colors"""

from grass.tools import Tools


def test_equalization_of_constant_3d_map(session_tools: Tools) -> None:
    """Histogram equalization does not change the colors of a constant 3D map"""
    session_tools.g_region(b=0, t=2, tbres=1)
    session_tools.r3_mapcalc(expression="constant = 1.5")
    session_tools.r3_colors(map="constant", color="grey")
    expected = session_tools.r3_colors_out(map="constant", format="json").json
    session_tools.r3_colors(map="constant", color="grey", flags="e")
    assert session_tools.r3_colors_out(map="constant", format="json").json == expected


def test_equalization_of_3d_series_starting_with_all_null_map(
    session_tools: Tools,
) -> None:
    """An all-NULL first map does not affect the equalization of the others"""
    session_tools.g_region(b=0, t=2, tbres=1)
    session_tools.r3_mapcalc(expression="data = row() + col() + depth()")
    session_tools.r3_mapcalc(expression="empty = null()")
    session_tools.r3_colors(map="data", color="viridis", flags="e")
    expected = session_tools.r3_colors_out(map="data", format="json").json
    session_tools.r3_colors(map="empty,data", color="viridis", flags="e")
    assert session_tools.r3_colors_out(map="data", format="json").json == expected
