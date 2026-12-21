from threading import Event

from emqos.components.instruments import SpectrumAnalyzerComponent
from emqos.components.laser import LaserComponent
from emqos.simulation.engine import SimulationEngine


TERMINAL_EVENTS = {"simulation_completed", "simulation_stopped", "simulation_error"}


def pause_at_first_step(engine, *, fail=False):
    observed_pause = Event()
    events = []

    def listener(kind, data):
        events.append(kind)
        if kind == "simulation_step" and data["step"] == 1:
            engine.pause_simulation()
            observed_pause.set()

    engine.add_event_listener(listener)
    if fail:
        def faulty_step(**kwargs):
            raise RuntimeError("test failure")

        engine._simulation_step = faulty_step
    engine.simulation_speed = 0
    assert engine.run_simulation(10 * engine.time_step)
    return observed_pause, events


def test_pause_keeps_worker_alive_and_resume_finishes_same_worker():
    engine = SimulationEngine()
    observed_pause, events = pause_at_first_step(engine)
    try:
        assert observed_pause.wait(2)
        thread = engine.simulation_thread
        assert thread.is_alive()
        assert not TERMINAL_EVENTS.intersection(events)
        assert not engine.run_simulation()
        engine.resume_simulation()
        thread.join(2)
        assert engine.simulation_thread is thread
        assert not thread.is_alive()
        assert [kind for kind in events if kind in TERMINAL_EVENTS] == ["simulation_completed"]
    finally:
        engine.stop_simulation()


def test_stop_wakes_paused_worker_and_emits_stopped():
    engine = SimulationEngine()
    observed_pause, events = pause_at_first_step(engine)
    try:
        assert observed_pause.wait(2)
        assert engine.stop_simulation()
        assert [kind for kind in events if kind in TERMINAL_EVENTS] == ["simulation_stopped"]
    finally:
        engine.stop_simulation()


def test_error_emits_only_error():
    engine = SimulationEngine()
    _, events = pause_at_first_step(engine, fail=True)
    engine.simulation_thread.join(2)
    assert [kind for kind in events if kind in TERMINAL_EVENTS] == ["simulation_error"]


def test_reset_preserves_configuration_and_rebuilds_analyzer_buffer():
    engine = SimulationEngine()
    laser = LaserComponent("laser", 0, 0)
    spectrum = SpectrumAnalyzerComponent("spectrum", 0, 0)
    for component in (laser, spectrum):
        engine.add_component(component)
    laser.update_parameter("power", .002)
    spectrum.update_parameter("trace_averaging", 3)
    laser.performance_metrics["output_power"].append(1)
    engine.reset_simulation()
    assert laser.parameters["power"] == .002
    assert not laser.performance_metrics
    assert spectrum.state["trace_buffer"].maxlen == 3
