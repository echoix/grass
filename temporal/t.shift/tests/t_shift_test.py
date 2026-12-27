# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for t.shift"""

import os

import pytest

import grass.script as gs
from grass.tools import ToolError, Tools


@pytest.fixture
def tools(tmp_path):
    """Tools in a new XY project"""
    project = tmp_path / "test"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        yield Tools(session=session)


@pytest.mark.parametrize("granularity", ["1 month", "9000000 days"])
def test_shift_to_nonexistent_date_is_an_error(tools, granularity):
    """A shift to a date which does not exist fails and changes nothing"""
    tools.r_mapcalc(expression="a = 1")
    tools.t_create(output="series", title="title", description="description")
    tools.t_register(input="series", maps="a", start="2024-01-31", end="2024-02-01")
    with pytest.raises(ToolError, match="Unable to shift map"):
        tools.t_shift(input="series", granularity=granularity)
    info = tools.t_info(input="series", format="json")
    assert info["start_time"] == "2024-01-31 00:00:00"
