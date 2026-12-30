# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test m.measure in projects with coordinates in feet"""

import os

import pytest

import grass.script as gs
from grass.tools import Tools


@pytest.mark.parametrize(
    ("epsg", "unit"),
    [("2264", "US feet"), ("2222", "feet")],
    ids=["us_survey_foot", "international_foot"],
)
def test_default_units_are_feet(tmp_path, epsg, unit):
    """The results were in meters and labeled as "units"."""
    project = tmp_path / "project"
    gs.create_project(project, epsg=epsg)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)

        result = tools.m_measure(
            coordinates=[0, 0, 100, 0, 100, 100, 0, 0], format="json"
        )

    assert result["units"] == {"length": unit, "area": f"square {unit}"}
    assert result["length"] == pytest.approx(341.421356)
    assert result["area"] == pytest.approx(5000)


@pytest.mark.parametrize("epsg", ["2264", "2222"], ids=["us_foot", "foot"])
def test_area_only_units_keep_length_in_feet(tmp_path, epsg):
    """With units=acres, the length was in meters and labeled "feet"."""
    project = tmp_path / "project"
    gs.create_project(project, epsg=epsg)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)

        result = tools.m_measure(
            coordinates=[0, 0, 100, 0, 100, 100, 0, 0], units="acres", format="json"
        )

    assert result["units"]["length"] == ("US feet" if epsg == "2264" else "feet")
    assert result["units"]["area"] == "acres"
    assert result["length"] == pytest.approx(341.421356)
    assert result["area"] == pytest.approx(5000 / 43560, rel=1e-5)


def test_area_only_units_give_length_in_meters_in_latlon(tmp_path):
    """With units=acres, the length in meters was labeled "degrees"."""
    project = tmp_path / "project"
    gs.create_project(project, epsg="4326")
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)

        result = tools.m_measure(coordinates=[0, 0, 0, 1], units="acres", format="json")

    assert result["units"]["length"] == "meters"
    assert result["length"] == pytest.approx(110574, rel=1e-4)
