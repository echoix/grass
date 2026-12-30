# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of the key=value argument handling of the option parser"""

import os
import shutil
import subprocess

import pytest

import grass.script as gs

MODULE = "# %module\n# % description: T\n# %end\n"
OPTION_A = "# %option\n# % key: a\n# % type: string\n# % description: A\n# %end\n"
FLAG_F = "# %flag\n# % key: f\n# % description: F\n# %end\n"


@pytest.fixture(scope="module")
def session(tmp_path_factory):
    """Set up a GRASS session for the tests."""
    tmp_path = tmp_path_factory.mktemp("grass_session")
    project = "test_project"
    gs.create_project(tmp_path, project)
    with gs.setup.init(tmp_path / project, env=os.environ.copy()) as session:
        yield session


@pytest.fixture
def run_parser(session, tmp_path):
    """Run g.parser on a script with the given arguments."""

    def run(script, *args):
        path = tmp_path / "t.py"
        path.write_text(script)
        return subprocess.run(
            [
                shutil.which("g.parser", path=session.env["PATH"]),
                "-s",
                str(path),
                *args,
            ],
            env=session.env,
            capture_output=True,
            text=True,
            check=False,
        )

    return run


@pytest.mark.parametrize("value", ["1", ""])
def test_long_argument_key(run_parser, value):
    """A key=value argument with an over-long key is an invalid parameter."""
    result = run_parser(MODULE + OPTION_A, "a" * 80 + "=" + value)
    assert result.returncode == 1
    assert "is not a valid parameter" in result.stderr
