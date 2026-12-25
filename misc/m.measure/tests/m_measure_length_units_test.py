# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of the length units of m.measure"""

import os

import pytest

import grass.script as gs
from grass.tools import Tools


@pytest.mark.parametrize("units", ["acres", "hectares"])
def test_length_with_area_units_is_in_meters(tmp_path, units):
    """A length is in meters, also where the map units are not"""
    project = tmp_path / "ll"
    gs.create_project(project, epsg="4326")
    with (
        gs.setup.init(project, env=os.environ.copy()) as session,
        Tools(session=session) as tools,
    ):
        result = tools.m_measure(coordinates=[0, 0, 0, 1], units=units, format="json")
    assert result["units"]["length"] == "meters"
    # One degree of latitude at the equator of the WGS84 ellipsoid
    assert result["length"] == pytest.approx(110574, abs=1)
