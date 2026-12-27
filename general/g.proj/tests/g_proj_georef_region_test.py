# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for the region of a project created from a raster file"""

import os
from pathlib import Path

import pytest

import grass.script as gs
from grass.tools import Tools


@pytest.mark.parametrize(
    "geotransform",
    [
        "100, 10, 0, 220, 0, -10",  # north-up
        "100, 10, 0, 200, 0, 10",  # bottom-up
        "130, -10, 0, 220, 0, -10",  # right-to-left
    ],
    ids=["north_up", "bottom_up", "right_to_left"],
)
def test_default_region(tmp_path: Path, geotransform: str) -> None:
    """All orientations of the same extent give the same default region"""
    raster = tmp_path / "input.vrt"
    raster.write_text(
        '<VRTDataset rasterXSize="3" rasterYSize="2">'
        "<SRS>EPSG:32633</SRS>"
        f"<GeoTransform>{geotransform}</GeoTransform>"
        '<VRTRasterBand dataType="Byte" band="1"/>'
        "</VRTDataset>"
    )
    gs.create_project(tmp_path / "source")
    with gs.setup.init(tmp_path / "source", env=os.environ.copy()) as session:
        Tools(session=session).g_proj(georef=raster, project="new", format="plain")

    with gs.setup.init(tmp_path / "new", env=os.environ.copy()) as session:
        region = gs.region(env=session.env)

    keys = ("n", "s", "e", "w", "nsres", "ewres")
    assert [region[key] for key in keys] == [220, 200, 130, 100, 10, 10]
