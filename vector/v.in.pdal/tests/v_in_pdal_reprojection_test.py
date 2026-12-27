# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of v.in.pdal when points cannot be reprojected"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

import grass.script as gs
from grass.exceptions import CalledModuleError
from grass.tools import Tools


@pytest.fixture(scope="module")
def unprojectable_las(tmp_path_factory) -> Path:
    """LAS file whose second point has a latitude which cannot be transformed"""
    if shutil.which("pdal") is None:
        pytest.skip("pdal command line tool not available")
    tmp_path = tmp_path_factory.mktemp("unprojectable")
    csv_file = tmp_path / "points.csv"
    las_file = tmp_path / "points.las"
    csv_file.write_text("X,Y,Z\n-79,36,1\n-79,100,2\n")
    subprocess.run(
        [
            "pdal",
            "translate",
            "-i",
            str(csv_file),
            "-o",
            str(las_file),
            "-r",
            "text",
            "-w",
            "las",
            "--writers.las.a_srs=EPSG:4326",
            "--writers.las.scale_x=0.000001",
            "--writers.las.scale_y=0.000001",
        ],
        check=True,
        capture_output=True,
    )
    return las_file


@pytest.fixture(scope="module")
def session(tmp_path_factory):
    """Active session in a project with a CRS which differs from the data"""
    project = tmp_path_factory.mktemp("v_in_pdal_project") / "test"
    gs.create_project(project, epsg="3358")
    with gs.setup.init(project, env=os.environ.copy()) as session:
        if shutil.which("v.in.pdal", path=session.env["PATH"]) is None:
            pytest.skip("v.in.pdal not available (GRASS built without PDAL)")
        yield session


def test_import_fails_when_point_cannot_be_reprojected(session, unprojectable_las):
    """Points are not silently left out and no partial map is left behind"""
    tools = Tools(session=session)
    with pytest.raises(CalledModuleError, match="reproject"):
        tools.v_in_pdal(input=unprojectable_las, output="unprojectable")
    found = gs.find_file("unprojectable", element="vector", env=session.env)
    assert not found["name"]
