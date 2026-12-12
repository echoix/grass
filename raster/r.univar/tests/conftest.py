"""Fixtures for the r.univar tests."""

import os

import pytest

import grass.script as gs
from grass.tools import Tools


@pytest.fixture(scope="module")
def session_with_maps(tmp_path_factory):
    """A GRASS session with maps of null cells, extreme and large values."""
    project = tmp_path_factory.mktemp("r_univar") / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(n=10, s=0, e=10, w=0, res=1)
        tools.r_mapcalc(expression="all_null = null()")
        tools.r_mapcalc(expression="zones = if(col() <= 5, 1, 2)")
        tools.r_mapcalc(expression="data = if(col() <= 5, row(), null())")
        tools.r_mapcalc(expression="dbl_max = 1.7976931348623157e308")
        tools.r_mapcalc(expression="minus_dbl_max = -1.7976931348623157e308")
        tools.r_mapcalc(expression="dbl_min = 2.2250738585072014e-308")
        tools.r_mapcalc(expression="large_int = if(col() <= 5, 50000, -50000)")
        yield session


@pytest.fixture(scope="module")
def large_session(tmp_path_factory):
    """A GRASS session with a raster large enough to be split among threads.

    The mask source covers the first 2000 of 4000 columns, so a quarter of the
    cells are unmasked.
    """
    project = tmp_path_factory.mktemp("r_univar_large") / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(n=2000, s=0, e=4000, w=0, res=1)
        tools.r_mapcalc(expression="values = row()")
        tools.r_mapcalc(expression="mask_source = if(col() <= 2000, 1, null())")
        yield session
