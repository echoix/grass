# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test which mapset GridModule reads its inputs from"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import grass.script as gs
from grass.pygrass.modules.grid import GridModule
from grass.tools import Tools

if TYPE_CHECKING:
    from pathlib import Path

    import pytest


def test_input_from_current_mapset(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A map of the current mapset wins over one of the same name in PERMANENT"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        # GridModule reads the session from os.environ.
        for name, value in session.env.items():
            monkeypatch.setenv(name, value)
        tools = Tools()
        tools.r_mapcalc(expression="value = 1")
        tools.g_mapset(flags="c", mapset="work")
        tools.g_region(n=10, s=0, e=10, w=0, res=1)
        tools.r_mapcalc(expression="value = 100")

        GridModule(
            "r.mapcalc.simple",
            expression="A",
            a="value",
            output="result",
            processes=2,
        ).run()

        assert tools.r_univar(map="result", format="json")["min"] == 100
