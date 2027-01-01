# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for v.net.visibility"""

from io import StringIO

from grass.script.setup import SessionHandle
from grass.tools import Tools


def test_line_with_one_vertex(xy_dataset_session: SessionHandle) -> None:
    """A line with a single vertex has no segment and must not crash"""
    tools = Tools(session=xy_dataset_session)
    tools.v_in_ascii(
        input=StringIO("L 1 1\n1 1\n1 1\n"),
        output="vertex",
        format="standard",
        flags="n",
    )
    tools.v_net_visibility(input="vertex", output="visibility")
    assert tools.v_info(map="visibility", format="json")["lines"] == 0


def test_line_with_one_vertex_before_other_lines(
    xy_dataset_session: SessionHandle,
) -> None:
    """The single vertex must not be linked to the segment of the next line"""
    tools = Tools(session=xy_dataset_session)
    tools.v_in_ascii(
        input=StringIO("L 1\n6 2\nL 2\n3 2\n8 6\nL 2\n0 1\n2 9\n"),
        output="lines",
        format="standard",
        flags="n",
    )
    tools.v_net_visibility(input="lines", output="visibility")
    # All pairs of the five vertices except (6, 2)-(2, 9), which crosses a line
    assert tools.v_info(map="visibility", format="json")["lines"] == 9
