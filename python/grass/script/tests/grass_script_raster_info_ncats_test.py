# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the number of categories from grass.script.raster_info"""

import os
from pathlib import Path

import grass.script as gs
from grass.tools import Tools


def test_raster_info_without_category_file(tmp_path: Path) -> None:
    """The number of categories is None when there is no category file."""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        Tools(session=session).r_mapcalc(expression="ones = 1")
        (project / "PERMANENT" / "cats" / "ones").unlink()
        assert gs.raster_info("ones", env=session.env)["ncats"] is None
