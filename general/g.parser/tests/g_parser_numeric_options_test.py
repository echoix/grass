# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the validation of integer and double options by g.parser"""

import os
import shutil
import subprocess

import pytest

import grass.script as gs

SCRIPT = """\
# %module
# % description: Test of numeric options
# %end
# %option
# % key: pair
# % type: double
# % key_desc: x,y
# % description: Pair of doubles
# %end
# %option
# % key: ipair
# % type: integer
# % key_desc: min,max
# % options: 0-100
# % description: Pair of integers with a range
# %end
# %option
# % key: nums
# % type: integer
# % multiple: yes
# % description: List of integers
# %end
"""


@pytest.fixture(scope="module")
def session(tmp_path_factory):
    """Set up a GRASS session for the tests."""
    tmp_path = tmp_path_factory.mktemp("grass_session")
    project = "test_project"
    gs.create_project(tmp_path, project)
    with gs.setup.init(tmp_path / project, env=os.environ.copy()) as session:
        yield session


@pytest.fixture(scope="module")
def script(tmp_path_factory):
    """Return the path to a script which defines the options."""
    path = tmp_path_factory.mktemp("script") / "numeric_options.py"
    path.write_text(SCRIPT)
    return path


def parse(session, script, option):
    """Run g.parser on the script with one option and return the process"""
    return subprocess.run(
        [shutil.which("g.parser", path=session.env["PATH"]), "-s", str(script), option],
        env=session.env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_each_value_of_a_tuple_is_checked(session, script):
    """Each item of a key_desc tuple is validated on its own"""
    result = parse(session, script, "pair=1.5,x")
    assert result.returncode != 0
    assert "Invalid value <x> for parameter <pair>" in result.stderr


def test_valid_tuple_is_accepted(session, script):
    """A tuple of well-formed numbers is accepted and passed on as written"""
    result = parse(session, script, "pair=1.5,-2e1")
    assert result.returncode == 0, result.stderr
    assert "opt_pair=1.5,-2e1\n" in result.stdout


@pytest.mark.parametrize("option", ["pair=,", "nums=,", "nums=,,"])
def test_list_without_values_is_rejected(session, script, option):
    """A list or tuple of only commas has no values"""
    key = option.partition("=")[0]
    result = parse(session, script, option)
    assert result.returncode != 0
    assert f"Missing value for parameter <{key}>" in result.stderr


def test_empty_first_argument_of_a_list_is_rejected(session, tmp_path):
    """An empty argument without the option name gives a list no values"""
    path = tmp_path / "list_option.py"
    path.write_text(
        "# %module\n# % description: Test of a list option\n# %end\n"
        "# %option\n# % key: names\n# % type: string\n# % multiple: yes\n"
        "# % description: List of names\n# %end\n"
    )
    result = parse(session, path, "")
    assert result.returncode != 0
    assert "Missing value for parameter <names>" in result.stderr


def test_dash_as_first_value_of_a_tuple_is_rejected(session, script):
    """A "-" stands for standard input only as a whole answer"""
    result = parse(session, script, "pair=-,5")
    assert result.returncode != 0
    assert "Invalid value <-,5>" in result.stderr


def test_range_applies_to_every_value_of_a_tuple(session, script):
    """A later item of a tuple is compared with the range too"""
    result = parse(session, script, "ipair=0,100")
    assert result.returncode == 0, result.stderr
    result = parse(session, script, "ipair=50,150")
    assert result.returncode != 0
    assert "Value <150> out of range" in result.stderr
