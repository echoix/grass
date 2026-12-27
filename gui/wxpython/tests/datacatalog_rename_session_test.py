# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the temporary session of renaming a map in the data catalog"""

from __future__ import annotations

from typing import TYPE_CHECKING
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock


import pytest

import grass.script as gs

pytest.importorskip("wx")

if TYPE_CHECKING:
    from grass.script.setup import SessionHandle

pytestmark = pytest.mark.needs_solo_run


def test_rename_dialog_removes_session_file(gui_session: SessionHandle) -> None:
    """The session file is removed even when the dialog is canceled"""
    from datacatalog.tree import DataCatalogTree

    env = gs.gisenv(env=gui_session.env)
    item = MagicMock()
    for attribute, name in (
        ("selected_grassdb", env["GISDBASE"]),
        ("selected_location", env["LOCATION_NAME"]),
        ("selected_mapset", env["MAPSET"]),
    ):
        setattr(item, attribute, [SimpleNamespace(data={"name": name})])
    session_files = []
    item._getNewMapName.side_effect = lambda *args, **kwargs: session_files.append(
        Path(kwargs["env"]["GISRC"])
    )

    DataCatalogTree.OnRenameMap(item, None)

    assert not session_files[0].exists()
