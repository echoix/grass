# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for v.net.visibility with boundaries"""

import shutil
import subprocess
from io import StringIO

import pytest

from grass.tools import Tools


TRIANGLE_AND_PENTAGON = """\
B 4
-0.129 -0.467
0.708 -0.416
-0.228 0.682
-0.129 -0.467
B 5
2.476 0.733
3.35 -0.514
3.392 -0.092
2.799 0.4
2.476 0.733
"""

QUADRILATERAL_AND_PENTAGON = """\
B 5
-2.97 262.68
-3.78 258.7
3.1 257.47
3.8 258.75
-2.97 262.68
B 6
176.0 90.05
176.07 89.27
178.02 86.52
178.93 86.15
183.17 87.56
176.0 90.05
"""


@pytest.mark.parametrize(
    ("boundaries", "edges"),
    [(TRIANGLE_AND_PENTAGON, 13), (QUADRILATERAL_AND_PENTAGON, 21)],
)
def test_separate_boundaries(xy_dataset_session, boundaries, edges):
    """The last segment of a boundary ends at its first vertex"""
    tools = Tools(session=xy_dataset_session)
    tools.v_in_ascii(
        input=StringIO(boundaries), output="areas", format="standard", flags="n"
    )
    # Run with a time limit because a wrong segment makes the tool loop forever.
    env = xy_dataset_session.env
    # On Windows, subprocess does not search the PATH given in env.
    program = shutil.which("v.net.visibility", path=env["PATH"])
    subprocess.run(
        [program, "input=areas", "output=visibility"],
        env=env,
        check=True,
        timeout=60,
    )
    assert tools.v_info(map="visibility", format="json")["lines"] == edges


def test_added_point_sees_past_last_segment(xy_dataset_session):
    """With the visibility option, the last segment was not an obstacle"""
    tools = Tools(session=xy_dataset_session)
    tools.v_in_ascii(
        input=StringIO("B 5\n0 0\n4 1\n5 5\n1 4\n0 0\n"),
        output="area",
        format="standard",
        flags="n",
    )
    tools.v_net_visibility(input="area", output="graph")

    tools.v_net_visibility(
        input="area", output="visibility", visibility="graph", coordinates=[6, -2]
    )

    assert tools.v_info(map="visibility", format="json")["lines"] == 7
