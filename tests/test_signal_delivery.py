import pytest

from emqos.components.detector import SPDComponent
from emqos.components.fiber import FiberComponent
from emqos.components.laser import LaserComponent
from emqos.components.passive import CirculatorComponent, FaradayMirrorComponent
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


def test_faraday_mirror_returns_light_through_circulator():
    engine = SimulationEngine()
    laser = LaserComponent('laser', 0, 0)
    circ = CirculatorComponent('circ', 0, 0)
    fiber = FiberComponent('fiber', 0, 0, length_km=0.01)
    mirror = FaradayMirrorComponent('mirror', 0, 0)
    detector = SPDComponent('detector', 0, 0)
    received = []
    detector.process_signal = lambda signal, port, time: received.append(signal) or {}
    for component in (laser, circ, fiber, mirror, detector):
        engine.add_component(component)
    for connection in [('laser', 'output', 'circ', 'port1'),
                       ('circ', 'port2', 'fiber', 'input'),
                       ('fiber', 'output', 'mirror', 'input'),
                       ('mirror', 'output', 'fiber', 'return_input'),
                       ('fiber', 'return_output', 'circ', 'return'),
                       ('circ', 'port3', 'detector', 'input')]:
        assert engine.connect_components(*connection)
    engine.time_step = 1e-6
    engine._simulation_step()
    assert received
    assert abs(received[0].pulses[0].polarization[1]) == pytest.approx(1.0)
