# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

import os
import shutil
import subprocess
import xml.etree.ElementTree as ET

import pytest

import grass.script as gs


@pytest.mark.parametrize("tool", ["db.in.ogr", "v.import"])
def test_encoding_option_has_description(tmp_path, tool):
    """The text under "descriptions" is only used for single option values."""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        xml = subprocess.run(
            [shutil.which(tool, path=session.env["PATH"]), "--interface-description"],
            env=session.env,
            capture_output=True,
            text=True,
            check=True,
        ).stdout

    description = ET.fromstring(xml).findtext("parameter[@name='encoding']/description")
    assert "Overrides encoding interpretation" in description
