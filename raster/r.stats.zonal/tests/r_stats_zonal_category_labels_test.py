# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test of r.stats.zonal -c"""

from io import StringIO

import pytest

from grass.tools import Tools


@pytest.mark.parametrize("method", ["average", "variance2"])
def test_values_from_category_labels(session_tools: Tools, method: str) -> None:
    """Both passes use the labels of the cover map as values"""
    session_tools.r_mapcalc(expression="zone = 1")
    session_tools.r_mapcalc(expression="cover = col()")
    # Labels which are ten times the value of the category.
    session_tools.r_category(
        map="cover",
        rules=StringIO("".join(f"{i}:{i * 10}\n" for i in range(1, 7))),
        separator=":",
    )
    session_tools.r_mapcalc(expression="labels = col() * 10")

    session_tools.r_stats_zonal(
        base="zone", cover="cover", method=method, output="from_labels", flags="c"
    )
    session_tools.r_stats_zonal(
        base="zone", cover="labels", method=method, output="expected"
    )

    session_tools.r_mapcalc(expression="difference = from_labels - expected")
    stats = session_tools.r_univar(map="difference", format="json")
    assert stats["min"] == stats["max"] == 0
