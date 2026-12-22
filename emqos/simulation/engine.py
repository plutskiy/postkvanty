"""Выполнение симуляции и распространение сигналов по схеме."""

import logging
import math
import threading
import time
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Dict, List, Tuple

from emqos.components.base import OpticalComponent
from emqos.components.laser import LaserComponent
from emqos.components.detector import SPDComponent
from emqos.physics.signals import OpticalSignal
from emqos.simulation.delivery import DeliveryQueue
from emqos.simulation.metrics_history import HISTORY_LIMIT

logger = logging.getLogger(__name__)

STEP_NOTIFY_INTERVAL = 0.025  # с реального времени между событиями simulation_step
YIELD_INTERVAL = 0.01  # как часто рабочий поток уступает GIL интерфейсу
YIELD_SLEEP = 0.002  # длительность уступки


class SimulationEngine:
    """Движок симуляции с физически точной моделью"""
    
    def __init__(self):
        self.components: Dict[str, OpticalComponent] = {}
        self.connections: List[Tuple[str, str, str, str]] = []
        self.simulation_time = 0.0
        self.time_step = 1e-9
        self.simulation_speed = 1.0
        self.lab_step = None
        self.is_running = False
        self.paused = False
        self.max_simulation_time = 10.0
        
        self.event_queue = DeliveryQueue()
        self.measurements = defaultdict(list)
        self.metric_sample_interval = 1e-6
        self._next_metric_sample = 0.0
        self._metric_history = defaultdict(lambda: deque(maxlen=HISTORY_LIMIT))
        
        self.simulation_thread = None
        self._condition = threading.Condition(threading.RLock())
        self.run_id = 0
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        self.event_listeners = []
        
        self.system_metrics = {
            'total_components': 0,
            'active_components': 0,
            'total_connections': 0,
            'simulation_steps': 0,
            'real_time_factor': 0.0
        }
    
    def add_component(self, component: OpticalComponent):
        """Добавление компонента в схему"""
        if component.id in self.components:
            raise ValueError(f"Component ID already exists: {component.id}")
        self.components[component.id] = component
        logger.debug("Добавлен компонент %s (%s)", component.id, type(component).__name__)
        self.system_metrics['total_components'] = len(self.components)
        component.add_observer(self._on_component_event)
    
    def next_component_id(self, prefix: str) -> str:
        """Return the first unused positive numeric ID for a component prefix."""
        index = 1
        while f"{prefix}_{index}" in self.components:
            index += 1
        return f"{prefix}_{index}"

    def replace_scheme_from(self, project: 'SimulationEngine'):
        """Установить полностью разобранную схему, сохранив подписчиков движка."""
        self.reset_simulation()
        self.lab_step = None
        logger.info("Установка схемы: %d компонентов, %d соединений",
                    len(project.components), len(project.connections))
        for component in self.components.values():
            component.remove_observer(self._on_component_event)
        self.components = project.components.copy()
        self.connections = project.connections.copy()
        for component in self.components.values():
            component.remove_observer(project._on_component_event)
            component.add_observer(self._on_component_event)
        self.system_metrics['total_components'] = len(self.components)
        self.system_metrics['total_connections'] = len(self.connections)

    def remove_component(self, component_id: str):
        """Удаление компонента из схемы"""
        if component_id in self.components:
            self.connections = [conn for conn in self.connections 
                              if conn[0] != component_id and conn[2] != component_id]
            component = self.components.pop(component_id)
            logger.debug("Удалён компонент %s", component_id)
            component.remove_observer(self._on_component_event)
            for key in tuple(self._metric_history):
                if key[0] == component_id:
                    del self._metric_history[key]
            self.system_metrics['total_components'] = len(self.components)
            self.system_metrics['total_connections'] = len(self.connections)
    
    def connect_components(self, comp1_id: str, port1: str, 
                          comp2_id: str, port2: str) -> bool:
        """Соединение компонентов"""
        if (comp1_id in self.components and comp2_id in self.components):
            comp1 = self.components[comp1_id]
            comp2 = self.components[comp2_id]
            
            if (port1 in comp1.ports and port2 in comp2.ports and
                comp1.ports[port1]['type'] == 'output' and
                comp2.ports[port2]['type'] == 'input'):
                
                connections_from_port1 = [c for c in self.connections 
                                         if c[0] == comp1_id and c[1] == port1]
                connections_to_port2 = [c for c in self.connections 
                                       if c[2] == comp2_id and c[3] == port2]
                
                if not connections_from_port1 and not connections_to_port2:
                    self.connections.append((comp1_id, port1, comp2_id, port2))
                    logger.debug("Соединение %s.%s -> %s.%s", comp1_id, port1, comp2_id, port2)
                    self.system_metrics['total_connections'] = len(self.connections)
                    self._notify_listeners('connection_added', 
                                          (comp1_id, port1, comp2_id, port2))
                    return True
        
        logger.debug("Соединение отклонено: %s.%s -> %s.%s", comp1_id, port1, comp2_id, port2)
        return False
    
    def disconnect_components(self, comp1_id: str, port1: str, 
                             comp2_id: str, port2: str):
        """Разъединение компонентов"""
        connection = (comp1_id, port1, comp2_id, port2)
        if connection in self.connections:
            self.connections.remove(connection)
            self.system_metrics['total_connections'] = len(self.connections)
            self._notify_listeners('connection_removed', connection)
    
    def run_simulation(self, duration: float = 1.0) -> bool:
        """Запустить один прогон на указанное модельное время."""
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError("Длительность симуляции должна быть положительной")
        if not math.isfinite(self.time_step) or self.time_step <= 0:
            raise ValueError("Шаг симуляции должен быть положительным")
        with self._condition:
            if self.simulation_thread and self.simulation_thread.is_alive():
                logger.warning("Запуск отклонён: предыдущий прогон ещё активен")
                return False
            self.run_id += 1
            self.is_running = True
            self.paused = False
            self.simulation_thread = threading.Thread(
                target=self._run_simulation, args=(self.run_id, duration), daemon=True,
            )
            self.simulation_thread.start()
        logger.info("Старт прогона run_id=%s duration=%s time_step=%s speed=%s components=%d connections=%d",
                    self.run_id, duration, self.time_step, self.simulation_speed,
                    len(self.components), len(self.connections))
        return True

    def _run_simulation(self, run_id: int, duration: float):
        started_at = time.perf_counter()
        start_time = self.simulation_time
        end_time = min(start_time + duration, self.max_simulation_time)
        steps = 0
        terminal = 'simulation_completed'
        error = None
        last_notify = last_yield = started_at
        try:
            while self.simulation_time < end_time:
                with self._condition:
                    self._condition.wait_for(lambda: not self.paused or not self.is_running)
                    if not self.is_running:
                        break
                step_started = time.perf_counter()
                previous_time = self.simulation_time
                metric_sampled = self._simulation_step(end_time=end_time)
                steps += 1
                elapsed = time.perf_counter() - step_started
                advance = self.simulation_time - previous_time
                rate = advance / elapsed if elapsed > 0 else 0
                self.system_metrics.update(simulation_steps=steps, real_time_factor=rate)
                now = time.perf_counter()
                # Событие нужно UI раз в десятки миллисекунд; лабораторным — при выборке метрик.
                if steps == 1 or metric_sampled or now - last_notify >= STEP_NOTIFY_INTERVAL:
                    last_notify = now
                    self._notify_listeners('simulation_step', {
                        'run_id': run_id, 'time': self.simulation_time,
                        'step': steps, 'real_time_factor': rate,
                        'metric_sampled': metric_sampled,
                    })
                # Рабочий поток обязан периодически отдавать GIL, иначе Tk-интерфейс замирает.
                if now - last_yield >= YIELD_INTERVAL:
                    with self._condition:
                        if self.is_running and not self.paused:
                            self._condition.wait(timeout=YIELD_SLEEP)
                    last_yield = time.perf_counter()
                if self.simulation_speed > 0:
                    delay = advance / self.simulation_speed - elapsed
                    with self._condition:
                        if delay > 0 and self.is_running and not self.paused:
                            self._condition.wait(timeout=delay)
        except Exception as exc:
            terminal = 'simulation_error'
            error = str(exc)
            logger.exception("Ошибка в прогоне run_id=%s на шаге %d (t=%s)",
                             run_id, steps, self.simulation_time)
        finally:
            with self._condition:
                if terminal == 'simulation_completed' and not self.is_running:
                    terminal = 'simulation_stopped'
                self.is_running = False
                self.paused = False
                self.event_queue.clear()
                self._condition.notify_all()

        elapsed = time.perf_counter() - started_at
        simulated = self.simulation_time - start_time
        result = {
            'run_id': run_id, 'duration': simulated, 'steps': steps,
            'real_time_elapsed': elapsed, 'real_time_factor': simulated / elapsed if elapsed else 0,
        }
        if error is not None:
            result['error'] = error
        logger.info("Прогон run_id=%s завершён: %s, шагов=%d, модельное время=%.6g, реальное=%.3f с",
                    run_id, terminal, steps, simulated, elapsed)
        self._notify_listeners(terminal, result)

    def _simulation_step(self, *, end_time=None):
        """Выполнение одного шага симуляции"""
        if self.lab_step is not None and self.lab_step(end_time):
            if self.simulation_time >= self._next_metric_sample:
                self._record_metric_samples()
                self._next_metric_sample = self.simulation_time + self.metric_sample_interval
                return True
            return False
        self.system_metrics['active_components'] = sum(
            1 for c in self.components.values() 
            if c.parameters.get('enabled', True)
        )
        
        step_end = self.simulation_time + self.time_step
        if end_time is not None:
            step_end = min(step_end, end_time)
        
        sources = [c for c in self.components.values() 
                  if isinstance(c, LaserComponent) and c.parameters.get('enabled', True)]

        # При выключенных источниках нет смысла проходить миллиард наносекундных
        # шагов ради одной секунды измерения темновых отсчётов.
        detectors = [c for c in self.components.values() if isinstance(c, SPDComponent)]
        if not sources and detectors and self.event_queue.is_empty():
            step_end = self.simulation_time + max(self.time_step, 1e-3)
            if end_time is not None:
                step_end = min(step_end, end_time)
            for detector in detectors:
                detector.sample_dark_interval(self.simulation_time, step_end)
        
        for source in sources:
            output_signals = source.process_signal(
                OpticalSignal(), 'input', self.simulation_time
            )
            
            for port, signal in output_signals.items():
                if signal.pulses:
                    self._propagate_signal(source.id, port, signal, current_time=self.simulation_time)
        
        while True:
            delivery = self.event_queue.pop_due(step_end)
            if delivery is None:
                break
            _, _, dst_id, dst_port = delivery.connection
            component = self.components.get(dst_id)
            if (component is None or delivery.connection not in self.connections
                    or not component.parameters.get('enabled', True)):
                continue
            output_signals = component.process_signal(delivery.signal, dst_port, delivery.time)
            for out_port, out_signal in output_signals.items():
                if out_signal.pulses:
                    self._propagate_signal(dst_id, out_port, out_signal,
                                           delivery.visited, current_time=delivery.time)

        self.simulation_time = step_end
        if step_end >= self._next_metric_sample:
            self._record_metric_samples()
            self._next_metric_sample = step_end + self.metric_sample_interval
            return True
        return False

    def _record_metric_samples(self):
        with self._condition:
            for comp_id, component in tuple(self.components.items()):
                for metric_name, values in component.get_performance_metrics().items():
                    if values:
                        self._metric_history[comp_id, metric_name].append(
                            (self.simulation_time, values[-1]),
                        )
    
    def _propagate_signal(self, source_id: str, source_port: str,
                         signal: OpticalSignal, visited=frozenset(), current_time=None):
        """Запланировать прохождение сигнала к следующему компоненту."""
        if current_time is None:
            current_time = self.simulation_time
        
        visited_key = source_id, source_port
        if visited_key in visited or len(visited) > 50:
            return
        path = visited | {visited_key}
        
        connections = [c for c in self.connections 
                      if c[0] == source_id and c[1] == source_port]
        
        for src_id, src_port, dst_id, dst_port in connections:
            if dst_id in self.components:
                self.event_queue.schedule((src_id, src_port, dst_id, dst_port),
                                          signal, current_time, path)
    
    def pause_simulation(self):
        with self._condition:
            if self.is_running:
                self.paused = True
                logger.info("Пауза прогона run_id=%s", self.run_id)
                self._condition.notify_all()

    def resume_simulation(self):
        with self._condition:
            if self.is_running:
                self.paused = False
                logger.info("Продолжение прогона run_id=%s", self.run_id)
                self._condition.notify_all()

    def stop_simulation(self) -> bool:
        with self._condition:
            worker = self.simulation_thread
            self.is_running = False
            self.paused = False
            self._condition.notify_all()
        logger.info("Запрошена остановка прогона run_id=%s", self.run_id)
        if worker is threading.current_thread():
            return False
        if worker is not None:
            worker.join(timeout=1)
        stopped = worker is None or not worker.is_alive()
        if not stopped:
            logger.warning("Рабочий поток не завершился за 1 с после остановки")
        return stopped

    def reset_simulation(self):
        """Сбросить состояние прогона и сохранить настройки компонентов."""
        if not self.stop_simulation():
            logger.error("Сброс невозможен: симуляция не остановилась")
            raise RuntimeError("Дождитесь остановки симуляции перед сбросом")
        self.run_id += 1
        self.simulation_time = 0.0
        self.event_queue.clear()
        self.measurements.clear()
        self.clear_performance_data()
        for component in self.components.values():
            component.reset_state()
        self.system_metrics.update(
            total_components=len(self.components), active_components=0,
            total_connections=len(self.connections), simulation_steps=0, real_time_factor=0.0,
        )
        logger.info("Симуляция сброшена, run_id=%s", self.run_id)
        self._notify_listeners('simulation_reset', {'run_id': self.run_id})

    def get_system_metrics(self) -> Dict[str, Any]:
        """Получение метрик системы"""
        return self.system_metrics.copy()
    
    def get_performance_data(self, component_id: str = None) -> Dict[str, List]:
        """Получение данных производительности"""
        with self._condition:
            return {
                f"{cid}_{name}": [value for _, value in series]
                for (cid, name), series in self._metric_history.items()
                if component_id is None or cid == component_id
            }

    def get_metric_samples(self, metric_name: str):
        """Вернуть выборки одноимённой метрики на общей шкале времени."""
        with self._condition:
            return {
                cid: dict(series)
                for (cid, name), series in self._metric_history.items()
                if name == metric_name
            }

    def clear_performance_data(self):
        with self._condition:
            self._metric_history.clear()
            self._next_metric_sample = self.simulation_time
    
    def add_event_listener(self, listener: Callable):
        """Добавление слушателя событий"""
        self.event_listeners.append(listener)
    
    def remove_event_listener(self, listener: Callable):
        """Удаление слушателя событий"""
        if listener in self.event_listeners:
            self.event_listeners.remove(listener)
    
    def _notify_listeners(self, event_type: str, data: Any = None):
        """Уведомление слушателей"""
        for listener in tuple(self.event_listeners):
            try:
                listener(event_type, data)
            except Exception:
                logger.exception("Ошибка слушателя %r на событии %s", listener, event_type)
    
    def _on_component_event(self, event_type: str, data: Any):
        """Обработка событий от компонентов"""
        if event_type == 'parameter_changed':
            self._notify_listeners('component_updated', {**data, 'run_id': self.run_id})


