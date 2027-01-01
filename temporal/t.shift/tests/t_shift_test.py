# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for t.shift"""

import os
from collections.abc import Generator
from pathlib import Path

import pytest

import grass.script as gs
from grass.tools import ToolError, Tools


@pytest.fixture
def tools(tmp_path: Path) -> Generator[Tools]:
    """Tools in a new XY project"""
    project = tmp_path / "test"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        yield Tools(session=session)


@pytest.mark.parametrize(
    ("granularity", "failing_map"), [("1 month", "b"), ("9000000 days", "a")]
)
def test_shift_to_nonexistent_date_is_an_error(
    tools: Tools, granularity: str, failing_map: str
) -> None:
    """A shift to a date which does not exist fails and changes nothing"""
    # With the shift by one month, only the second map can't be shifted
    tools.r_mapcalc(expression="a = 1")
    tools.r_mapcalc(expression="b = 2")
    tools.t_create(output="series", title="title", description="description")
    tools.t_register(input="series", maps="a", start="2024-01-01", end="2024-01-02")
    tools.t_register(input="series", maps="b", start="2024-01-31", end="2024-02-01")
    with pytest.raises(ToolError, match=f"{failing_map}@PERMANENT"):
        tools.t_shift(input="series", granularity=granularity)
    maps = tools.t_rast_list(input="series", format="json")["data"]
    assert [item["start_time"] for item in maps] == [
        "2024-01-01 00:00:00",
        "2024-01-31 00:00:00",
    ]
