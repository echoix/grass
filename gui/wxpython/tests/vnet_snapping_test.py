# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test activating the snapping to nodes in vector network analysis"""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock, Mock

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

    # parent is a required argument of the real dialog.
    assert dialog.call_args.kwargs["parent"] is nodes.mapWin

    nodes.data.SetSnapping.assert_called_with(False)
    nodes.snapping.emit.assert_called_once_with(evt="deactivated")


@pytest.mark.parametrize("layer_names", [["1", "2"], []], ids=["layers", "none"])
def test_refilling_layer_lists_keeps_snapping(
    gui_session: SessionHandle, layer_names: list[str]
) -> None:
    """Snapping is not validated while the layer lists are empty"""
    from vnet import dialogs

    dialog = MagicMock()
    dialog.refillingLayers = False
    dialog._parseMapStr.return_value = ("roads", "PERMANENT")
    dialog.vnet_mgr.IsSnappingActive.return_value = True
    dialog.OnNLayerSel = lambda event: dialogs.VNETDialog.OnNLayerSel(dialog, event)
    layers = MagicMock()
    layers.GetItems.return_value = layer_names
    # A real list sends a selection event when InsertLayers() resets its value.
    layers.InsertLayers.side_effect = lambda vector: dialog.OnNLayerSel(None)
    dialog.inputData = {
        key: layers if key.endswith("_layer") else MagicMock()
        for key in (
            "input",
            "arc_layer",
            "node_layer",
            "arc_column",
            "arc_backward_column",
            "node_column",
        )
    }

    dialogs.VNETDialog.OnVectSel(dialog, None)

    # Once before the lists are cleared and once after they are filled or left empty.
    assert dialog.vnet_mgr.Snapping.call_count == 2
