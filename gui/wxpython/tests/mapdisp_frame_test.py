# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test switching of the map display to 3D view"""

from unittest.mock import MagicMock, patch

import pytest

pytest.importorskip("wx")


def test_display_stays_in_2d_without_opengl(gui_session, wx_app):
    """Failure to create the GL window is reported and changes nothing else"""
    from mapdisp.frame import MapPanel

    display = MagicMock(spec=MapPanel)
    display.MapWindow3D = None
    display._giface = display.Map = display.tree = display._layerManager = None
    display.toolbars = {"map": MagicMock()}
    # wxPython fails this way when the display does not have GLX.
    error = SystemError("returned a result with an exception set")
    error.__cause__ = AssertionError("GLX is missing")

    with (
        patch("nviz.main.haveNviz", new=True),
        patch("nviz.main.GLWindow", side_effect=error),
        patch("mapdisp.frame.GError") as show_error,
    ):
        MapPanel.AddNviz(display)

    assert "GLX is missing" in show_error.call_args.kwargs["message"]
    assert display.MapWindow3D is None
    display.toolbars["map"].combo.SetValue.assert_called_once_with("2D view")
    display.toolbars["map"].Enable2D.assert_not_called()
