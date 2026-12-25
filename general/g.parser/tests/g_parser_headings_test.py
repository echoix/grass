# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of the heading parsing of g.parser"""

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


@pytest.mark.parametrize(
    ("script", "key", "line"),
    [
        (MODULE + FLAG_F.replace("key: f", "key"), "key", 5),
        (MODULE + OPTION_A.replace("key: a", "key"), "key", 5),
        ("# %module\n# % description\n# %end\n", "description", 2),
        (MODULE + OPTION_A + "# %rules\n# % required\n# %end\n", "required", 10),
    ],
)
def test_heading_without_colon(run_parser, script, key, line):
    """A heading line with a key but no colon is an error, not a crash."""
    result = run_parser(script)
    assert result.returncode == 1
    assert f'Missing value for "{key}" at line {line}' in result.stderr


@pytest.mark.parametrize("line", ["# % continued description", "# % "])
def test_unused_heading_without_colon(run_parser, line):
    """A line without a colon which is not a known key is only a warning."""
    script = MODULE + OPTION_A.replace("# %end", f"{line}\n# %end")
    result = run_parser(script, "a=1")
    assert result.returncode == 0, result.stderr
