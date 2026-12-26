# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for r.contour"""


def test_step_with_all_null_input(session_tools):
    """An all-NULL input gives an empty map, as it does with levels="""
    session_tools.r_mapcalc(expression="empty = null()")
    session_tools.r_contour(input="empty", output="contours", step=1)
    assert session_tools.v_info(map="contours", format="json")["primitives"] == 0
