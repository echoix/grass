# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test articulation points of v.net.bridge"""

from io import StringIO

import pytest

from grass.tools import Tools


@pytest.mark.parametrize(
    "lines",
    [
        # The search starts at an end of the path.
        "L 2 0\n0 0\n1 0\nL 2 0\n1 0\n2 0\n",
        # The search starts in the middle of the path.
        "L 2 0\n1 0\n0 0\nL 2 0\n1 0\n2 0\n",
    ],
)
def test_articulation_point_of_a_path(xy_dataset_session, lines: str) -> None:
    """Only the middle node of a path of two lines is an articulation point"""
    tools = Tools(session=xy_dataset_session)
    tools.v_in_ascii(input=StringIO(lines), output="path", format="standard", flags="n")

    tools.v_net_bridge(input="path", output="points", method="articulation")

    # The points have no category, so all layers have to be written.
    points = tools.v_out_ascii(
        input="points", format="standard", layer="-1", output="-"
    ).text
    records = points.split("VERTI:\n")[1].split("\n")
    assert [r.split() for r in records if r] == [["P", "1"], ["1", "0"]]
