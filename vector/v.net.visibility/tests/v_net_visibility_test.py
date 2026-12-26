# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for v.net.visibility"""

from io import StringIO

from grass.tools import Tools


def test_line_with_one_vertex(xy_dataset_session):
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
