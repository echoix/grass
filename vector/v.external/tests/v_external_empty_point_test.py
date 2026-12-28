# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

import os
import shutil
import subprocess

import pytest

import grass.script as gs
from grass.tools import Tools

# A CSV file with a WKT column is read by OGR as a layer with geometries.
CSV = """WKT,name
"POINT (1 2)",a
"POINT EMPTY",b
"MULTIPOINT ((3 4),EMPTY,(5 6))",c
"""


@pytest.fixture
def session(tmp_path):
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        yield session


def link(session, source):
    """Link the points layer of a data source as the vector map "points"."""
    tools = Tools(session=session)
    tools.v_external(input=str(source), layer="points", output="points", flags="o")
    return tools


def point_coordinates(tools, name):
    text = tools.v_out_ascii(input=name, format="point").text
    return [line.split("|")[:2] for line in text.splitlines()]


def test_empty_points_are_skipped_without_topology(session, tmp_path):
    """CSV has no random read, so features are read sequentially."""
    path = tmp_path / "points.csv"
    path.write_text(CSV)
    tools = link(session, path)

    tools.v_transform(input="points", output="copy")

    assert point_coordinates(tools, "copy") == [["1", "2"], ["3", "4"], ["5", "6"]]


@pytest.mark.skipif(not shutil.which("ogr2ogr"), reason="ogr2ogr is not available")
def test_empty_points_are_skipped_in_topology(session, tmp_path):
    """An empty point had NaN coordinates and made the map extent NaN."""
    csv = tmp_path / "points.csv"
    csv.write_text(CSV)
    path = tmp_path / "points.gpkg"
    subprocess.run(["ogr2ogr", str(path), str(csv)], check=True)

    tools = link(session, path)

    info = gs.vector_info("points", env=session.env)
    assert info["points"] == 3
    assert (info["west"], info["east"], info["south"], info["north"]) == (1, 5, 2, 6)
    assert point_coordinates(tools, "points") == [["1", "2"], ["3", "4"], ["5", "6"]]


@pytest.mark.skipif(not shutil.which("ogr2ogr"), reason="ogr2ogr is not available")
@pytest.mark.parametrize(
    ("empty", "line", "expected"),
    [
        ("LINESTRING EMPTY", "LINESTRING (1 2, 3 4)", {"lines": 1}),
        ("POLYGON EMPTY", "POLYGON ((1 2, 3 2, 3 4, 1 2))", {"areas": 1}),
    ],
    ids=["line", "polygon"],
)
def test_empty_lines_and_polygons_are_skipped(session, tmp_path, empty, line, expected):
    """Empty lines and polygons were registered without coordinates."""
    csv = tmp_path / "points.csv"
    csv.write_text(f'WKT,name\n"{empty}",a\n"{line}",b\n')
    path = tmp_path / "points.gpkg"
    subprocess.run(["ogr2ogr", str(path), str(csv)], check=True)

    link(session, path)

    info = gs.vector_info("points", env=session.env)
    assert {key: info[key] for key in expected} == expected
    assert (info["west"], info["south"]) == (1, 2)
