"""Модели оптического импульса и сигнала."""

import time
from dataclasses import dataclass
from typing import Callable

import numpy as np

from emqos.physics.constants import C_LIGHT, H_PLANCK


@dataclass
class OpticalPulse:
    """Класс для представления оптического импульса с полной физической информацией"""
    timestamp: float  # Время начала импульса, с
    duration: float  # Длительность импульса, с
    power: float  # Пиковая мощность, Вт
    wavelength: float  # Длина волны, м
    phase: float  # Фаза, рад
    polarization: np.ndarray  # Вектор Джонса [Ex, Ey]
    spectral_width: float  # Ширина спектра, Гц
    photon_number: float  # Среднее число фотонов
    pulse_shape: Callable[[float], float]  # Форма импульса
    id: str  # Уникальный идентификатор
    emission_time: float | None = None  # Время зондирующего импульса, с
    
    def __post_init__(self):
        if self.polarization is None:
            self.polarization = np.array([1.0, 0.0], dtype=complex)  # Линейная поляризация по X
    
    def get_power_at_time(self, t: float) -> float:
        """Мощность в момент времени t"""
        rel_time = t - self.timestamp
        if 0 <= rel_time <= self.duration:
            return self.power * self.pulse_shape(rel_time / self.duration)
        return 0.0
    
    def get_photon_flux(self) -> float:
        """Поток фотонов в импульсе"""
        photon_energy = H_PLANCK * C_LIGHT / self.wavelength
        return self.power / photon_energy
    
    def clone(self) -> 'OpticalPulse':
        """Создание копии импульса"""
        return OpticalPulse(
            timestamp=self.timestamp,
            duration=self.duration,
            power=self.power,
            wavelength=self.wavelength,
            phase=self.phase,
            polarization=self.polarization.copy(),
            spectral_width=self.spectral_width,
            photon_number=self.photon_number,
            pulse_shape=self.pulse_shape,
            id=f"{self.id}_clone_{int(time.time()*1000)}",
            emission_time=self.emission_time,
        )


class OpticalSignal:
    """Класс для представления оптического сигнала как последовательности импульсов"""
    def __init__(self):
        self.pulses: List[OpticalPulse] = []
        self.noise_power: float = 0.0
        self.background: float = 0.0
        self.spectrum: Optional[np.ndarray] = None
    
    def add_pulse(self, pulse: OpticalPulse):
        self.pulses.append(pulse)
    
    def get_total_power(self, t: float) -> float:
        """Суммарная мощность всех импульсов в момент времени t"""
        total = 0.0
        for pulse in self.pulses:
            total += pulse.get_power_at_time(t)
        return total + self.noise_power + self.background
    
    def clear(self):
        self.pulses.clear()
    
    def clone(self) -> 'OpticalSignal':
        new_signal = OpticalSignal()
        new_signal.pulses = [p.clone() for p in self.pulses]
        new_signal.noise_power = self.noise_power
        new_signal.background = self.background
        if self.spectrum is not None:
            new_signal.spectrum = self.spectrum.copy()
        return new_signal
    
    def get_average_power(self) -> float:
        """Средняя мощность сигнала"""
        if not self.pulses:
            return 0.0
        total_energy = sum(p.power * p.duration for p in self.pulses)
        if len(self.pulses) > 1:
            times = [p.timestamp for p in self.pulses]
            total_time = max(times) - min(times) + max(p.duration for p in self.pulses)
        else:
            total_time = self.pulses[0].duration
        return total_energy / total_time if total_time > 0 else 0.0
