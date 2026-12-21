"""Модели фазового модулятора и оптического усилителя."""

import math
import random
from collections import deque
from tkinter import Canvas
from typing import Dict

import numpy as np

from emqos.components.base import OpticalComponent
from emqos.physics.constants import C_LIGHT, H_PLANCK
from emqos.physics.signals import OpticalPulse, OpticalSignal


class PhaseModulatorComponent(OpticalComponent):
    """Фазовый модулятор"""
    
    def __init__(self, component_id: str, x: int, y: int):
        super().__init__(component_id, "Фазовый модулятор", x, y)
        self.ports = {
            'input': {'type': 'input', 'position': (0.0, 0.5)},
            'output': {'type': 'output', 'position': (1.0, 0.5)}
        }
    
    def _init_parameters(self):
        self.parameters = {
            'phase_shift': 0.0,
            'v_pi': 3.5,
            'applied_voltage': 0.0,
            'modulation_frequency': 0.0,
            'modulation_depth': 0.0,
            'bandwidth': 10e9,
            'insertion_loss': 0.5,
            'temperature_coefficient': 0.001,
            'enabled': True,
            'linearity_error': 0.02,
            'response_time': 1e-9
        }
        
        self.state = {
            'phase_history': deque(maxlen=1000),
            'input_power_history': deque(maxlen=1000),
            'output_power_history': deque(maxlen=1000),
            'modulation_depth_history': deque(maxlen=1000)
        }
    
    def _draw_icon(self, canvas: Canvas):
        center_x = self.x + self.width // 2
        center_y = self.y + self.height // 2
        
        canvas.create_rectangle(
            center_x - 25, center_y - 10,
            center_x + 25, center_y + 10,
            fill="#34D399", outline="#10B981", width=1,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        points = []
        for i in range(0, 50, 2):
            x = center_x - 25 + i
            phase = self.parameters['phase_shift'] * (i / 50)
            y = center_y + 8 * math.sin(i * 0.2 + phase)
            points.extend([x, y])
        
        if points:
            canvas.create_line(points, fill="#FFFFFF", width=2, smooth=True,
                              tags=("comp", f"comp_{self.id}", f"icon_{self.id}"))
        
        phase_text = f"{self.parameters['phase_shift']:.1f} рад"
        canvas.create_text(
            center_x, center_y + 20,
            text=phase_text, font=("Segoe UI", 8),
            fill="#C9D1E0",
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
    
    def process_signal(self, input_signal: OpticalSignal, input_port: str,
                      current_time: float) -> Dict[str, OpticalSignal]:
        """Изменение фазы сигнала"""
        if not self.parameters['enabled'] or not input_signal.pulses:
            return {'output': input_signal}
        
        input_power = sum(p.power for p in input_signal.pulses)
        self.state['input_power_history'].append(input_power)
        
        output_signal = input_signal.clone()
        
        linearity_error = random.gauss(1.0, self.parameters['linearity_error'])
        phase_shift = (self.parameters['applied_voltage'] / self.parameters['v_pi']) * math.pi * linearity_error
        
        if self.parameters['modulation_frequency'] > 0:
            modulation = self.parameters['modulation_depth'] * math.sin(
                2 * math.pi * self.parameters['modulation_frequency'] * current_time
            )
            phase_shift += modulation
            self.state['modulation_depth_history'].append(modulation)
        
        for pulse in output_signal.pulses:
            pulse.phase += phase_shift
            
            loss_factor = 10 ** (-self.parameters['insertion_loss'] / 10)
            pulse.power *= loss_factor
            pulse.photon_number *= loss_factor
        
        output_power = sum(p.power for p in output_signal.pulses)
        self.state['output_power_history'].append(output_power)
        
        self.performance_metrics['phase_shift'].append(phase_shift)
        self.performance_metrics['input_power'].append(input_power)
        self.performance_metrics['output_power'].append(output_power)
        if self.state['modulation_depth_history']:
            self.performance_metrics['modulation_depth'].append(
                self.state['modulation_depth_history'][-1]
            )
        
        return {'output': output_signal}


class OpticalAmplifierComponent(OpticalComponent):
    """Оптический усилитель с моделью шума"""
    
    def __init__(self, component_id: str, x: int, y: int):
        super().__init__(component_id, "Оптический усилитель", x, y)
        self.ports = {
            'input': {'type': 'input', 'position': (0.0, 0.5)},
            'output': {'type': 'output', 'position': (1.0, 0.5)}
        }
    
    def _init_parameters(self):
        self.parameters = {
            'gain': 20.0,
            'noise_figure': 4.5,
            'saturation_power': 10e-3,
            'bandwidth': 40e9,
            'gain_flatness': 0.5,
            'wavelength_range': [1520e-9, 1580e-9],
            'enabled': True,
            'ase_noise': True,
            'gain_compression': 0.1
        }
        
        self.state = {
            'input_power_history': deque(maxlen=1000),
            'output_power_history': deque(maxlen=1000),
            'noise_power_history': deque(maxlen=1000),
            'gain_history': deque(maxlen=1000)
        }
    
    def _draw_icon(self, canvas: Canvas):
        center_x = self.x + self.width // 2
        center_y = self.y + self.height // 2
        
        canvas.create_rectangle(
            center_x - 25, center_y - 15,
            center_x + 25, center_y + 15,
            fill="#A78BFA", outline="#8B5CF6", width=1,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        points_in = []
        points_out = []
        for i in range(0, 30, 2):
            x_in = center_x - 25 + i
            y_in = center_y + 5 * math.sin(i * 0.3)
            points_in.extend([x_in, y_in])
            
            x_out = center_x - 5 + i
            y_out = center_y + 15 * math.sin(i * 0.3)
            points_out.extend([x_out, y_out])
        
        if points_in:
            canvas.create_line(points_in, fill="#FFFFFF", width=1, smooth=True,
                              tags=("comp", f"comp_{self.id}", f"icon_{self.id}"))
        if points_out:
            canvas.create_line(points_out, fill="#FFFFFF", width=2, smooth=True,
                              tags=("comp", f"comp_{self.id}", f"icon_{self.id}"))
        
        gain_text = f"{self.parameters['gain']:.1f} дБ"
        canvas.create_text(
            center_x, center_y + 25,
            text=gain_text, font=("Segoe UI", 8),
            fill="#C9D1E0",
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
    
    def process_signal(self, input_signal: OpticalSignal, input_port: str,
                      current_time: float) -> Dict[str, OpticalSignal]:
        """Усиление оптического сигнала с добавлением шума"""
        if not self.parameters['enabled'] or not input_signal.pulses:
            return {'output': input_signal}
        
        input_power = sum(p.power for p in input_signal.pulses)
        self.state['input_power_history'].append(input_power)
        
        output_signal = input_signal.clone()
        
        gain_linear = 10 ** (self.parameters['gain'] / 10)
        
        if input_power > self.parameters['saturation_power']:
            compression = self.parameters['gain_compression'] * \
                         (input_power / self.parameters['saturation_power'] - 1)
            gain_linear /= (1 + compression)
        
        for pulse in output_signal.pulses:
            pulse.power *= gain_linear
            pulse.photon_number *= gain_linear
            
            if self.parameters['ase_noise']:
                noise_figure_linear = 10 ** (self.parameters['noise_figure'] / 10)
                ase_power = H_PLANCK * C_LIGHT / pulse.wavelength * \
                           (gain_linear - 1) * noise_figure_linear * \
                           self.parameters['bandwidth']
                
                if ase_power > 0:
                    noise_pulse = OpticalPulse(
                        timestamp=current_time,
                        duration=pulse.duration,
                        power=ase_power,
                        wavelength=pulse.wavelength,
                        phase=random.uniform(0, 2*math.pi),
                        polarization=np.array([1.0, 0.0], dtype=complex),
                        spectral_width=self.parameters['bandwidth'],
                        photon_number=ase_power * pulse.duration / (H_PLANCK * C_LIGHT / pulse.wavelength),
                        pulse_shape=lambda x: 1.0,
                        id=f"ase_{pulse.id}"
                    )
                    output_signal.add_pulse(noise_pulse)
                    self.state['noise_power_history'].append(ase_power)
        
        output_power = sum(p.power for p in output_signal.pulses)
        self.state['output_power_history'].append(output_power)
        
        if input_power > 0:
            actual_gain = 10 * math.log10(output_power / input_power)
            self.state['gain_history'].append(actual_gain)
        
        self.performance_metrics['input_power'].append(input_power)
        self.performance_metrics['output_power'].append(output_power)
        self.performance_metrics['gain_db'].append(self.parameters['gain'])
        self.performance_metrics['noise_power'].append(
            self.state['noise_power_history'][-1] if self.state['noise_power_history'] else 0
        )
        
        return {'output': output_signal}
