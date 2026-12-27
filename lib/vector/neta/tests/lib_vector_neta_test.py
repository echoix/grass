# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test network tools when node ids are larger than the number of graph nodes"""

from collections.abc import Iterator
from io import StringIO

import pytest

import grass.script as gs
from grass.tools import Tools

# Line 1 has a negative cost and is the only line at node 1, so node 1 is not in
# the graph, which leaves 3 nodes with ids 2, 3, and 4.
NETWORK = """L 2 1
0 0
1 0
1 1
L 2 1
1 0
2 0
1 2
L 2 1
2 0
3 0
1 3
P 1 1
3 0
2 1
P 1 1
1 0
2 2
"""


@pytest.fixture(scope="module")
def session(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Tools]:
    project = tmp_path_factory.mktemp("neta") / "project"
    gs.create_project(project)
    with gs.setup.init(project) as grass_session:
        tools = Tools(session=grass_session)
        tools.v_in_ascii(
            input=StringIO(NETWORK), output="net", format="standard", flags="n"
        )
        tools.v_db_addtable(map="net", columns="cost double precision")
        tools.db_execute(sql="UPDATE net SET cost = CASE cat WHEN 1 THEN -1 ELSE 1 END")
        yield tools


def column_values(tools: Tools, name: str, column: str) -> list[float]:
    records = tools.v_db_select(map=name, columns=column, format="json")["records"]
    return sorted(record[column] for record in records)


def test_centrality(session: Tools) -> None:
    session.v_net_centrality(
        input="net",
        output="centrality",
        arc_column="cost",
        closeness="closeness",
        flags="a",
    )
    # The average distances from the three nodes of the path and 0 for node 1.
    assert column_values(session, "centrality", "closeness") == pytest.approx(
        [0, 2 / 3, 1, 1]
    )


def test_bridges_and_articulation_points(session: Tools) -> None:
    session.v_net_bridge(
        input="net", output="bridges", arc_column="cost", method="bridge"
    )
    assert session.v_info(map="bridges", flags="t", format="json")["lines"] == 2
    session.v_net_bridge(
        input="net", output="points", arc_column="cost", method="articulation"
    )
    # The points have no category, so all layers have to be written.
    points = session.v_out_ascii(
        input="points", format="standard", layer="-1", output="-"
    ).text
    assert ["2", "0"] in [line.split() for line in points.splitlines()]


def test_connectivity(session: Tools) -> None:
    """The node between the two sets is reported, not its neighbor"""
    session.v_net_connectivity(
        input="net",
        output="connectivity",
        arc_column="cost",
        set1_cats="2",
        set2_cats="1",
    )
    points = session.v_out_ascii(
        input="connectivity", format="standard", layer="-1", output="-"
    ).text
    assert ["2", "0"] in [line.split() for line in points.splitlines()]


def test_distance(session: Tools) -> None:
    """The distance from the node with the largest id is computed"""
    session.v_net_distance(
        input="net",
        output="distance",
        arc_column="cost",
        from_layer="2",
        from_cats="1",
        to_layer="2",
        to_cats="2",
    )
    assert column_values(session, "distance", "dist") == [2]


def test_alloc(session: Tools) -> None:
    """A center on the node with the largest id is used"""
    session.v_net_alloc(
        input="net",
        output="alloc",
        arc_column="cost",
        center_cats="1",
    )
    categories = session.v_category(input="alloc", option="print", type="line")
    assert categories.text.split() == ["1", "1"]
