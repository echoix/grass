# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of library values which are read from the environment only once"""

import os
import subprocess
import sys
from textwrap import dedent

import pytest

import grass.script as gs


@pytest.mark.skipif(
    sys.platform.startswith("win"),
    reason="On Windows, C has a cached environment and there is no libc putenv.",
)
def test_cached_values_are_copied(tmp_path):
    """Check that cached values do not point into the environment

    getenv() returns a pointer to storage which later environment changes may
    reuse or free (musl does). putenv() makes the storage a buffer owned by
    the test, so overwriting it simulates that with any C library.
    """
    first_log = tmp_path / "first.log"
    second_log = tmp_path / "second.log"
    first_log.touch()
    second_log.touch()
    code = f"""
        import ctypes
        import os
        from pathlib import Path
        import grass.lib.gis as libgis
        from grass.script.utils import decode

        libc = ctypes.CDLL(None)
        # G__home() is private, so grass.lib.gis does not provide it.
        library = next(Path(os.environ["GISBASE"], "lib").glob("*grass_gis.*"))
        g_home = ctypes.CDLL(str(library)).G__home
        g_home.restype = ctypes.c_char_p

        def put(variable):
            # Must stay alive because putenv() does not copy it.
            buffer = ctypes.create_string_buffer(variable.encode(), 4096)
            libc.putenv(buffer)
            return buffer

        user = put("LOGNAME=first_user")
        home = put("HOME=/first_home")
        log = put(r"GIS_ERROR_LOG={first_log}")
        libgis.G_whoami()
        g_home()
        libgis.G_warning(b"first warning")

        user.value = b"LOGNAME=second_user"
        home.value = b"HOME=/second_home"
        log.value = rb"GIS_ERROR_LOG={second_log}"
        libgis.G_warning(b"second warning")
        print(decode(libgis.G_whoami()), decode(g_home()))
        """
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        result = subprocess.run(
            [sys.executable, "-c", dedent(code)],
            env=session.env,
            capture_output=True,
            text=True,
            check=True,
        )

    assert result.stdout.split() == ["first_user", "/first_home"]
    assert "second warning" in first_log.read_text()
    assert not second_log.read_text()
