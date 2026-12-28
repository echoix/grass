# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test of building a network graph from a map with a deleted line"""

import os
import subprocess
import sys
from collections.abc import Iterator
from io import StringIO
from pathlib import Path

import pytest

import grass.script as gs
from grass.tools import Tools

# No tool deletes without rebuilding topology, but the library does.
DELETE_LINE = """
import sys

import grass.lib.vector as libvect
from grass.pygrass.vector import VectorTopo

network = VectorTopo(sys.argv[1])
network.open("rw")
libvect.Vect_set_category_index_update(network.c_mapinfo)
libvect.Vect_delete_line(network.c_mapinfo, int(sys.argv[2]))
network.close(build=False)
"""


def delete_line(session: gs.setup.SessionHandle, name: str, line: int) -> None:
    subprocess.run(
        [sys.executable, "-c", DELETE_LINE, name, str(line)],
        env=session.env,
        check=True,
    )


@pytest.fixture
def session(tmp_path: Path) -> Iterator[gs.setup.SessionHandle]:
    """Session with a network of three lines and two points with node costs

    Deleting the line to 5 5 also leaves a dead node at its far end.
    """
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.v_in_ascii(
            input=StringIO(
                "L 2 1\n0 0\n10 0\n1 1\nL 2 1\n0 0\n5 5\n1 2\n"
                "L 2 1\n10 0\n20 0\n1 3\nP 1 1\n10 0\n2 1\nP 1 1\n20 0\n2 2\n"
            ),
            output="network",
            format="standard",
            flags="n",
        )
        tools.db_connect(flags="d")
        # The turntable operation requires a table on the lines.
        tools.v_db_addtable(map="network")
        tools.v_db_addtable(
            map="network", layer=2, table="costs", columns="cost double precision"
        )
        tools.v_db_update(map="network", layer=2, column="cost", value="0")
        yield session


@pytest.mark.parametrize("node_column", [None, "cost"])
def test_shortest_path(
    session: gs.setup.SessionHandle, tmp_path: Path, node_column: str | None
) -> None:
    delete_line(session, "network", 2)
    assert (
        shortest_path_length(
            session, tmp_path, input="network", node_column=node_column
        )
        == 20
    )


def test_shortest_path_with_turntable(
    session: gs.setup.SessionHandle, tmp_path: Path
) -> None:
    Tools(session=session).v_net(
        input="network",
        output="turns",
        operation="turntable",
        turn_layer=3,
        turn_cat_layer=4,
    )
    # v.net writes the lines of the turntable map in another order.
    delete_line(session, "turns", 1)

    length = shortest_path_length(
        session,
        tmp_path,
        input="turns",
        flags="t",
        turn_layer=3,
        turn_cat_layer=4,
    )
    assert length == 20


@pytest.mark.parametrize(
    ("tool", "parameters", "categories"),
    # Zones of v.net.iso: line 1, and line 2 split at the cost of 15.
    [("v_net_alloc", {}, "1 1"), ("v_net_iso", {"costs": 15}, "1 1 2")],
)
def test_allocation(
    session: gs.setup.SessionHandle,
    tool: str,
    parameters: dict[str, int],
    categories: str,
) -> None:
    delete_line(session, "network", 3)
    tools = Tools(session=session)

    getattr(tools, tool)(input="network", output="zones", center_cats="1", **parameters)

    output = tools.v_category(input="zones", option="print", type="line").text
    assert sorted(output.split()) == categories.split()


def test_flow(session: gs.setup.SessionHandle) -> None:
    delete_line(session, "network", 1)
    tools = Tools(session=session)

    tools.v_net_flow(
        input="network", output="flow", cut="cut", source_cats="1", sink_cats="2"
    )

    info = tools.v_info(map="flow", flags="t", format="json")
    assert (info["lines"], info["points"]) == (2, 2)


def test_shortest_path_with_turntable_takes_detour(
    session: gs.setup.SessionHandle, tmp_path: Path
) -> None:
    """The turns to and from a deleted line are not part of the graph"""
    tools = Tools(session=session)
    # A straight route of three lines and a detour around the middle one.
    tools.v_in_ascii(
        input=StringIO(
            "L 2 1\n0 0\n5 0\n1 1\nL 2 1\n5 0\n15 0\n1 2\n"
            "L 2 1\n15 0\n20 0\n1 3\nL 3 1\n5 0\n10 12\n15 0\n1 4\n"
        ),
        output="detour",
        format="standard",
        flags="n",
    )
    tools.v_db_addtable(map="detour")
    tools.v_net(
        input="detour",
        output="turns",
        operation="turntable",
        turn_layer=3,
        turn_cat_layer=4,
    )
    # v.net writes the lines in another order: the middle one is line 3.
    delete_line(session, "turns", 3)

    length = shortest_path_length(
        session,
        tmp_path,
        input="turns",
        flags="t",
        turn_layer=3,
        turn_cat_layer=4,
    )
    assert length == pytest.approx(36)


def shortest_path_length(
    session: gs.setup.SessionHandle, tmp_path: Path, **parameters
) -> float:
    tools = Tools(session=session)
    points = tmp_path / "points.txt"
    points.write_text("1 0 0 20 0\n")

    tools.v_net_path(output="path", file=points, **parameters)

    length = tools.v_to_db(map="path", option="length", flags="pc", format="json")
    return length["totals"]["length"]
