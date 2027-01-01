# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test reading a layer linked by v.external with where"""

import json
import os

import pytest

import grass.script as gs
from grass.exceptions import CalledModuleError
from grass.tools import Tools


def test_where_applies_to_sequential_reading(tmp_path):
    """Filtered out features were read in place of the selected ones"""
    source = tmp_path / "points.geojson"
    features = [
        {
            "type": "Feature",
            "properties": {"value": value},
            "geometry": {"type": "Point", "coordinates": [value, 0]},
        }
        for value in (1, 2, 3)
    ]
    source.write_text(json.dumps({"type": "FeatureCollection", "features": features}))
    project = tmp_path / "project"
    gs.create_project(project, epsg=4326)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.v_external(
            input=source, layer="points", output="linked", where="value > 1"
        )

        text = tools.v_out_ascii(input="linked", format="point").text

    assert [line.split("|")[0] for line in text.splitlines()] == ["2", "3"]


def test_rejected_where_is_an_error(tmp_path):
    """A filter which OGR rejects linked all features"""
    source = tmp_path / "points.geojson"
    feature = {
        "type": "Feature",
        "properties": {"value": 1},
        "geometry": {"type": "Point", "coordinates": [1, 0]},
    }
    source.write_text(json.dumps({"type": "FeatureCollection", "features": [feature]}))
    project = tmp_path / "project"
    gs.create_project(project, epsg=4326)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        with pytest.raises(CalledModuleError, match="attribute filter"):
            tools.v_external(
                input=source, layer="points", output="linked", where="no_column > 1"
            )

        assert not gs.list_strings("vector", env=session.env)
