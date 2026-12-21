"""Приборы для измерения мощности и спектра."""

import math
import logging
import random
from collections import deque
from tkinter import Canvas
from typing import Dict, List, Tuple

import numpy as np

from emqos.components.base import OpticalComponent
from emqos.physics.signals import OpticalPulse, OpticalSignal
from emqos.simulation.metrics_history import HISTORY_LIMIT

logger = logging.getLogger(__name__)


class PowerMeterComponent(OpticalComponent):
    """Измеритель мощности"""
    
    def __init__(self, component_id: str, x: int, y: int):
        super().__init__(component_id, "Измеритель мощности", x, y)
        self.ports = {
            'input': {'type': 'input', 'position': (0.0, 0.5)},
            'electrical': {'type': 'output', 'position': (1.0, 0.5)}
        }
    
    def _init_parameters(self):
        self.parameters = {
            'wavelength_range': [800e-9, 1700e-9],
            'power_range': [-70.0, 10.0],
            'accuracy': 0.1,
            'resolution': 0.01,
            'averaging_time': 0.1,
            'calibration_factor': 1.0,
            'response_time': 0.01,
            'enabled': True,
            'linearity': 0.02,
            'temperature_stability': 0.001
        }
        
        self.state = {
            'current_power': 0.0,
            'current_power_dbm': -float('inf'),
            'measurements': deque(maxlen=HISTORY_LIMIT),
            'last_update': 0.0,
            'average_buffer': deque(maxlen=1000),
            'power_history': deque(maxlen=1000)
            , 'power_history_mean': 0.0,
            'power_history_m2': 0.0,
            'power_history_updates': 0
        }
    
    def _draw_icon(self, canvas: Canvas):
        center_x = self.x + self.width // 2
        center_y = self.y + self.height // 2
        
        canvas.create_rectangle(
            center_x - 25, center_y - 15,
            center_x + 25, center_y + 15,
            fill="#10B981", outline="#059669", width=1,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        canvas.create_rectangle(
            center_x - 20, center_y - 10,
            center_x + 20, center_y + 10,
            fill="#FFFFFF", outline="#C0C0C0", width=1,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        if self.state['current_power_dbm'] > -float('inf'):
            reading = f"{self.state['current_power_dbm']:.1f} дБм"
            canvas.create_text(
                center_x, center_y,
                text=reading, font=("Segoe UI", 9),
                fill="#000000",
                tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
            )
    
    def process_signal(self, input_signal: OpticalSignal, input_port: str,
                      current_time: float) -> Dict[str, OpticalSignal]:
        """Измерение мощности"""
        if not self.parameters['enabled']:
            return {'electrical': OpticalSignal()}
        
        total_power = 0.0
        for pulse in input_signal.pulses:
            total_power += pulse.get_power_at_time(current_time)
        
        self.state['average_buffer'].append(total_power)
        history = self.state['power_history']
        count = len(history)
        mean = self.state['power_history_mean']
        m2 = self.state['power_history_m2']
        if count == history.maxlen:
            # Remove oldest sample using the parallel-variance identity.
            old = history[0]
            remaining = count - 1
            if remaining:
                new_mean = mean - (old - mean) / remaining
                m2 -= (old - mean) * (old - new_mean)
                mean = new_mean
            else:
                mean = m2 = 0.0
        history.append(total_power)
        count = len(history)
        delta = total_power - mean
        mean += delta / count
        m2 += delta * (total_power - mean)
        self.state['power_history_mean'] = mean
        self.state['power_history_m2'] = max(0.0, m2)
        
        if (current_time - self.state['last_update'] >= 
            self.parameters['averaging_time'] and 
            self.state['average_buffer']):
            
            avg_power = np.mean(list(self.state['average_buffer']))
            
            linearity_error = random.gauss(1.0, self.parameters['linearity'])
            avg_power *= linearity_error
            
            calibrated_power = (avg_power * self.parameters['calibration_factor'])
            accuracy_error = random.gauss(0, self.parameters['accuracy'] / 3)
            measured_power = calibrated_power * (1 + accuracy_error)
            
            if measured_power > 0:
                self.state['current_power_dbm'] = 10 * math.log10(measured_power * 1000)
            else:
                self.state['current_power_dbm'] = -float('inf')
            
            self.state['current_power'] = measured_power
            
            self.state['measurements'].append({
                'time': current_time,
                'power_w': measured_power,
                'power_dbm': self.state['current_power_dbm']
            })
            
            self.state['last_update'] = current_time
            self.state['average_buffer'].clear()
        
        electrical_signal = OpticalSignal()
        if self.state['current_power'] > 0:
            pulse = OpticalPulse(
                timestamp=current_time,
                duration=1e-9,
                power=self.state['current_power'],
                wavelength=0.0,
                phase=0.0,
                polarization=np.array([1.0, 0.0], dtype=complex),
                spectral_width=0.0,
                photon_number=0.0,
                pulse_shape=lambda x: 1.0,
                id=f"powermeter_{self.id}"
            )
            electrical_signal.add_pulse(pulse)
        
        self.performance_metrics['power_w'].append(self.state['current_power'])
        self.performance_metrics['power_dbm'].append(self.state['current_power_dbm'])
        if len(self.state['power_history']) > 1:
            power_std = math.sqrt(self.state['power_history_m2'] / len(history))
            self.performance_metrics['power_std'].append(power_std)
        
        return {'electrical': electrical_signal}


class SpectrumAnalyzerComponent(OpticalComponent):
    """Спектральный анализатор с высоким разрешением"""
    
    def __init__(self, component_id: str, x: int, y: int):
        super().__init__(component_id, "Спектр. анализатор", x, y)
        self.ports = {
            'input': {'type': 'input', 'position': (0.0, 0.5)},
            'electrical': {'type': 'output', 'position': (1.0, 0.5)}
        }
    
    def reset_state(self):
        super().reset_state()
        self.state['trace_buffer'] = deque(maxlen=self.parameters['trace_averaging'])

    def _init_parameters(self):
        self.parameters = {
            'wavelength_range': [1520e-9, 1580e-9],
            'resolution_bandwidth': 0.01e-9,
            'sensitivity': -70.0,
            'sweep_time': 0.1,
            'dynamic_range': 60.0,
            'wavelength_accuracy': 0.02e-9,
            'noise_floor': -90.0,
            'enabled': True,
            'sweep_mode': 'continuous',
            'video_bandwidth': 1e6,
            'trace_averaging': 16,
            'amplitude_scale': 'log',
            'reference_level': 0.0,
            'peak_threshold': -60.0,
            'marker_enabled': True,
            'noise_correction': True,
            'polarization_dependence': 0.1,
        }
        
        self.state = {
            'spectrum': {},
            'last_sweep': 0.0,
            'current_wavelength': 1550e-9,
            'spectrum_history': deque(maxlen=100),
            'peak_wavelengths': [],
            'peak_powers': [],
            'noise_spectrum': {},
            'spectral_power_density': {},
            'trace_buffer': deque(maxlen=self.parameters['trace_averaging']),
            'markers': {},
            'spectral_flatness': 0.0,
            'optical_snr': 0.0,
        }
    
    def _draw_icon(self, canvas: Canvas):
        center_x = self.x + self.width // 2
        center_y = self.y + self.height // 2
        
        canvas.create_rectangle(
            center_x - 25, center_y - 15,
            center_x + 25, center_y + 15,
            fill="#14B8A6", outline="#0F766E", width=1,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        canvas.create_line(
            center_x - 20, center_y,
            center_x + 20, center_y,
            fill="#FFFFFF", width=1,
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
        
        for i in range(-2, 3):
            x = center_x + i * 8
            height = random.randint(2, 10)
            canvas.create_line(
                x, center_y - height,
                x, center_y,
                fill="#5EEAD4", width=2,
                tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
            )
        
        canvas.create_text(
            center_x, center_y + 20,
            text="Спектр", font=("Segoe UI", 8),
            fill="#C9D1E0",
            tags=("comp", f"comp_{self.id}", f"icon_{self.id}")
        )
    
    def _preprocess_signals(self, input_signal: OpticalSignal) -> List[OpticalPulse]:
        """Предварительная обработка сигналов для спектрального анализа"""
        processed_pulses = []
        
        for pulse in input_signal.pulses:
            pol_factor = self._calculate_polarization_factor(pulse)
            processed_pulse = pulse.clone()
            processed_pulse.power *= pol_factor
            processed_pulses.append(processed_pulse)
        
        return processed_pulses
    
    def _calculate_polarization_factor(self, pulse: OpticalPulse) -> float:
        """Расчет влияния поляризации"""
        pol_dependence = self.parameters['polarization_dependence']
        
        if pol_dependence <= 0:
            return 1.0
        
        pol_vector = pulse.polarization
        pol_angle = np.angle(pol_vector[0]) - np.angle(pol_vector[1])
        sensitivity_variation = abs(math.cos(pol_angle))
        
        return 1.0 - pol_dependence * (1 - sensitivity_variation)
    
    def _add_noise_floor_and_correct(self, spectrum: Dict, 
                                    noise_spectrum: Dict) -> Dict:
        """Добавление шумового дна и коррекция спектра"""
        corrected_spectrum = {}
        
        wl_start, wl_end = self.parameters['wavelength_range']
        rbw = self.parameters['resolution_bandwidth']
        
        current_wl = wl_start
        while current_wl <= wl_end:
            if current_wl in spectrum:
                power = spectrum[current_wl]
                
                if self.parameters['noise_correction']:
                    noise = self.parameters['noise_floor']
                    if current_wl in noise_spectrum:
                        noise = noise_spectrum[current_wl]
                    
                    signal_linear = 10**(power / 10) / 1000
                    noise_linear = 10**(noise / 10) / 1000 if noise > -float('inf') else 0
                    
                    corrected_power = signal_linear - noise_linear
                    if corrected_power > 0:
                        power = 10 * math.log10(corrected_power * 1000)
                    else:
                        power = self.parameters['noise_floor']
            else:
                power = self.parameters['noise_floor'] + random.gauss(0, 1)
            
            corrected_spectrum[current_wl] = power
            current_wl += rbw
        
        return corrected_spectrum
    
    def _find_peaks(self, spectrum: Dict) -> List[Tuple[float, float]]:
        """Обнаружение пиков в спектре"""
        wavelengths = sorted(spectrum.keys())
        powers = [spectrum[wl] for wl in wavelengths]
        
        peaks = []
        threshold = self.parameters['peak_threshold']
        
        for i in range(1, len(wavelengths) - 1):
            wl = wavelengths[i]
            power = powers[i]
            
            if (power > threshold and
                power > powers[i-1] and
                power > powers[i+1]):
                
                if i > 0 and i < len(wavelengths) - 1:
                    x = [wavelengths[i-1], wavelengths[i], wavelengths[i+1]]
                    y = [powers[i-1], powers[i], powers[i+1]]
                    
                    try:
                        A = np.vstack([np.square(x), x, np.ones(3)]).T
                        a, b, c = np.linalg.lstsq(A, y, rcond=None)[0]
                        
                        peak_wl = -b / (2 * a)
                        peak_power = a * peak_wl**2 + b * peak_wl + c
                        
                        peaks.append((peak_wl, peak_power))
                    except Exception:
                        logger.debug("Параболическая аппроксимация пика не удалась, берём измеренное значение", exc_info=True)
                        peaks.append((wl, power))
        
        peaks.sort(key=lambda x: x[1], reverse=True)
        return peaks[:10]
    
    def _calculate_spectral_metrics(self, spectrum: Dict, 
                                   total_power: float, total_noise: float) -> Dict:
        """Расчет метрик спектра"""
        wavelengths = list(spectrum.keys())
        powers = list(spectrum.values())
        
        if not wavelengths:
            return {
                'center_wavelength': 0.0,
                'spectral_width': 0.0,
                'flatness': 0.0,
                'osnr': 0.0,
                'total_power': 0.0,
                'peak_to_average': 0.0,
            }
        
        power_linear = [10**(p/10) for p in powers]
        center_wavelength = sum(w * p for w, p in zip(wavelengths, power_linear)) / sum(power_linear)
        
        max_power = max(powers)
        threshold_3db = max_power - 3
        
        left_wl = None
        right_wl = None
        
        for i, (wl, power) in enumerate(zip(wavelengths, powers)):
            if power >= threshold_3db:
                if left_wl is None:
                    left_wl = wl
                right_wl = wl
        
        spectral_width = (right_wl - left_wl) if left_wl is not None and right_wl is not None else 0.0
        
        if spectral_width > 0:
            in_band_powers = [p for w, p in zip(wavelengths, powers) 
                             if left_wl <= w <= right_wl]
            if in_band_powers:
                flatness = min(in_band_powers) / max(in_band_powers)
            else:
                flatness = 0.0
        else:
            flatness = 0.0
        
        osnr = 10 * math.log10(total_power / total_noise) if total_noise > 0 else float('inf')
        peak_to_average = max_power - (sum(powers) / len(powers))
        
        return {
            'center_wavelength': center_wavelength,
            'spectral_width': spectral_width,
            'flatness': flatness,
            'osnr': osnr,
            'total_power': total_power,
            'peak_to_average': peak_to_average,
        }
    
    def process_signal(self, input_signal: OpticalSignal, input_port: str,
                      current_time: float) -> Dict[str, OpticalSignal]:
        """Анализ спектра с высоким разрешением"""
        if not self.parameters['enabled']:
            return {'electrical': OpticalSignal()}
        
        sweep_required = False
        if self.parameters['sweep_mode'] == 'continuous':
            sweep_interval = self.parameters['sweep_time']
            sweep_required = (current_time - self.state['last_sweep'] >= sweep_interval)
        elif self.parameters['sweep_mode'] == 'single':
            sweep_required = (self.state['last_sweep'] == 0.0)
        elif self.parameters['sweep_mode'] == 'peak_hold':
            sweep_required = True
        
        if not sweep_required:
            return {'electrical': OpticalSignal()}
        
        processed_signals = self._preprocess_signals(input_signal)
        
        spectrum = {}
        noise_spectrum = {}
        spectral_density = {}
        
        total_power = 0.0
        total_noise = 0.0
        
        for pulse in processed_signals:
            wavelength = pulse.wavelength
            power = pulse.power
            
            if (wavelength < self.parameters['wavelength_range'][0] or 
                wavelength > self.parameters['wavelength_range'][1]):
                continue
            
            if power > 0:
                power_dbm = 10 * math.log10(power * 1000)
                
                if power_dbm >= self.parameters['sensitivity']:
                    rbw = self.parameters['resolution_bandwidth']
                    wl_key = round(wavelength / rbw) * rbw
                    
                    wavelength_error = random.gauss(0, self.parameters['wavelength_accuracy'])
                    measured_wl = wl_key + wavelength_error
                    
                    video_factor = min(1.0, self.parameters['video_bandwidth'] / (1.0 / sweep_interval))
                    smoothed_power = power_dbm * video_factor
                    
                    if measured_wl in spectrum:
                        if self.parameters['sweep_mode'] == 'peak_hold':
                            spectrum[measured_wl] = max(spectrum[measured_wl], smoothed_power)
                        else:
                            spectrum[measured_wl] = (spectrum[measured_wl] + smoothed_power) / 2
                    else:
                        spectrum[measured_wl] = smoothed_power
                    
                    total_power += power
                    spectral_density[measured_wl] = power / rbw
                    
                    if power_dbm < self.parameters['peak_threshold']:
                        noise_spectrum[measured_wl] = smoothed_power
                        total_noise += power
        
        spectrum = self._add_noise_floor_and_correct(spectrum, noise_spectrum)
        peaks = self._find_peaks(spectrum)
        self.state['peak_wavelengths'] = [p[0] for p in peaks]
        self.state['peak_powers'] = [p[1] for p in peaks]
        
        metrics = self._calculate_spectral_metrics(spectrum, total_power, total_noise)
        
        self.state['spectrum'] = spectrum
        self.state['noise_spectrum'] = noise_spectrum
        self.state['spectral_power_density'] = spectral_density
        self.state['last_sweep'] = current_time
        self.state['spectral_flatness'] = metrics['flatness']
        self.state['optical_snr'] = metrics['osnr']
        
        self.state['trace_buffer'].append(spectrum)
        
        if self.state['trace_buffer']:
            averaged_spectrum = self._average_traces()
            self.state['spectrum'] = averaged_spectrum
        
        if self.parameters['marker_enabled'] and peaks:
            self._update_markers(peaks)
        
        electrical_signal = self._create_electrical_output(current_time, metrics)
        self._record_metrics(metrics, peaks)
        
        return {'electrical': electrical_signal}
    
    def _average_traces(self) -> Dict:
        """Усреднение трасс"""
        if not self.state['trace_buffer']:
            return {}
        
        all_wavelengths = set()
        for trace in self.state['trace_buffer']:
            all_wavelengths.update(trace.keys())
        
        averaged_spectrum = {}
        for wl in sorted(all_wavelengths):
            powers = []
            for trace in self.state['trace_buffer']:
                if wl in trace:
                    powers.append(trace[wl])
                else:
                    powers.append(self.parameters['noise_floor'])
            
            averaged_spectrum[wl] = sum(powers) / len(powers)
        
        return averaged_spectrum
    
    def _update_markers(self, peaks: List[Tuple[float, float]]):
        """Обновление маркеров на спектре"""
        self.state['markers'].clear()
        
        for i, (wl, power) in enumerate(peaks[:4]):
            marker_id = f"MARKER_{i+1}"
            self.state['markers'][marker_id] = (wl, power)
            
            if i == 0:
                self.performance_metrics['peak_wavelength'].append(wl)
                self.performance_metrics['peak_power'].append(power)
    
    def _create_electrical_output(self, current_time: float, 
                             metrics: Dict) -> OpticalSignal:
        """Создание электрического выходного сигнала"""
        signal = OpticalSignal()
        
        if metrics['total_power'] > 0:
            pulse = OpticalPulse(
                timestamp=current_time,
                duration=1e-9,
                power=1.0,
                wavelength=metrics['center_wavelength'],
                phase=0.0,
                polarization=np.array([1.0, 0.0], dtype=complex),
                spectral_width=metrics['spectral_width'],
                photon_number=self._calculate_photon_number(power=metrics['total_power'], 
                                                        duration=1e-9,
                                                        wavelength=metrics['center_wavelength']),
                pulse_shape=lambda x: 1.0,
                id=f"spectrum_{self.id}_{int(current_time*1e9)}"
            )
            signal.add_pulse(pulse)
        
        return signal
    
    def _record_metrics(self, metrics: Dict, peaks: List[Tuple[float, float]]):
        """Запись метрик производительности"""
        self.performance_metrics['center_wavelength'].append(metrics['center_wavelength'])
        self.performance_metrics['spectral_width'].append(metrics['spectral_width'])
        self.performance_metrics['total_power'].append(metrics['total_power'])
        self.performance_metrics['spectral_flatness'].append(metrics['flatness'])
        self.performance_metrics['osnr'].append(metrics['osnr'])
        self.performance_metrics['peak_to_average'].append(metrics['peak_to_average'])
        
        for i, (wl, power) in enumerate(peaks[:3]):
            self.performance_metrics[f'peak_{i+1}_wavelength'].append(wl)
            self.performance_metrics[f'peak_{i+1}_power'].append(power)
        
        spectral_efficiency = math.log2(1 + 10**(metrics['osnr'] / 10)) if metrics['osnr'] > 0 else 0
        self.performance_metrics['spectral_efficiency'].append(spectral_efficiency)
