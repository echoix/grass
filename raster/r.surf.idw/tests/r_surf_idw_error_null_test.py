# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test of r.surf.idw -e with null cells in the input"""

from grass.tools import Tools


def test_error_is_null_where_input_is_null(session_tools: Tools) -> None:
    session_tools.r_mapcalc(
        expression="points = if(col() <= 2, 7, if(col() == 3, 0, null()))"
    )

    session_tools.r_surf_idw(input="points", output="error", flags="e")

    # The error of constant data is zero. Null cells stay null, and zero cells
    # are still zero.
    session_tools.r_mapcalc(
        expression="wrong = if(isnull(points), if(isnull(error), 0, 1), "
        "if(isnull(error), 1, if(points == 0, error != 0, 0)))"
    )
    assert session_tools.r_univar(map="wrong", format="json")["max"] == 0
