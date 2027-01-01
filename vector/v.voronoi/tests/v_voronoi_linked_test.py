# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test v.voronoi with a layer linked by v.external"""

import json
import os

import grass.script as gs
from grass.tools import Tools


def test_single_multipolygon(tmp_path):
    """Reading skipped boundaries by number failed and added centroids"""
    source = tmp_path / "multi.geojson"
    squares = [[[[x, 0], [x, 1], [x + 1, 1], [x + 1, 0], [x, 0]]] for x in (0, 2)]
    feature = {
        "type": "Feature",
        "properties": {"name": "squares"},
        "geometry": {"type": "MultiPolygon", "coordinates": squares},
    }
    source.write_text(json.dumps({"type": "FeatureCollection", "features": [feature]}))
    project = tmp_path / "project"
    gs.create_project(project, epsg=4326)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(n=2, s=-1, e=4, w=-1, res=1)
        tools.v_external(input=source, layer="multi", output="linked")
        tools.v_voronoi(input="linked", output="diagram", flags="t")

        info = tools.v_info(map="diagram", flags="t", format="json")

    assert info["centroids"] == 2
