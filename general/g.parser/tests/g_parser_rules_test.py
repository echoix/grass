# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the rule parsing of g.parser"""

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


def test_long_rule_token(run_parser):
    """A rule token longer than any fixed buffer is read in full."""
    long_key = "x" * 300
    option = OPTION_A.replace("key: a", f"key: {long_key}")
    rules = f"# %rules\n# % requires_all: a,{long_key}\n# %end\n"
    # Trigger the rule, so that the error shows which option the token resolved to.
    result = run_parser(MODULE + OPTION_A + option + rules, "a=1")
    assert result.returncode == 1
    assert f"<{long_key}>" in result.stderr


@pytest.mark.parametrize(
    ("rule", "args", "message"),
    [
        ("requires: a,nosuch", [], 'flag "nosuch" in rule at line 14'),
        ("requires: a,nosuch", ["a=1"], 'flag "nosuch" in rule at line 14'),
        ("exclusive:", ["a=1"], 'flag "" in rule at line 14'),
        ("requires: -f", ["-f"], 'Too few options in "requires" rule at line 14'),
        ("requires_all: a", [], 'Too few options in "requires_all" rule at line 14'),
        ("excludes: a", [], 'Too few options in "excludes" rule at line 14'),
        ("require: a,-f", [], 'Unknown rule type "require" at line 14'),
    ],
)
def test_bad_rule_is_rejected_whatever_the_arguments(run_parser, rule, args, message):
    """Unknown names and too few tokens fail when the script is read."""
    script = MODULE + OPTION_A + FLAG_F + f"# %rules\n# % {rule}\n# %end\n"
    result = run_parser(script, *args)
    assert result.returncode == 1
    assert message in result.stderr
