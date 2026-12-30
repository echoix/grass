# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for r.stats.zonal"""

import numpy as np
import pytest

from grass.tools import Tools


@pytest.mark.parametrize("method", ["kurtosis", "kurtosis2"])
def test_kurtosis_per_zone(session_tools: Tools, method: str) -> None:
    """Excess kurtosis of each zone, computed in one pass or in two"""
    session_tools.r_mapcalc(expression="base = if(col() <= 3, 1, 2)")
    session_tools.r_mapcalc(expression="cover = (6 * row() + col() - 17) ^ 2")
    session_tools.r_stats_zonal(
        base="base", cover="cover", method=method, output="result"
    )
    result = session_tools.r_mapcalc_simple(expression="A", a="result", output=np.array)
    # The same cells as in the maps above
    base = np.tile([1, 1, 1, 2, 2, 2], (5, 1))
    cover = np.arange(-10.0, 20.0).reshape(5, 6) ** 2
    for zone in (1, 2):
        values = cover[base == zone]
        # The tool divides the mean fourth power by the sample variance squared
        fourth_moment = np.mean((values - values.mean()) ** 4)
        expected = fourth_moment / values.var(ddof=1) ** 2 - 3
        assert result[base == zone] == pytest.approx(expected)
