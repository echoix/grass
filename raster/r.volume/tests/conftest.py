# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Fixtures for the r.volume tests."""

import os

import pytest

import grass.script as gs
from grass.tools import Tools


@pytest.fixture(scope="module")
def session_with_maps(tmp_path_factory):
    """A GRASS session with data and a clump map with a masked-out area."""
    project = tmp_path_factory.mktemp("r_volume") / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(n=10, s=0, e=10, w=0, res=1)
        tools.r_mapcalc(expression="data = row()")
        tools.r_mapcalc(expression="clumps = if(col() <= 5, 1, null())")
        yield session
