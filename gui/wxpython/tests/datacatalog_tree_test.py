# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test reading the content of projects for the data catalog"""

from __future__ import annotations

from pathlib import Path
from queue import Queue
from typing import TYPE_CHECKING

import pytest

import grass.script as gs

pytest.importorskip("wx")

if TYPE_CHECKING:
    from grass.script.setup import SessionHandle

pytestmark = pytest.mark.needs_solo_run


def test_lazy_location_tree_removes_session_file(
    gui_session: SessionHandle, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Listing only the mapsets leaves no temporary session file behind"""
    from datacatalog import tree

    session_files = []
    create_environment = gs.create_environment

    def recording_create_environment(*args):
        gisrc, env = create_environment(*args)
        session_files.append(Path(gisrc))
        return gisrc, env

    monkeypatch.setattr(tree.gs, "create_environment", recording_create_environment)
    gisenv = gs.gisenv(env=gui_session.env)
    queue: Queue = Queue()

    tree.getLocationTree(gisenv["GISDBASE"], gisenv["LOCATION_NAME"], queue, lazy=True)

    assert queue.get_nowait() == ({"PERMANENT": []}, None)
    assert not session_files[0].exists()
