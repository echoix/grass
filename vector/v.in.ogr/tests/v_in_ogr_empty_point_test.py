# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of v.in.ogr with empty points"""

import os
from pathlib import Path

import grass.script as gs
from grass.tools import Tools


def test_empty_point_is_skipped(tmp_path: Path) -> None:
    """An empty point is reported and not imported as a point at (0, 0)"""
    csv = tmp_path / "points.csv"
    csv.write_text(
        "id,WKT\n"
        '1,"POINT EMPTY"\n'
        '2,"POINT (1 2)"\n'
        '3,"MULTIPOINT (EMPTY, (3 4))"\n'
        '4,"GEOMETRYCOLLECTION (POINT EMPTY, POINT (5 6))"\n'
    )
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(
            env=session.env, capture_stderr=True, consistent_return_value=True
        )
        result = tools.v_in_ogr(input=csv, output="points", flags="o")
        points = tools.v_out_ascii(input="points", format="point").text
        cats = tools.v_db_select(map="points", columns="cat", flags="c").text

    assert "Skipping empty geometry feature" in result.stderr
    assert points.splitlines() == ["1|2|2", "3|4|3", "5|6|4"]
    assert cats.split() == ["1", "2", "3", "4"]
