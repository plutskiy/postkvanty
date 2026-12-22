"""Запуск интерфейса и управление жизненным циклом приложения."""

import tkinter as tk
import logging
from tkinter import ttk
from collections import deque
from threading import Lock

from emqos.labs.manager import LabWorkManager
from emqos.logging_config import install_tk_exception_logging
from emqos.simulation.engine import SimulationEngine
from emqos.ui.analysis_windows import AnalysisWindows
from emqos.ui.dock_panels import DockPanels
from emqos.ui.inspector import ComponentInspector
from emqos.ui.lab_windows import LabWindows
from emqos.ui.layout import ApplicationLayout
from emqos.ui.project_files import ProjectFiles
from emqos.ui.visualization import VisualizationEngine
from emqos.ui.workspace import SchemeWorkspace
from emqos.ui.scheme_history import SchemeHistory

logger = logging.getLogger(__name__)


class MainApplication(
    SchemeHistory,
    ApplicationLayout,
    ComponentInspector,
    SchemeWorkspace,
    LabWindows,
    AnalysisWindows,
    DockPanels,
    ProjectFiles,
):
    """Запуск интерфейса и управление жизненным циклом приложения."""

    def __init__(self):
        self.root = tk.Tk()
        install_tk_exception_logging(self.root)
        logger.info("Интерфейс инициализируется (Tk %s)", tk.TkVersion)
        self.root.title("EMQOS 4.0 - Модернизированный симулятор оптических схем")
        self.root.minsize(1100, 700)
        self.root.geometry(f"1400x{min(900, self.root.winfo_screenheight() - 90)}")
        self.root.configure(bg="#0F1218")
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        self.simulation_engine = SimulationEngine()
        self.visualization_engine = None
        self.lab_manager = None
        self.student_name = ""
        self.student_group = ""
        self._student_overlay = None
        
        self.selected_component = None
        self.selected_components = set()
        self.dragging = False
        self.connecting = False
        self.connection_start = None
        self.temp_line = None
        self.drag_start = None
        self.drag_start_world = None
        self._drag_origin_world = None
        self._drag_start_positions = {}
        self._selecting_box = False
        self._box_start = None
        self._selection_box_id = None
        
        self.zoom_factor = 1.0
        self.MIN_ZOOM = 0.2
        self.MAX_ZOOM = 5.0
        
        self.component_widgets = {}
        self.parameter_widgets = {}
        self.metric_widgets = {}
        self.current_metrics_comp = None
        self.metric_labels = {}
        self.dirty_metrics = True
        self._after_ids = []   # свои after-идентификаторы
        self._global_after_ids = []  # все запланированные after (для отмены при закрытии)
        self._closing = False   # флаг завершения
        self._event_lock = Lock()
        self._latest_step_event = None
        self._pending_events = deque()
        
        self.setup_styles()
        self.create_menu()
        self.create_toolbar()
        self.create_main_panels()
        self.create_status_bar()
        self.initialize_engines()
        self._history_begin()
        self.setup_bindings()
        self.start_periodic_updates()
        self.show_student_overlay()

    def initialize_engines(self):
        self.visualization_engine = VisualizationEngine(self.canvas)
        self.lab_manager = LabWorkManager(self.simulation_engine, self.visualization_engine)
        self.lab_manager.on_lab_instructions = lambda _lab: self.refresh_lab_guide()
        self.lab_manager.on_lab_started = lambda n, lab: self.status_message.config(
            text=f"ЛР{n} начата: {lab['title']}"
        )
        self.lab_manager.on_show_plot = self._show_lab_plot
        self.lab_manager.on_show_certificate = self.show_certificate_inline
        self.simulation_engine.add_event_listener(self.on_simulation_event)
        self.visualization_engine.start_animation()
        self.update_component_list()
        self.update_system_metrics()

    def _tracked_after(self, widget, ms, func):
        """Планирует after и запоминает id для отмены при закрытии приложения."""
        if not hasattr(self, '_global_after_ids'):
            self._global_after_ids = []
        if getattr(self, '_closing', False):
            return None
        try:
            aid = widget.after(ms, func)
        except tk.TclError:
            return None
        self._global_after_ids.append(aid)
        return aid

    def _cancel_all_afters(self):
        """Отменяет все запланированные after-вызовы."""
        for aid in list(getattr(self, '_global_after_ids', [])):
            try:
                self.root.after_cancel(aid)
            except (tk.TclError, ValueError):
                pass
        self._global_after_ids = []

    @staticmethod
    def _safe_destroy(widget):
        """Безопасно уничтожает виджет, если он ещё существует."""
        try:
            if widget.winfo_exists():
                widget.destroy()
        except tk.TclError:
            pass

    def start_periodic_updates(self):
        if self._closing or not self.root.winfo_exists():
            return
        try:
            self._apply_simulation_events()
            if self.dirty_metrics:
                self.update_metrics_display()
                self.update_readouts()
                self.dirty_metrics = False
            self.update_simulation_time()
            self.update_memory_usage()
        except (tk.TclError, AttributeError):
            pass
        after_id = self.root.after(200, self.start_periodic_updates)
        self._after_ids.append(after_id)
        if len(self._after_ids) > 20:
            self._after_ids.pop(0)

    def on_simulation_event(self, event_type, data):
        """Thread-safe event intake. Tk is only touched by periodic callback."""
        if self._closing:
            return
        if event_type not in {
            "simulation_step", "simulation_completed", "simulation_stopped",
            "simulation_error", "component_updated",
        }:
            return
        with self._event_lock:
            if self._closing:
                return
            if event_type == "simulation_step":
                self._latest_step_event = (event_type, data)
            else:
                self._pending_events.append((event_type, data))

    def _apply_simulation_events(self):
        if self._closing:
            return
        with self._event_lock:
            events = []
            if self._latest_step_event is not None:
                events.append(self._latest_step_event)
                self._latest_step_event = None
            events.extend(self._pending_events)
            self._pending_events.clear()
        run_id = getattr(self.simulation_engine, "run_id", None)
        for event_type, data in events:
            if self._closing:
                return
            if isinstance(data, dict) and data.get("run_id") is not None and run_id is not None and data["run_id"] != run_id:
                continue
            try:
                if event_type == 'simulation_step':
                    self.update_simulation_time()
                    self.dirty_metrics = True
                    self.update_system_metrics()
                    self.update_simulation_info(data)
                elif event_type in ('simulation_completed', 'simulation_stopped'):
                    self.dirty_metrics = True
                    self.status_indicator.config(fg="#34D399" if event_type == 'simulation_completed' else "#F87171")
                    self.progress_bar.stop()
                    self.update_simulation_time()
                    self.status_message.config(text="Симуляция завершена" if event_type == 'simulation_completed' else "Симуляция остановлена")
                elif event_type == 'simulation_error':
                    error = data.get('error', data) if isinstance(data, dict) else data
                    self.status_message.config(text=f"Ошибка симуляции: {error}", fg="#F87171")
                    self.status_indicator.config(fg="#F87171")
                    self.progress_bar.stop()
                elif event_type == 'component_updated':
                    if self.selected_component == data.get('component_id'):
                        comp = self.simulation_engine.components.get(self.selected_component)
                        if comp:
                            self.update_properties_panel(comp)
                            self.dirty_metrics = True
            except tk.TclError:
                pass

    def start_simulation(self):
        if self.simulation_engine.is_running:
            if not self.simulation_engine.paused:
                return
            self.simulation_engine.resume_simulation()
        else:
            try:
                if not self.simulation_engine.run_simulation(duration=self.get_simulation_duration()):
                    return
            except ValueError as error:
                logger.warning("Неверные параметры запуска: %s", error)
                self.status_message.config(text=str(error))
                return
        self.status_indicator.config(fg="#FBBF24")
        self.progress_bar.start(10)
        self.status_message.config(text="Симуляция запущена")

    def pause_simulation(self):
        if self.simulation_engine.is_running and not self.simulation_engine.paused:
            self.simulation_engine.pause_simulation()
            self.status_indicator.config(fg="#FB923C")
            self.progress_bar.stop()
            self.status_message.config(text="Симуляция на паузе")

    def stop_simulation(self):
        if self.simulation_engine.is_running:
            finished = self.simulation_engine.stop_simulation()
            self.status_indicator.config(fg="#F87171")
            self.progress_bar.stop()
            self.status_message.config(text="Симуляция остановлена" if finished else "Остановка симуляции")

    def reset_simulation(self):
        try:
            self.simulation_engine.reset_simulation()
        except RuntimeError as error:
            logger.warning("Сброс отклонён: %s", error)
            self.status_message.config(text=str(error))
            return
        self.visualization_engine.stop_animation()
        self.visualization_engine.clear()
        self.selected_component = None
        self._clear_props_frame()
        self.no_selection_label.pack(pady=50)
        self._clear_metrics_frame()
        self.no_metrics_label.pack(pady=50)
        self.canvas.delete("all")
        self.redraw_all()
        self.visualization_engine.start_animation()
        self.status_indicator.config(fg="#34D399")
        self.progress_bar.stop()
        self.sim_time_label.config(text="0.0 с")
        self.step_label.config(text="0")
        self.status_message.config(text="Симуляция сброшена")
        self.update_readouts()

    def simulation_settings(self):
        frame, close = self.open_inline_modal("Настройки симуляции", max_width=440, max_height=460)
        inner = tk.Frame(frame, bg="#0F1218", padx=24, pady=18)
        inner.pack(fill=tk.BOTH, expand=True)
        ttk.Label(inner, text="Параметры симуляции", font=("Segoe UI Semibold", 11)).pack(anchor='w', pady=(0, 10))
        step_var = tk.DoubleVar(value=self.simulation_engine.time_step)
        tk.Scale(inner, from_=1e-12, to=1e-6, resolution=1e-9, variable=step_var, orient=tk.HORIZONTAL,
                 label="Шаг (с)", bg="#0F1218", fg="#C9D1E0", troughcolor="#1C212C",
                 highlightthickness=0).pack(fill=tk.X, pady=3)
        speed_var = tk.DoubleVar(value=self.simulation_engine.simulation_speed)
        tk.Scale(inner, from_=0.1, to=10, resolution=0.1, variable=speed_var, orient=tk.HORIZONTAL,
                 label="Скорость симуляции", bg="#0F1218", fg="#C9D1E0", troughcolor="#1C212C",
                 highlightthickness=0).pack(fill=tk.X, pady=3)
        max_time_var = tk.DoubleVar(value=self.simulation_engine.max_simulation_time)
        tk.Scale(inner, from_=0.1, to=3600, resolution=1.0, variable=max_time_var, orient=tk.HORIZONTAL,
                 label="Макс. время (с)", bg="#0F1218", fg="#C9D1E0", troughcolor="#1C212C",
                 highlightthickness=0).pack(fill=tk.X, pady=3)
        ttk.Separator(inner, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=14)
        ttk.Label(inner, text="Визуализация", font=("Segoe UI Semibold", 11)).pack(anchor='w', pady=(0, 6))
        anim_var = tk.DoubleVar(value=self.visualization_engine.pulse_animation_speed)
        tk.Scale(inner, from_=0.1, to=5, resolution=0.1, variable=anim_var, orient=tk.HORIZONTAL,
                 label="Скорость анимации", bg="#0F1218", fg="#C9D1E0", troughcolor="#1C212C",
                 highlightthickness=0).pack(fill=tk.X, pady=3)

        def apply():
            self.simulation_engine.time_step = step_var.get()
            self.simulation_engine.simulation_speed = speed_var.get()
            self.simulation_engine.max_simulation_time = max_time_var.get()
            self.visualization_engine.pulse_animation_speed = anim_var.get()
            close()
            self.status_message.config(text="Настройки применены")

        btn_row = tk.Frame(inner, bg="#0F1218")
        btn_row.pack(side=tk.BOTTOM, fill=tk.X, pady=(16, 0))
        ttk.Button(btn_row, text="Применить", style="Accent.TButton", command=apply).pack(side=tk.RIGHT, padx=(8, 0))
        ttk.Button(btn_row, text="Отмена", command=close).pack(side=tk.RIGHT)

    def on_closing(self):
        logger.info("Закрытие приложения")
        self._closing = True
        self._remove_trackpad_zoom()
        for after_id in self._after_ids:
            try:
                self.root.after_cancel(after_id)
            except (ValueError, tk.TclError):
                pass
        self._after_ids.clear()
        self._cancel_all_afters()
        self.stop_simulation()
        if self.visualization_engine:
            self.visualization_engine.stop_animation()
        self.root.destroy()

    def run(self):
        self.root.mainloop()
