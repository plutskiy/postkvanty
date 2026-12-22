"""Модель лазерного источника."""

import math
import random
import time
import tkinter as tk
from collections import deque
from tkinter import Canvas
from typing import Dict

from emqos.components.base import OpticalComponent
from emqos.physics.constants import C_LIGHT
from emqos.physics.signals import OpticalPulse, OpticalSignal


class LaserComponent(OpticalComponent):
    """Компонент лазера с физически точной моделью"""
    
    def __init__(self, component_id: str, x: int, y: int):
        super().__init__(component_id, "Лазер", x, y)
        self.ports = {
            'output': {'type': 'output', 'position': (1.0, 0.5)}
        }
    
    def _init_parameters(self):
        self.parameters = {
            'wavelength': 1550e-9,  # м
            'power': 1e-3,  # Вт (0 дБм)
            'linewidth': 1e6,  # Гц
            'pulse_frequency': 10e6,  # Гц
            'pulse_width': 1e-9,  # с
            'timing_jitter_fraction': 0.01,
            'modulation': 'cw',  # 'cw', 'pulsed', 'modulated'
            'polarization_angle': 0.0,  # градусы
            'phase_noise': 0.01,  # рад
            'temperature': 25.0,  # °C
            'enabled': True,
            'stability': 0.01,  # стабильность мощности
            'sideband_suppression': 40.0,  # подавление боковых полос, дБ
            'modulation_depth': 0.0,  # глубина модуляции
            'modulation_frequency': 1e6,  # Гц, частота модуляции
            'spectral_purity': 99.9,  #% чистота спектра
        }
        
        self.state = {
            'last_pulse_time': 0.0,
            'pulse_count': 0,
            'current_phase': 0.0,
            'temperature_effects': 1.0,
            'output_power_history': deque(maxlen=1000),
            'frequency_history': deque(maxlen=1000),
            'phase_history': deque(maxlen=1000),
            'spectral_shift': 0.0  # спектральный сдвиг из-за температуры
        }
    
    def _draw_icon(self, canvas: Canvas):
            center_x = self.x + self.width // 2
            center_y = self.y + self.height // 2
            
            # Символ лазера
            canvas.create_rectangle(
                center_x - 20, center_y - 10,
                center_x + 20, center_y + 10,
                fill="#EF4444", outline="#DC2626", width=1,
                tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
            )
            
            # Луч
            canvas.create_line(
                center_x + 20, center_y,
                center_x + 35, center_y,
                fill="#F87171", width=2, arrow=tk.LAST,
                tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
            )
    
    def process_signal(self, input_signal: OpticalSignal, input_port: str, 
                    current_time: float) -> Dict[str, OpticalSignal]:
        """Генерация оптических импульсов с улучшенной моделью"""
        if not self.parameters['enabled']:
            return {}
        
        output_signal = OpticalSignal()
        
        # Учет температурных эффектов
        temp_diff = self.parameters['temperature'] - 25.0
        temp_factor = 1.0 - 0.001 * abs(temp_diff) - 0.0001 * temp_diff**2
        
        # Температурный сдвиг длины волны
        wavelength_shift = 0.1e-9 * temp_diff / 1000
        actual_wavelength = self.parameters['wavelength'] + wavelength_shift
        
        # Учет стабильности мощности
        stability_noise = random.gauss(1.0, self.parameters['stability'])
        
        # Учет подавления боковых полос
        sideband_suppression = 10 ** (-self.parameters['sideband_suppression'] / 10)
        main_power_factor = 1.0 - sideband_suppression
        
        if self.parameters['modulation'] == 'cw':
            # Непрерывное излучение
            pulse_power = self.parameters['power'] * temp_factor * stability_noise * main_power_factor
            pulse = OpticalPulse(
                timestamp=current_time,
                duration=1e-9,
                power=pulse_power,
                wavelength=actual_wavelength,
                phase=self.state['current_phase'],
                polarization=self._get_polarization_vector(),
                spectral_width=self.parameters['linewidth'],
                photon_number=self._calculate_photon_number(power=pulse_power, duration=1e-9, wavelength=actual_wavelength),
                pulse_shape=lambda x: 1.0,
                id=f"laser_{self.id}_{self.state['pulse_count']}_{int(time.time()*1000)}"
            )
            output_signal.add_pulse(pulse)
            
        elif self.parameters['modulation'] == 'pulsed':
            # Импульсный режим
            period = 1.0 / self.parameters['pulse_frequency']
            time_since_last = current_time - self.state['last_pulse_time']
            
            if time_since_last >= period:
                jitter = random.gauss(0, period * self.parameters.get('timing_jitter_fraction', 0.01))
                actual_time = max(current_time, current_time + jitter)
                
                pulse_power = self.parameters['power'] * temp_factor * stability_noise * main_power_factor
                pulse = OpticalPulse(
                    timestamp=actual_time,
                    duration=self.parameters['pulse_width'],
                    power=pulse_power,
                    wavelength=actual_wavelength,
                    phase=self.state['current_phase'],
                    polarization=self._get_polarization_vector(),
                    spectral_width=self.parameters['linewidth'],
                    photon_number=self._calculate_photon_number(power=pulse_power, 
                                                            duration=self.parameters['pulse_width'], 
                                                            wavelength=actual_wavelength),
                    pulse_shape=self._gaussian_pulse_shape,
                    id=f"laser_{self.id}_{self.state['pulse_count']}_{int(time.time()*1000)}"
                )
                output_signal.add_pulse(pulse)
                
                self.state['last_pulse_time'] = actual_time
                self.state['pulse_count'] += 1
        
        elif self.parameters['modulation'] == 'modulated':
            # Амплитудная модуляция
            modulation = self.parameters['modulation_depth'] * math.sin(
                2 * math.pi * self.parameters['modulation_frequency'] * current_time
            )
            modulated_power = self.parameters['power'] * (1 + modulation)
            pulse_power = modulated_power * temp_factor * stability_noise * main_power_factor
            
            pulse = OpticalPulse(
                timestamp=current_time,
                duration=1e-9,
                power=pulse_power,
                wavelength=actual_wavelength,
                phase=self.state['current_phase'],
                polarization=self._get_polarization_vector(),
                spectral_width=self.parameters['linewidth'] * (1 + abs(modulation)),
                photon_number=self._calculate_photon_number(power=pulse_power, duration=1e-9, wavelength=actual_wavelength),
                pulse_shape=lambda x: 1.0,
                id=f"laser_mod_{self.id}_{int(time.time()*1000)}"
            )
            output_signal.add_pulse(pulse)
        
        # Обновление фазы
        phase_noise = random.gauss(0, self.parameters['phase_noise'])
        phase_drift = 0.01 * current_time
        self.state['current_phase'] += phase_noise + phase_drift
        self.state['current_phase'] %= (2 * math.pi)
        
        # Запись метрик
        if output_signal.pulses:
            pulse = output_signal.pulses[0]
            self.state['output_power_history'].append(pulse.power)
            self.state['frequency_history'].append(C_LIGHT / pulse.wavelength)
            self.state['phase_history'].append(pulse.phase)
            self.state['spectral_shift'] = wavelength_shift
            
            self.performance_metrics['output_power'].append(pulse.power)
            self.performance_metrics['output_power_dbm'].append(
                10 * math.log10(pulse.power * 1000) if pulse.power > 0 else -float('inf')
            )
            self.performance_metrics['wavelength'].append(pulse.wavelength)
        
        return {'output': output_signal}
