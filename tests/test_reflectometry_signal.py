from unittest.mock import Mock

import pytest

from emqos.labs.manager import LabWorkManager
from emqos.simulation.engine import SimulationEngine


def test_reflectometry_uses_returned_signal_and_measures_slope():
    engine = SimulationEngine()
    manager = LabWorkManager(engine, Mock())
    manager._setup_lab3_scheme()
    assert not manager._check_lab3_step2({})['completed']
    for _ in range(1200):
        engine._simulation_step()
    result = manager._check_lab3_step2({})
    assert result['completed']
    data = result['plot_data']['data']
    assert len(data['z']) == 201
    assert data['z'][-1] == pytest.approx(10, rel=0.01)
    assert '0.200' in result['message']
    assert '0.50 дБ' in manager._check_lab3_step3({})['message']
    assert '-14.44 дБ' in manager._check_lab3_step4({})['message']
    assert not manager._check_lab3_step5({})['completed']
    engine.components['laser1'].parameters['wavelength'] = 1310e-9
    for _ in range(1100):
        engine._simulation_step()
    assert '17.00' in manager._check_lab3_step5({})['message']


def test_disconnected_return_has_no_trace():
    engine = SimulationEngine()
    manager = LabWorkManager(engine, Mock())
    manager._setup_lab3_scheme()
    engine.disconnect_components('fiber1', 'backscatter', 'circulator1', 'return')
    for _ in range(1200):
        engine._simulation_step()
    assert not engine.components['detector1'].performance_metrics['received_time']
    assert not manager._check_lab3_step2({})['completed']
