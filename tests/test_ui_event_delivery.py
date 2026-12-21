import threading
from collections import deque
from types import SimpleNamespace
from unittest.mock import Mock

from emqos.ui.application import MainApplication


def test_simulation_events_are_coalesced_and_applied_on_ui_thread():
    app = MainApplication.__new__(MainApplication)
    app._closing = False
    app._event_lock = threading.Lock()
    app._latest_step_event = None
    app._pending_events = deque()
    app.simulation_engine = SimpleNamespace(run_id=2)
    app.update_simulation_time = Mock()
    app.update_system_metrics = Mock()
    app.update_simulation_info = Mock()
    app.status_indicator = SimpleNamespace(config=Mock())
    app.progress_bar = SimpleNamespace(stop=Mock())
    app.status_message = SimpleNamespace(config=Mock())
    main_thread = threading.get_ident()
    calls = []
    app.update_simulation_info.side_effect = lambda data: calls.append((threading.get_ident(), data))

    def producer():
        for i in range(1000):
            app.on_simulation_event("simulation_step", {"run_id": 2, "i": i})
        app.on_simulation_event("simulation_completed", {"run_id": 2})

    worker = threading.Thread(target=producer)
    worker.start()
    worker.join()
    app.update_simulation_info.assert_not_called()
    app._apply_simulation_events()
    assert calls == [(main_thread, {"run_id": 2, "i": 999})]
    app.status_message.config.assert_called_once_with(text="Симуляция завершена")


def test_simulation_events_from_stale_run_are_ignored():
    app = MainApplication.__new__(MainApplication)
    app._closing = False
    app._event_lock = threading.Lock()
    app._latest_step_event = None
    app._pending_events = deque()
    app.simulation_engine = SimpleNamespace(run_id=2)
    app.update_simulation_time = Mock()
    app.update_system_metrics = Mock()
    app.update_simulation_info = Mock()

    app.on_simulation_event("simulation_step", {"run_id": 1})
    app._apply_simulation_events()
    app.update_simulation_info.assert_not_called()
