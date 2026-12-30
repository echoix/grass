# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the timestamps of vector map layers in grass.temporal"""

import io
import os

import grass.script as gs
import grass.temporal as tgis
from grass.tools import Tools


def test_timestamp_of_layer(tmp_path, monkeypatch):
    """Reading and removing used the timestamp of layer 1 for every layer"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        # grass.temporal reads the session from os.environ.
        for key, value in session.env.items():
            monkeypatch.setenv(key, value)
        tools = Tools(session=session)
        tools.v_in_ascii(input=io.StringIO("0|0\n"), output="points")
        tools.v_timestamp(map="points", layer=1, date="1 jan 2000")
        tools.v_timestamp(map="points", layer=2, date="1 jan 2001")
        tgis.init()

        layer_2 = tgis.VectorDataset("points:2@PERMANENT")
        assert layer_2.read_timestamp_from_grass()
        assert layer_2.get_absolute_time()[0].year == 2001

        assert layer_2.remove_timestamp_from_grass()
        assert not layer_2.has_grass_timestamp()
        assert tgis.VectorDataset("points:1@PERMANENT").has_grass_timestamp()
