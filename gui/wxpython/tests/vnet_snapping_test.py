# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test activating the snapping to nodes in vector network analysis"""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import Mock

import pytest

pytest.importorskip("wx")

if TYPE_CHECKING:
    from grass.script.setup import SessionHandle

pytestmark = pytest.mark.needs_solo_run


def test_declined_overwrite_deactivates_snapping(
    gui_session: SessionHandle, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Answering No to the overwrite question leaves snapping inactive"""
    from vnet import vnet_core

    dialog = Mock()
    dialog.return_value.ShowModal.return_value = vnet_core.wx.ID_NO
    monkeypatch.setattr(vnet_core.wx, "MessageDialog", dialog)
    monkeypatch.setattr(vnet_core, "haveCtypes", True)
    nodes = Mock()
    nodes.data.GetParams.return_value = ({}, [], {})
    # The temporary map exists and was changed, and then it is deleted.
    nodes.tmp_maps.HasTmpVectMap.side_effect = [True, False]
    nodes.snapPts.VectMapState.return_value = 0
    nodes.snapData = {}
    nodes.ComputeNodes = lambda activate: vnet_core.SnappingNodes.ComputeNodes(
        nodes, activate
    )

    nodes.ComputeNodes(True)

    nodes.data.SetSnapping.assert_called_with(False)
    nodes.snapping.emit.assert_called_once_with(evt="deactivated")
