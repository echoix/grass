# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test of category labels as values in r3.mapcalc"""

import os

import grass.script as gs
from grass.tools import Tools


def test_category_labels(tmp_path):
    """The @ operator looked up one category for a whole block of categories"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(n=1, s=0, e=3, w=0, t=1, b=0, res=1, res3=1)
        tools.r3_mapcalc(expression="classes = int(col())")
        # No tool sets the labels of a 3D raster, so write the file.
        cats = project / "PERMANENT" / "grid3" / "classes" / "cats"
        cats.write_text("# 3 categories\n\n\n0.00 0.00 0.00 0.00\n1:10\n2:20\n3:30\n")

        tools.r3_mapcalc(expression="labels = @classes")

        info = tools.r3_univar(map="labels", format="json")
    assert (info["min"], info["max"], info["sum"]) == (10, 30, 60)
