"""Test r.path handling of start points on and outside the region edges"""

import os

import pytest

import grass.script as gs
from grass.exceptions import CalledModuleError
from grass.tools import Tools


@pytest.fixture
def session(tmp_path):
    """Session in an XY project with a 6 by 5 cell region"""
    project = tmp_path / "xy_test"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(s=0, n=5, w=0, e=6, res=1)
        tools.r_mapcalc(expression="elevation = 100 - row() - col()")
        tools.r_watershed(elevation="elevation", drainage="direction", flags="s")
        yield session


@pytest.mark.parametrize("point", [(0.5, 0.5), (5.5, 0.5), (0.5, 4.5), (5.5, 4.5)])
def test_start_point_in_corner_cell(session, point):
    """Start points in the corner cells are accepted"""
    tools = Tools(session=session)
    tools.r_path(input="direction", raster_path="path", start_coordinates=point)


@pytest.mark.parametrize(
    "point",
    [
        (3, 0),  # south edge
        (6, 2.5),  # east edge
        (-0.5, 2.5),  # west of the region, within one cell
        (3, 5.5),  # north of the region, within one cell
    ],
)
def test_start_point_outside_region(session, point):
    """Start points on the south or east edge or outside are rejected"""
    tools = Tools(session=session)
    with pytest.raises(CalledModuleError):
        tools.r_path(input="direction", raster_path="path", start_coordinates=point)
