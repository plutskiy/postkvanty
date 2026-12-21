import logging
import threading

import pytest

from emqos import logging_config
from emqos.simulation.engine import SimulationEngine
from emqos.simulation.events import Observable


@pytest.fixture
def log_file(tmp_path):
    logging_config.shutdown_logging()
    path = logging_config.setup_logging(log_dir=tmp_path, console=False)
    yield path
    for handler in logging.getLogger().handlers:
        handler.flush()
    logging_config.shutdown_logging()


def _read(path):
    for handler in logging.getLogger().handlers:
        handler.flush()
    return path.read_text(encoding="utf-8")


def test_setup_is_idempotent_and_creates_file(log_file):
    assert logging_config.setup_logging() == log_file
    assert log_file.exists()
    tagged = [h for h in logging.getLogger().handlers if getattr(h, "_emqos_handler", False)]
    assert len(tagged) == 1


def test_observer_exception_is_logged_with_traceback(log_file):
    observable = Observable()

    def broken(event_type, data):
        raise RuntimeError("boom-observer")

    observable.add_observer(broken)
    observable.notify_observers("evt")
    text = _read(log_file)
    assert "boom-observer" in text
    assert "Traceback" in text


def test_engine_logs_lifecycle_and_listener_errors(log_file):
    engine = SimulationEngine()
    engine.add_event_listener(lambda *_: (_ for _ in ()).throw(ValueError("boom-listener")))
    engine.reset_simulation()
    text = _read(log_file)
    assert "Симуляция сброшена" in text
    assert "boom-listener" in text


def test_thread_exception_is_logged(log_file):
    def worker():
        raise RuntimeError("boom-thread")

    thread = threading.Thread(target=worker, name="crash-worker")
    thread.start()
    thread.join()
    text = _read(log_file)
    assert "boom-thread" in text
    assert "crash-worker" in text
