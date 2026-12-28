# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

import os
from pathlib import Path

import pytest

import grass.script as gs
from grass.tools import Tools


@pytest.fixture
def session(tmp_path):
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        yield session


def test_truncated_history_file(session):
    """A truncated history file gives a warning, not a crash."""
    tools = Tools(session=session)
    tools.g_region(n=1, s=0, e=1, w=0, t=1, b=0, res3=1)
    tools.r3_mapcalc(expression="volume = 1")
    gisenv = gs.gisenv(env=session.env)
    mapset = Path(gisenv["GISDBASE"], gisenv["LOCATION_NAME"], gisenv["MAPSET"])
    history = mapset / "grid3" / "volume" / "hist"
    history.write_text(history.read_text().splitlines()[0] + "\n")

    result = tools.r3_info(map="volume", format="json")

    assert result["rows"] == 1
