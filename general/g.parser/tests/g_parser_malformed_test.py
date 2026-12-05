"""Tests that malformed scripts and arguments are rejected without crashing"""

import os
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
            ["g.parser", "-s", str(path), *args],
            env=session.env,
            capture_output=True,
            text=True,
            check=False,
        )

    return run


@pytest.mark.parametrize(
    "script",
    [
        MODULE + FLAG_F.replace("key: f", "key"),
        MODULE + OPTION_A.replace("key: a", "key"),
        "# %module\n# % description\n# %end\n",
    ],
)
def test_heading_without_colon(run_parser, script):
    """A heading line with a key but no colon is an error, not a crash."""
    result = run_parser(script)
    assert result.returncode == 1
    assert "Missing value" in result.stderr


def test_long_argument_key(run_parser):
    """A key=value argument with an over-long key is an invalid parameter."""
    result = run_parser(MODULE + OPTION_A, "a" * 80 + "=1")
    assert result.returncode == 1
    assert "is not a valid parameter" in result.stderr


def test_long_rule_token(run_parser):
    """A rule token longer than any buffer is reported as unknown."""
    rules = f"# %rules\n# % requires_all: a,{'x' * 300}\n# %end\n"
    result = run_parser(MODULE + OPTION_A + rules)
    assert result.returncode == 1
    assert "Unknown option or flag" in result.stderr


@pytest.mark.parametrize(
    ("rule", "args", "message"),
    [
        ("requires: a,nosuch", [], "in rule at line"),
        ("requires: a,nosuch", ["a=1"], "in rule at line"),
        ("exclusive:", ["a=1"], "in rule at line"),
        ("requires: -f", ["-f"], "Too few options in rule"),
        ("excludes: a", [], "Too few options in rule"),
    ],
)
def test_bad_rule_is_rejected_whatever_the_arguments(run_parser, rule, args, message):
    """Unknown names and too few tokens fail when the script is read."""
    script = MODULE + OPTION_A + FLAG_F + f"# %rules\n# % {rule}\n# %end\n"
    result = run_parser(script, *args)
    assert result.returncode == 1
    assert message in result.stderr


@pytest.mark.parametrize(
    "gisprompt", ["YES", "old,cell", "x" * 100, ",".join(["x" * 100] * 3)]
)
def test_gisprompt_with_missing_or_long_parts(run_parser, gisprompt):
    """A malformed gisprompt must not crash the parser."""
    option = OPTION_A.replace("# %end", f"# % gisprompt: {gisprompt}\n# %end")
    result = run_parser(MODULE + option, "a=1")
    assert result.returncode == 0, result.stderr
