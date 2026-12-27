# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test precision of the one-pass methods of r.stats.zonal"""

import pytest

from grass.tools import Tools


@pytest.mark.parametrize("method", ["variance", "stddev", "skewness"])
def test_large_values_with_small_spread(session_tools: Tools, method: str) -> None:
    """One-pass methods agree with the two-pass ones"""
    session_tools.r_mapcalc(expression="zone = if(col() <= 3, 1, 2)")
    session_tools.r_mapcalc(expression="cover = 1000000.0 * zone + row() * row() * 0.1")

    for name in (method, f"{method}2"):
        session_tools.r_stats_zonal(
            base="zone", cover="cover", method=name, output=name
        )

    session_tools.r_mapcalc(expression=f"difference = abs({method} - {method}2)")
    assert session_tools.r_univar(map="difference", format="json")["max"] < 1e-6
