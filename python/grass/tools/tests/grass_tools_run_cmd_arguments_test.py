# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test what Tools.run_cmd() accepts"""

from __future__ import annotations

import inspect

from grass.tools import Tools


def test_run_cmd_has_no_ignored_parameters() -> None:
    """Parameters which run_cmd() would not use are not part of its signature"""
    parameters = inspect.signature(Tools.run_cmd).parameters

    assert list(parameters) == ["self", "command", "input", "popen_options"]
