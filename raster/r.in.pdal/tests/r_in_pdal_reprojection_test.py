# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of r.in.pdal and v.in.pdal when points cannot be reprojected"""

import shutil
import subprocess
from pathlib import Path

import pytest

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


def test_extent_fails_when_point_cannot_be_reprojected(session, unprojectable_las):
    """The extent is not printed with untransformed coordinates in it"""
    tools = Tools(session=session)
    with pytest.raises(CalledModuleError, match="Reprojection of the data extent"):
        tools.r_in_pdal(input=unprojectable_las, flags="g")


def test_import_fails_when_point_cannot_be_reprojected(session, unprojectable_las):
    """Points are not silently left out of the raster"""
    tools = Tools(session=session)
    tools.g_region(n=1, s=0, e=1, w=0, res=1)
    with pytest.raises(CalledModuleError, match="reproject"):
        tools.r_in_pdal(input=unprojectable_las, output="unprojectable", method="n")


def test_vector_import_fails_when_point_cannot_be_reprojected(
    session, unprojectable_las
):
    """v.in.pdal does not silently leave points out either"""
    if shutil.which("v.in.pdal", path=session.env["PATH"]) is None:
        pytest.skip("v.in.pdal not available")
    tools = Tools(session=session)
    with pytest.raises(CalledModuleError, match="reproject"):
        tools.v_in_pdal(input=unprojectable_las, output="unprojectable")
