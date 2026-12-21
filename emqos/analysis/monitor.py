"""Мониторинг состояния схемы и пороговых значений."""

import time
from collections import deque
from typing import Dict, List

import numpy as np

from emqos.components.base import OpticalComponent
from emqos.components.laser import LaserComponent
from emqos.simulation.engine import SimulationEngine


class StateMonitor:
    """Класс для мониторинга состояния системы в реальном времени"""
    
    def __init__(self, simulation_engine: SimulationEngine):
        self.simulation_engine = simulation_engine
        self.state_history = deque(maxlen=1000)
        self.alerts = deque(maxlen=100)
        self.thresholds = self._initialize_thresholds()
        self.monitoring_enabled = True
        
    def _initialize_thresholds(self) -> Dict:
        """Инициализация пороговых значений для мониторинга"""
        return {
            'power_thresholds': {
                'critical_low': -50,  # дБм
                'warning_low': -30,
                'normal': -20,
                'warning_high': 0,
                'critical_high': 10
            },
            'temperature_thresholds': {
                'critical_low': -40,  # °C
                'warning_low': -20,
                'normal': 25,
                'warning_high': 60,
                'critical_high': 85
            },
            'error_rate_thresholds': {
                'normal': 0.01,  # 1%
                'warning': 0.05,  # 5%
                'critical': 0.10   # 10%
            },
            'stability_thresholds': {
                'jitter_max_ps': 100,  # пс
                'drift_max_ppm': 100   # ppm
            }
        }
    
    def monitor_system_state(self) -> Dict:
        """Мониторинг текущего состояния системы"""
        if not self.monitoring_enabled:
            return {}
        
        current_state = {
            'timestamp': time.time(),
            'simulation_time': self.simulation_engine.simulation_time,
            'components': {},
            'connections': {},
            'system_metrics': {},
            'alerts': [],
            'health_score': 0
        }
        
        # Мониторинг компонентов
        for comp_id, comp in self.simulation_engine.components.items():
            comp_state = self._monitor_component_state(comp)
            current_state['components'][comp_id] = comp_state
            
            # Проверка пороговых значений
            alerts = self._check_thresholds(comp_id, comp_state)
            if alerts:
                current_state['alerts'].extend(alerts)
                self.alerts.extend(alerts)
        
        # Мониторинг соединений
        current_state['connections'] = self._monitor_connections()
        
        # Системные метрики
        current_state['system_metrics'] = self.simulation_engine.get_system_metrics()
        
        # Расчет показателя здоровья системы
        current_state['health_score'] = self._calculate_health_score(current_state)
        
        # Сохранение в историю
        self.state_history.append(current_state)
        
        return current_state
    
    def _monitor_component_state(self, component: OpticalComponent) -> Dict:
        """Мониторинг состояния отдельного компонента"""
        state = {
            'type': component.type,
            'enabled': component.parameters.get('enabled', True),
            'operational': True,
            'parameters': {},
            'performance': {},
            'stability': {},
            'temperature': component.parameters.get('temperature', 25.0),
            'power_status': 'unknown'
        }
        
        # Параметры компонента
        for param_name, param_value in component.parameters.items():
            if isinstance(param_value, (int, float, str, bool)):
                state['parameters'][param_name] = param_value
        
        # Производительность
        for metric_name, values in component.performance_metrics.items():
            if values:
                state['performance'][metric_name] = {
                    'current': values[-1],
                    'average': np.mean(values[-10:]) if len(values) >= 10 else np.mean(values),
                    'trend': 'increasing' if len(values) > 1 and values[-1] > values[-2] else 'decreasing',
                    'stability': np.std(values[-10:]) if len(values) >= 10 else np.std(values)
                }
        
        # Стабильность
        if component.state:
            for state_key, state_value in component.state.items():
                if isinstance(state_value, (int, float)):
                    state['stability'][state_key] = state_value
        
        # Определение статуса питания
        if 'power' in state['parameters']:
            power = state['parameters']['power']
            if isinstance(power, (int, float)):
                power_dbm = 10 * np.log10(power * 1000) if power > 0 else -float('inf')
                state['power_dbm'] = power_dbm
                
                if power_dbm > self.thresholds['power_thresholds']['warning_high']:
                    state['power_status'] = 'high'
                elif power_dbm < self.thresholds['power_thresholds']['warning_low']:
                    state['power_status'] = 'low'
                else:
                    state['power_status'] = 'normal'
        
        # Проверка операционного состояния
        if isinstance(component, LaserComponent):
            if 'output_power_history' in component.state:
                if not component.state['output_power_history']:
                    state['operational'] = False
        
        return state
    
    def _monitor_connections(self) -> Dict:
        """Мониторинг соединений между компонентами"""
        connections_state = {}
        
        for i, conn in enumerate(self.simulation_engine.connections):
            conn_id = f"conn_{i}"
            comp1_id, port1, comp2_id, port2 = conn
            
            comp1 = self.simulation_engine.components.get(comp1_id)
            comp2 = self.simulation_engine.components.get(comp2_id)
            
            if comp1 and comp2:
                connections_state[conn_id] = {
                    'source': comp1_id,
                    'source_port': port1,
                    'destination': comp2_id,
                    'destination_port': port2,
                    'source_enabled': comp1.parameters.get('enabled', True),
                    'destination_enabled': comp2.parameters.get('enabled', True),
                    'status': 'active' if comp1.parameters.get('enabled', True) and 
                                       comp2.parameters.get('enabled', True) else 'inactive'
                }
        
        return connections_state
    
    def _check_thresholds(self, component_id: str, component_state: Dict) -> List[Dict]:
        """Проверка пороговых значений для компонента"""
        alerts = []
        
        # Проверка температуры
        temp = component_state.get('temperature', 25.0)
        temp_thresholds = self.thresholds['temperature_thresholds']
        
        if temp >= temp_thresholds['critical_high']:
            alerts.append({
                'component': component_id,
                'severity': 'critical',
                'parameter': 'temperature',
                'value': temp,
                'threshold': temp_thresholds['critical_high'],
                'message': f'Критически высокая температура: {temp}°C'
            })
        elif temp >= temp_thresholds['warning_high']:
            alerts.append({
                'component': component_id,
                'severity': 'warning',
                'parameter': 'temperature',
                'value': temp,
                'threshold': temp_thresholds['warning_high'],
                'message': f'Высокая температура: {temp}°C'
            })
        elif temp <= temp_thresholds['critical_low']:
            alerts.append({
                'component': component_id,
                'severity': 'critical',
                'parameter': 'temperature',
                'value': temp,
                'threshold': temp_thresholds['critical_low'],
                'message': f'Критически низкая температура: {temp}°C'
            })
        elif temp <= temp_thresholds['warning_low']:
            alerts.append({
                'component': component_id,
                'severity': 'warning',
                'parameter': 'temperature',
                'value': temp,
                'threshold': temp_thresholds['warning_low'],
                'message': f'Низкая температура: {temp}°C'
            })
        
        # Проверка мощности для лазеров
        if component_state['type'] == 'Лазер':
            power_dbm = component_state.get('power_dbm')
            if power_dbm:
                power_thresholds = self.thresholds['power_thresholds']
                
                if power_dbm >= power_thresholds['critical_high']:
                    alerts.append({
                        'component': component_id,
                        'severity': 'critical',
                        'parameter': 'power',
                        'value': power_dbm,
                        'threshold': power_thresholds['critical_high'],
                        'message': f'Критически высокая мощность: {power_dbm:.1f} дБм'
                    })
                elif power_dbm >= power_thresholds['warning_high']:
                    alerts.append({
                        'component': component_id,
                        'severity': 'warning',
                        'parameter': 'power',
                        'value': power_dbm,
                        'threshold': power_thresholds['warning_high'],
                        'message': f'Высокая мощность: {power_dbm:.1f} дБм'
                    })
                elif power_dbm <= power_thresholds['critical_low']:
                    alerts.append({
                        'component': component_id,
                        'severity': 'critical',
                        'parameter': 'power',
                        'value': power_dbm,
                        'threshold': power_thresholds['critical_low'],
                        'message': f'Критически низкая мощность: {power_dbm:.1f} дБм'
                    })
                elif power_dbm <= power_thresholds['warning_low']:
                    alerts.append({
                        'component': component_id,
                        'severity': 'warning',
                        'parameter': 'power',
                        'value': power_dbm,
                        'threshold': power_thresholds['warning_low'],
                        'message': f'Низкая мощность: {power_dbm:.1f} дБм'
                    })
        
        return alerts
    
    def _calculate_health_score(self, system_state: Dict) -> float:
        """Расчет показателя здоровья системы"""
        score = 100.0
        penalty = 0.0
        
        # Штрафы за предупреждения
        alerts = system_state.get('alerts', [])
        for alert in alerts:
            if alert['severity'] == 'critical':
                penalty += 10.0
            elif alert['severity'] == 'warning':
                penalty += 5.0
        
        # Штрафы за отключенные компоненты
        for comp_id, comp_state in system_state.get('components', {}).items():
            if not comp_state.get('enabled', True):
                penalty += 2.0
            if not comp_state.get('operational', True):
                penalty += 5.0
        
        # Штрафы за неактивные соединения
        for conn_id, conn_state in system_state.get('connections', {}).items():
            if conn_state.get('status') == 'inactive':
                penalty += 1.0
        
        # Максимальный штраф 50 баллов
        penalty = min(penalty, 50.0)
        
        return max(0.0, score - penalty)
    
    def get_system_health_report(self) -> Dict:
        """Получение отчета о здоровье системы"""
        current_state = self.state_history[-1] if self.state_history else {}
        
        return {
            'timestamp': time.time(),
            'health_score': current_state.get('health_score', 0),
            'component_count': len(current_state.get('components', {})),
            'active_components': sum(1 for c in current_state.get('components', {}).values() 
                                   if c.get('enabled', True)),
            'alerts_count': len(current_state.get('alerts', [])),
            'critical_alerts': sum(1 for a in current_state.get('alerts', []) 
                                 if a.get('severity') == 'critical'),
            'warning_alerts': sum(1 for a in current_state.get('alerts', []) 
                                if a.get('severity') == 'warning'),
            'connection_health': len([c for c in current_state.get('connections', {}).values() 
                                    if c.get('status') == 'active']) / 
                                max(1, len(current_state.get('connections', {}))) * 100,
            'recommendations': self._generate_recommendations(current_state)
        }
    
    def _generate_recommendations(self, system_state: Dict) -> List[str]:
        """Генерация рекомендаций по улучшению системы"""
        recommendations = []
        
        # Проверка критических предупреждений
        for alert in system_state.get('alerts', []):
            if alert['severity'] == 'critical':
                recommendations.append(f"Немедленно устраните критическую проблему: {alert['message']}")
        
        # Проверка отключенных компонентов
        disabled_components = [cid for cid, state in system_state.get('components', {}).items() 
                             if not state.get('enabled', True)]
        if disabled_components:
            recommendations.append(f"Включите отключенные компоненты: {', '.join(disabled_components[:3])}")
        
        # Проверка низкой мощности
        for comp_id, comp_state in system_state.get('components', {}).items():
            if comp_state.get('power_status') == 'low':
                recommendations.append(f"Проверьте питание компонента {comp_id}")
        
        # Рекомендации по оптимизации
        if len(system_state.get('components', {})) > 20:
            recommendations.append("Рассмотрите возможность упрощения схемы для повышения производительности")
        
        return recommendations[:5]  # Ограничиваем 5 рекомендациями
