# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of command line parsing using tools with suitable options"""

from io import StringIO

import pytest

from grass.tools import ToolError


@pytest.mark.parametrize(
    ("tool", "parameters", "count"),
    [
        ("r.circle", {"output": "circle", "coordinates": "-"}, 2),
        ("r.rescale", {"input": "none", "output": "rescaled", "to": "-"}, 2),
        ("r.transect", {"map": "none", "line": "-"}, 4),
    ],
)
def test_lone_dash_is_not_several_values(tools, tool, parameters, count):
    """An option which needs several values does not accept only a dash"""
    with pytest.raises(ToolError, match=f"must be provided in multiples of {count}"):
        tools.run(tool, **parameters)


def test_lone_dash_for_standard_input(tools):
    """v.what still accepts a dash for reading coordinates from standard input"""
    tools.v_in_ascii(input=StringIO("1|1\n"), output="points")
    result = tools.run_cmd(
        ["v.what", "map=points", "coordinates=-", "distance=1"], input="1,1\n"
    )
    assert "Map: points" in result.text
