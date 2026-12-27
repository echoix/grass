# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test adding a mapset to the search path with PyGRASS"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import grass.lib.gis as libgis
import grass.script as gs
from grass.pygrass.gis import VisibleMapset

if TYPE_CHECKING:
    from pathlib import Path

    import pytest


def test_add_keeps_default_search_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Check that the default mapsets stay when there is no SEARCH_PATH file

    PERMANENT of another user stays too, and no session is needed.
    """
    project = tmp_path / "test"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        gs.run_command("g.mapset", mapset="other", flags="c", env=session.env)
        gs.run_command("g.mapset", mapset="user", flags="c", env=session.env)
    # All mapsets belong to somebody else.
    monkeypatch.setattr(libgis, "G_mapset_permissions", lambda _mapset: 0)
    visible = VisibleMapset("user", project.name, str(tmp_path))

    visible.add("other")

    assert visible.read() == ["user", "PERMANENT", "other"]

    visible.reset()
    visible.extend(["other"])

    assert visible.read() == ["user", "PERMANENT", "other"]
