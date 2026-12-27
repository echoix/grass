# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test of v.lidar.growing with a renamed output of v.lidar.edgedetection"""

from io import StringIO

from grass.tools import Tools


def test_renamed_input(xy_dataset_session) -> None:
    tools = Tools(session=xy_dataset_session)
    tools.g_region(n=20, s=0, e=20, w=0, res=1)
    tools.db_connect(flags="d")
    points = "".join(
        f"{x}.5|{y}.5|{5 if 8 < x < 12 and 8 < y < 12 else 0}\n"
        for x in range(20)
        for y in range(20)
    )
    tools.v_in_ascii(input=StringIO(points), output="points", z=3, flags="zbt")
    tools.v_build(map="points")
    tools.v_lidar_edgedetection(input="points", output="edges", ew_step=4, ns_step=4)
    tools.g_rename(vector="edges,renamed")

    tools.v_lidar_growing(input="renamed", output="grown", first="points")

    assert tools.v_info(map="grown", format="json")["points"] == 400
