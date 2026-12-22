"""Пассивные компоненты оптической схемы."""

import math
import random
import tkinter as tk
from collections import defaultdict, deque
from tkinter import Canvas
from typing import Dict

import numpy as np

from emqos.components.base import OpticalComponent
from emqos.physics.signals import OpticalSignal


class BeamSplitterComponent(OpticalComponent):
    """Светоделитель 50/50 с учетом поляризации и потерь"""
    
    def __init__(self, component_id: str, x: int, y: int, polarizing: bool = False):
        self.polarizing = polarizing
        super().__init__(component_id, "Светоделитель", x, y)
        
        if polarizing:
            self.type = "Поляр. светоделитель"
            self.ports = {
                'input_H': {'type': 'input', 'position': (0.0, 0.25)},
                'input_V': {'type': 'input', 'position': (0.0, 0.75)},
                'output_H': {'type': 'output', 'position': (1.0, 0.25)},
                'output_V': {'type': 'output', 'position': (1.0, 0.75)}
            }
        else:
            self.ports = {
                'input': {'type': 'input', 'position': (0.0, 0.25)},
                'input2': {'type': 'input', 'position': (0.0, 0.75)},
                'output1': {'type': 'output', 'position': (1.0, 0.25)},
                'output2': {'type': 'output', 'position': (1.0, 0.75)}
            }
    
    def _init_parameters(self):
        self.parameters = {
            'splitting_ratio': 0.5,
            'insertion_loss': 0.2,
            'excess_loss': 0.1,
            'isolation': 30.0 if self.polarizing else 20.0,
            'pdl': 0.1,
            'wavelength_range': [1520e-9, 1580e-9],
            'temperature': 25.0,
            'reflection': -50.0,
            'phase_imbalance': 0.05,
            'combine_inputs': False,
            'polarization_crosstalk': -25.0
        }
        
        self.state = {
            'input_power_history': deque(maxlen=1000),
            'output1_power_history': deque(maxlen=1000),
            'output2_power_history': deque(maxlen=1000),
            'imbalance_history': deque(maxlen=1000)
        }
        self._pending_inputs = {}
    
    def _draw_icon(self, canvas: Canvas):
        center_x = self.x + self.width // 2
        center_y = self.y + self.height // 2
        
        if self.polarizing:
            canvas.create_rectangle(
                center_x - 25, center_y - 20,
                center_x + 25, center_y + 20,
                fill="#4F46E5", outline="#4338CA", width=1,
                tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
            )
            
            canvas.create_text(
                center_x - 15, center_y - 10,
                text="H", font=("Segoe UI", 10, "bold"),
                fill="#FFFFFF",
                tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
            )
            canvas.create_text(
                center_x - 15, center_y + 10,
                text="V", font=("Segoe UI", 10, "bold"),
                fill="#FFFFFF",
                tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
            )
        else:
            points = [
                center_x, center_y - 20,
                center_x + 20, center_y,
                center_x, center_y + 20,
                center_x - 20, center_y
            ]
            canvas.create_polygon(
                points, fill="#4F46E5",
                outline="#4338CA", width=1,
                tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
            )
            
            ratio_text = f"{self.parameters['splitting_ratio']*100:.0f}/{100-self.parameters['splitting_ratio']*100:.0f}"
            canvas.create_text(
                center_x, center_y,
                text=ratio_text, font=("Segoe UI", 8),
                fill="#FFFFFF",
                tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
            )
    
    def process_signal(self, input_signal: OpticalSignal, input_port: str,
                      current_time: float) -> Dict[str, OpticalSignal]:
        """Деление входного сигнала"""
        if not input_signal.pulses:
            return {}
        if not self.polarizing and self.parameters.get('combine_inputs', False):
            return self._combine_signals(input_signal, input_port, current_time)
        
        outputs = {}
        
        loss_factor = 10 ** (-self.parameters['insertion_loss'] / 10)
        excess_loss = 10 ** (-self.parameters['excess_loss'] / 10)
        total_loss = loss_factor * excess_loss
        
        input_power = sum(p.power for p in input_signal.pulses)
        self.state['input_power_history'].append(input_power)
        
        if self.polarizing:
            if input_port == 'input_H':
                output_signal = input_signal.clone()
                for pulse in output_signal.pulses:
                    pulse.power *= total_loss
                    pulse.polarization = np.array([1.0, 0.0], dtype=complex)
                outputs['output_H'] = output_signal
                
                isolation_factor = 10 ** (-self.parameters['isolation'] / 10)
                isolated_signal = input_signal.clone()
                for pulse in isolated_signal.pulses:
                    pulse.power *= isolation_factor
                outputs['output_V'] = isolated_signal
                
            elif input_port == 'input_V':
                output_signal = input_signal.clone()
                for pulse in output_signal.pulses:
                    pulse.power *= total_loss
                    pulse.polarization = np.array([0.0, 1.0], dtype=complex)
                outputs['output_V'] = output_signal
                
                isolation_factor = 10 ** (-self.parameters['isolation'] / 10)
                isolated_signal = input_signal.clone()
                for pulse in isolated_signal.pulses:
                    pulse.power *= isolation_factor
                outputs['output_H'] = isolated_signal
        else:
            ratio = self.parameters['splitting_ratio']
            phase_imbalance = random.gauss(0, self.parameters['phase_imbalance'])
            
            signal1 = input_signal.clone()
            output1_power = 0
            for pulse in signal1.pulses:
                pulse.power *= total_loss * ratio
                pulse.phase += math.pi + phase_imbalance
                output1_power += pulse.power
            outputs['output1'] = signal1
            self.state['output1_power_history'].append(output1_power)
            
            signal2 = input_signal.clone()
            output2_power = 0
            for pulse in signal2.pulses:
                pulse.power *= total_loss * (1 - ratio)
                output2_power += pulse.power
            outputs['output2'] = signal2
            self.state['output2_power_history'].append(output2_power)
            
            if output1_power + output2_power > 0:
                imbalance = abs(output1_power - output2_power) / (output1_power + output2_power)
                self.state['imbalance_history'].append(imbalance)
        
        self.performance_metrics['input_power'].append(input_power)
        if 'output1' in outputs:
            output1_power = sum(p.power for p in outputs['output1'].pulses)
            self.performance_metrics['output1_power'].append(output1_power)
        if 'output2' in outputs:
            output2_power = sum(p.power for p in outputs['output2'].pulses)
            self.performance_metrics['output2_power'].append(output2_power)
        
        return outputs

    def _combine_signals(self, signal, input_port, current_time):
        """Смешать синхронные поля двух входов с учётом поляризации."""
        if input_port not in ('input', 'input2'):
            return {}
        # Несовпавшие по времени импульсы не интерферируют. Ограничиваем
        # буфер, чтобы разорванное плечо не приводило к утечке памяти.
        key = current_time
        pending = self._pending_inputs.setdefault(key, {})
        pending[input_port] = signal
        while len(self._pending_inputs) > 1024:
            del self._pending_inputs[next(iter(self._pending_inputs))]
        if 'input' not in pending or 'input2' not in pending:
            return {}
        first, second = pending['input'], pending['input2']
        del self._pending_inputs[key]
        if len(first.pulses) != 1 or len(second.pulses) != 1:
            return {}
        a, b = first.pulses[0], second.pulses[0]
        ratio = min(1.0, max(0.0, self.parameters['splitting_ratio']))
        loss = 10 ** (-(self.parameters['insertion_loss'] + self.parameters['excess_loss']) / 10)
        field_a = np.sqrt(max(a.power, 0.0)) * np.exp(1j * a.phase) * a.polarization
        field_b = np.sqrt(max(b.power, 0.0)) * np.exp(1j * b.phase) * b.polarization
        fields = (np.sqrt(ratio) * field_a + 1j * np.sqrt(1 - ratio) * field_b,
                  1j * np.sqrt(1 - ratio) * field_a + np.sqrt(ratio) * field_b)
        outputs = {}
        for port, field in zip(('output1', 'output2'), fields):
            power = float(np.vdot(field, field).real * loss)
            pulse = a.clone()
            pulse.power = power
            pulse.photon_number = power * pulse.duration * pulse.wavelength / (6.62607015e-34 * 299792458.0)
            if power > 0:
                pulse.polarization = field / np.linalg.norm(field)
            pulse.phase = 0.0
            result = OpticalSignal()
            result.add_pulse(pulse)
            outputs[port] = result
            self.performance_metrics[f'{port}_power'].append(power)
        self.performance_metrics['input_power'].append(a.power + b.power)
        return outputs


