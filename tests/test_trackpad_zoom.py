import sys
from types import SimpleNamespace
from unittest.mock import Mock

from emqos.ui.workspace import SchemeWorkspace


def test_macos_pinch_zooms_canvas_and_ignores_other_widgets(monkeypatch):
    monitor = object()
    events = SimpleNamespace(
        addLocalMonitorForEventsMatchingMask_handler_=Mock(return_value=monitor),
        removeMonitor_=Mock(),
    )
    monkeypatch.setitem(sys.modules, 'AppKit', SimpleNamespace(
        NSEvent=events, NSEventMaskMagnify=1, NSEventMaskScrollWheel=2,
        NSEventModifierFlagControl=4))
    monkeypatch.setattr('emqos.ui.workspace.sys.platform', 'darwin')
    workspace = SchemeWorkspace()
    workspace.canvas = Mock()
    workspace.canvas.winfo_pointerxy.return_value = (120, 230)
    workspace.canvas.winfo_rootx.return_value = 100
    workspace.canvas.winfo_rooty.return_value = 200
    workspace.canvas.winfo_containing.return_value = workspace.canvas
    workspace._apply_zoom = Mock()
    workspace._setup_trackpad_zoom()
    callback = events.addLocalMonitorForEventsMatchingMask_handler_.call_args_list[0].args[1]
    event = Mock()
    event.magnification.return_value = 0.1

    assert callback(event) is None
    workspace._apply_zoom.assert_called_once_with(1.1, 20, 30)
    workspace.canvas.winfo_containing.return_value = object()
    assert callback(event) is event
    workspace._apply_zoom.assert_called_once()
    workspace._remove_trackpad_zoom()
    assert events.removeMonitor_.call_count == 2


def test_macos_two_finger_scroll_moves_both_axes_only_over_canvas(monkeypatch):
    events = SimpleNamespace(addLocalMonitorForEventsMatchingMask_handler_=Mock(return_value=object()))
    monkeypatch.setitem(sys.modules, 'AppKit', SimpleNamespace(
        NSEvent=events, NSEventMaskMagnify=1, NSEventMaskScrollWheel=2,
        NSEventModifierFlagControl=4))
    monkeypatch.setattr('emqos.ui.workspace.sys.platform', 'darwin')
    workspace = SchemeWorkspace()
    workspace.canvas = Mock()
    workspace.canvas.winfo_pointerxy.return_value = (10, 20)
    workspace.canvas.winfo_containing.return_value = workspace.canvas
    workspace._pan_view = Mock()
    workspace._setup_trackpad_zoom()
    callback = events.addLocalMonitorForEventsMatchingMask_handler_.call_args_list[1].args[1]
    event = Mock()
    event.modifierFlags.return_value = 0
    event.scrollingDeltaX.return_value = 4.5
    event.scrollingDeltaY.return_value = -7.5
    assert callback(event) is None
    workspace._pan_view.assert_called_once_with(-4.5, 7.5)
    event.modifierFlags.return_value = 4
    assert callback(event) is event


def test_windows_trackpad_wheel_pans_vertical_and_shift_horizontal(monkeypatch):
    monkeypatch.setattr('emqos.ui.workspace.sys.platform', 'win32')
    workspace = SchemeWorkspace()
    workspace._pan_view = Mock()
    event = SimpleNamespace(delta=120, num=None)
    assert workspace.on_pan_wheel(event) == 'break'
    assert workspace.on_pan_horizontal_wheel(event) == 'break'
    assert workspace._pan_view.call_args_list[0].args == (0, -40)
    assert workspace._pan_view.call_args_list[1].args == (-40, 0)
