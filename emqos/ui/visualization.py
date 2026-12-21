"""Отрисовка схемы и анимация импульсов на холсте Tk."""

import math
import logging
import random
import time
import tkinter as tk
from tkinter import Canvas
from typing import List

import numpy as np

from emqos.components.base import OpticalComponent
from emqos.physics.signals import OpticalPulse
from emqos.simulation.engine import SimulationEngine

logger = logging.getLogger(__name__)


class VisualizationEngine:
    """Движок визуализации с поддержкой анимации"""
    
    def __init__(self, canvas: Canvas):
        self.canvas = canvas
        self.components = {}
        self.connections = []
        self.pulses = []
        self.grid_enabled = True
        self.animation_enabled = True
        self.show_power_gradient = True
        self.pulse_animation_speed = 1.0
        self.time_step = 1e-9
        self.animation_running = False
        self.canvas.config(highlightthickness=0)
        self.arrow_size = 12
        self.connection_width = 2
        
        self.colors = {
            'background': '#0F1218',
            'grid': '#1C212C',
            'component': '#1C212C',
            'component_selected': '#2A3140',
            'port_input': '#F87171',
            'port_output': '#34D399',
            'connection': '#5B8CFF',
            'connection_selected': '#FBBF24',
            'pulse': '#FBBF24',
            'pulse_high_power': '#F87171',
            'text': '#C9D1E0'
        }
        
        self.animation_frames = {}
        self.current_frame = 0
        self.pulse_paths = {}
        self._after_ids = []          # id запланированных after‑вызовов
        
    def draw_grid(self, width: int, height: int, step: int = 40):
        if not self.grid_enabled:
            return
        dot_color = '#252C3B'
        for x in range(step // 2, width, step):
            for y in range(step // 2, height, step):
                self.canvas.create_oval(
                    x - 1, y - 1, x + 1, y + 1,
                    fill=dot_color, outline='', tags='grid'
                )
    
    def draw_component(self, component: OpticalComponent):
        component.draw(self.canvas)
        self.components[component.id] = component
    
    def draw_connection(self, comp1_id: str, port1: str, comp2_id: str, port2: str, selected=False):
        if comp1_id in self.components and comp2_id in self.components:
            comp1 = self.components[comp1_id]
            comp2 = self.components[comp2_id]
            x1, y1 = comp1.get_port_position(port1)
            x2, y2 = comp2.get_port_position(port2)
            points = self._calculate_connection_path(x1, y1, x2, y2)
            connection_id = f"{comp1_id}:{port1}->{comp2_id}:{port2}"
            self.pulse_paths[connection_id] = points
            color = self.colors['connection_selected'] if selected else self.colors['connection']
            line_id = self.canvas.create_line(points, fill=color, width=3 if selected else 2, smooth=True,
                                              tags=("connection", "conn_line", f"from_{comp1_id}", f"to_{comp2_id}",
                                                    f"conn_{comp1_id}_{port1}_{comp2_id}_{port2}"))
            self._draw_arrow_head(points, color, line_id, comp1_id, comp2_id)
            self.connections.append((comp1_id, port1, comp2_id, port2, selected))
    
    def _draw_arrow_head(self, points, color, line_id, from_id, to_id):
        if len(points) >= 4:
            x1, y1 = points[-4], points[-3]
            x2, y2 = points[-2], points[-1]
            angle = math.atan2(y2 - y1, x2 - x1)
            arrow_length = 12
            arrow_width = 8
            left_x = x2 - arrow_length * math.cos(angle - math.pi/6)
            left_y = y2 - arrow_length * math.sin(angle - math.pi/6)
            right_x = x2 - arrow_length * math.cos(angle + math.pi/6)
            right_y = y2 - arrow_length * math.sin(angle + math.pi/6)
            self.canvas.create_polygon(x2, y2, left_x, left_y, right_x, right_y,
                                       fill=color, outline="", width=0,
                                       tags=("connection", "conn_line", f"from_{from_id}", f"to_{to_id}",
                                             f"conn_{from_id}_arrow_{line_id}"))
    
    def _calculate_connection_path(self, x1: int, y1: int, x2: int, y2: int) -> List[int]:
        dx = x2 - x1
        dy = y2 - y1
        min_arrow_length = 20
        if abs(dx) < min_arrow_length * 2 and abs(dy) < min_arrow_length * 2:
            mid_x = x1 + dx // 2
            return [x1, y1, mid_x, y1, mid_x, y2, x2, y2]
        if abs(dx) > abs(dy):
            mid_x = x1 + dx // 2
            return [x1, y1, mid_x, y1, mid_x, y2, x2, y2]
        else:
            mid_y = y1 + dy // 2
            return [x1, y1, x1, mid_y, x2, mid_y, x2, y2]
    
    def _calculate_path_length(self, path: List[int]) -> float:
        length = 0.0
        points = [(path[i], path[i+1]) for i in range(0, len(path), 2)]
        for i in range(len(points) - 1):
            x1, y1 = points[i]
            x2, y2 = points[i + 1]
            length += math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
        return length
    
    def _get_point_on_path(self, path, ratio):
        points = [(path[i], path[i+1]) for i in range(0, len(path), 2)]
        if not points:
            return (0, 0)
        if ratio <= 0:
            return points[0]
        if ratio >= 1:
            return points[-1]
        total_length = self._calculate_path_length(path)
        if total_length == 0:
            return points[0]
        target_length = total_length * ratio
        current_length = 0.0
        for i in range(len(points) - 1):
            x1, y1 = points[i]
            x2, y2 = points[i + 1]
            seg_len = math.hypot(x2 - x1, y2 - y1)
            if current_length + seg_len >= target_length:
                seg_ratio = (target_length - current_length) / seg_len if seg_len > 0 else 0
                x = x1 + (x2 - x1) * seg_ratio
                y = y1 + (y2 - y1) * seg_ratio
                return (int(x), int(y))
            current_length += seg_len
        return points[-1]
    
    def _get_power_color(self, power_normalized: float) -> str:
        if not self.show_power_gradient:
            return self.colors['pulse']
        power_normalized = max(0.0, min(1.0, power_normalized))
        if power_normalized < 0.3:
            r = 255
            g = int(224 * (1 - power_normalized * 3) + 128)
            b = int(94 * (1 - power_normalized * 3))
        elif power_normalized < 0.7:
            r = 255
            g = int(128 * (1 - (power_normalized - 0.3) * 2.5))
            b = 0
        else:
            r = 255
            g = 0
            b = 0
        r = max(0, min(255, r))
        g = max(0, min(255, g))
        b = max(0, min(255, b))
        return f'#{r:02x}{g:02x}{b:02x}'
    
    def start_animation(self):
        if self.animation_enabled and not self.animation_running:
            self.animation_running = True
            self.update_animation()
    
    def stop_animation(self):
        self.animation_running = False
        for after_id in self._after_ids:
            try:
                self.canvas.after_cancel(after_id)
            except (ValueError, tk.TclError):
                pass
        self._after_ids.clear()
        self.animation_frames.clear()
        self.canvas.delete('pulse')
        self.canvas.delete('pulse_phase')
    
    def update_animation(self):
        if not self.animation_running or not self.animation_enabled:
            return
        try:
            if not self.canvas.winfo_exists():
                self.animation_running = False
                return
            
            self.current_frame += 1
            self.canvas.delete('pulse')
            self.canvas.delete('pulse_phase')
            
            pulses_to_remove = []
            for pulse_id, pulse_data in list(self.animation_frames.items()):
                try:
                    connection_id = pulse_data['connection_id']
                    progress = pulse_data['progress']
                    pulse = pulse_data['pulse']
                    speed_factor = self.pulse_animation_speed * 0.2
                    progress += speed_factor / 100.0
                    if progress >= 1.0:
                        pulses_to_remove.append(pulse_id)
                    else:
                        self.animation_frames[pulse_id]['progress'] = progress
                        if connection_id in self.pulse_paths:
                            path = self.pulse_paths[connection_id]
                            pos_x, pos_y = self._get_point_on_path(path, progress)
                            power_normalized = min(1.0, pulse.power / 1e-3)
                            color = self._get_power_color(power_normalized)
                            radius = 4 + power_normalized * 8
                            self.canvas.create_oval(pos_x - radius, pos_y - radius,
                                                    pos_x + radius, pos_y + radius,
                                                    fill=color, outline=color, tags=('pulse', pulse_id))
                            if power_normalized > 0.5 and abs(pulse.phase % (2*math.pi)) > 0.1:
                                phase_radius = radius * 0.5
                                phase_x = pos_x + phase_radius * math.cos(pulse.phase)
                                phase_y = pos_y + phase_radius * math.sin(pulse.phase)
                                self.canvas.create_oval(phase_x - 1.5, phase_y - 1.5,
                                                        phase_x + 1.5, phase_y + 1.5,
                                                        fill="#FFFFFF", outline="#FFFFFF",
                                                        tags=('pulse_phase', pulse_id))
                except Exception:
                    logger.exception("Ошибка обновления импульса %s", pulse_id)
                    pulses_to_remove.append(pulse_id)
            
            for pulse_id in pulses_to_remove:
                self.animation_frames.pop(pulse_id, None)
            
            if not self.animation_frames and self.pulse_paths and self.current_frame % 100 == 0 and random.random() < 0.3:
                connection_ids = list(self.pulse_paths.keys())
                if connection_ids:
                    connection_id = random.choice(connection_ids)
                    pulse = OpticalPulse(
                        timestamp=time.time(),
                        duration=1e-9,
                        power=random.uniform(0.2e-3, 0.6e-3),
                        wavelength=1550e-9,
                        phase=random.uniform(0, 2*math.pi),
                        polarization=np.array([1.0, 0.0], dtype=complex),
                        spectral_width=1e6,
                        photon_number=random.randint(200, 600),
                        pulse_shape=lambda x: math.exp(-4 * math.log(2) * (2*x - 1)**2),
                        id=f"auto_pulse_{self.current_frame}"
                    )
                    self.add_pulse_to_animation(pulse, connection_id)
            
            if self.animation_running:
                after_id = self.canvas.after(50, self.update_animation)
                self._after_ids.append(after_id)
                if len(self._after_ids) > 10:
                    self._after_ids.pop(0)
        except tk.TclError:
            self.animation_running = False
    
    def add_pulse_to_animation(self, pulse: OpticalPulse, connection_id: str):
        if not self.animation_enabled:
            return
        if len(self.animation_frames) >= 3:
            return
        try:
            if connection_id in self.pulse_paths:
                pulse_id = f"pulse_{pulse.id}_{int(time.time()*1000)}"
                self.animation_frames[pulse_id] = {
                    'pulse': pulse,
                    'connection_id': connection_id,
                    'progress': 0.0,
                    'start_time': self.current_frame
                }
        except Exception:
            logger.exception("Ошибка добавления импульса в анимацию")
    
    def clear(self):
        self.stop_animation()
        self.canvas.delete('all')
        self.components.clear()
        self.connections.clear()
        self.pulses.clear()
        self.animation_frames.clear()
        self.pulse_paths.clear()
        self.current_frame = 0
        self._after_ids.clear()
    
    def redraw_all(self, simulation_engine: SimulationEngine):
        self.clear()
        for component in simulation_engine.components.values():
            self.draw_component(component)
        for connection in simulation_engine.connections:
            self.draw_connection(*connection)
