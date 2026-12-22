"""Модель детектора одиночных фотонов."""

import math
import random
from collections import defaultdict, deque
from tkinter import Canvas
from typing import Dict, Tuple

import numpy as np

from emqos.components.base import OpticalComponent
from emqos.physics.constants import (
    C_LIGHT,
    H_PLANCK,
    SPD_AFTERPULSE_PROB_TYPICAL,
    SPD_DARK_COUNT_TYPICAL,
    SPD_DEAD_TIME_TYPICAL,
)
from emqos.physics.signals import OpticalPulse, OpticalSignal


class SPDComponent(OpticalComponent):
    """Детектор одиночных фотонов с физически точной моделью"""
    
    def __init__(self, component_id: str, x: int, y: int):
        super().__init__(component_id, "Детектор SPD", x, y)
        self.ports = {
            'input': {'type': 'input', 'position': (0.0, 0.5)},
            'electrical': {'type': 'output', 'position': (1.0, 0.5)}
        }
    
    def _init_parameters(self):
        self.parameters = {
            'quantum_efficiency': 0.1,
            'dark_count_rate': SPD_DARK_COUNT_TYPICAL,
            'dead_time': SPD_DEAD_TIME_TYPICAL,
            'afterpulse_prob': SPD_AFTERPULSE_PROB_TYPICAL,
            'jitter': 50e-12,
            'recovery_time': 10e-9,
            'wavelength_range': [900e-9, 1700e-9],
            'temperature': -30.0,
            'gating_enabled': True,
            'gate_frequency': 5e6,
            'gate_width': 2e-9,
            'enabled': True,
            'saturation_power': 1e-6,
            'linearity_error': 0.02,
            'timing_resolution': 100e-12,
            'photon_resolution': 0.5,
            'cross_talk': 0.001,
            'quantum_noise': True,
            'excess_noise_factor': 1.5,
        }
        
        self.state = {
            'last_detection_time': -float('inf'),
            'dead_until': 0.0,
            'counts': 0,
            'count_rate': 0.0,
            'afterpulse_active': False,
            'count_history': deque(maxlen=1000),
            'timing_jitter': 0.0,
            'detection_efficiency_history': deque(maxlen=1000),
            'dark_count_history': deque(maxlen=1000),
            'photon_number_estimation': 0.0,
            'timing_histogram': defaultdict(int),
            'coincidence_window': 1e-9,
            'coincidence_counts': 0,
            'heralding_efficiency': 0.0,
        }
    
    def _draw_icon(self, canvas: Canvas):
        center_x = self.x + self.width // 2
        center_y = self.y + self.height // 2
        
        # Символ детектора
        canvas.create_rectangle(
            center_x - 20, center_y - 15,
            center_x + 20, center_y + 15,
            fill="#F87171", outline="#DC2626", width=1,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        # Вход
        canvas.create_line(
            center_x - 30, center_y,
            center_x - 20, center_y,
            fill="#FFFFFF", width=2,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        # Выход (электрический)
        canvas.create_line(
            center_x + 20, center_y,
            center_x + 30, center_y,
            fill="#34D399", width=2,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        # Индикатор срабатывания
        canvas.create_oval(
            center_x - 5, center_y - 5,
            center_x + 5, center_y + 5,
            fill="#FFFFFF", outline="#FFFFFF",
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
    
    def _calculate_detection_probability(self, input_signal: OpticalSignal, 
                                    current_time: float) -> Tuple[float, float, Dict]:
        """Расчет вероятности детектирования фотонов"""
        if not input_signal.pulses:
            return 0.0, 0.0, {}

        total_prob = 0.0
        total_photons = 0.0
        photon_statistics = {
            'per_pulse_photons': [],
            'wavelength_dependence': [],
            'temporal_overlap': []
        }

        for pulse in input_signal.pulses:
            wavelength = pulse.wavelength
            if (wavelength < self.parameters['wavelength_range'][0] or 
                wavelength > self.parameters['wavelength_range'][1]):
                continue

            power = pulse.get_power_at_time(current_time)
            if power <= 0:
                continue

            # Насыщение по мощности (ограничиваем, чтобы не выйти за динамический диапазон)
            if power > self.parameters['saturation_power']:
                saturation_factor = self.parameters['saturation_power'] / power
                power *= saturation_factor

            photon_energy = H_PLANCK * C_LIGHT / wavelength
            photon_flux = power / photon_energy

            gate_width = self.parameters['gate_width'] if self.parameters['gating_enabled'] else 1e-9
            effective_duration = min(pulse.duration, gate_width)

            temporal_overlap = self._calculate_temporal_overlap(pulse, current_time, gate_width)
            mean_photons = photon_flux * effective_duration * temporal_overlap
            total_photons += mean_photons

            photon_statistics['per_pulse_photons'].append(mean_photons)
            photon_statistics['temporal_overlap'].append(temporal_overlap)

            wavelength_efficiency = self._calculate_wavelength_efficiency(wavelength)
            photon_statistics['wavelength_dependence'].append(wavelength_efficiency)

            if mean_photons > 0:
                poisson_prob = 1 - math.exp(-mean_photons)
                prob = self.parameters['quantum_efficiency'] * wavelength_efficiency * poisson_prob

                # Учёт джиттера (фактор временного разрешения)
                jitter_factor = math.exp(-0.5 * (self.state['timing_jitter'] / effective_duration)**2)
                prob *= jitter_factor

                # Более корректный учёт нелинейности (насыщение, а не обнуление)
                # Линейность снижается при больших потоках, но не делает вероятность отрицательной
                linear_loss = min(1.0, self.parameters['linearity_error'] * mean_photons)
                prob *= (1.0 - linear_loss)
                prob = max(0.0, prob)   # защита от отрицательных значений

                # Температурный фактор
                temp_factor = self._calculate_temperature_factor()
                prob *= temp_factor

                total_prob += prob

        if total_photons > 0:
            efficiency = total_prob / total_photons if total_photons > 0 else 0
            self.state['detection_efficiency_history'].append(efficiency)
            self.state['photon_number_estimation'] = total_photons

        total_prob = max(0.0, min(1.0, total_prob))
        return total_prob, total_photons, photon_statistics
    
    def _calculate_temporal_overlap(self, pulse: OpticalPulse, current_time: float, 
                                   gate_width: float) -> float:
        """Расчет временного перекрытия"""
        pulse_start = pulse.timestamp
        pulse_end = pulse_start + pulse.duration
        
        if self.parameters['gating_enabled']:
            gate_start, gate_end = self._get_gate_times(current_time)
            overlap_start = max(pulse_start, gate_start)
            overlap_end = min(pulse_end, gate_end)
            overlap = max(0, overlap_end - overlap_start)
            return overlap / gate_width
        else:
            return 1.0 if pulse_start <= current_time <= pulse_end else 0.0
    
    def _get_gate_times(self, current_time: float) -> Tuple[float, float]:
        """Получение временных границ строба"""
        period = 1.0 / self.parameters['gate_frequency']
        gate_number = int(current_time / period)
        gate_start = gate_number * period
        gate_end = gate_start + self.parameters['gate_width']
        return gate_start, gate_end
    
    def _calculate_wavelength_efficiency(self, wavelength: float) -> float:
        """Зависимость квантовой эффективности от длины волны"""
        wavelength_nm = wavelength * 1e9
        
        if wavelength_nm < 900:
            return 0.0
        elif 900 <= wavelength_nm < 1000:
            return 0.05 + 0.0005 * (wavelength_nm - 900)
        elif 1000 <= wavelength_nm < 1300:
            return 0.1 + 0.0003 * (wavelength_nm - 1000)
        elif 1300 <= wavelength_nm < 1550:
            return 0.25 + 0.0004 * (wavelength_nm - 1300)
        elif 1550 <= wavelength_nm < 1700:
            return 0.1 - 0.0003 * (wavelength_nm - 1550)
        else:
            return 0.0
    
    def _calculate_temperature_factor(self) -> float:
        """Влияние температуры на эффективность"""
        temp_diff = self.parameters['temperature'] - (-30.0)
        return 1.0 - 0.001 * temp_diff
    
    def _calculate_dark_count_probability(self) -> float:
        """Расчет вероятности темнового отсчета"""
        dt = 1.0 / self.parameters['gate_frequency'] if self.parameters['gating_enabled'] else 1e-9
        return self.parameters['dark_count_rate'] * dt

    def sample_dark_interval(self, start: float, end: float) -> None:
        """Сэмплировать темновые события за интервал без входного света."""
        if not self.parameters['enabled'] or end <= start:
            return
        rate = max(0.0, float(self.parameters['dark_count_rate']))
        count = np.random.poisson(rate * (end - start))
        for detection_time in sorted(np.random.uniform(start, end, count)):
            detection_time = float(detection_time)
            if detection_time >= self.state['dead_until']:
                self._register_detection(detection_time, 0.0, 0.0)
                self.state['timing_histogram'][int(detection_time * 1e9)] += 1
    
    def _calculate_afterpulse_probability(self, current_time: float) -> float:
        """Расчет вероятности остаточного импульса"""
        if not self.state['afterpulse_active']:
            return 0.0
        
        time_since_last = current_time - self.state['last_detection_time']
        if time_since_last < 0:
            return 0.0
        
        decay = math.exp(-time_since_last / self.parameters['recovery_time'])
        return self.parameters['afterpulse_prob'] * decay
    
    def _register_detection(self, detection_time: float, mean_photons: float, 
                           detection_prob: float):
        """Регистрация срабатывания детектора"""
        self.state['last_detection_time'] = detection_time
        self.state['dead_until'] = detection_time + self.parameters['dead_time']
        self.state['counts'] += 1
        
        self.state['count_history'].append(detection_time)
        if len(self.state['count_history']) >= 2:
            times = list(self.state['count_history'])
            intervals = [times[i+1] - times[i] for i in range(len(times)-1)]
            if intervals:
                self.state['count_rate'] = 1.0 / np.mean(intervals)
        
        self.state['afterpulse_active'] = True
        self.state['timing_jitter'] = random.gauss(0, self.parameters['jitter'])
        
        if mean_photons > 0:
            self.state['heralding_efficiency'] = detection_prob / (1 - math.exp(-mean_photons))
        
        # Запись метрик
        self.performance_metrics['counts'].append(self.state['counts'])
        self.performance_metrics['count_rate'].append(self.state['count_rate'])
        self.performance_metrics['detection_time'].append(detection_time)
        self.performance_metrics['mean_photons'].append(mean_photons)
        self.performance_metrics['detection_probability'].append(detection_prob)
    
    def process_signal(self, input_signal: OpticalSignal, input_port: str,
                      current_time: float) -> Dict[str, OpticalSignal]:
        """Детектирование оптического сигнала"""
        if input_signal.pulses and self.parameters['enabled']:
            self.performance_metrics['received_time'].append(current_time)
            self.performance_metrics['received_power'].append(
                sum(p.power for p in input_signal.pulses))
            pulse = input_signal.pulses[0]
            self.performance_metrics['received_wavelength'].append(pulse.wavelength)
            self.performance_metrics['received_phase'].append(pulse.phase)
            self.performance_metrics['emission_time'].append(
                pulse.emission_time if pulse.emission_time is not None else current_time)
        if not self.parameters['enabled']:
            return {'electrical': self._create_electrical_signal(0.0, current_time, False)}
        
        if current_time < self.state['dead_until']:
            return {'electrical': self._create_electrical_signal(0.0, current_time, False)}
        
        if self.parameters['gating_enabled']:
            if not self._is_gate_open(current_time):
                return {'electrical': self._create_electrical_signal(0.0, current_time, False)}
        
        detection_prob, mean_photons, photon_statistics = self._calculate_detection_probability(
            input_signal, current_time
        )
        
        dark_prob = self._calculate_dark_count_probability()
        self.state['dark_count_history'].append(dark_prob)
        
        afterpulse_prob = self._calculate_afterpulse_probability(current_time)
        crosstalk_prob = self.parameters['cross_talk'] * detection_prob
        
        quantum_noise = 0.0
        if self.parameters['quantum_noise'] and mean_photons > 0:
            quantum_noise = math.sqrt(mean_photons) / mean_photons * self.parameters['excess_noise_factor']
        
        total_prob = detection_prob + dark_prob + afterpulse_prob + crosstalk_prob + quantum_noise
        total_prob = min(total_prob, 1.0)
        
        detection_occurred = False
        detection_time = current_time
        
        if random.random() < total_prob:
            timing_jitter = random.gauss(0, self.parameters['jitter'])
            detection_time += timing_jitter
            detection_occurred = True
            
            self._register_detection(detection_time, mean_photons, detection_prob)
            
            time_bin = int(detection_time * 1e9)
            self.state['timing_histogram'][time_bin] += 1
            
            voltage = self._calculate_output_voltage(input_signal, mean_photons, detection_prob)
            
            return {'electrical': self._create_electrical_signal(voltage, detection_time, True)}
        
        return {'electrical': self._create_electrical_signal(0.0, current_time, False)}
    
    def _is_gate_open(self, current_time: float) -> bool:
        """Проверка, открыт ли строб"""
        if not self.parameters['gating_enabled']:
            return True
        
        period = 1.0 / self.parameters['gate_frequency']
        gate_start, gate_end = self._get_gate_times(current_time)
        time_in_gate = current_time - gate_start
        return 0 <= time_in_gate <= self.parameters['gate_width']
    
    def _calculate_output_voltage(self, input_signal: OpticalSignal, 
                                 mean_photons: float, detection_prob: float) -> float:
        """Расчет выходного напряжения"""
        base_voltage = 1.0
        photon_gain = math.log(1 + mean_photons)
        efficiency_factor = self.parameters['quantum_efficiency']
        saturation_factor = 1.0 / (1.0 + mean_photons / 100)
        voltage = base_voltage * photon_gain * efficiency_factor * saturation_factor
        
        noise_voltage = random.gauss(0, 0.1)
        return max(0.0, voltage + noise_voltage)
    
    def _create_electrical_signal(self, voltage: float, time: float, 
                             detection_occurred: bool) -> OpticalSignal:
        """Создание электрического сигнала"""
        signal = OpticalSignal()
        
        if detection_occurred:
            pulse_shape = lambda x: math.exp(-4 * math.log(2) * (2*x - 1)**2)
            
            pulse = OpticalPulse(
                timestamp=time,
                duration=100e-9,
                power=voltage,
                wavelength=1.0,
                phase=0.0,
                polarization=np.array([1.0, 0.0], dtype=complex),
                spectral_width=0.0,
                photon_number=self._calculate_photon_number(power=voltage, duration=100e-9, wavelength=1.0),
                pulse_shape=pulse_shape,
                id=f"spd_{self.id}_{self.state['counts']}"
            )
            signal.add_pulse(pulse)
            
            signal.noise_power = voltage * 0.01
        
        return signal
