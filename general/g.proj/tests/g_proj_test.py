# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of g.proj output formats"""

import json
import os

import pytest

import grass.script as gs
from grass.tools import Tools


@pytest.fixture
def tools_project_without_wkt_and_srid(tmp_path):
    """Tools in a project with only the PROJ_INFO and PROJ_UNITS files

    Projects created by older GRASS versions have no PROJ_WKT and PROJ_SRID.
    """
    gs.create_project(tmp_path, "old_project", epsg="3358")
    permanent = tmp_path / "old_project" / "PERMANENT"
    (permanent / "PROJ_WKT").unlink()
    (permanent / "PROJ_SRID").unlink()
    with gs.setup.init(tmp_path / "old_project", env=os.environ.copy()) as session:
        yield Tools(session=session, consistent_return_value=True)


def test_projjson_without_srid_and_wkt(tools_project_without_wkt_and_srid):
    """PROJJSON is created from the PROJ_INFO and PROJ_UNITS files"""
    result = tools_project_without_wkt_and_srid.g_proj(flags="p", format="projjson")
    assert result.text, result.stderr
    assert json.loads(result.text)["type"] == "ProjectedCRS"
