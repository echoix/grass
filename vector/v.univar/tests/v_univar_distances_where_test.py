# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the where option with the distance statistics of v.univar -d"""

import io
import os

import grass.script as gs
from grass.tools import Tools


def test_distances_only_between_selected_features(tmp_path):
    """Distances to features which the where option excludes were included"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.v_in_ascii(
            input=io.StringIO("0|0|1\n5000|0|0\n1|0|1\n3|0|1\n9000|0|0\n"),
            output="points",
            columns="x double, y double, selected int",
        )

        # A category of another layer does not select a feature.
        tools.v_category(
            input="points", output="layers", option="add", cat=1, step=0, layer=2
        )

        result = tools.v_univar(
            map="layers",
            type="point",
            where="selected = 1",
            flags="d",
            format="json",
        )

    assert result["n"] == 3
    assert (result["min"], result["max"], result["sum"]) == (1, 3, 6)
