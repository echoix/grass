# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test which mapset GridModule reads its inputs from"""

from __future__ import annotations

import os
import subprocess
import sys
from typing import TYPE_CHECKING

import pytest

import grass.script as gs
from grass.tools import Tools

if TYPE_CHECKING:
    from pathlib import Path


def run_grid(env: dict[str, str], arguments: str) -> None:
    """Run GridModule in a new process, because libgis keeps its first session"""
    code = (
        "from grass.pygrass.modules.grid import GridModule\n"
        f"GridModule({arguments}, processes=2).run()"
    )
    subprocess.run([sys.executable, "-c", code], env=env, check=True)


def test_input_from_current_mapset(tmp_path: Path) -> None:
    """A map of the current mapset wins over one of the same name in PERMANENT"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(env=session.env)
        tools.r_mapcalc(expression="value = 1")
        tools.g_mapset(flags="c", mapset="work")
        tools.g_region(n=10, s=0, e=10, w=0, res=1)
        tools.r_mapcalc(expression="value = 100")

        run_grid(
            session.env,
            "'r.mapcalc.simple', expression='A', a='value', output='result'",
        )

        assert tools.r_univar(map="result", format="json")["min"] == 100


@pytest.mark.parametrize("move", [False, True])
def test_input_from_permanent_and_basename(tmp_path: Path, move: bool) -> None:
    """Unqualified maps are found with move=, and other values are not changed"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(env=session.env)
        tools.g_region(n=10, s=0, e=10, w=0, res=1)
        tools.r_mapcalc(expression="value = 7")
        tools.g_mapset(flags="c", mapset="work")
        tools.g_region(n=10, s=0, e=10, w=0, res=1)

        arguments = "'r.mapcalc.simple', expression='A', a='value', output='result'"
        if move:
            arguments += f", move={str(tmp_path / 'moved' / 'project')!r}"
        run_grid(session.env, arguments)

        assert tools.r_univar(map="result", format="json")["min"] == 7
