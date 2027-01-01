# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of r.external with bottom-up and right-to-left rasters"""

import os
from pathlib import Path

import pytest

import grass.script as gs
from grass.tools import Tools


def write_vrt(path: Path, geotransform: str) -> None:
    """Write a GDAL raster with 2 rows and 3 columns holding values 1 to 6"""
    path.with_suffix(".bin").write_bytes(bytes(range(1, 7)))
    path.write_text(
        '<VRTDataset rasterXSize="3" rasterYSize="2">'
        f"<GeoTransform>{geotransform}</GeoTransform>"
        '<VRTRasterBand dataType="Byte" band="1" subClass="VRTRawRasterBand">'
        f'<SourceFilename relativeToVRT="1">{path.stem}.bin</SourceFilename>'
        "</VRTRasterBand></VRTDataset>"
    )


@pytest.mark.parametrize(
    ("geotransform", "expected_rows"),
    [
        # North-up, for reference
        ("100, 10, 0, 220, 0, -10", ["1 2 3", "4 5 6"]),
        # Bottom-up
        ("100, 10, 0, 200, 0, 10", ["4 5 6", "1 2 3"]),
        # Right-to-left
        ("130, -10, 0, 220, 0, -10", ["3 2 1", "6 5 4"]),
    ],
    ids=["north_up", "bottom_up", "right_to_left"],
)
def test_extent_and_values(
    tmp_path: Path, geotransform: str, expected_rows: list[str]
) -> None:
    """All orientations of the same extent are linked in the same place"""
    project = tmp_path / "project"
    gs.create_project(project)
    vrt = tmp_path / "input.vrt"
    write_vrt(vrt, geotransform)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(env=session.env)
        tools.r_external(input=vrt, output="linked", flags="o")
        info = tools.r_info(map="linked", format="json")
        tools.g_region(raster="linked")
        values = tools.r_out_ascii(input="linked", output="-", flags="h").text

    assert [info[key] for key in ("north", "south", "east", "west")] == [
        220,
        200,
        130,
        100,
    ]
    assert [row.strip() for row in values.splitlines()] == expected_rows
