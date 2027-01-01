# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

import os

import pytest

import grass.script as gs
from grass.exceptions import CalledModuleError
from grass.tools import Tools


@pytest.fixture
def session(tmp_path):
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        yield session


@pytest.mark.parametrize(
    ("last_eta_doy", "end_period", "message"),
    [
        (119, 125, "No ETo map for day 119"),
        (126, 125, "No ETo map for day 126"),
        (122, 126, "end before end_period"),
    ],
    ids=["eta_doy_before", "eta_doy_after", "end_period"],
)
def test_day_without_eto_map(session, last_eta_doy, end_period, message):
    """Days not covered by the ETo maps give an error, not an invalid read."""
    tools = Tools(session=session)
    tools.g_region(n=1, s=0, e=1, w=0, res=1)
    tools.r_mapcalc(expression="eta_1 = 1")
    tools.r_mapcalc(expression="eta_2 = 1")
    tools.r_mapcalc(expression="doy_1 = 120")
    tools.r_mapcalc(expression=f"doy_2 = {last_eta_doy}")
    eto = [f"eto_{i}" for i in range(6)]
    for name in eto:
        tools.r_mapcalc(expression=f"{name} = 10")

    with pytest.raises(CalledModuleError, match=message):
        tools.i_evapo_time(
            eta="eta_1,eta_2",
            eta_doy="doy_1,doy_2",
            eto=eto,
            eto_doy_min=120,
            start_period=120,
            end_period=end_period,
            output="et",
        )


@pytest.mark.parametrize("last_eta_doy", [122, 125])
def test_eta_equal_to_eto(session, last_eta_doy):
    """With ETa equal to ETo, the result is the sum of ETo over the period."""
    tools = Tools(session=session)
    tools.g_region(n=1, s=0, e=1, w=0, res=1)
    eto = {day: 10 * (day - 119) for day in range(120, 126)}
    for day, value in eto.items():
        tools.r_mapcalc(expression=f"eto_{day} = {value}")
        tools.r_mapcalc(expression=f"doy_{day} = {day}")

    tools.i_evapo_time(
        eta=["eto_120", f"eto_{last_eta_doy}"],
        eta_doy=["doy_120", f"doy_{last_eta_doy}"],
        eto=[f"eto_{day}" for day in eto],
        eto_doy_min=120,
        start_period=120,
        end_period=125,
        output="et",
    )

    stats = tools.r_univar(map="et", format="json")
    assert stats["sum"] == pytest.approx(sum(eto.values()))
