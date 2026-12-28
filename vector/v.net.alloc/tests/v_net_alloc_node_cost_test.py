# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test which node costs v.net.alloc and v.net.iso read with a turntable"""

import re
from io import StringIO

import pytest

from grass.tools import Tools

# A path of two lines with a center at one end
NETWORK = "L 2 1\n0 0\n10 0\n1 1\nL 2 1\n10 0\n20 0\n1 2\nP 1 1\n0 0\n2 1\n"


@pytest.mark.parametrize("method", ["from", "to"])
@pytest.mark.parametrize(
    ("tool", "parameters"), [("v_net_alloc", {}), ("v_net_iso", {"costs": 100})]
)
def test_node_costs_are_read_for_nodes(
    xy_dataset_session, tool: str, parameters: dict[str, int], method: str
) -> None:
    """No node cost is read with a line id, which can be larger than any node id"""
    tools = Tools(session=xy_dataset_session)
    tools.v_in_ascii(
        input=StringIO(NETWORK), output="net", format="standard", flags="n"
    )
    tools.v_db_addtable(map="net", columns="a integer")
    tools.v_net(
        input="net",
        output="turntable",
        operation="turntable",
        arc_layer=1,
        node_layer=2,
        turn_layer=3,
        turn_cat_layer=4,
    )
    nodes = tools.v_info(map="turntable", flags="t", format="json")["nodes"]

    # The read past the array does not change the result, so check the node
    # numbers in the debug messages.
    tools.g_gisenv(set="DEBUG=3")
    result = getattr(
        Tools(session=xy_dataset_session, consistent_return_value=True), tool
    )(
        input="turntable",
        output="result",
        center_cats="1",
        arc_layer=1,
        node_layer=2,
        turn_layer=3,
        turn_cat_layer=4,
        method=method,
        flags="t",
        **parameters,
    )

    read = re.findall(r"Vect_net_get_node_cost\(\): node = (\d+)", result.stderr)
    assert read
    assert max(int(node) for node in read) <= nodes
