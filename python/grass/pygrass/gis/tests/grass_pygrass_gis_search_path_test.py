# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test adding a mapset to the search path with PyGRASS"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import grass.script as gs
from grass.pygrass.gis import VisibleMapset

if TYPE_CHECKING:
    from pathlib import Path

    import pytest


def test_add_keeps_default_search_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Check that the default mapsets stay when there is no SEARCH_PATH file"""
    project = tmp_path / "test"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        gs.run_command("g.mapset", mapset="other", flags="c", env=session.env)
        gs.run_command("g.mapset", mapset="user", flags="c", env=session.env)
        # PyGRASS calls libgis in this process, which reads the session from
        # os.environ and exits the process without one.
        for name, value in session.env.items():
            monkeypatch.setenv(name, value)
        visible = VisibleMapset("user", project.name, str(tmp_path))

        visible.add("other")

        assert visible.read() == ["user", "PERMANENT", "other"]
