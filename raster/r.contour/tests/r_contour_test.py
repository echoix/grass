# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for r.contour"""

import pytest

from grass.tools import ToolError, Tools


def test_step_with_all_null_input(session_tools: Tools) -> None:
    """An all-NULL input gives an empty map, as it does with levels="""
    session_tools.r_mapcalc(expression="empty = null()")
    session_tools.r_contour(input="empty", output="contours", step=1)
    assert session_tools.v_info(map="contours", format="json")["primitives"] == 0


def test_step_zero_with_all_null_input(session_tools: Tools) -> None:
    """A step of zero is an error also without data"""
    session_tools.r_mapcalc(expression="empty = null()")
    with pytest.raises(ToolError, match="step value"):
        session_tools.r_contour(input="empty", output="contours", step=0)


def test_step_with_all_null_input_and_both_limits(session_tools: Tools) -> None:
    """With both limits, the table lists the levels even without data"""
    session_tools.r_mapcalc(expression="empty = null()")
    session_tools.r_contour(
        input="empty", output="contours", step=1, minlevel=0, maxlevel=5
    )
    records = session_tools.v_db_select(map="contours", format="json")["records"]
    assert [record["level"] for record in records] == [0, 1, 2, 3, 4, 5]
