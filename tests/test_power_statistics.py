import numpy as np

from emqos.components.instruments import PowerMeterComponent
from emqos.physics.signals import OpticalPulse, OpticalSignal


def test_power_std_tracks_rolling_window_and_resets():
    meter = PowerMeterComponent("meter", 0, 0)
    meter.parameters["averaging_time"] = 1e9
    signal = OpticalSignal()
    powers = []

    def process(power, index):
        signal.clear()
        signal.add_pulse(OpticalPulse(
            timestamp=float(index), duration=1.0, power=power,
            wavelength=1550e-9, phase=0.0,
            polarization=np.array([1.0, 0.0], dtype=complex),
            spectral_width=0.0, photon_number=0.0,
            pulse_shape=lambda _: 1.0, id=f"pulse-{index}",
        ))
        meter.process_signal(signal, "input", float(index))
        powers.append(power)
        if len(powers) > 1:
            assert meter.performance_metrics["power_std"][-1] == pytest.approx(
                np.std(powers[-1000:]), rel=1e-10, abs=1e-12
            )

    import pytest

    for i in range(1030):
        process(2.0, i)
    assert meter.performance_metrics["power_std"][-1] == pytest.approx(0.0, abs=1e-12)

    for i in range(1030, 2060):
        process(1.0 + (i % 7) * 0.25, i)

    meter._init_parameters()
    powers.clear()
    for i in range(2060, 3090):
        process(3.0 if i % 2 else 1.0, i)
