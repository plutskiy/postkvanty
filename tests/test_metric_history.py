from emqos.components.laser import LaserComponent
from emqos.simulation.engine import SimulationEngine


def test_display_samples_are_bounded_and_keep_the_latest_value():
    engine = SimulationEngine()
    laser = LaserComponent("laser_1", 0, 0)
    engine.add_component(laser)
    values = laser.performance_metrics["output_power"]
    values.append(0)
    for timestamp in range(100_000):
        engine.simulation_time = timestamp
        values[0] = timestamp
        engine._record_metric_samples()

    sample_window = engine.get_metric_samples("output_power")["laser_1"]
    assert len(sample_window) == 10_000
    assert sample_window[90_000] == 90_000
    assert sample_window[99_999] == 99_999
    assert engine.get_performance_data("laser_10") == {}
    engine.reset_simulation()
    assert engine.get_metric_samples("output_power") == {}


def test_component_metric_window_preserves_recent_order_and_cumulative_count():
    laser = LaserComponent("laser", 0, 0)
    series = laser.performance_metrics["counts"]
    for count in range(1, 100_001):
        series.append(count)
    assert len(series) == 10_000
    assert series[-3:] == [99_998, 99_999, 100_000]


def test_fixed_steps_publish_metrics_at_sampling_interval():
    engine = SimulationEngine()
    engine.time_step = 1e-9
    engine.add_component(LaserComponent("laser", 0, 0))
    for _ in range(100):
        engine._simulation_step()
    assert len(engine.get_metric_samples("output_power")["laser"]) == 1
