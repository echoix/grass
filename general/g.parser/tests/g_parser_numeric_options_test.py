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
# % key: num
# % type: integer
# % options: 0-10
# % description: Integer with a range
# %end
# %option
# % key: free_num
# % type: integer
# % description: Integer without a range
# %end
# %option
# % key: dbl
# % type: double
# % options: 0-10
# % description: Double with a range
# %end
# %option
# % key: pair
# % type: double
# % key_desc: x,y
# % description: Pair of doubles
# %end
# %option
# % key: free_dbl
# % type: double
# % description: Double without a range
# %end
# %option
# % key: ipair
# % type: integer
# % key_desc: min,max
# % options: 0-100
# % description: Pair of integers with a range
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


@pytest.mark.parametrize(
    "option",
    [
        "num=5",
        "num=+5",
        "num=0",
        "num=10",
        "free_num=-2147483648",
        "free_num=2147483647",
        "free_num=4294967295",
        "free_num=9223372036854775807",
        "free_num=-",
        "dbl=0.5",
        "dbl=1e1",
        "free_dbl=-1.5e-3",
        "free_dbl=.5",
        "pair=1.5,-2e1",
        "pair=55:58W,33:18:30.5S",
        "free_dbl=0:02",
    ],
)
def test_valid_numbers_are_accepted(session, script, option):
    """Well-formed numbers are accepted and passed on as written"""
    result = parse(session, script, option)
    assert result.returncode == 0, result.stderr
    assert f"opt_{option}\n" in result.stdout


@pytest.mark.parametrize(
    "option",
    [
        "num=5x",
        "num=1.5e1",
        "num=2.5",
        "num=0x5",
        "free_num=9223372036854775808",
        "free_num=-9223372036854775809",
        "free_num=99999999999999999999",
        "dbl=0.5.5",
        "dbl=0.5x",
        "free_dbl=1,5",
        "free_dbl=5:x",
        "dbl=0:02",
        "free_num= ",
        "free_dbl= ",
    ],
)
def test_malformed_numbers_are_rejected(session, script, option):
    """Trailing characters and integers not fitting in 64 bits are invalid"""
    key, _, value = option.partition("=")
    result = parse(session, script, option)
    assert result.returncode != 0
    assert f"Invalid value <{value}> for parameter <{key}>" in result.stderr


@pytest.mark.parametrize("option", ["num=11", "num=-1", "num=4294967297", "dbl=10.5"])
def test_values_outside_range_are_rejected(session, script, option):
    """Well-formed numbers outside the declared range are out of range"""
    result = parse(session, script, option)
    assert result.returncode != 0
    assert "out of range" in result.stderr


def test_each_value_of_a_tuple_is_checked(session, script):
    """Each item of a key_desc tuple is validated on its own"""
    result = parse(session, script, "pair=1.5,x")
    assert result.returncode != 0
    assert "Invalid value <x> for parameter <pair>" in result.stderr


@pytest.mark.parametrize(
    "option",
    ["num=5 ", "num= 5", "num=5\n", "num=5\r", "free_dbl=1.5 ", "free_dbl=2\n"],
)
def test_white_space_around_numbers_is_accepted(session, script, option):
    """White space around a number, such as a newline from a command, is allowed"""
    result = parse(session, script, option)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("option", ["pair=,", "pair=-,5"])
def test_tuple_without_a_first_value_is_rejected(session, script, option):
    """Only commas, or a "-" as the first item, is not a tuple of numbers"""
    result = parse(session, script, option)
    assert result.returncode != 0
    assert f"Invalid value <{option.partition('=')[2]}>" in result.stderr


def test_range_applies_to_every_value_of_a_tuple(session, script):
    """A later item of a tuple is compared with the range too"""
    result = parse(session, script, "ipair=0,100")
    assert result.returncode == 0, result.stderr
    result = parse(session, script, "ipair=50,150")
    assert result.returncode != 0
    assert "Value <150> out of range" in result.stderr


@pytest.mark.parametrize("option", ["pair=5,-", "pair=1,2,-,-"])
def test_dash_inside_a_list_is_rejected(session, script, option):
    """A "-" stands for standard input only as the whole answer"""
    result = parse(session, script, option)
    assert result.returncode != 0
    assert f"Invalid value <{option.partition('=')[2]}>" in result.stderr
