# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the parsing of latitude and longitude values"""

import pytest

import grass.script as gs
from grass.tools import Tools


@pytest.mark.parametrize("value", ["1:02:03.{}N", "1:02.{}N"])
def test_long_fraction_of_a_coordinate(tmp_path, value):
    """A fraction with many digits is read without overflowing a buffer"""
    project = tmp_path / "latlong"
    gs.create_project(project, epsg="4326")
    with gs.setup.init(project) as session:
        tools = Tools(session=session)
        tools.g_region(n=value.format("0" * 80), s="0", e="1", w="0", res="1")
        assert tools.g_region(flags="p", format="json")["north"] > 1
