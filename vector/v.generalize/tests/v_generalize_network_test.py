# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test v.generalize method=network"""

from io import StringIO

from grass.tools import Tools


def test_points_before_lines(tools: Tools) -> None:
    """Line ids larger than the number of lines in the network are handled"""
    points = "".join(f"P 1 1\n{x} 5\n1 {x}\n" for x in range(1, 6))
    lines = "".join(f"L 2 1\n{x} 0\n{x + 1} 0\n1 {x + 10}\n" for x in range(3))
    tools.v_in_ascii(
        input=StringIO(points + lines),
        output="network",
        format="standard",
        flags="n",
    )

    tools.v_generalize(
        input="network", output="generalized", method="network", threshold=0
    )

    # The default thresholds keep every line.
    info = tools.v_info(map="generalized", flags="t", format="json")
    assert info["lines"] == 3
