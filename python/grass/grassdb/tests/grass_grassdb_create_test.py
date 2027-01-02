# SPDX-FileCopyrightText: 2027 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the project creation functions"""

import os

from grass.grassdb.create import _set_project_description, create_xy_project


def test_project_description_bytes(tmp_path):
    """The description is written in UTF-8 with one platform line ending"""
    project = tmp_path / "project"
    create_xy_project(project)

    _set_project_description(project, "Montr\u00e9al")

    expected = "Montr\u00e9al".encode() + os.linesep.encode()
    assert (project / "PERMANENT" / "MYNAME").read_bytes() == expected
