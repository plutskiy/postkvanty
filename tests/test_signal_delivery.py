from emqos.components.detector import SPDComponent
from emqos.components.fiber import FiberComponent
from emqos.components.laser import LaserComponent
from emqos.physics.constants import C_LIGHT
from emqos.physics.signals import OpticalPulse, OpticalSignal
from emqos.simulation.delivery import DeliveryQueue
from emqos.simulation.engine import SimulationEngine


def test_laser_signal_waits_for_ten_km_fiber_propagation():
    engine = SimulationEngine()
    laser = LaserComponent("laser", 0, 0)
    fiber = FiberComponent("fiber", 0, 0, length_km=10)
    spd = SPDComponent("spd", 0, 0)
    arrivals = []
    spd.process_signal = lambda signal, port, time: arrivals.append(time) or {}

    engine.add_component(laser)
    engine.add_component(fiber)
    engine.add_component(spd)
    assert laser.parameters["modulation"] == "cw"
    assert engine.connect_components("laser", "output", "fiber", "input")
    assert engine.connect_components("fiber", "output", "spd", "input")

    expected = 10000 * fiber.parameters["refractive_index"] / C_LIGHT
    engine.time_step = 10e-6
    engine._simulation_step()
    assert arrivals == []

    while engine.simulation_time < expected:
        engine._simulation_step()

    assert arrivals
    assert arrivals[0] == expected


def test_delivery_queue_orders_timestamps_and_preserves_equal_time_fifo():
    queue = DeliveryQueue()
    signal = OpticalSignal()
    early = OpticalSignal()
    late = OpticalSignal()
    first = ("a", "out", "b", "in")
    second = ("c", "out", "d", "in")
    third = ("e", "out", "f", "in")
    queue.schedule(first, signal, 2.0, frozenset())
    queue.schedule(second, early, 1.0, frozenset())
    queue.schedule(third, late, 2.0, frozenset())

    assert queue.pop_due(0.999) is None
    assert queue.pop_due(1.0).connection == second
    assert queue.pop_due(1.999) is None
    assert queue.pop_due(2.0).connection == first
    assert queue.pop_due(2.0).connection == third
    assert queue.pop_due(2.0) is None
