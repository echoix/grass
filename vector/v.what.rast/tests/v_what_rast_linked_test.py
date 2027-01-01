# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test v.what.rast with a layer linked by v.external"""

import json
import os

import grass.script as gs
from grass.tools import Tools


def test_point_after_line(tmp_path):
    """A skipped feature was read in place of the following point"""
    source = tmp_path / "mixed.geojson"
    geometries = [
        {"type": "LineString", "coordinates": [[0.5, 0.5], [1.5, 0.5]]},
        # Boundaries with a centroid, and a feature with two parts.
        {
            "type": "Polygon",
            "coordinates": [
                [[0, 0], [2, 0], [2, 1], [0, 1], [0, 0]],
                [[0.5, 0.2], [0.5, 0.8], [1.5, 0.8], [1.5, 0.2], [0.5, 0.2]],
            ],
        },
        {
            "type": "MultiLineString",
            "coordinates": [[[0, 0], [1, 1]], [[1, 0], [2, 1]]],
        },
        {"type": "Point", "coordinates": [3.5, 0.5]},
    ]
    features = [
        {"type": "Feature", "properties": {}, "geometry": geometry}
        for geometry in geometries
    ]
    source.write_text(json.dumps({"type": "FeatureCollection", "features": features}))
    project = tmp_path / "project"
    gs.create_project(project, epsg=4326)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(n=1, s=0, e=5, w=0, res=1)
        tools.r_mapcalc(expression="column = col()")
        tools.v_external(input=source, layer="mixed", output="linked")

        text = tools.v_what_rast(
            map="linked", raster="column", type="point", flags="p"
        ).text

    # The point is in the fourth column.
    assert text.splitlines() == ["3|4"]
