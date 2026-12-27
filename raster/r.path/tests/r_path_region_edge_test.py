# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of r.path with start points at the edges of the region"""

from io import StringIO

import pytest

from grass.tools import Tools


@pytest.mark.parametrize(
    "outside",
    [(5, 3.5), (4.5, 0), (-0.5, 3.5), (4.5, 5.5)],
    ids=["east-edge", "south-edge", "west-of-region", "north-of-region"],
)
def test_start_point_not_in_a_cell(session_in_mapset, capfd, outside):
    """A start point which is in no cell of the region is skipped"""
    # Not captured, so that capfd sees the warning of a successful run.
    tools = Tools(session=session_in_mapset, capture_stderr=False)
    tools.g_region(n=5, s=0, e=5, w=0, res=1)
    # All cells flow west (180 degrees) to the first column.
    tools.r_mapcalc(expression="direction = if(col() == 1, 0, 180)", overwrite=True)

    tools.r_path(
        input="direction",
        format="degree",
        raster_path="path",
        start_coordinates=[4.5, 2.5, *outside],
        overwrite=True,
    )

    assert "Starting point 2 is outside the current region" in capfd.readouterr().err
    stats = tools.r_stats(input="path", flags="cn", format="json")
    assert [(c["categories"][0]["category"], c["count"]) for c in stats] == [(1, 5)]


def test_vector_start_point_on_the_edge(session_in_mapset):
    """A start point of a vector map on the south edge is skipped"""
    tools = Tools(session=session_in_mapset)
    tools.g_region(n=5, s=0, e=5, w=0, res=1)
    tools.r_mapcalc(expression="direction = if(col() == 1, 0, 180)", overwrite=True)
    tools.v_in_ascii(input=StringIO("4.5|2.5\n4.5|0"), output="points")

    tools.r_path(
        input="direction",
        format="degree",
        raster_path="vector_path",
        start_points="points",
    )

    stats = tools.r_stats(input="vector_path", flags="cn", format="json")
    assert [c["count"] for c in stats] == [5]
