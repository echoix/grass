# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the parsing of latitude and longitude values"""

import os

import pytest

import grass.script as gs
from grass.tools import Tools


@pytest.mark.parametrize(
    ("value", "expected"),
    [("1:02:03.5{}N", 1 + 2 / 60 + 3.5 / 3600), ("1:02.5{}N", 1 + 2.5 / 60)],
)
def test_long_fraction_of_a_coordinate(tmp_path, value, expected):
    """A fraction with many digits is read without overflowing a buffer"""
    project = tmp_path / "latlong"
    gs.create_project(project, epsg="4326")
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(n=value.format("0" * 80), s="0", e="1", w="0", res="1")
        north = tools.g_region(flags="p", format="json")["north"]
        assert north == pytest.approx(expected)
