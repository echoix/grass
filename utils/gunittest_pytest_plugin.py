# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Session for grass.gunittest tests run by pytest

The grass.gunittest tests (in testsuite directories) expect to run inside a
GRASS session, with the session variables in the process environment and the
data in the sample project (e.g., North Carolina). Set GRASS_TEST_PROJECT to
the path of that project to run them with pytest outside of a session. The
tests then run in a temporary mapset which is removed afterwards. Without
GRASS_TEST_PROJECT, the tests run in the current session (e.g., started with
grass --tmp-mapset ... --exec pytest).

The session is started by the first gunittest test that runs, so that it does
not affect the other pytest tests.

All files of a process run in that process, so state kept by the libraries
loaded in it (e.g., by grass.temporal, grass.lib, or grass.pygrass, such as the
region of the raster library) carries over to the next file.
"""

import os
import shutil
from pathlib import Path

import pytest


def _is_gunittest(path):
    """Tell if a test file is in a testsuite directory, as the collection patterns"""
    return path.parent.name == "testsuite"


@pytest.fixture(scope="session")
def _gunittest_mapset():
    """Temporary mapset in the sample project, with a global GRASS session"""
    project = os.environ.get("GRASS_TEST_PROJECT")
    if not project:
        yield None
        return
    project = Path(project)
    if not (project / "PERMANENT" / "DEFAULT_WIND").is_file():
        pytest.exit(
            f"GRASS_TEST_PROJECT is not a GRASS project: {project}",
            returncode=pytest.ExitCode.USAGE_ERROR,
        )
    import grass.script as gs
    from grass.experimental.create import create_temporary_mapset

    mapset = create_temporary_mapset(project.parent, location=project.name)
    # The tests and grass.gunittest read os.environ, so the session must be
    # global (no env=).
    with gs.setup.init(mapset.path):
        yield Path(mapset.path)
    shutil.rmtree(mapset.path, ignore_errors=True)


@pytest.fixture(autouse=True, scope="module")
def _gunittest_file(request, tmp_path_factory):
    """Run each testsuite file as the runner does: own directory, clean mapset

    Tests load data by relative path and may write files to the current
    directory, which must not be the source tree. After the file, the mapset is
    emptied and the environment and session variables restored, standing in for
    the new process and mapset per file of the runner. The mapset is emptied
    rather than replaced because libraries loaded in this process (e.g.,
    through grass.lib) keep the name of the mapset they started with.
    """
    if not _is_gunittest(request.path):
        yield
        return
    mapset = request.getfixturevalue("_gunittest_mapset")
    directory = tmp_path_factory.mktemp(request.path.stem)
    data = request.path.parent / "data"
    if data.is_dir():
        shutil.copytree(data, directory / "data")
    saved_environ = os.environ.copy()
    # The current mapset and the g.gisenv variables are in the GISRC file.
    saved_gisrc = Path(os.environ["GISRC"]).read_text() if mapset else None
    with pytest.MonkeyPatch.context() as mp:
        mp.chdir(directory)
        yield
    os.environ.clear()
    os.environ.update(saved_environ)
    if mapset:
        Path(os.environ["GISRC"]).write_text(saved_gisrc)
        for entry in mapset.iterdir():
            if entry.is_dir():
                shutil.rmtree(entry, ignore_errors=True)
            else:
                entry.unlink(missing_ok=True)
        shutil.copy(mapset.parent / "PERMANENT" / "DEFAULT_WIND", mapset / "WIND")
