# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test NULL cells of i.evapo.time"""

import os

import pytest

import grass.script as gs
from grass.tools import Tools


@pytest.mark.parametrize(
    ("day", "eto"),
    [("null()", "10"), ("120", "0")],
    ids=["eta_doy", "eto"],
)
def test_cell_without_data_is_null(tmp_path, day, eto):
    """The NULL was overwritten with a value left from the cell before"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(n=1, s=0, e=2, w=0, res=1)
        tools.r_mapcalc(expression="eta_1 = 1")
        tools.r_mapcalc(expression="eta_2 = 1")
        # Only the second cell lacks the day or has a zero ETo.
        tools.r_mapcalc(expression=f"doy_1 = if(col() == 1, 120, {day})")
        tools.r_mapcalc(expression="doy_2 = 122")
        names = [f"eto_{i}" for i in range(6)]
        for name in names:
            tools.r_mapcalc(expression=f"{name} = if(col() == 1, 10, {eto})")

        tools.i_evapo_time(
            eta="eta_1,eta_2",
            eta_doy="doy_1,doy_2",
            eto=names,
            eto_doy_min=120,
            start_period=120,
            end_period=124,
            output="et",
        )

        assert tools.r_univar(map="et", format="json")["n"] == 1


def test_eta_before_start_period_is_null(tmp_path):
    """The NULL was overwritten with a value left from the cell before"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(n=1, s=0, e=2, w=0, res=1)
        tools.r_mapcalc(expression="eta_1 = 1")
        tools.r_mapcalc(expression="eta_2 = 1")
        # Only the second cell has a day before the start of the period.
        tools.r_mapcalc(expression="doy_1 = if(col() == 1, 120, 118)")
        tools.r_mapcalc(expression="doy_2 = 122")
        names = [f"eto_{i}" for i in range(8)]
        for name in names:
            tools.r_mapcalc(expression=f"{name} = 10")

        tools.i_evapo_time(
            eta="eta_1,eta_2",
            eta_doy="doy_1,doy_2",
            eto=names,
            eto_doy_min=118,
            start_period=120,
            end_period=124,
            output="et",
        )

        assert tools.r_univar(map="et", format="json")["n"] == 1
