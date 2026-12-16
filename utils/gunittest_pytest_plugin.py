# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Session for grass.gunittest tests run by pytest

The grass.gunittest tests (in testsuite directories) expect to run inside a
GRASS session, with the session variables in the process environment and the
data in the sample project (e.g., North Carolina). Set GRASS_TEST_PROJECT to
the path of that project to run them with pytest outside of a session. The
tests then run in a temporary mapset which is removed afterwards. Inside a
session (e.g., grass --tmp-mapset ... --exec pytest), nothing is done.

The session is started after collection and only when a gunittest test was
collected, so that it does not affect the other pytest tests.
"""

import os
import shutil
from pathlib import Path

import pytest

_state = {}

# Settings of the mapset itself, not data created by tests.
_KEPT_IN_MAPSET = {"WIND", "VAR", "SEARCH_PATH"}


def _is_gunittest(path):
    """Tell if a test file is in a testsuite directory, as the collection patterns"""
    return path.parent.name == "testsuite"


def pytest_addoption(parser):
    parser.addoption(
        "--xfail-from",
        action="append",
        default=[],
        metavar="FILE",
        help="Mark the tests whose node id starts with a line of FILE as "
        "xfail (strict), without changing the test files",
    )


def pytest_collection_modifyitems(config, items):
    prefixes = tuple(
        line.strip()
        for name in config.getoption("--xfail-from")
        for line in Path(name).read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    )
    if not prefixes:
        return
    marker = pytest.mark.xfail(
        reason="Known failure listed with --xfail-from", strict=True
    )
    for item in items:
        if item.nodeid.startswith(prefixes):
            item.add_marker(marker)


def pytest_collection_finish(session):
    project = os.environ.get("GRASS_TEST_PROJECT")
    # The OSGeo4W environment sets GISRC to a dummy value which is not a file.
    gisrc = os.environ.get("GISRC")
    if not project or (gisrc and Path(gisrc).is_file()):
        return
    if not any(_is_gunittest(item.path) for item in session.items):
        return
    project = Path(project)
    if not project.is_dir():
        pytest.exit(
            f"GRASS_TEST_PROJECT is not a directory: {project}",
            returncode=pytest.ExitCode.USAGE_ERROR,
        )
    import grass.script as gs
    from grass.experimental.create import create_temporary_mapset

    mapset = create_temporary_mapset(project.parent, location=project.name)
    # The tests and grass.gunittest read os.environ, so the session must be
    # global (no env=), and set up before the first setUpClass runs.
    _state["session"] = gs.setup.init(mapset.path)
    _state["mapset"] = Path(mapset.path)


@pytest.hookimpl(wrapper=True)
def pytest_make_collect_report(collector):
    """Import test files from their directory, as some build paths at import"""
    if not (isinstance(collector, pytest.Module) and _is_gunittest(collector.path)):
        return (yield)
    with pytest.MonkeyPatch.context() as mp:
        mp.chdir(collector.path.parent)
        return (yield)


# Run after the module fixtures are torn down, which still need the session
# when the run is interrupted.
@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session):
    if "session" in _state:
        _state.pop("session").finish()
        shutil.rmtree(_state.pop("mapset"), ignore_errors=True)


@pytest.fixture(autouse=True, scope="module")
def _run_in_results_directory(request, tmp_path_factory):
    """Run gunittest tests in a directory with a copy of data, as the runner does

    Tests load data by relative path and may write files to the current
    directory, which must not be the source tree.
    """
    if not _is_gunittest(request.path):
        yield
        return
    directory = tmp_path_factory.mktemp(request.path.stem)
    data = request.path.parent / "data"
    if data.is_dir():
        shutil.copytree(data, directory / "data")
    with pytest.MonkeyPatch.context() as mp:
        mp.chdir(directory)
        yield


@pytest.fixture(autouse=True, scope="module")
def _clean_state_after_testsuite_file(request):
    """Empty the mapset and restore region and environment after each test file

    This stands in for the new process and mapset per file of the runner. The
    mapset is emptied rather than replaced because libraries loaded in this
    process (e.g., through grass.lib) keep the name of the mapset they started with.
    """
    if "session" not in _state or not _is_gunittest(request.path):
        yield
        return
    saved_environ = os.environ.copy()
    yield
    os.environ.clear()
    os.environ.update(saved_environ)
    mapset = _state["mapset"]
    for entry in mapset.iterdir():
        if entry.name in _KEPT_IN_MAPSET:
            continue
        if entry.is_dir():
            shutil.rmtree(entry, ignore_errors=True)
        else:
            entry.unlink()
    shutil.copy(mapset.parent / "PERMANENT" / "DEFAULT_WIND", mapset / "WIND")
