# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test r3.out.vtk"""

import os
from io import StringIO

import pytest

import grass.script as gs
from grass.exceptions import CalledModuleError
from grass.tools import Tools


@pytest.fixture
def session(tmp_path):
    """Session with 3D rasters x, y, z and a vector map named x"""
    gs.create_project(tmp_path / "xy_test")
    with (
        gs.setup.init(tmp_path / "xy_test", env=os.environ.copy()) as session,
        Tools(session=session) as tools,
    ):
        tools.g_region(n=3, s=0, e=3, w=0, t=3, b=0, res=1, res3=1, flags="3")
        for name, value in (("x", 1), ("y", 2), ("z", 3)):
            tools.r3_mapcalc(expression=f"{name} = {value}")
        tools.v_in_ascii(
            input=StringIO("1|1|1\n"), output="x", format="point", separator="pipe"
        )
        yield session


def test_vectormaps_are_inputs_not_new_vector_outputs(session, tmp_path):
    """The 3D raster maps of vectormaps must not clash with existing vector maps."""
    output = tmp_path / "out.vtk"
    with Tools(session=session) as tools:
        tools.r3_out_vtk(input="x", output=output, vectormaps="x,y,z")
    lines = output.read_text().splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("VECTORS"))
    # One vector per cell, with the x, y and z maps in this order.
    rows = [line.split() for line in lines[start + 1 : start + 28]]
    assert [[float(value) for value in row] for row in rows] == [[1, 2, 3]] * 27


def test_missing_vectormaps_raster_is_named_as_raster(session, tmp_path):
    with (
        Tools(session=session) as tools,
        pytest.raises(CalledModuleError, match="3D raster map <missing> not found"),
    ):
        tools.r3_out_vtk(output=tmp_path / "out.vtk", vectormaps="x,y,missing")
