"""Сводный анализ, прогнозы и рекомендации."""

from datetime import datetime
from typing import Dict

import numpy as np

from emqos.analysis.metrics import DataAnalyzer
from emqos.analysis.monitor import StateMonitor
from emqos.simulation.engine import SimulationEngine


class AdvancedAnalysisEngine:
    """Продвинутый движок анализа с машинным обучением"""
    
    def __init__(self, simulation_engine: SimulationEngine):
        self.simulation_engine = simulation_engine
        self.data_analyzer = DataAnalyzer(simulation_engine)
        self.state_monitor = StateMonitor(simulation_engine)
        self.prediction_models = {}
        self.anomaly_detectors = {}
        self.optimization_suggestions = {}
        
    def perform_comprehensive_analysis(self) -> Dict:
        """Выполнение комплексного анализа системы"""
        analysis_results = {}
        
        # 1. Анализ производительности системы
        analysis_results['performance'] = self.data_analyzer.analyze_system_performance()
        
        # 2. Мониторинг состояния
        analysis_results['state'] = self.state_monitor.monitor_system_state()
        
        # 3. Анализ корреляций
        analysis_results['correlations'] = self.data_analyzer.analyze_correlation_matrix()
        
        # 4. Спектральный анализ
        analysis_results['spectral'] = self.data_analyzer.analyze_spectral_content()
        
        # 5. Анализ временных рядов
        analysis_results['time_series'] = self.data_analyzer.analyze_time_series()
        
        # 6. Бенчмаркинг
        analysis_results['benchmark'] = self.data_analyzer.benchmark_performance()
        
        # 7. Отчет о здоровье
        analysis_results['health'] = self.state_monitor.get_system_health_report()
        
        # 8. Детекция аномалий
        analysis_results['anomalies'] = self.detect_anomalies(analysis_results)
        
        # 9. Оптимизация
        analysis_results['optimization'] = self.suggest_optimizations(analysis_results)
        
        # 10. Прогнозирование
        analysis_results['predictions'] = self.predict_system_behavior(analysis_results)
        
        return analysis_results
    
    def detect_anomalies(self, analysis_data: Dict) -> Dict:
        """Детекция аномалий в работе системы"""
        anomalies = {
            'component_anomalies': [],
            'system_anomalies': [],
            'temporal_anomalies': [],
            'correlation_anomalies': []
        }
        
        # Анализ компонентов на аномалии
        for comp_id, comp_data in analysis_data.get('state', {}).get('components', {}).items():
            # Проверка на внезапные изменения
            if 'performance' in comp_data:
                for metric, values in comp_data['performance'].items():
                    if 'current' in values and 'average' in values:
                        deviation = abs(values['current'] - values['average'])
                        if deviation > 3 * values.get('stability', 0):  # 3 сигмы
                            anomalies['component_anomalies'].append({
                                'component': comp_id,
                                'metric': metric,
                                'deviation': deviation,
                                'current_value': values['current'],
                                'expected_value': values['average']
                            })
        
        # Анализ корреляций на аномалии
        corr_matrix = analysis_data.get('correlations', {}).get('matrix', [])
        observations = [abs(corr) for i, row in enumerate(corr_matrix)
                        for j, corr in enumerate(row) if i != j and corr is not None]
        if observations:
            avg_correlation = np.mean(observations)
            for i, row in enumerate(corr_matrix):
                for j, corr in enumerate(row):
                    if i != j and corr is not None and abs(corr) < 0.1 and avg_correlation > 0.3:
                        anomalies['correlation_anomalies'].append({
                            'component_i': analysis_data['correlations']['component_ids'][i],
                            'component_j': analysis_data['correlations']['component_ids'][j],
                            'correlation': corr,
                            'expected': avg_correlation
                        })
        
        # Анализ временных аномалий
        time_series = analysis_data.get('time_series', {})
        for comp_id, series in time_series.items():
            for metric, analysis in series.items():
                if 'trend' in analysis and analysis['trend']['r_squared'] > 0.8:
                    anomalies['temporal_anomalies'].append({
                        'component': comp_id,
                        'metric': metric,
                        'trend_strength': analysis['trend']['r_squared'],
                        'trend_type': analysis['trend']['trend_type']
                    })
        
        # Системные аномалии
        health_score = analysis_data.get('health', {}).get('health_score', 100)
        if health_score < 70:
            anomalies['system_anomalies'].append({
                'type': 'system_health_low',
                'score': health_score,
                'threshold': 70
            })
        
        return anomalies
    
    def suggest_optimizations(self, analysis_data: Dict) -> Dict:
        """Генерация рекомендаций по оптимизации"""
        optimizations = {
            'power_optimizations': [],
            'performance_optimizations': [],
            'stability_improvements': [],
            'cost_reductions': []
        }
        
        # Анализ энергетического бюджета
        power_budget = analysis_data.get('performance', {}).get('power_budget', {})
        margin_db = power_budget.get('margin_db', 0)
        
        if margin_db < 10:
            optimizations['power_optimizations'].append({
                'type': 'increase_power_margin',
                'current_margin_db': margin_db,
                'target_margin_db': 10,
                'suggestion': 'Увеличьте мощность лазеров или уменьшите потери в волокне'
            })
        
        # Анализ производительности
        benchmark = analysis_data.get('benchmark', {})
        efficiency = benchmark.get('processing_efficiency', 0)
        
        if efficiency < 0.5:
            optimizations['performance_optimizations'].append({
                'type': 'improve_processing_efficiency',
                'current_efficiency': efficiency,
                'target_efficiency': 0.7,
                'suggestion': 'Оптимизируйте сложные компоненты или используйте более простую схему'
            })
        
        # Анализ стабильности
        for comp_id, comp_data in analysis_data.get('state', {}).get('components', {}).items():
            if 'stability' in comp_data:
                for param, value in comp_data['stability'].items():
                    if isinstance(value, (int, float)) and value > 0.1:
                        optimizations['stability_improvements'].append({
                            'component': comp_id,
                            'parameter': param,
                            'instability': value,
                            'suggestion': f'Увеличьте стабильность параметра {param} в компоненте {comp_id}'
                        })
        
        # Снижение стоимости
        fiber_length = analysis_data.get('performance', {}).get('fiber_length_total', 0)
        if fiber_length > 50:
            optimizations['cost_reductions'].append({
                'type': 'reduce_fiber_length',
                'current_length_km': fiber_length,
                'target_length_km': 50,
                'suggestion': 'Оптимизируйте схему для уменьшения общей длины волокна'
            })
        
        return optimizations
    
    def predict_system_behavior(self, analysis_data: Dict) -> Dict:
        """Прогнозирование поведения системы"""
        predictions = {
            'short_term': {},
            'long_term': {},
            'failure_probabilities': {}
        }
        
        # Краткосрочные прогнозы
        time_series = analysis_data.get('time_series', {})
        for comp_id, series in time_series.items():
            for metric, analysis in series.items():
                if 'trend' in analysis:
                    trend = analysis['trend']
                    predictions['short_term'][f"{comp_id}_{metric}"] = {
                        'predicted_value': trend['intercept'] + trend['slope'] * 10,
                        'confidence': trend['r_squared'],
                        'time_horizon_minutes': 10
                    }
        
        # Вероятности отказов
        health_score = analysis_data.get('health', {}).get('health_score', 100)
        critical_alerts = analysis_data.get('health', {}).get('critical_alerts', 0)
        
        failure_probability = max(0, 1 - health_score/100) * (1 + critical_alerts * 0.2)
        
        predictions['failure_probabilities'] = {
            'next_hour': min(0.95, failure_probability * 0.1),
            'next_day': min(0.99, failure_probability * 0.5),
            'next_week': min(1.0, failure_probability * 2),
            'mitigation_suggestions': [
                'Регулярно проверяйте критические компоненты',
                'Поддерживайте достаточный запас мощности',
                'Мониторьте температуру компонентов'
            ]
        }
        
        # Долгосрочные прогнозы
        system_metrics = analysis_data.get('state', {}).get('system_metrics', {})
        real_time_factor = system_metrics.get('real_time_factor', 1.0)
        
        predictions['long_term'] = {
            'simulation_speed_prediction': real_time_factor * 0.9,  # Консервативная оценка
            'memory_usage_growth': len(self.simulation_engine.components) * 0.1,
            'scalability_limit': 100 / max(1, real_time_factor)
        }
        
        return predictions
    
    def generate_analysis_report(self) -> str:
        """Генерация полного аналитического отчета"""
        analysis = self.perform_comprehensive_analysis()
        
        report = []
        report.append("=" * 80)
        report.append("КОМПЛЕКСНЫЙ АНАЛИТИЧЕСКИЙ ОТЧЕТ")
        report.append("=" * 80)
        report.append(f"Дата генерации: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}")
        report.append(f"Время симуляции: {analysis['performance'].get('system_latency', {}).get('total_latency_ms', 0):.2f} мс")
        report.append("")
        
        # 1. Состояние системы
        report.append("1. СОСТОЯНИЕ СИСТЕМЫ")
        report.append("-" * 80)
        health = analysis['health']
        report.append(f"Показатель здоровья: {health['health_score']:.1f}/100")
        report.append(f"Компонентов: {health['component_count']}")
        report.append(f"Активных: {health['active_components']}")
        report.append(f"Предупреждений: {health['alerts_count']} (критических: {health['critical_alerts']})")
        report.append("")
        
        # 2. Производительность
        report.append("2. ПРОИЗВОДИТЕЛЬНОСТЬ")
        report.append("-" * 80)
        perf = analysis['performance']
        report.append(f"Энергетический бюджет: {perf.get('power_budget', {}).get('margin_db', 0):.1f} дБ запаса")
        report.append(f"Общие потери: {perf.get('total_loss', {}).get('total_loss_db', 0):.1f} дБ")
        report.append(f"SNR системы: {perf.get('signal_integrity', {}).get('average_snr_db', 0):.1f} дБ")
        report.append("")
        
        # 3. Аномалии
        report.append("3. ОБНАРУЖЕННЫЕ АНОМАЛИИ")
        report.append("-" * 80)
        anomalies = analysis['anomalies']
        total_anomalies = sum(len(v) for v in anomalies.values())
        report.append(f"Всего аномалий: {total_anomalies}")
        
        for anomaly_type, anomaly_list in anomalies.items():
            if anomaly_list:
                report.append(f"  {anomaly_type}: {len(anomaly_list)}")
                for anomaly in anomaly_list[:3]:  # Показываем только первые 3
                    report.append(f"    • {anomaly.get('component', 'Unknown')}: {anomaly.get('message', 'Anomaly detected')}")
        report.append("")
        
        # 4. Рекомендации
        report.append("4. РЕКОМЕНДАЦИИ ПО ОПТИМИЗАЦИИ")
        report.append("-" * 80)
        optimizations = analysis['optimization']
        for opt_type, opt_list in optimizations.items():
            if opt_list:
                report.append(f"  {opt_type}:")
                for opt in opt_list[:3]:
                    report.append(f"    • {opt.get('suggestion', 'No suggestion')}")
        report.append("")
        
        # 5. Прогнозы
        report.append("5. ПРОГНОЗЫ И ПРЕДСКАЗАНИЯ")
        report.append("-" * 80)
        predictions = analysis['predictions']
        failure_probs = predictions.get('failure_probabilities', {})
        report.append(f"Вероятность отказа в течение часа: {failure_probs.get('next_hour', 0)*100:.1f}%")
        report.append(f"Вероятность отказа в течение дня: {failure_probs.get('next_day', 0)*100:.1f}%")
        report.append("")
        
        # 6. Ключевые метрики
        report.append("6. КЛЮЧЕВЫЕ МЕТРИКИ")
        report.append("-" * 80)
        benchmark = analysis['benchmark']
        report.append(f"Скорость обработки: {benchmark.get('components_per_second', 0):.1f} компон/с")
        report.append(f"Эффективность: {benchmark.get('processing_efficiency', 0)*100:.1f}%")
        report.append(f"Задержка системы: {perf.get('system_latency', {}).get('total_latency_ms', 0):.2f} мс")
        report.append("")
        
        # 7. Резюме
        report.append("7. РЕЗЮМЕ")
        report.append("-" * 80)
        if health['health_score'] >= 90:
            report.append("СИСТЕМА В ОТЛИЧНОМ СОСТОЯНИИ")
            report.append("Все компоненты работают нормально, система стабильна.")
        elif health['health_score'] >= 70:
            report.append("СИСТЕМА В ХОРОШЕМ СОСТОЯНИИ")
            report.append("Незначительные проблемы требуют внимания.")
        elif health['health_score'] >= 50:
            report.append("СИСТЕМА ТРЕБУЕТ ВНИМАНИЯ")
            report.append("Критические проблемы требуют немедленного решения.")
        else:
            report.append("СИСТЕМА В КРИТИЧЕСКОМ СОСТОЯНИИ")
            report.append("Требуется срочное вмешательство!")
        
        report.append("=" * 80)
        
        return "\n".join(report)
