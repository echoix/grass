# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test reading of long values by r3.in.ascii"""

import os
from io import StringIO

import pytest

import grass.script as gs
from grass.exceptions import CalledModuleError
from grass.tools import Tools

HEADER = """\
north: 1
south: 0
east: 1
west: 0
top: 1
bottom: 0
rows: 1
cols: 1
levels: 1
"""


@pytest.fixture
def tools(tmp_path):
    """Tools in a project with a region of one cell"""
    project = tmp_path / "xy_test"
    gs.create_project(project)
    with (
        gs.setup.init(project, env=os.environ.copy()) as session,
        Tools(session=session) as tools,
    ):
        tools.g_region(n=1, s=0, e=1, w=0, t=1, b=0, res=1, res3=1)
        yield tools


def test_value_longer_than_255_characters(tools):
    """A large number written without an exponent is read whole"""
    value = "1" + "0" * 300
    tools.r3_in_ascii(input=StringIO(HEADER + value), output="imported")
    info = tools.r3_info(map="imported", flags="r", format="json")
    assert info["max"] == pytest.approx(1e300)


def test_too_long_value_is_refused(tools):
    """A value which does not fit the buffer is an error, not split or cut"""
    with pytest.raises(CalledModuleError, match="Value is too long"):
        tools.r3_in_ascii(input=StringIO(HEADER + "1" * 2000), output="imported")


def test_long_null_value(tools):
    """A null_value longer than 255 characters is matched"""
    null = "n" * 300
    tools.r3_in_ascii(input=StringIO(HEADER + null), output="imported", null_value=null)
    assert tools.r3_out_ascii(input="imported", flags="h").stdout.split() == ["*"]


def test_null_value_with_surrounding_blanks(tools):
    """Blanks around null_value are ignored"""
    tools.r3_in_ascii(input=StringIO(HEADER + "*"), output="imported", null_value=" * ")
    assert tools.r3_out_ascii(input="imported", flags="h").stdout.split() == ["*"]


def test_blank_null_value_is_refused(tools):
    """A null_value with only blanks would match every value"""
    with pytest.raises(CalledModuleError, match="NULL-value value invalid"):
        tools.r3_in_ascii(
            input=StringIO(HEADER + "1"), output="imported", null_value=" "
        )
