# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the percentiles of attribute values of v.univar -e"""

import io
import os

import grass.script as gs
from grass.tools import Tools


def test_null_values_are_not_percentile_values(tmp_path):
    """NULL values were sorted among the values as zeros"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.v_in_ascii(
            input=io.StringIO("0|0|7\n1|0|\n2|0|\n3|0|9\n4|0|8\n"),
            output="points",
            columns="x double, y double, value int",
        )

        result = tools.v_univar(
            map="points", column="value", type="point", flags="e", format="json"
        )

    assert (result["first_quartile"], result["median"], result["third_quartile"]) == (
        7,
        8,
        8,
    )
