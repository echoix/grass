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


def _is_gunittest(path):
    """Tell if a test file is in a testsuite directory, as the collection patterns"""
    return path.parent.name == "testsuite"


def pytest_collection_finish(session):
    project = os.environ.get("GRASS_TEST_PROJECT")
    if not project or os.environ.get("GISRC"):
        return
    if not any(_is_gunittest(item.path) for item in session.items):
        return
    import grass.script as gs
    from grass.experimental.create import create_temporary_mapset

    project = Path(project)
    mapset = create_temporary_mapset(project.parent, location=project.name)
    # The tests and grass.gunittest read os.environ, so the session must be
    # global (no env=), and set up before the first setUpClass runs.
    _state["session"] = gs.setup.init(mapset.path)
    _state["mapset"] = mapset.path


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
def _mapset_per_testsuite_file(request):
    """Give each gunittest file its own mapset, as the grass.gunittest runner does"""
    if "session" not in _state or not _is_gunittest(request.path):
        yield
        return
    import grass.script as gs

    base = gs.gisenv()
    name = gs.legalize_vector_name(f"{request.path.stem}_{os.getpid()}")
    # The runner starts a new process per file, so nothing a file leaves in
    # the environment (e.g., WIND_OVERRIDE after a missing del_temp_region)
    # may reach the next one.
    saved_environ = os.environ.copy()
    gs.run_command("g.mapset", mapset=name, flags="c", quiet=True)
    yield
    os.environ.clear()
    os.environ.update(saved_environ)
    gs.run_command("g.mapset", mapset=base["MAPSET"], quiet=True)
    shutil.rmtree(
        Path(base["GISDBASE"]) / base["LOCATION_NAME"] / name, ignore_errors=True
    )
