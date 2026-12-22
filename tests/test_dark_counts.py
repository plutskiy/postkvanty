import numpy as np
import pytest

from emqos.components.detector import SPDComponent
from emqos.components.laser import LaserComponent
from emqos.simulation.engine import SimulationEngine
from emqos.labs.manager import LabWorkManager
from unittest.mock import Mock


def test_dark_counts_without_light_complete_in_bounded_steps():
    np.random.seed(124)
    engine = SimulationEngine()
    laser = LaserComponent('laser', 0, 0)
    laser.parameters['enabled'] = False
    detector = SPDComponent('detector', 0, 0)
    detector.parameters.update(dark_count_rate=1000, dead_time=0)
    engine.add_component(laser)
    engine.add_component(detector)
    steps = 0
    while engine.simulation_time < 1:
        engine._simulation_step(end_time=1)
        steps += 1
    assert steps <= 1001
    assert detector.state['counts'] == pytest.approx(1000, rel=0.15)
    assert detector.state['count_rate'] == pytest.approx(1000, rel=0.2)


def test_detector_sweep_requires_actual_measurements():
    engine = SimulationEngine()
    manager = LabWorkManager(engine, Mock())
    manager._setup_lab1_scheme()
    assert not manager._check_lab1_step4({})['completed']
    assert not manager._check_lab1_step5({})['completed']
    manager.lab_data[1]['detector_samples'] = [
        {'modulation': 'cw', 'attenuation': a, 'frequency': 1e6,
         'power': 1e-3, 'rate': 100000 / (a + 1)} for a in range(0, 25, 5)]
    result = manager._check_lab1_step4({})
    assert result['completed']
    assert result['plot_data']['data']['rates'][0] == 100000


def test_lab_detector_batch_measures_efficiency_and_finishes():
    np.random.seed(42)
    engine = SimulationEngine()
    manager = LabWorkManager(engine, Mock())
    manager._setup_lab1_scheme()
    laser = engine.components['laser1']
    laser.parameters['power'] = 1e-6
    engine.components['attenuator1'].parameters['attenuation'] = 35
    for _ in range(1000):
        engine._simulation_step(end_time=1)
    assert engine.simulation_time == pytest.approx(1)
    result = manager._check_lab1_step3({})
    assert result['completed']
    assert 8 < float(result['message'].split(': ')[1].split('%')[0]) < 12
