"""Модель распространения сигнала в оптоволокне."""

import math
from collections import deque
from tkinter import Canvas
from typing import Dict, Tuple

import numpy as np

from emqos.components.base import OpticalComponent
from emqos.physics.constants import (
    C_LIGHT,
    FIBER_ATTENUATION,
    FIBER_DISPERSION,
    FIBER_DISPERSION_SLOPE,
    FIBER_NONLINEAR_COEFF,
    FIBER_PMD,
    FIBER_REFRACTIVE_INDEX,
)
from emqos.physics.signals import OpticalPulse, OpticalSignal


class FiberComponent(OpticalComponent):
    """Компонент оптического волокна с физически точной моделью"""
    
    def __init__(self, component_id: str, x: int, y: int, length_km: float = 10.0):
        self.length_km = length_km
        super().__init__(component_id, "Волокно", x, y)
        self.update_parameter('length', length_km)
        
        self.ports = {
            'input': {'type': 'input', 'position': (0.0, 0.5)},
            'output': {'type': 'output', 'position': (1.0, 0.5)},
            'return_input': {'type': 'input', 'position': (1.0, 0.8)},
            'return_output': {'type': 'output', 'position': (0.0, 1.0)},
            'backscatter': {'type': 'output', 'position': (0.0, 0.8)}
        }
    
    def _init_parameters(self):
        default_length = getattr(self, 'length_km', 10.0)
        self.parameters = {
            'length': default_length,
            'attenuation': FIBER_ATTENUATION,
            'dispersion': FIBER_DISPERSION,
            'dispersion_slope': FIBER_DISPERSION_SLOPE,
            'pmd': FIBER_PMD,
            'nonlinear_coeff': FIBER_NONLINEAR_COEFF,
            'refractive_index': FIBER_REFRACTIVE_INDEX,
            'temperature': 25.0,
            'bending_loss': 0.0,
            'connector_loss': 0.3,
            'nonlinear_threshold': 1e-3,
            'zero_dispersion_wavelength': 1310e-9,
            'raman_gain_coefficient': 0.3e-13,
            'brillouin_gain_coefficient': 5e-11,
            'effective_area': 80e-12,
            'mode_field_diameter': 10.4e-6,
            'polarization_mode_dispersion': 0.1,
            'backscatter_enabled': False,
            'backscatter_fraction': 1e-5,
            'end_reflectivity': 0.036,
            'defect_position_km': 5.0,
            'defect_loss_db': 0.5,
            'defect_reflectivity': 0.0001,
        }
        
        self.state = {
            'total_loss': 0.0,
            'total_dispersion': 0.0,
            'temperature_effects': 1.0,
            'input_power_history': deque(maxlen=1000),
            'output_power_history': deque(maxlen=1000),
            'dispersion_history': deque(maxlen=1000),
            'nonlinear_phase_shift': 0.0,
            'raman_amplification': 0.0,
            'brillouin_threshold': 0.0,
            'pulse_broadening_factor': 1.0,
            'eye_opening_penalty': 0.0
        }
    
    def _draw_icon(self, canvas: Canvas):
        center_x = self.x + self.width // 2
        center_y = self.y + self.height // 2
        
        # Символ оптического волокна
        canvas.create_line(
            center_x - 30, center_y,
            center_x + 30, center_y,
            fill="#F59E0B", width=3,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        # Оболочка
        canvas.create_line(
            center_x - 30, center_y - 3,
            center_x + 30, center_y - 3,
            fill="#D97706", width=1,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        canvas.create_line(
            center_x - 30, center_y + 3,
            center_x + 30, center_y + 3,
            fill="#D97706", width=1,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        # Длина (отображаем один раз с корректными тегами)
        length_text = f"{self.parameters['length']} км"
        canvas.create_text(
            center_x, center_y + 20,
            text=length_text, font=("Segoe UI", 8),
            fill="#C9D1E0",
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
    
    def _calculate_attenuation_factor(self, wavelength: float) -> float:
        """Расчет коэффициента затухания"""
        attenuation_db = (self.parameters['attenuation'] * self.parameters['length'] +
                         self.parameters['bending_loss'] + self.parameters['connector_loss'])
        
        wavelength_nm = wavelength * 1e9
        
        if wavelength_nm < 1310:
            rayleigh_factor = (1310 / wavelength_nm)**4
            attenuation_db *= rayleigh_factor
        elif wavelength_nm > 1625:
            oh_absorption = 0.1 * (wavelength_nm - 1625)
            attenuation_db += oh_absorption
        
        temp_diff = self.parameters['temperature'] - 25.0
        temp_correction = 0.001 * abs(temp_diff) * self.parameters['length']
        attenuation_db += temp_correction
        
        return 10 ** (-attenuation_db / 10)
    
    def _apply_dispersion(self, pulse: OpticalPulse) -> Tuple[float, float, float]:
        """Применение дисперсионного уширения"""
        wavelength_nm = pulse.wavelength * 1e9
        lambda0_nm = self.parameters['zero_dispersion_wavelength'] * 1e9
        
        D = self.parameters['dispersion'] * self.parameters['length']
        S = self.parameters['dispersion_slope'] * self.parameters['length']
        
        delta_lambda = wavelength_nm - lambda0_nm
        dispersion_ps = D * delta_lambda + 0.5 * S * delta_lambda**2
        dispersion_ps = abs(dispersion_ps)
        
        pulse_duration_ps = pulse.duration * 1e12
        chirp_parameter = 0.0
        
        broadening_factor = math.sqrt(
            (1 + chirp_parameter**2) * 
            (1 + (dispersion_ps / (pulse_duration_ps**2))**2) + 
            (chirp_parameter * dispersion_ps / pulse_duration_ps**2)**2
        )
        
        new_duration_ps = pulse_duration_ps * broadening_factor
        
        return new_duration_ps * 1e-12, dispersion_ps, chirp_parameter
    
    def _apply_pmd(self, pulse: OpticalPulse) -> float:
        """Учет PMD"""
        pmd_ps = self.parameters['pmd'] * math.sqrt(self.parameters['length'])
        pmd_broadening = math.sqrt(pulse.duration**2 + (pmd_ps * 1e-12)**2)
        return pmd_broadening
    
    def _apply_nonlinear_effects(self, pulse: OpticalPulse) -> Tuple[float, float, float]:
        """Учет нелинейных эффектов"""
        gamma = self.parameters['nonlinear_coeff']
        length_km = self.parameters['length']
        power_w = pulse.power
        
        alpha_db_per_km = self.parameters['attenuation']
        alpha_np_per_m = alpha_db_per_km * math.log(10) / (10 * 1000)
        L_eff = (1 - math.exp(-alpha_np_per_m * length_km * 1000)) / alpha_np_per_m
        
        phi_nl = gamma * power_w * L_eff
        
        raman_gain = self.parameters['raman_gain_coefficient'] * power_w * L_eff
        raman_gain = min(raman_gain, 0.1)
        
        brillouin_gain = self.parameters['brillouin_gain_coefficient'] * power_w * L_eff
        brillouin_threshold = 21 * 1e-3 * self.parameters['effective_area'] / (
            self.parameters['brillouin_gain_coefficient'] * L_eff
        )
        
        if power_w > brillouin_threshold:
            brillouin_scattering = min(0.1, (power_w - brillouin_threshold) / brillouin_threshold)
        else:
            brillouin_scattering = 0.0
        
        return phi_nl, raman_gain, brillouin_scattering
    
    def _calculate_temperature_factor(self, wavelength: float) -> float:
        """Расчет температурного фактора"""
        temp_diff = self.parameters['temperature'] - 25.0
        return 1.0 - 0.001 * abs(temp_diff)
    
    def _apply_polarization_effects(self, pulse: OpticalPulse) -> float:
        """Учет поляризационных эффектов"""
        return 1.0
    
    def process_signal(self, input_signal: OpticalSignal, input_port: str,
                      current_time: float) -> Dict[str, OpticalSignal]:
        """Обработка сигнала в волокне"""
        if not input_signal.pulses:
            return {'output': input_signal}
        
        output_signal = input_signal.clone()
        
        # Расчет задержки распространения
        delay = (self.parameters['length'] * 1000 * self.parameters['refractive_index']) / C_LIGHT
        
        input_power = sum(p.power for p in output_signal.pulses)
        input_duration = np.mean([p.duration for p in output_signal.pulses]) if output_signal.pulses else 0
        
        self.state['input_power_history'].append(input_power)
        
        total_dispersion = 0.0
        total_nonlinear_phase = 0.0
        output_pulses = []
        
        for pulse in output_signal.pulses:
            pulse.timestamp += delay
            
            original_power = pulse.power
            original_duration = pulse.duration
            
            # Затухание
            attenuation_factor = self._calculate_attenuation_factor(pulse.wavelength)
            pulse.power *= attenuation_factor
            pulse.photon_number *= attenuation_factor
            
            # Дисперсия
            new_duration, dispersion_ps, chirp = self._apply_dispersion(pulse)
            pulse.duration = new_duration
            total_dispersion += dispersion_ps
            
            # PMD
            pulse.duration = self._apply_pmd(pulse)
            
            # Нелинейные эффекты
            if pulse.power > self.parameters['nonlinear_threshold']:
                nonlinear_phase, raman_gain, brillouin_scattering = self._apply_nonlinear_effects(pulse)
                pulse.phase += nonlinear_phase
                total_nonlinear_phase += nonlinear_phase
                
                if raman_gain > 0:
                    pulse.power *= (1 + raman_gain)
                    pulse.photon_number *= (1 + raman_gain)
                
                if brillouin_scattering > 0:
                    pulse.power *= (1 - brillouin_scattering)
                    pulse.photon_number *= (1 - brillouin_scattering)
            
            output_pulses.append(pulse)
        
        output_signal.pulses = output_pulses
        
        output_power = sum(p.power for p in output_signal.pulses)
        output_duration = np.mean([p.duration for p in output_signal.pulses]) if output_signal.pulses else 0
        
        self.state['output_power_history'].append(output_power)
        self.state['dispersion_history'].append(total_dispersion / len(output_signal.pulses) if output_signal.pulses else 0)
        self.state['nonlinear_phase_shift'] = total_nonlinear_phase
        self.state['pulse_broadening_factor'] = output_duration / input_duration if input_duration > 0 else 1.0
        
        # Запись метрик
        self.performance_metrics['input_power'].append(input_power)
        self.performance_metrics['output_power'].append(output_power)
        
        if input_power > 0:
            attenuation_db = -10 * math.log10(output_power / input_power)
            self.performance_metrics['attenuation_db'].append(attenuation_db)
        
        self.performance_metrics['total_dispersion_ps'].append(total_dispersion)
        self.performance_metrics['nonlinear_phase_shift'].append(total_nonlinear_phase)
        
        outputs = {('return_output' if input_port == 'return_input' else 'output'): output_signal}
        if input_port != 'return_input' and self.parameters.get('backscatter_enabled'):
            outputs['backscatter'] = self._backscatter(input_signal)
        return outputs

    def _backscatter(self, input_signal):
        """Дискретная модель двухпроходного обратного рассеяния и отражений."""
        result = OpticalSignal()
        length = max(0.0, float(self.parameters['length']))
        n = float(self.parameters['refractive_index'])
        alpha = float(self.parameters['attenuation'])
        defect = float(self.parameters['defect_position_km'])
        for source in input_signal.pulses:
            positions = np.linspace(0, length, 201)
            for position in positions:
                loss = alpha * 2 * position
                if 0 <= defect <= position:
                    loss += 2 * float(self.parameters['defect_loss_db'])
                reflected = float(self.parameters['backscatter_fraction'])
                if abs(position - defect) <= length / 400:
                    reflected += float(self.parameters['defect_reflectivity'])
                if position == length:
                    reflected += float(self.parameters['end_reflectivity'])
                pulse = source.clone()
                pulse.emission_time = source.timestamp
                delta_nm = (source.wavelength - self.parameters['zero_dispersion_wavelength']) * 1e9
                dispersion_delay = 2 * position * self.parameters['dispersion'] * delta_nm * 1e-12
                pulse.timestamp = source.timestamp + 2 * position * 1000 * n / C_LIGHT + dispersion_delay
                factor = max(0.0, reflected) * 10 ** (-loss / 10)
                pulse.power *= factor
                pulse.photon_number *= factor
                result.add_pulse(pulse)
        return result
