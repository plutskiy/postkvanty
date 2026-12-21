"""Анализ метрик симуляции."""

import time
from typing import Dict

import numpy as np

from emqos.components.active import OpticalAmplifierComponent, PhaseModulatorComponent
from emqos.components.detector import SPDComponent
from emqos.components.fiber import FiberComponent
from emqos.components.instruments import PowerMeterComponent, SpectrumAnalyzerComponent
from emqos.components.laser import LaserComponent
from emqos.components.passive import AttenuatorComponent, BeamSplitterComponent
from emqos.physics.constants import C_LIGHT
from emqos.simulation.engine import SimulationEngine


class DataAnalyzer:
    """Класс для расширенного анализа данных симуляции"""
    
    def __init__(self, simulation_engine: SimulationEngine):
        self.simulation_engine = simulation_engine
        self.analysis_results = {}
        self.statistical_data = {}
        self.correlation_matrices = {}
        self.spectral_analyses = {}
        self.time_series_analyses = {}
        self.performance_benchmarks = {}
        
    def analyze_system_performance(self):
        """Комплексный анализ производительности системы"""
        components = self.simulation_engine.components
        connections = self.simulation_engine.connections
        
        analysis = {
            'component_count': len(components),
            'connection_count': len(connections),
            'active_components': sum(1 for c in components.values() 
                                   if c.parameters.get('enabled', True)),
            'laser_count': sum(1 for c in components.values() 
                             if isinstance(c, LaserComponent)),
            'fiber_length_total': sum(c.parameters.get('length', 0) 
                                    for c in components.values() 
                                    if isinstance(c, FiberComponent)),
            'detector_count': sum(1 for c in components.values() 
                                if isinstance(c, SPDComponent)),
            'system_latency': self._calculate_system_latency(),
            'total_loss': self._calculate_total_loss(),
            'signal_integrity': self._assess_signal_integrity(),
            'noise_characteristics': self._analyze_noise(),
            'power_budget': self._calculate_power_budget(),
            'timing_characteristics': self._analyze_timing()
        }
        
        self.analysis_results['system_performance'] = analysis
        return analysis
    
    def _calculate_system_latency(self) -> Dict:
        """Расчет задержки в системе"""
        latencies = []
        
        for comp in self.simulation_engine.components.values():
            if isinstance(comp, FiberComponent):
                length = comp.parameters.get('length', 0)
                n = comp.parameters.get('refractive_index', 1.47)
                delay = (length * 1000 * n) / C_LIGHT
                latencies.append(delay)
        
        return {
            'total_latency_ms': sum(latencies) * 1000,
            'average_latency_ms': np.mean(latencies) * 1000 if latencies else 0,
            'max_latency_ms': max(latencies) * 1000 if latencies else 0,
            'latency_distribution': latencies
        }
    
    def _calculate_total_loss(self) -> Dict:
        """Расчет суммарных потерь в системе"""
        total_loss_db = 0
        component_losses = []
        
        for comp in self.simulation_engine.components.values():
            if isinstance(comp, FiberComponent):
                length = comp.parameters.get('length', 0)
                attenuation = comp.parameters.get('attenuation', 0.2)
                loss = length * attenuation
                total_loss_db += loss
                component_losses.append({'component': comp.id, 'loss_db': loss})
            
            elif isinstance(comp, AttenuatorComponent):
                loss = comp.parameters.get('attenuation', 0)
                total_loss_db += loss
                component_losses.append({'component': comp.id, 'loss_db': loss})
            
            elif isinstance(comp, BeamSplitterComponent):
                insertion_loss = comp.parameters.get('insertion_loss', 0.2)
                excess_loss = comp.parameters.get('excess_loss', 0.1)
                loss = insertion_loss + excess_loss
                total_loss_db += loss
                component_losses.append({'component': comp.id, 'loss_db': loss})
        
        return {
            'total_loss_db': total_loss_db,
            'component_losses': component_losses,
            'power_budget_margin': 30 - total_loss_db  # Предполагаемый запас 30 дБ
        }
    
    def _assess_signal_integrity(self) -> Dict:
        """Оценка целостности сигнала"""
        integrity_metrics = {
            'signal_to_noise_ratio': [],
            'bit_error_rate': [],
            'eye_diagram_metrics': [],
            'timing_jitter': []
        }
        
        for comp in self.simulation_engine.components.values():
            if isinstance(comp, SPDComponent):
                if 'count_rate' in comp.performance_metrics:
                    count_rate = comp.performance_metrics['count_rate']
                    if count_rate:
                        dark_rate = comp.parameters.get('dark_count_rate', 1000)
                        if count_rate[-1] > 0:
                            snr = 10 * np.log10(count_rate[-1] / dark_rate)
                            integrity_metrics['signal_to_noise_ratio'].append(snr)
            
            elif isinstance(comp, PowerMeterComponent):
                if 'power_std' in comp.performance_metrics:
                    std_dev = comp.performance_metrics['power_std'][-1] if comp.performance_metrics['power_std'] else 0
                    if std_dev > 0:
                        jitter = std_dev / np.mean(comp.performance_metrics['power_w']) if comp.performance_metrics['power_w'] else 0
                        integrity_metrics['timing_jitter'].append(jitter)
        
        return {
            'average_snr_db': np.mean(integrity_metrics['signal_to_noise_ratio']) if integrity_metrics['signal_to_noise_ratio'] else 0,
            'min_snr_db': min(integrity_metrics['signal_to_noise_ratio']) if integrity_metrics['signal_to_noise_ratio'] else 0,
            'average_jitter': np.mean(integrity_metrics['timing_jitter']) if integrity_metrics['timing_jitter'] else 0,
            'metrics': integrity_metrics
        }
    
    def _analyze_noise(self) -> Dict:
        """Анализ шумовых характеристик"""
        noise_sources = {
            'laser_phase_noise': [],
            'detector_dark_counts': [],
            'fiber_nonlinearity': [],
            'amplifier_ase': [],
            'thermal_noise': []
        }
        
        for comp in self.simulation_engine.components.values():
            if isinstance(comp, LaserComponent):
                phase_noise = comp.parameters.get('phase_noise', 0.01)
                linewidth = comp.parameters.get('linewidth', 1e6)
                noise_sources['laser_phase_noise'].append(phase_noise * linewidth)
            
            elif isinstance(comp, SPDComponent):
                dark_rate = comp.parameters.get('dark_count_rate', 1000)
                noise_sources['detector_dark_counts'].append(dark_rate)
            
            elif isinstance(comp, FiberComponent):
                nonlinear_coeff = comp.parameters.get('nonlinear_coeff', 1.3)
                length = comp.parameters.get('length', 10.0)
                noise_sources['fiber_nonlinearity'].append(nonlinear_coeff * length)
            
            elif isinstance(comp, OpticalAmplifierComponent):
                noise_figure = comp.parameters.get('noise_figure', 4.5)
                noise_sources['amplifier_ase'].append(noise_figure)
        
        return {
            'total_noise_power': sum(sum(vals) for vals in noise_sources.values() if vals),
            'dominant_noise_source': max(noise_sources.items(), key=lambda x: sum(x[1]) if x[1] else 0)[0],
            'noise_breakdown': {k: sum(v) for k, v in noise_sources.items() if v},
            'noise_figure_db': 10 * np.log10(sum(sum(v) for v in noise_sources.values() if v) + 1)
        }
    
    def _calculate_power_budget(self) -> Dict:
        """Расчет энергетического бюджета системы"""
        # Найти все источники и потребители
        sources = []
        consumers = []
        
        for comp in self.simulation_engine.components.values():
            if isinstance(comp, LaserComponent):
                power = comp.parameters.get('power', 1e-3)
                sources.append(power)
            
            elif isinstance(comp, SPDComponent):
                sensitivity = comp.parameters.get('saturation_power', 1e-6)
                consumers.append(sensitivity)
            
            elif isinstance(comp, PowerMeterComponent):
                min_power = 10 ** (comp.parameters['power_range'][0] / 10) / 1000
                consumers.append(min_power)
        
        total_source_power = sum(sources) if sources else 0
        min_required_power = max(consumers) if consumers else 0
        power_budget = total_source_power - min_required_power
        
        return {
            'total_source_power_dbm': 10 * np.log10(total_source_power * 1000) if total_source_power > 0 else -float('inf'),
            'min_required_power_dbm': 10 * np.log10(min_required_power * 1000) if min_required_power > 0 else -float('inf'),
            'power_budget_db': 10 * np.log10(power_budget * 1000) if power_budget > 0 else -float('inf'),
            'margin_db': 10 * np.log10((total_source_power - min_required_power) / min_required_power) if min_required_power > 0 else 0,
            'components': len(sources) + len(consumers)
        }
    
    def _analyze_timing(self) -> Dict:
        """Анализ временных характеристик"""
        timing_data = {
            'propagation_delays': [],
            'response_times': [],
            'jitter_values': [],
            'dead_times': []
        }
        
        for comp in self.simulation_engine.components.values():
            if isinstance(comp, FiberComponent):
                length = comp.parameters.get('length', 0)
                n = comp.parameters.get('refractive_index', 1.47)
                delay = (length * 1000 * n) / C_LIGHT
                timing_data['propagation_delays'].append(delay)
            
            elif isinstance(comp, SPDComponent):
                dead_time = comp.parameters.get('dead_time', 100e-9)
                jitter = comp.parameters.get('jitter', 50e-12)
                timing_data['dead_times'].append(dead_time)
                timing_data['jitter_values'].append(jitter)
            
            elif isinstance(comp, PhaseModulatorComponent):
                response_time = comp.parameters.get('response_time', 1e-9)
                timing_data['response_times'].append(response_time)
        
        return {
            'total_propagation_delay_ns': sum(timing_data['propagation_delays']) * 1e9,
            'max_dead_time_ns': max(timing_data['dead_times']) * 1e9 if timing_data['dead_times'] else 0,
            'average_jitter_ps': np.mean(timing_data['jitter_values']) * 1e12 if timing_data['jitter_values'] else 0,
            'system_response_time_ns': sum(timing_data['response_times']) * 1e9,
            'timing_margin_ns': 100 - (sum(timing_data['propagation_delays']) + sum(timing_data['response_times'])) * 1e9
        }
    
    def analyze_correlation_matrix(self, metric_name: str = 'output_power'):
        """Анализ корреляционной матрицы между компонентами"""
        component_data = self.simulation_engine.get_metric_samples(metric_name)
        if len(component_data) < 2:
            return {}
        ids = list(component_data.keys())
        matrix = [[None for _ in ids] for _ in ids]
        for i in range(len(ids)):
            for j in range(i, len(ids)):
                common = sorted(set(component_data[ids[i]]) & set(component_data[ids[j]]))
                pairs = [(component_data[ids[i]][t], component_data[ids[j]][t]) for t in common]
                pairs = [(a, b) for a, b in pairs if np.isfinite(a) and np.isfinite(b)]
                if len(pairs) < 3:
                    continue
                left, right = np.asarray(pairs, dtype=float).T
                if np.ptp(left) == 0 or np.ptp(right) == 0:
                    continue
                corr = 1.0 if i == j else float(np.corrcoef(left, right)[0, 1])
                matrix[i][j] = matrix[j][i] = corr
        
        self.correlation_matrices['component_correlation'] = {
            'matrix': matrix,
            'component_ids': ids,
            'metric': metric_name,
            'timestamp': time.time()
        }
        
        return self.correlation_matrices['component_correlation']
    
    def analyze_spectral_content(self):
        """Анализ спектрального содержания сигналов"""
        spectral_data = {}
        
        for comp in self.simulation_engine.components.values():
            if isinstance(comp, SpectrumAnalyzerComponent) and comp.state['spectrum']:
                spectrum = comp.state['spectrum']
                
                if spectrum:
                    wavelengths = list(spectrum.keys())
                    powers = list(spectrum.values())
                    
                    # Основные спектральные характеристики
                    spectral_data[comp.id] = {
                        'center_wavelength_nm': np.mean(wavelengths) * 1e9 if wavelengths else 0,
                        'spectral_width_nm': (max(wavelengths) - min(wavelengths)) * 1e9 if len(wavelengths) > 1 else 0,
                        'peak_power_dbm': max(powers) if powers else 0,
                        'osnr_db': comp.state.get('optical_snr', 0),
                        'flatness': comp.state.get('spectral_flatness', 0),
                        'spectrum_points': len(spectrum)
                    }
            
            elif isinstance(comp, LaserComponent):
                wavelength = comp.parameters.get('wavelength', 1550e-9)
                linewidth = comp.parameters.get('linewidth', 1e6)
                
                spectral_data[comp.id] = {
                    'center_wavelength_nm': wavelength * 1e9,
                    'spectral_width_hz': linewidth,
                    'linewidth_nm': (linewidth * wavelength**2 / C_LIGHT) * 1e9,
                    'type': 'laser_source'
                }
        
        self.spectral_analyses = spectral_data
        return spectral_data
    
    def analyze_time_series(self, component_id: str = None):
        """Анализ временных рядов данных"""
        time_series = {}
        
        if component_id:
            components = {component_id: self.simulation_engine.components.get(component_id)}
        else:
            components = self.simulation_engine.components
        
        for comp_id, comp in components.items():
            if comp:
                series_data = {}
                
                for metric_name, values in comp.performance_metrics.items():
                    if len(values) > 1:
                        # Анализ временного ряда
                        series = np.array(values)
                        
                        analysis = {
                            'mean': np.mean(series),
                            'std': np.std(series),
                            'variance': np.var(series),
                            'min': np.min(series),
                            'max': np.max(series),
                            'trend': self._calculate_trend(series),
                            'autocorrelation': self._calculate_autocorrelation(series),
                            'stationarity': self._test_stationarity(series)
                        }
                        
                        series_data[metric_name] = analysis
                
                if series_data:
                    time_series[comp_id] = series_data
        
        self.time_series_analyses = time_series
        return time_series
    
    def _calculate_trend(self, series: np.ndarray) -> Dict:
        """Расчет тренда временного ряда"""
        if len(series) < 2:
            return {'slope': 0, 'intercept': 0, 'r_squared': 0}
        
        x = np.arange(len(series))
        slope, intercept = np.polyfit(x, series, 1)
        y_pred = slope * x + intercept
        ss_res = np.sum((series - y_pred) ** 2)
        ss_tot = np.sum((series - np.mean(series)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
        
        return {
            'slope': slope,
            'intercept': intercept,
            'r_squared': r_squared,
            'trend_type': 'positive' if slope > 0 else 'negative' if slope < 0 else 'flat'
        }
    
    def _calculate_autocorrelation(self, series: np.ndarray, lag: int = 1) -> float:
        """Расчет автокорреляции"""
        if len(series) <= lag:
            return 0
        
        mean = np.mean(series)
        numerator = np.sum((series[lag:] - mean) * (series[:-lag] - mean))
        denominator = np.sum((series - mean) ** 2)
        
        return numerator / denominator if denominator != 0 else 0
    
    def _test_stationarity(self, series: np.ndarray) -> Dict:
        """Проверка стационарности временного ряда"""
        if len(series) < 4:
            return {'is_stationary': False, 'adf_statistic': 0, 'p_value': 1.0}
        
        # Простой тест на основе разности средних
        split_point = len(series) // 2
        first_half = series[:split_point]
        second_half = series[split_point:]
        
        mean_diff = abs(np.mean(first_half) - np.mean(second_half))
        var_diff = abs(np.var(first_half) - np.var(second_half))
        
        return {
            'is_stationary': mean_diff < np.std(series) and var_diff < np.var(series),
            'mean_difference': mean_diff,
            'variance_difference': var_diff,
            'split_ratio': split_point / len(series)
        }
    
    def benchmark_performance(self):
        """Бенчмаркинг производительности системы"""
        benchmark_start = time.time()
        
        # Базовые метрики производительности
        metrics = {
            'component_processing_times': [],
            'memory_usage': [],
            'simulation_speed': []
        }
        
        # Измерение времени обработки компонентов
        for comp in self.simulation_engine.components.values():
            if comp.performance_metrics:
                # Оценка сложности обработки по количеству метрик
                complexity = len(comp.performance_metrics)
                metrics['component_processing_times'].append(complexity)
        
        # Расчет производительности
        total_components = len(self.simulation_engine.components)
        total_connections = len(self.simulation_engine.connections)
        simulation_time = self.simulation_engine.simulation_time
        
        benchmark = {
            'total_components': total_components,
            'total_connections': total_connections,
            'simulation_duration_s': simulation_time,
            'components_per_second': total_components / simulation_time if simulation_time > 0 else 0,
            'connections_per_second': total_connections / simulation_time if simulation_time > 0 else 0,
            'average_complexity': np.mean(metrics['component_processing_times']) if metrics['component_processing_times'] else 0,
            'processing_efficiency': total_components / sum(metrics['component_processing_times']) if sum(metrics['component_processing_times']) > 0 else 0,
            'benchmark_time_s': time.time() - benchmark_start
        }
        
        self.performance_benchmarks = benchmark
        return benchmark
