# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the snapping when its map of nodes was changed by the user"""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import Mock

import pytest

pytest.importorskip("wx")

if TYPE_CHECKING:
    from grass.script.setup import SessionHandle

pytestmark = pytest.mark.needs_solo_run


@pytest.mark.parametrize("answer", ["ID_YES", "ID_NO"])
def test_changed_nodes_map(
    gui_session: SessionHandle, monkeypatch: pytest.MonkeyPatch, answer: str
) -> None:
    """The map is kept when overwriting is declined, computed again otherwise"""
    from vnet import vnet_core

    dialog = Mock()
    dialog.return_value.ShowModal.return_value = getattr(vnet_core.wx, answer)
    monkeypatch.setattr(vnet_core.wx, "MessageDialog", dialog)
    monkeypatch.setattr(vnet_core, "haveCtypes", True)
    monkeypatch.setattr(vnet_core, "CmdThread", Mock())
    monkeypatch.setattr(vnet_core, "VectMap", Mock())
    nodes = Mock()
    nodes.data.GetParams.return_value = ({"input": "roads@PERMANENT"}, [], {})
    nodes.snapPts.VectMapState.return_value = 0
    nodes.snapPts.GetVectMapName.return_value = "vnet_snap_points"
    # The nodes of this input map were computed before.
    computed = Mock()
    computed.GetVectMapName.return_value = "roads@PERMANENT"
    computed.VectMapState.return_value = 1
    nodes.snapData = {"inputMap": computed}

    vnet_core.SnappingNodes.ComputeNodes(nodes, activate=True)

    assert dialog.call_args.kwargs["parent"] is nodes.mapWin
    nodes.tmp_maps.DeleteTmpMap.assert_not_called()
    if answer == "ID_NO":
        nodes.tmp_maps.RemoveFromTmpMaps.assert_called_once_with(nodes.snapPts)
        assert "inputMap" not in nodes.snapData
        nodes.ComputeNodes.assert_called_once_with(False)
    else:
        nodes.snapping.emit.assert_called_once_with(evt="computing_points")
