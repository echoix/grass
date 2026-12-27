# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test activating the snapping to nodes without ctypes"""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import Mock

import pytest

pytest.importorskip("wx")

if TYPE_CHECKING:
    from grass.script.setup import SessionHandle

pytestmark = pytest.mark.needs_solo_run


def test_snapping_is_deactivated_without_ctypes(
    gui_session: SessionHandle, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The message has a window as parent and snapping is reported off"""
    from vnet import vnet_core

    message = Mock()
    monkeypatch.setattr(vnet_core, "GMessage", message)
    monkeypatch.setattr(vnet_core, "haveCtypes", False)
    nodes = Mock()

    vnet_core.SnappingNodes.ComputeNodes(nodes, activate=True)

    assert message.call_args.kwargs["parent"] is nodes.mapWin
    nodes.snapping.emit.assert_called_once_with(evt="deactivated")
