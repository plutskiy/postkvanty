"""Общий интерфейс оптических компонентов."""

import math
from abc import ABC, abstractmethod
from collections import defaultdict
from tkinter import Canvas
from tkinter import font as tkfont
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from emqos.physics.constants import C_LIGHT, H_PLANCK
from emqos.physics.signals import OpticalSignal
from emqos.simulation.events import Observable
from emqos.simulation.metrics_history import RecentMetrics


class OpticalComponent(ABC, Observable):
    """Абстрактный базовый класс для всех оптических компонентов"""
    
    def __init__(self, component_id: str, component_type: str, x: int, y: int):
        super().__init__()
        self.id = component_id
        self.type = component_type
        self.x = x
        self.y = y
        self.width = 150
        self.height = 120
        self.selected = False
        self.rotation = 0
        self.mirrored = False
        self.ports: Dict[str, Dict] = {}
        self.parameters: Dict[str, Any] = {}
        self.state: Dict[str, Any] = {}
        self.z_order = 0
        self.label = component_id
        self.performance_metrics: Dict[str, RecentMetrics] = defaultdict(RecentMetrics)
        
        # Инициализация параметров по умолчанию
        self._init_parameters()
    
    @abstractmethod
    def _init_parameters(self):
        """Инициализация параметров компонента"""
        pass

    def reset_state(self):
        """Сбросить состояние оборудования, сохранив настройки схемы."""
        parameters = self.parameters
        self._init_parameters()
        self.parameters = parameters
        self.clear_metrics()
    
    @abstractmethod
    def process_signal(self, input_signal: OpticalSignal, input_port: str, 
                      current_time: float) -> Dict[str, OpticalSignal]:
        """Обработка входного сигнала"""
        pass
    
    def update_parameter(self, name: str, value: Any):
        """Обновление параметра с уведомлением наблюдателей"""
        old_value = self.parameters.get(name)
        self.parameters[name] = value
        self.notify_observers('parameter_changed', {
            'component_id': self.id,
            'parameter': name,
            'old_value': old_value,
            'new_value': value
        })
    
    def get_port_position(self, port_name: str) -> Tuple[int, int]:
        """Получение координат порта с исправленным расчетом"""
        if port_name in self.ports:
            port = self.ports[port_name]
            rel_x, rel_y = port['position']
            
            # Простой расчет без учета вращения (для упрощения)
            x = self.x + int(rel_x * self.width)
            y = self.y + int(rel_y * self.height)
            return (x, y)
        return (self.x + self.width // 2, self.y + self.height // 2)
    
    def contains_point(self, x: int, y: int) -> bool:
        """Проверка, содержит ли компонент точку"""
        return (self.x <= x <= self.x + self.width and 
                self.y <= y <= self.y + self.height)
    
    def get_port_at_point(self, x: int, y: int, threshold: int = 15) -> Optional[str]:
        """Получение порта в указанной точке с фиксированным порогом"""
        for port_name in self.ports:
            px, py = self.get_port_position(port_name)
            if abs(px - x) <= threshold and abs(py - y) <= threshold:
                return port_name
        return None
    
    def draw(self, canvas: Canvas):
        """Отрисовка компонента на canvas с правильными тегами"""
        # Определение цветов в зависимости от состояния
        fill_color = "#1C212C" if not self.selected else "#242B3A"
        header_color = "#232A38" if not self.selected else "#2D364A"
        outline_color = "#3A465C" if not self.selected else "#FBBF24"
        outline_width = 1 if not self.selected else 2
        
        # Отрисовка тела компонента (карточка с заголовком)
        canvas.create_rectangle(
            self.x, self.y, 
            self.x + self.width, self.y + self.height,
            fill=fill_color, outline=outline_color,
            width=outline_width, tags=("comp", f"comp_{self.id}", f"component_{self.id}")
        )
        canvas.create_rectangle(
            self.x + outline_width, self.y + outline_width,
            self.x + self.width - outline_width, self.y + 24,
            fill=header_color, outline="",
            tags=("comp", f"comp_{self.id}", f"component_{self.id}")
        )
        
        # Отрисовка иконки
        self._draw_icon(canvas)
        
        def fit_font(text, size, weight='normal'):
            font = tkfont.Font(root=canvas, family='Segoe UI', size=size, weight=weight)
            while size > 6 and font.measure(text) > self.width - 12:
                size -= 1
                font.configure(size=size)
            return ('Segoe UI', size, weight)

        # Отрисовка метки типа
        canvas.create_text(
            self.x + self.width // 2, self.y + 13,
            text=self.type, font=fit_font(self.type, 9, 'bold'),
            fill="#F1F5F9", tags=("comp", f"comp_{self.id}", f"label_{self.id}")
        )
        
        # Отрисовка пользовательской метки
        canvas.create_text(
            self.x + self.width // 2, self.y + self.height - 11,
            text=self.label, font=fit_font(self.label, 8),
            fill="#94A3B8", tags=("comp", f"comp_{self.id}", f"label_{self.id}")
        )
        
        # Отрисовка портов
        for port_name, port_info in self.ports.items():
            x, y = self.get_port_position(port_name)
            port_color = "#34D399" if port_info['type'] == 'output' else "#F87171"
            canvas.create_oval(
                x-5, y-5, x+5, y+5,
                fill=port_color, outline="#0F1218",
                width=1, tags=("comp", f"comp_{self.id}", f"port_{self.id}_{port_name}")
            )
            
            # Подписи портов (над линией связи, чтобы не перекрывать стрелки)
            rel_x, rel_y = port_info['position']
            if rel_y == 0.0:
                canvas.create_text(
                    x, y-8, text=port_name, font=("Segoe UI", 7), anchor="s",
                    fill="#94A3B8", tags=("comp", f"comp_{self.id}", f"port_label_{self.id}_{port_name}")
                )
            elif rel_y == 1.0:
                canvas.create_text(
                    x, y+8, text=port_name, font=("Segoe UI", 7), anchor="n",
                    fill="#94A3B8", tags=("comp", f"comp_{self.id}", f"port_label_{self.id}_{port_name}")
                )
            elif rel_x <= 0.5:
                canvas.create_text(
                    x-7, y-9, text=port_name,
                    font=("Segoe UI", 7), anchor="e",
                    fill="#94A3B8", tags=("comp", f"comp_{self.id}", f"port_label_{self.id}_{port_name}")
                )
            else:
                canvas.create_text(
                    x+7, y-9, text=port_name,
                    font=("Segoe UI", 7), anchor="w",
                    fill="#94A3B8", tags=("comp", f"comp_{self.id}", f"port_label_{self.id}_{port_name}")
                )
    
    @abstractmethod
    def _draw_icon(self, canvas: Canvas):
        """Отрисовка иконки компонента (должна добавлять теги comp и comp_<id>)"""
        pass
    
    def move(self, dx: int, dy: int):
        """Перемещение компонента"""
        self.x += dx
        self.y += dy
        self.notify_observers('component_moved', {'dx': dx, 'dy': dy})
    
    def rotate(self, angle: int):
        """Поворот компонента"""
        self.rotation = (self.rotation + angle) % 360
        self.notify_observers('component_rotated', {'angle': angle})
    
    def mirror(self):
        """Отражение компонента"""
        self.mirrored = not self.mirrored
        self.notify_observers('component_mirrored')
    
    def get_performance_metrics(self) -> Dict[str, RecentMetrics]:
        """Получение метрик производительности компонента"""
        return dict(self.performance_metrics)
    
    def clear_metrics(self):
        """Очистка метрик"""
        self.performance_metrics.clear()
    
    def _get_polarization_vector(self) -> np.ndarray:
        """Получение вектора поляризации"""
        if 'polarization_angle' in self.parameters:
            angle = math.radians(self.parameters['polarization_angle'])
            return np.array([math.cos(angle), math.sin(angle)], dtype=complex)
        return np.array([1.0, 0.0], dtype=complex)
    
    def _gaussian_pulse_shape(self, x: float) -> float:
        """Форма гауссова импульса"""
        return math.exp(-4 * math.log(2) * (2*x - 1)**2)
    
    def _calculate_photon_number(self, power: float = None, duration: float = None, wavelength: float = None) -> float:
        """Расчет среднего числа фотонов"""
        p = power if power is not None else self.parameters.get('power', 0.0)
        d = duration if duration is not None else self.parameters.get('pulse_width', 0.0)
        w = wavelength if wavelength is not None else self.parameters.get('wavelength', 1550e-9)
        
        if p > 0 and d > 0 and w > 0:
            photon_energy = H_PLANCK * C_LIGHT / w
            return p * d / photon_energy
        return 0.0