class FaradayMirrorComponent(OpticalComponent):
    """Зеркало с поворотом поляризации на 90 градусов при отражении."""

    def __init__(self, component_id, x, y):
        super().__init__(component_id, 'Зеркало Фарадея', x, y)
        self.ports = {
            'input': {'type': 'input', 'position': (0.0, 0.3)},
            'output': {'type': 'output', 'position': (0.0, 0.7)},
        }

    def _init_parameters(self):
        self.parameters = {'reflectivity': 0.98, 'enabled': True}
        self.state = {}

    def _draw_icon(self, canvas):
        canvas.create_line(self.x + 55, self.y + 28, self.x + 55, self.y + 60,
                           fill='#C4B5FD', width=4)

    def process_signal(self, input_signal, input_port, current_time):
        if not self.parameters['enabled']:
            return {}
        result = input_signal.clone()
        reflectivity = min(1.0, max(0.0, float(self.parameters['reflectivity'])))
        for pulse in result.pulses:
            pulse.power *= reflectivity
            pulse.photon_number *= reflectivity
            pulse.polarization = np.array([-pulse.polarization[1], pulse.polarization[0]])
        return {'output': result}


class AttenuatorComponent(OpticalComponent):
    """Аттенюатор с переменным коэффициентом ослабления"""
    
    def __init__(self, component_id: str, x: int, y: int):
        super().__init__(component_id, "Аттенюатор", x, y)
        self.ports = {
            'input': {'type': 'input', 'position': (0.0, 0.5)},
            'output': {'type': 'output', 'position': (1.0, 0.5)}
        }
    
    def _init_parameters(self):
        self.parameters = {
            'attenuation': 10.0,
            'min_attenuation': 0.0,
            'max_attenuation': 60.0,
            'wavelength_dependence': 0.001,
            'polarization_dependence': 0.05,
            'accuracy': 0.1,
            'temperature_coefficient': 0.001,
            'reflection': -50.0,
            'enabled': True,
            'resolution': 0.1
        }
        
        self.state = {
            'input_power_history': deque(maxlen=1000),
            'output_power_history': deque(maxlen=1000),
            'actual_attenuation_history': deque(maxlen=1000)
        }
    
    def _draw_icon(self, canvas: Canvas):
        center_x = self.x + self.width // 2
        center_y = self.y + self.height // 2
        
        canvas.create_line(
            center_x - 20, center_y,
            center_x + 20, center_y,
            fill="#5B8CFF", width=2,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        canvas.create_line(
            center_x - 10, center_y - 10,
            center_x + 10, center_y + 10,
            fill="#5B8CFF", width=1,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        canvas.create_line(
            center_x - 10, center_y + 10,
            center_x + 10, center_y - 10,
            fill="#5B8CFF", width=1,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        att_text = f"{self.parameters['attenuation']:.1f} дБ"
        canvas.create_text(
            center_x, center_y + 20,
            text=att_text, font=("Segoe UI", 8),
            fill="#C9D1E0",
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
    
    def process_signal(self, input_signal: OpticalSignal, input_port: str,
                  current_time: float) -> Dict[str, OpticalSignal]:
        """Ослабление сигнала"""
        if not self.parameters['enabled'] or not input_signal.pulses:
            return {'output': input_signal}
        
        input_power = sum(p.power for p in input_signal.pulses)
        self.state['input_power_history'].append(input_power)
        
        output_signal = input_signal.clone()
        
        attenuation_error = random.gauss(0, self.parameters['accuracy'] / 3)
        actual_attenuation = max(0, self.parameters['attenuation'] + attenuation_error)
        attenuation_factor = 10 ** (-actual_attenuation / 10)
        
        if self.parameters['wavelength_dependence'] > 0:
            for pulse in output_signal.pulses:
                wavelength_nm = pulse.wavelength * 1e9
                delta = abs(wavelength_nm - 1550.0)
                wavelength_loss = self.parameters['wavelength_dependence'] * delta
                wavelength_factor = 10 ** (-wavelength_loss / 10)
                pulse.power *= wavelength_factor
        
        if self.parameters['polarization_dependence'] > 0:
            for pulse in output_signal.pulses:
                pol_angle = np.angle(pulse.polarization[0]) - np.angle(pulse.polarization[1])
                pol_variation = abs(math.sin(pol_angle))
                pol_factor = 10 ** (-self.parameters['polarization_dependence'] * pol_variation / 10)
                pulse.power *= pol_factor
        
        for pulse in output_signal.pulses:
            pulse.power *= attenuation_factor
            pulse.photon_number *= attenuation_factor
        
        output_power = sum(p.power for p in output_signal.pulses)
        self.state['output_power_history'].append(output_power)
        
        # Защита от вычисления log(0)
        if input_power > 0 and output_power > 0:
            actual_attenuation_db = -10 * math.log10(output_power / input_power)
            self.state['actual_attenuation_history'].append(actual_attenuation_db)
        
        self.performance_metrics['input_power'].append(input_power)
        self.performance_metrics['output_power'].append(output_power)
        if self.state['actual_attenuation_history']:
            self.performance_metrics['actual_attenuation'].append(
                self.state['actual_attenuation_history'][-1]
            )
        
        return {'output': output_signal}


class CirculatorComponent(OpticalComponent):
    """Оптический циркулятор"""
    
    def __init__(self, component_id: str, x: int, y: int):
        super().__init__(component_id, "Циркулятор", x, y)
        self.ports = {
            'port1': {'type': 'input', 'position': (0.0, 0.33)},
            'port2': {'type': 'output', 'position': (0.5, 1.0)},
            'return': {'type': 'input', 'position': (0.5, 0.0)},
            'port3': {'type': 'output', 'position': (1.0, 0.67)}
        }
    
    def _init_parameters(self):
        self.parameters = {
            'direction': '1→2→3',
            'isolation': 40.0,
            'insertion_loss': 0.5,
            'return_loss': 50.0,
            'pdl': 0.1,
            'bandwidth': 40.0,
            'max_power': 30.0,
            'enabled': True,
            'directivity': 60.0
        }
        
        self.state = {
            'port_power_history': defaultdict(lambda: deque(maxlen=1000)),
            'isolation_history': deque(maxlen=1000)
        }
    
    def _draw_icon(self, canvas: Canvas):
        center_x = self.x + self.width // 2
        center_y = self.y + self.height // 2
        
        canvas.create_oval(
            center_x - 20, center_y - 20,
            center_x + 20, center_y + 20,
            fill="#8B5CF6", outline="#7C3AED", width=2,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        canvas.create_line(
            center_x - 10, center_y - 5,
            center_x, center_y + 10,
            fill="#FFFFFF", width=2, arrow=tk.LAST,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        canvas.create_line(
            center_x, center_y + 10,
            center_x + 10, center_y - 5,
            fill="#FFFFFF", width=2, arrow=tk.LAST,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        canvas.create_text(
            center_x - 25, center_y - 10,
            text="1", font=("Segoe UI", 9, "bold"),
            fill="#FFFFFF",
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        canvas.create_text(
            center_x, center_y + 30,
            text="2", font=("Segoe UI", 9, "bold"),
            fill="#FFFFFF",
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        canvas.create_text(
            center_x + 25, center_y + 10,
            text="3", font=("Segoe UI", 9, "bold"),
            fill="#FFFFFF",
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
    
    def process_signal(self, input_signal: OpticalSignal, input_port: str,
                      current_time: float) -> Dict[str, OpticalSignal]:
        """Направление сигнала по портам"""
        if not self.parameters['enabled'] or not input_signal.pulses:
            return {}
        
        input_power = sum(p.power for p in input_signal.pulses)
        self.state['port_power_history'][input_port].append(input_power)
        
        output_signal = input_signal.clone()
        
        loss_factor = 10 ** (-self.parameters['insertion_loss'] / 10)
        for pulse in output_signal.pulses:
            pulse.power *= loss_factor
            pulse.photon_number *= loss_factor
        
        outputs = {}
        if self.parameters['direction'] == '1→2→3':
            if input_port == 'port1':
                outputs['port2'] = output_signal
            elif input_port in ('port2', 'return'):
                outputs['port3'] = output_signal
            elif input_port == 'port3':
                isolation_factor = 10 ** (-self.parameters['isolation'] / 10)
                isolated_signal = output_signal.clone()
                for pulse in isolated_signal.pulses:
                    pulse.power *= isolation_factor
                outputs['port1'] = isolated_signal
                self.state['isolation_history'].append(isolation_factor)
        
        for port, signal in outputs.items():
            port_power = sum(p.power for p in signal.pulses)
            self.performance_metrics[f'{input_port}_to_{port}_power'].append(port_power)
        
        return outputs
