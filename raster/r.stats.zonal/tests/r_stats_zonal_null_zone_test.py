# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test of r.stats.zonal with a zone which has no cover values"""

import pytest

from grass.tools import Tools


@pytest.mark.parametrize(("method", "expected"), [("min", 4), ("max", 6), ("range", 2)])
def test_zone_without_values_is_null(
    session_tools: Tools, method: str, expected: int
) -> None:
    session_tools.r_mapcalc(expression="zone = if(col() <= 3, 1, 2)")
    session_tools.r_mapcalc(expression="cover = if(col() <= 3, null(), col())")

    session_tools.r_stats_zonal(
        base="zone", cover="cover", method=method, output="result"
    )

    session_tools.r_mapcalc(
        expression=f"wrong = if(zone == 1, !isnull(result), result != {expected})"
    )
    assert session_tools.r_univar(map="wrong", format="json")["max"] == 0
