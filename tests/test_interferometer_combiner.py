import math
from collections import defaultdict
from unittest.mock import Mock

import numpy as np
import pytest

from emqos.components.passive import BeamSplitterComponent
from emqos.labs.manager import LabWorkManager
from emqos.physics.signals import OpticalPulse, OpticalSignal
from emqos.simulation.engine import SimulationEngine


def signal(phase, polarization=(1, 0)):
    result = OpticalSignal()
    result.add_pulse(OpticalPulse(0, 1e-9, 1.0, 1550e-9, phase,
                                  np.array(polarization, dtype=complex), 0,
                                  1.0, lambda _: 1.0, 'test'))
    return result


def test_combiner_interference_and_conservation():
    splitter = BeamSplitterComponent('combiner', 0, 0)
    splitter.parameters.update(combine_inputs=True, insertion_loss=0, excess_loss=0)
    assert splitter.process_signal(signal(0), 'input', 0) == {}
    out = splitter.process_signal(signal(math.pi / 2), 'input2', 0)
    powers = [out[p].pulses[0].power for p in ('output1', 'output2')]
    assert powers == pytest.approx([0, 2], abs=1e-12)
    splitter.process_signal(signal(0), 'input', 1)
    out = splitter.process_signal(signal(-math.pi / 2), 'input2', 1)
    assert [out[p].pulses[0].power for p in ('output1', 'output2')] == pytest.approx([2, 0], abs=1e-12)


def test_interferometer_template_connects_both_arms():
    engine = SimulationEngine()
    manager = LabWorkManager(engine, Mock())
    manager._setup_lab2_scheme()
    assert ('phase_mod1', 'output', 'splitter2', 'input') in engine.connections
    assert ('phase_mod2', 'output', 'splitter2', 'input2') in engine.connections
    assert len(engine.connections) == 7


def test_lab_uses_recorded_output_measurements():
    engine = SimulationEngine()
    manager = LabWorkManager(engine, Mock())
    manager._setup_lab2_scheme()
    assert not manager._check_lab2_step3({})['completed']
    manager.lab_data[2]['raw_data'] = defaultdict(list)
    engine.components['splitter1'].parameters['phase_imbalance'] = 0
    engine.components['laser1'].parameters.update(stability=0, phase_noise=0)
    for mod in ('phase_mod1', 'phase_mod2'):
        engine.components[mod].parameters['linearity_error'] = 0
    for voltage in (0, 0.875, 1.75, 2.625, 3.5, 4.375, 5.25, 6.125, 7):
        engine.components['phase_mod1'].parameters['applied_voltage'] = voltage
        engine._simulation_step()
        manager._collect_step_data(2, {'time': engine.simulation_time})
    visibility = manager._check_lab2_step3({})
    calibration = manager._check_lab2_step4({})
    assert visibility['completed'] and calibration['completed']
    assert '100.0%' in visibility['message']
    assert '3.500' in calibration['message']
