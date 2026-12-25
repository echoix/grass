# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of r.path"""

from io import StringIO


def test_only_point_features_are_start_points(session_tools):
    """Lines and centroids in the start points map are not used as start points"""
    tools = session_tools
    # Directions in degrees CCW from east: all cells flow west (180) except the
    # westernmost column, which stops the path. The format is given explicitly
    # because auto-detection reads a maximum of 180 as a bitmask.
    tools.r_mapcalc(expression="direction = if(col() == 1, 0, 180)")
    # A point (category 1), a line (category 2) and a centroid (category 3)
    # in different rows.
    tools.v_in_ascii(
        input=StringIO(
            "L 2 1\n 4.5 2.5\n 4.5 0.5\n 1 2\nC 1 1\n 4.5 1.5\n 1 3\nP 1 1\n 4.5 3.5\n 1 1\n"
        ),
        output="start",
        format="standard",
        flags="n",
    )
    tools.r_path(
        input="direction", format="degree", raster_path="path", start_points="start"
    )

    stats = tools.r_stats(input="path", flags="cn", format="json")
    # Cells 4 to 0 in the point's row, none from the line or centroid.
    assert [(c["categories"][0]["category"], c["count"]) for c in stats] == [(1, 5)]
