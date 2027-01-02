# SPDX-FileCopyrightText: 2027 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test that conftest.py keeps pytest from importing the Python packages"""

import pytest


def test_package_is_collected_as_directory(request: pytest.FixtureRequest) -> None:
    """No parent directory of this test is collected as a package

    Checking where a module comes from would not work here: in a run of several
    files, another test file may have imported the installed package before.
    """
    assert not any(
        isinstance(node, pytest.Package) for node in request.node.listchain()
    )
