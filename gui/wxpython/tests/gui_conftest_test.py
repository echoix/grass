# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of the fixtures which report GUI errors"""

import pytest

wx = pytest.importorskip("wx")


def test_event_handler_exception_is_reported(wx_app, gui_errors):
    """An exception in an event handler, which wxPython only prints, is kept"""

    def fail(event):
        msg = "handler failed"
        raise ValueError(msg)

    frame = wx.Frame(None)
    frame.Bind(wx.EVT_BUTTON, fail)
    frame.ProcessEvent(wx.CommandEvent(wx.wxEVT_BUTTON))
    frame.Destroy()

    assert [str(error) for error in gui_errors] == ["handler failed"]
    gui_errors.clear()


def test_modal_dialogs_are_cancelled_and_reported(wx_app, gui_errors):
    """Modal dialogs don't wait for a user"""
    assert wx.MessageBox("first") == wx.CANCEL
    dialog = wx.MessageDialog(None, "text", caption="second")
    assert dialog.ShowModal() == wx.ID_CANCEL
    dialog.Destroy()

    assert [str(error) for error in gui_errors] == [
        "Modal message box: first",
        "Modal dialog: second",
    ]
    gui_errors.clear()
