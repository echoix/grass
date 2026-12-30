# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

import os

import pytest

import grass.script as gs
from grass.tools import Tools


@pytest.fixture
def session(tmp_path):
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        yield session


@pytest.mark.parametrize("instruction", ["line", "rectangle"])
def test_long_instruction_line(session, tmp_path, instruction):
    """A line longer than 300 characters is read without overflowing."""
    instructions = tmp_path / "instructions.txt"
    instructions.write_text(f"{instruction} 1 1 9 9\n  color black{' ' * 400}\nend\n")
    output = tmp_path / "output.ps"

    tools = Tools(session=session)
    tools.ps_map(input=instructions, output=output)

    assert output.stat().st_size > 0
