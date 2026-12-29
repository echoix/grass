# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for v.net.iso with a turntable"""

import shutil
import subprocess
from io import StringIO

import pytest

from grass.tools import Tools

# Two lines, with a center (category 1) and two other nodes in layer 2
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


@pytest.mark.parametrize("method", ["from", "to"])
def test_turntable(xy_dataset_session, method):
    """The array of nodes is not written past its end"""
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
    # Make glibc check the end of each allocation when it is freed. Without
    # this, the write past the end goes unnoticed. Other systems ignore it.
    env = xy_dataset_session.env.copy()
    env["GLIBC_TUNABLES"] = "glibc.malloc.check=3"
    env["LD_PRELOAD"] = "libc_malloc_debug.so.0"
    # With env=, Windows does not search the PATH of the session.
    v_net_iso = shutil.which("v.net.iso", path=env["PATH"])
    subprocess.run(
        [
            v_net_iso,
            "input=turntable",
            "output=result",
            "center_cats=1",
            "costs=5",
            "arc_layer=1",
            "node_layer=2",
            "turn_layer=3",
            "turn_cat_layer=4",
            f"method={method}",
            "-t",
        ],
        env=env,
        check=True,
    )
    assert tools.v_info(map="result", format="json")["lines"] == 3


def test_turntable_to_two_centers(xy_dataset_session):
    """With no one-way arc, costs to and from two centers give the same result"""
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
    results = {}
    for method in ("from", "to"):
        tools.v_net_iso(
            input="turntable",
            output=method,
            center_cats="1,3",
            costs=5,
            arc_layer=1,
            node_layer=2,
            turn_layer=3,
            turn_cat_layer=4,
            method=method,
            flags="t",
        )
        results[method] = tools.v_out_ascii(input=method, format="standard").text
        results[method] = results[method].split("VERTI:")[1]

    assert results["to"] == results["from"]
