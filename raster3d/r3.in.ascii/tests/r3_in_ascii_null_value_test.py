# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the null_value option of r3.in.ascii"""

import os
from io import StringIO

import grass.script as gs
from grass.tools import Tools

ASCII = """\
north: 1
south: 0
east: 3
west: 0
top: 1
bottom: 0
rows: 1
cols: 3
levels: 1
0 0.25 5
"""


def test_only_whole_value_is_null(tmp_path):
    """A value which only starts with the null value string is not NULL"""
    project = tmp_path / "xy_test"
    gs.create_project(project)
    with (
        gs.setup.init(project, env=os.environ.copy()) as session,
        Tools(session=session) as tools,
    ):
        tools.g_region(n=1, s=0, e=3, w=0, t=1, b=0, res=1, res3=1)
        tools.r3_in_ascii(input=StringIO(ASCII), output="imported", null_value="0")
        data = tools.r3_out_ascii(input="imported", flags="h", precision=2).stdout
        assert data.split() == ["*", "0.25", "5.00"]
