# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for v.lidar.growing"""

import io

from grass.tools import Tools


def test_object_fills_region(xy_dataset_session):
    """An object covering all cells and the region edges fits in the arrays"""
    tools = Tools(session=xy_dataset_session)
    tools.g_region(n=3, s=0, e=3, w=0, res=1)
    # Points at 3 are on the region edges, in the extra row and column.
    coordinates = [(x, y) for y in (0, 0.5, 1.5, 3) for x in (0.5, 1.5, 2.5, 3)]
    # Layer 1 has the edge detection class, layer 3 the interpolation ID.
    points = "".join(
        f"P 1 2\n{x} {y} 5\n1 3\n3 {i}\n" for i, (x, y) in enumerate(coordinates, 1)
    )
    for name in ("edge", "first"):
        tools.v_in_ascii(
            input=io.StringIO(points), output=name, format="standard", flags="nz"
        )
    table = "edge_edge_Interpolation"
    values = ", ".join(f"(5.0, {i})" for i in range(1, len(coordinates) + 1))
    tools.db_connect(flags="c")
    tools.db_execute(sql=f"CREATE TABLE {table} (Interp double precision, ID integer)")
    tools.db_execute(sql=f"INSERT INTO {table} VALUES {values}")
    tools.v_db_connect(map="edge", table=table, key="ID", layer=3)

    tools.v_lidar_growing(input="edge", output="growing", first="first")

    info = tools.v_info(map="growing", flags="t", format="json")
    assert info["points"] == len(coordinates)
