# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test GridModule with move="""

from __future__ import annotations

import os
import subprocess
import sys
from typing import TYPE_CHECKING

import pytest

import grass.script as gs
from grass.tools import Tools

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path


def run_grid(env: dict[str, str], arguments: str) -> None:
    """Run GridModule in a new process, because libgis keeps its first session"""
    code = (
        "from grass.pygrass.modules.grid import GridModule\n"
        f"GridModule({arguments}, processes=2).run()"
    )
    subprocess.run(
        [sys.executable, "-c", code],
        env=env,
        check=True,
        stderr=subprocess.PIPE,
        text=True,
    )


@pytest.fixture
def tools_env(tmp_path: Path) -> Generator[dict[str, str]]:
    """Environment of a session with an elevation raster in PERMANENT"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(env=session.env)
        tools.g_region(n=10, s=0, e=10, w=0, res=1)
        tools.r_mapcalc(expression="elevation = row()")
        yield session.env


@pytest.fixture
def tools(tools_env: dict[str, str]) -> Tools:
    return Tools(env=tools_env)


def test_move_qualified_input(
    tools: Tools, tools_env: dict[str, str], tmp_path: Path
) -> None:
    """An input with a mapset name is read from its copy"""
    tools.g_mapset(flags="c", mapset="work")
    tools.g_region(n=10, s=0, e=10, w=0, res=1)
    move = str(tmp_path / "moved" / "project")

    run_grid(
        tools_env,
        f"'r.slope.aspect', elevation='elevation@PERMANENT', slope='slope', move={move!r}",
    )

    assert tools.r_univar(map="slope", format="json")["n"] > 0


def test_move_same_name_in_two_mapsets(
    tools: Tools, tools_env: dict[str, str], tmp_path: Path
) -> None:
    """Copies of maps with the same name would replace each other"""
    tools.g_mapset(flags="c", mapset="work")
    tools.g_region(n=10, s=0, e=10, w=0, res=1)
    tools.r_mapcalc(expression="elevation = 100")
    move = tmp_path / "moved" / "project"

    with pytest.raises(subprocess.CalledProcessError) as error:
        run_grid(
            tools_env,
            "'r.mapcalc.simple', expression='A + B', a='elevation@PERMANENT', "
            f"b='elevation@work', output='total', move={str(move)!r}",
        )

    assert "different mapsets" in error.value.stderr
    assert not move.exists()


@pytest.mark.parametrize("mapset", ["PERMANENT", "work"])
def test_move_to_existing_mapset(
    tools: Tools, tools_env: dict[str, str], tmp_path: Path, mapset: str
) -> None:
    """A mapset which exists under the move= path is not removed"""
    tools.g_mapset(flags="c", mapset="work")
    keep = tmp_path / "other" / mapset / "keep"
    keep.parent.mkdir(parents=True)
    keep.touch()

    with pytest.raises(subprocess.CalledProcessError) as error:
        run_grid(
            tools_env,
            "'r.slope.aspect', elevation='elevation@PERMANENT', slope='slope', "
            f"move={str(tmp_path / 'other')!r}",
        )

    assert f"Mapset <{mapset}> already exists" in error.value.stderr
    assert keep.exists()


def test_move_with_trailing_slash(
    tools: Tools, tools_env: dict[str, str], tmp_path: Path
) -> None:
    tools.g_mapset(flags="c", mapset="work")
    tools.g_region(n=10, s=0, e=10, w=0, res=1)
    move = str(tmp_path / "moved" / "project") + "/"

    run_grid(
        tools_env,
        "'r.slope.aspect', elevation='elevation@PERMANENT', slope='slope', "
        f"move={move!r}",
    )

    assert tools.r_univar(map="slope", format="json")["n"] > 0


def test_move_can_be_retried(
    tools: Tools, tools_env: dict[str, str], tmp_path: Path
) -> None:
    """A run which fails while copying does not block its path"""
    tools.g_mapset(flags="c", mapset="work")
    tools.g_region(n=10, s=0, e=10, w=0, res=1)
    move = str(tmp_path / "moved" / "project")
    arguments = "'r.slope.aspect', slope='slope', elevation={}, move=" + repr(move)

    with pytest.raises(subprocess.CalledProcessError):
        run_grid(tools_env, arguments.format("'missing'"))
    run_grid(tools_env, arguments.format("'elevation@PERMANENT'"))

    assert tools.r_univar(map="slope", format="json")["n"] > 0
