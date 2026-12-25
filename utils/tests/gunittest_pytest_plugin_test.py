# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of the pytest plugin which runs grass.gunittest tests"""

import os
import site
from pathlib import Path

import pytest

import grass.script as gs

pytest_plugins = ["pytester"]

UTILS = Path(__file__).parents[1]


@pytest.fixture(autouse=True)
def keep_user_site(monkeypatch):
    # Pytester changes HOME, which would hide pytest installed with pip --user.
    monkeypatch.setenv("PYTHONUSERBASE", site.getuserbase())


@pytest.fixture
def project(tmp_path):
    path = tmp_path / "project"
    gs.create_project(path)
    return path


def test_files_get_own_mapset_and_environment(pytester, project, monkeypatch):
    monkeypatch.setenv("GRASS_TEST_PROJECT", str(project))
    monkeypatch.setenv(
        "PYTHONPATH", f"{UTILS}{os.pathsep}{os.environ.get('PYTHONPATH', '')}"
    )
    suite = pytester.mkdir("testsuite")
    (suite / "data").mkdir()
    (suite / "data" / "input.txt").write_text("x")
    (suite / "test_a.py").write_text(
        "import os\n"
        "import grass.script as gs\n"
        "from grass.gunittest.case import TestCase\n"
        "class A(TestCase):\n"
        "    def test_a(self):\n"
        "        os.environ['LEAK'] = '1'\n"
        "        gs.run_command('r.mapcalc', expression='leak = 1')\n"
        "        gs.run_command('g.gisenv', set='LEAK=1')\n"
        "        gs.run_command('g.region', n=10, s=0, e=10, w=0, res=1)\n"
    )
    (suite / "test_b.py").write_text(
        "import os\n"
        "import grass.script as gs\n"
        "from grass.gunittest.case import TestCase\n"
        "class B(TestCase):\n"
        "    def test_b(self):\n"
        "        assert 'LEAK' not in os.environ\n"
        "        assert 'LEAK' not in gs.gisenv()\n"
        "        assert not gs.find_file('leak', element='cell')['name']\n"
        "        assert gs.region()['rows'] == 1\n"
        "        assert os.getcwd() != os.path.dirname(__file__)\n"
        "        assert open('data/input.txt').read() == 'x'\n"
    )
    before = sorted(path.name for path in project.iterdir())
    # The files must run in this order, which pytest-randomly would change.
    result = pytester.runpytest_subprocess(
        "-p", "gunittest_pytest_plugin", "-p", "no:randomly"
    )
    result.assert_outcomes(passed=2)
    assert sorted(path.name for path in project.iterdir()) == before


@pytest.mark.parametrize("name", ["missing", "."])
def test_invalid_project_is_a_usage_error(pytester, tmp_path, monkeypatch, name):
    monkeypatch.setenv("GRASS_TEST_PROJECT", str(tmp_path / name))
    monkeypatch.delenv("GISRC", raising=False)
    monkeypatch.setenv(
        "PYTHONPATH", f"{UTILS}{os.pathsep}{os.environ.get('PYTHONPATH', '')}"
    )
    suite = pytester.mkdir("testsuite")
    (suite / "test_a.py").write_text("def test_a():\n    pass\n")
    result = pytester.runpytest_subprocess("-p", "gunittest_pytest_plugin")
    assert result.ret == pytest.ExitCode.USAGE_ERROR
    result.stdout.fnmatch_lines(["*GRASS_TEST_PROJECT is not a GRASS project*"])
