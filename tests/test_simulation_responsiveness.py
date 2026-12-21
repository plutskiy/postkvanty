import time

from emqos.components.laser import LaserComponent
from emqos.simulation.engine import SimulationEngine


def test_worker_thread_does_not_starve_main_thread():
    engine = SimulationEngine()
    engine.add_component(LaserComponent("Laser_1", 0, 0))
    seen = []
    engine.add_event_listener(lambda kind, data: seen.append(kind))
    assert engine.run_simulation(duration=1.0)  # 1e9 шагов: прогон не успеет закончиться сам
    try:
        gaps, last, deadline = [], time.perf_counter(), time.perf_counter() + 1.5
        while time.perf_counter() < deadline:
            time.sleep(0.005)
            now = time.perf_counter()
            gaps.append(now - last)
            last = now
    finally:
        engine.stop_simulation()
    assert max(gaps) < 0.15, f"главный поток простаивал {max(gaps):.3f} с"
    # события шагов ограничены по частоте, а не приходят на каждый шаг
    assert 1 <= seen.count("simulation_step") < engine.system_metrics["simulation_steps"]
