# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test opening workspace files saved in 3D view"""

from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

pytest.importorskip("wx")

WORKSPACE = """\
<?xml version="1.0" encoding="UTF-8"?>
<gxw>
  <layer_manager dim="0,0,800,600"/>
  <display name="Map Display 1" dim="0,0,800,600" extent="0,0,50,50,0,1" viewMode="3d">
    <nviz_state>
      <view>
        <v_position><x>0.70</x><y>0.16</y></v_position>
        <persp>
          <value>33</value><step>2</step><min>1</min><max>100</max>
        </persp>
        <v_height><value>25</value><min>-100</min><max>150</max></v_height>
        <twist><value>0</value><min>-180</min><max>180</max></twist>
        <z-exag>
          <value>1.00</value><min>0</min><max>10</max><llRatio>1.00</llRatio>
        </z-exag>
        <focus><x>24</x><y>24</y><z>38</z></focus>
        <background_color><value>255:255:255</value></background_color>
      </view>
      <light>
        <l_position><x>0.68</x><y>-0.68</y><z>80</z></l_position>
        <bright><value>44</value></bright>
        <ambient><value>20</value></ambient>
        <color><value>255:255:255</value></color>
      </light>
      <constant_planes>
        <plane>
          <height><value>5</value></height>
          <fine_resolution><value>6</value></fine_resolution>
          <color><value>100:100:100</value></color>
        </plane>
        <plane>
          <height><value>10</value></height>
          <fine_resolution><value>6</value></fine_resolution>
          <color><value>100:100:100</value></color>
        </plane>
      </constant_planes>
    </nviz_state>
  </display>
</gxw>
"""


@pytest.fixture
def workspace_file(tmp_path) -> Path:
    path = tmp_path / "view_3d.gxw"
    path.write_text(WORKSPACE, encoding="utf-8")
    return path


@pytest.fixture
def layer_manager(gui_session, wx_app):
    """Main window which has only the methods of its class"""
    from main_window.frame import GMFrame

    layer_manager = MagicMock(spec=GMFrame)
    layer_manager.notebookLayers = MagicMock()
    # BusyInfo needs a real window as its parent.
    with patch("lmgr.workspace.wx.BusyInfo"):
        yield layer_manager


def load_workspace(layer_manager, workspace_file):
    from lmgr.workspace import WorkspaceManager

    manager = WorkspaceManager(lmgr=layer_manager, giface=Mock())
    return manager.Load(str(workspace_file))


def test_3d_view_is_restored(layer_manager, workspace_file):
    """Settings of the 3D view are passed to the 3D view tools"""
    from nviz.main import NvizToolWindow, haveNviz

    if not haveNviz:
        pytest.skip("3D view is not available")
    layer_manager.nviz = Mock(spec=NvizToolWindow)

    assert load_workspace(layer_manager, workspace_file)

    state = layer_manager.nviz.UpdateState.call_args.kwargs
    assert state["view"]["persp"]["value"] == 33
    assert state["iview"]["height"]["value"] == 25
    assert state["light"]["bright"] == 44
    window = layer_manager.NewDisplay.return_value.MapWindow3D
    planes = [call.args for call in window.AddConstant.call_args_list]
    assert [(plane["constant"]["value"], name) for plane, name in planes] == [
        (5, 1),
        (10, 2),
    ]


def test_opens_in_2d_when_3d_view_is_not_available(layer_manager, workspace_file):
    """Workspace is opened even when the 3D window can't be created"""
    display = layer_manager.NewDisplay.return_value
    display.MapWindow3D = None

    assert load_workspace(layer_manager, workspace_file)

    display.toolbars["map"].combo.SetSelection.assert_not_called()
