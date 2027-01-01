# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for v.net.visibility with inputs without vertices to connect"""

from io import StringIO

import pytest

from grass.tools import Tools


@pytest.mark.parametrize(
    "features",
    ["", "C 1 1\n1 1\n1 1\n", "B 1\n1 1\n"],
    ids=["empty", "centroid", "one_vertex_boundary"],
)
def test_input_without_points(xy_dataset_session, features):
    """An input without points to connect gives an empty map"""
    tools = Tools(session=xy_dataset_session)
    tools.v_in_ascii(
        input=StringIO(features), output="input", format="standard", flags="n"
    )
    tools.v_net_visibility(input="input", output="visibility")
    assert tools.v_info(map="visibility", format="json")["lines"] == 0
