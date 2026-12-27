# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test of r3.out.bin with a null value which is not a number"""

import os
from pathlib import Path

import pytest

import grass.script as gs
from grass.tools import ToolError, Tools


@pytest.mark.parametrize("null", ["nan", "inf"])
def test_integer_output_is_rejected(tmp_path: Path, null: str) -> None:
    project = tmp_path / "project"
    gs.create_project(project)
    output = tmp_path / "a.bin"
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.r3_mapcalc(expression="a = null()")

        with pytest.raises(ToolError, match="requires floating point output"):
            tools.r3_out_bin(input="a", output=output, null=null, bytes=4, flags="i")

    assert not output.exists()
