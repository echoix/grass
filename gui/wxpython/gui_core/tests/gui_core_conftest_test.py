# SPDX-FileCopyrightText: 2027 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test that conftest.py makes tests in a GUI package use the installed GUI"""

from pathlib import Path

import pytest

import grass.script as gs

pytest.importorskip("wx")


def test_installed_package_is_imported(gui_session: gs.setup.SessionHandle) -> None:
    """The package comes from the installation, not from the source tree

    This needs to be in a directory inside a GUI package to test the hook in
    conftest.py, which keeps pytest from importing that package as gui_core.
    """
    import gui_core  # noqa: PLC0415

    installed = Path(gui_session.env["GRASS_GUIWXDIR"], "gui_core")
    assert Path(gui_core.__file__).parent.samefile(installed)
