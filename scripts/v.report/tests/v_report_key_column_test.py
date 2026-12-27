# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test of v.report -d when the key column is not the first one"""

import os
from io import StringIO
from pathlib import Path

import grass.script as gs
from grass.tools import Tools


def test_category_without_record_is_in_key_column(tmp_path: Path) -> None:
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.v_in_ascii(input=StringIO("0|0\n1|1\n"), output="points")
        tools.db_connect(flags="d")
        tools.db_execute(sql="CREATE TABLE points (name text, cat integer)")
        tools.db_execute(sql="INSERT INTO points VALUES ('known', 1)")
        tools.v_db_connect(map="points", table="points", key="cat")

        result = tools.v_report(map="points", option="coor", flags="d")

    lines = result.text.splitlines()
    assert lines[0].split("|")[:2] == ["name", "cat"]
    assert lines[2].split("|")[:2] == ["", "2"]
