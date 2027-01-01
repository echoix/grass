# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for v.net.path with a turntable"""

from io import StringIO

from grass.tools import Tools

# Two lines, with a node in layer 2 at both ends of each
NETWORK = """\
L 2 1
0 0
10 0
1 1
L 2 1
10 0
20 0
1 2
P 1 1
0 0
2 1
P 1 1
10 0
2 2
P 1 1
20 0
2 3
"""


def test_closed_direction(xy_dataset_session, tmp_path):
    """A path does not use a line closed with the cost -1"""
    tools = Tools(session=xy_dataset_session)
    tools.v_in_ascii(
        input=StringIO(NETWORK), output="net", format="standard", flags="n"
    )
    tools.v_db_addtable(map="net", columns="forward integer, backward integer")
    tools.v_db_update(map="net", column="forward", value="10")
    tools.v_db_update(map="net", column="backward", value="-1")
    layers = {"arc_layer": 1, "node_layer": 2, "turn_layer": 3, "turn_cat_layer": 4}
    tools.v_net(input="net", output="turntable", operation="turntable", **layers)

    # One path, from category 3 to 1, both against the only open direction.
    queries = tmp_path / "queries.txt"
    queries.write_text("1 3 1\n")
    tools.v_net_path(
        input="turntable",
        output="path",
        file=queries,
        arc_column="forward",
        arc_backward_column="backward",
        flags="t",
        **layers,
    )

    assert tools.v_info(map="path", flags="t", format="json")["lines"] == 0
