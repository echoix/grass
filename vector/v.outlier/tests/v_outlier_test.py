# SPDX-FileCopyrightText: 2027 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of v.outlier"""

import os
from io import StringIO

import grass.script as gs
from grass.tools import Tools


def test_estimation_keeps_existing_table(tmp_path):
    """-e only reports point density, so it must not drop the <output>_aux table"""
    project = tmp_path / "project"
    gs.create_project(project)
    with (
        gs.setup.init(project, env=os.environ.copy()) as session,
        Tools(session=session) as tools,
    ):
        tools.v_in_ascii(input=StringIO("1|2|3\n"), output="points", z=3, flags="z")
        tools.db_connect(flags="d")
        tools.db_execute(sql="CREATE TABLE result_aux (x INTEGER)")

        tools.v_outlier(input="points", output="result", outlier="bad", flags="e")

        # Fails if the table was dropped.
        tools.db_select(sql="SELECT * FROM result_aux")
