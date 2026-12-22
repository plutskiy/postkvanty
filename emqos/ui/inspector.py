"""Панели свойств компонентов и метрик симуляции."""

import tkinter as tk
import logging
from tkinter import ttk

from emqos.ui.widgets import ModernButton

logger = logging.getLogger(__name__)


class ComponentInspector:
    """Панели свойств компонентов и метрик симуляции."""

    def create_properties_tab(self, parent):
        self.props_container = tk.Frame(parent, bg="#0F1218")
        self.props_container.pack(fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(self.props_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.props_canvas = tk.Canvas(self.props_container, bg="#0F1218", highlightthickness=0,
                                      yscrollcommand=scrollbar.set)
        self.props_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.props_canvas.yview)
        self.props_frame = tk.Frame(self.props_canvas, bg="#0F1218")
        self._props_window_id = self.props_canvas.create_window(
            (0, 0), window=self.props_frame, anchor="nw"
        )
        self.no_selection_label = tk.Label(self.props_frame, text="Выберите компонент для просмотра свойств",
                                           bg="#0F1218", fg="#7D869B", font=("Segoe UI", 10, "italic"),
                                           wraplength=300, justify=tk.CENTER)
        self.no_selection_label.pack(pady=50, padx=16)
        self.props_frame.bind("<Configure>",
                              lambda e: self.props_canvas.configure(scrollregion=self.props_canvas.bbox("all")))
        self.props_canvas.bind(
            "<Configure>",
            lambda e: self.props_canvas.itemconfigure(self._props_window_id, width=e.width),
        )

    def create_metrics_tab(self, parent):
        self.metrics_container = tk.Frame(parent, bg="#0F1218")
        self.metrics_container.pack(fill=tk.BOTH, expand=True)
        self.lab_plots_frame = tk.Frame(self.metrics_container, bg="#0F1218")
        self.lab_plots_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=(8, 0))
        self._lab_plots_signature = None
        scrollbar = ttk.Scrollbar(self.metrics_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.metrics_canvas = tk.Canvas(self.metrics_container, bg="#0F1218", highlightthickness=0,
                                        yscrollcommand=scrollbar.set)
        self.metrics_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.metrics_canvas.yview)
        self.metrics_frame = tk.Frame(self.metrics_canvas, bg="#0F1218")
        self._metrics_window_id = self.metrics_canvas.create_window(
            (0, 0), window=self.metrics_frame, anchor="nw"
        )
        self.no_metrics_label = tk.Label(self.metrics_frame, text="Запустите симуляцию для сбора метрик",
                                         bg="#0F1218", fg="#7D869B", font=("Segoe UI", 10, "italic"),
                                         wraplength=300, justify=tk.CENTER)
        self.no_metrics_label.pack(pady=50, padx=16)
        self.metrics_frame.bind("<Configure>",
                                lambda e: self.metrics_canvas.configure(scrollregion=self.metrics_canvas.bbox("all")))
        self.metrics_canvas.bind(
            "<Configure>",
            lambda e: self.metrics_canvas.itemconfigure(self._metrics_window_id, width=e.width),
        )

    def create_system_tab(self, parent):
        frame = tk.Frame(parent, bg="#0F1218")
        metrics_frame = ttk.LabelFrame(frame, text="Системные метрики", padding=10)
        metrics_frame.pack(fill=tk.X, padx=10, pady=10)
        self.system_metrics_labels = {}
        for label, key in [("Компонентов:", "total_components"), ("Активных компонентов:", "active_components"),
                           ("Соединений:", "total_connections"), ("Шагов симуляции:", "simulation_steps"),
                           ("Коэффициент реального времени:", "real_time_factor")]:
            lbl_frame = tk.Frame(metrics_frame, bg="#0F1218")
            lbl_frame.pack(fill=tk.X, pady=2)
            ttk.Label(lbl_frame, text=label, width=25).pack(side=tk.LEFT)
            self.system_metrics_labels[key] = ttk.Label(lbl_frame, text="0")
            self.system_metrics_labels[key].pack(side=tk.LEFT)
        ttk.Separator(frame, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=10, pady=10)
        mem_frame = ttk.LabelFrame(frame, text="Управление памятью", padding=10)
        mem_frame.pack(fill=tk.X, padx=10, pady=10)
        self.memory_label = ttk.Label(mem_frame, text="Память: загрузка...")
        self.memory_label.pack()
        ModernButton(mem_frame, text="Очистить кэш", command=self.clear_cache,
                     width=150, anchor="center", fg="#FCA5A5").pack(pady=5)
        ttk.Separator(frame, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=10, pady=10)
        info_frame = ttk.LabelFrame(frame, text="Информация о симуляции", padding=10)
        info_frame.pack(fill=tk.X, padx=10, pady=10)
        self.simulation_info_text = tk.Text(info_frame, height=8, bg="#1C212C", fg="#C9D1E0", font=("Consolas", 9),
                                            wrap=tk.WORD)
        scrollbar = ttk.Scrollbar(info_frame, command=self.simulation_info_text.yview)
        self.simulation_info_text.configure(yscrollcommand=scrollbar.set)
        self.simulation_info_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.simulation_info_text.insert(1.0, "Информация о текущей симуляции...")
        self.simulation_info_text.config(state=tk.DISABLED)
        frame.pack(fill=tk.BOTH, expand=True)

    def _quick_update_props_position(self, component):
        for w in self.props_frame.winfo_children():
            if hasattr(w, 'param_name') and w.param_name == 'Позиция X':
                w.value_var.set(f"{component.x:.0f} px")
            elif hasattr(w, 'param_name') and w.param_name == 'Позиция Y':
                w.value_var.set(f"{component.y:.0f} px")

    def select_component(self, component_id):
        if component_id in self.simulation_engine.components:
            if self.selected_component and self.selected_component in self.simulation_engine.components:
                self.simulation_engine.components[self.selected_component].selected = False
                self.redraw_component(self.simulation_engine.components[self.selected_component])
            self.selected_component = component_id
            comp = self.simulation_engine.components[component_id]
            comp.selected = True
            self.redraw_component(comp)
            self.update_properties_panel(comp)
            self.dirty_metrics = True
            self.status_message.config(text=f"Выбран: {comp.type} ({comp.id})")
            self.update_readouts()
        else:
            self.selected_component = None
            self._clear_props_frame()
            self.no_selection_label.pack(pady=50)

    def _clear_props_frame(self):
        for w in self.props_frame.winfo_children():
            if w != self.no_selection_label:
                w.destroy()
        if self.no_selection_label.winfo_exists():
            self.no_selection_label.pack_forget()

    def _make_entry(self, parent, textvariable=None, readonly=False, width=14):
        return tk.Entry(
            parent,
            textvariable=textvariable,
            state='readonly' if readonly else 'normal',
            bg="#1C212C",
            fg="#E2E8F0",
            readonlybackground="#161B24",
            disabledbackground="#161B24",
            disabledforeground="#8B95A8",
            insertbackground="#F1F5F9",
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground="#2A3140",
            highlightcolor="#5B8CFF",
            font=("Segoe UI", 9),
            width=width,
        )

    def update_properties_panel(self, component):
        self._clear_props_frame()
        title_frame = tk.Frame(self.props_frame, bg="#1C212C")
        title_frame.pack(fill=tk.X, pady=(0, 10))
        tk.Label(title_frame, text=f"{component.type} — {component.id}", bg="#1C212C", fg="#FFFFFF",
                 font=("Segoe UI", 11, "bold"), anchor='w', padx=12).pack(fill=tk.X, pady=10)

        # Компактный блок основных свойств (позиция, ID, метка)
        meta_frame = tk.Frame(self.props_frame, bg="#0F1218")
        meta_frame.pack(fill=tk.X, padx=12)
        meta_frame.columnconfigure(1, weight=1)
        meta_frame.columnconfigure(3, weight=1)

        tk.Label(meta_frame, text="Позиция X", bg="#0F1218", fg="#94A3B8",
                 font=("Segoe UI", 9), anchor='w').grid(row=0, column=0, sticky='w', padx=(0, 6), pady=4)
        pos_x_var = tk.StringVar(value=f"{component.x:.0f}")
        self._make_entry(meta_frame, textvariable=pos_x_var, readonly=True, width=7).grid(
            row=0, column=1, sticky='ew', padx=(0, 12), pady=4)

        tk.Label(meta_frame, text="Y", bg="#0F1218", fg="#94A3B8",
                 font=("Segoe UI", 9), anchor='w').grid(row=0, column=2, sticky='w', padx=(0, 6), pady=4)
        pos_y_var = tk.StringVar(value=f"{component.y:.0f}")
        self._make_entry(meta_frame, textvariable=pos_y_var, readonly=True, width=7).grid(
            row=0, column=3, sticky='ew', pady=4)

        tk.Label(meta_frame, text="ID", bg="#0F1218", fg="#94A3B8",
                 font=("Segoe UI", 9), anchor='w').grid(row=1, column=0, sticky='w', padx=(0, 6), pady=4)
        id_var = tk.StringVar(value=component.id)
        self._make_entry(meta_frame, textvariable=id_var, readonly=True).grid(
            row=1, column=1, columnspan=3, sticky='ew', pady=4)

        tk.Label(meta_frame, text="Метка", bg="#0F1218", fg="#94A3B8",
                 font=("Segoe UI", 9), anchor='w').grid(row=2, column=0, sticky='w', padx=(0, 6), pady=4)
        label_var = tk.StringVar(value=component.label)
        label_var.trace_add('write', lambda *a, c=component, v=label_var: self.update_component_label(c, v.get()))
        self._make_entry(meta_frame, textvariable=label_var).grid(
            row=2, column=1, columnspan=3, sticky='ew', pady=4)

        ttk.Separator(self.props_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=12, pady=10)

        # Параметры в ровной сетке: подпись | поле | единицы
        main_frame = tk.Frame(self.props_frame, bg="#0F1218")
        main_frame.pack(fill=tk.X, padx=12)
        main_frame.columnconfigure(0, weight=0, minsize=148)
        main_frame.columnconfigure(1, weight=1)
        main_frame.columnconfigure(2, weight=0, minsize=34)

        row = 0
        for param_name, param_value in component.parameters.items():
            if isinstance(param_value, bool):
                var = tk.BooleanVar(value=param_value)
                self.create_property_widget(main_frame, param_name, "", row, 0, widget_type="checkbox", var=var,
                                            callback=lambda v, p=param_name, c=component: self.on_param_changed(c, p, v))
                row += 1
            elif isinstance(param_value, (int, float)):
                # Отображаемое значение: нм для длины волны, мВт для мощности, иначе как есть
                display_val = param_value
                param_low = param_name.lower()
                if 'wavelength' in param_low or 'длина волны' in param_low:
                    display_val = param_value * 1e9       # м -> нм
                elif 'power' in param_low or 'мощность' in param_low:
                    display_val = param_value * 1e3       # Вт -> мВт
                var = tk.StringVar(value=f"{display_val:.6g}")
                units = self.get_parameter_units(param_name)
                self.create_property_widget(main_frame, param_name, units, row, 0, widget_type="numeric", var=var,
                                            callback=lambda v, p=param_name, c=component: self.on_param_changed(c, p, v))
                row += 1

        # Кнопки действий (сетка 2×2, чтобы ничего не обрезалось)
        btn_frame = tk.Frame(self.props_frame, bg="#0F1218")
        btn_frame.pack(fill=tk.X, padx=12, pady=(16, 16))
        btn_frame.columnconfigure(0, weight=1, uniform='prop_btn')
        btn_frame.columnconfigure(1, weight=1, uniform='prop_btn')
        actions = [
            ("Удалить", self.delete_selected, "#F87171"),
            ("Дублировать", self.duplicate_component, "#5B8CFF"),
            ("Повернуть", self.rotate_component, "#34D399"),
            ("Отобразить", self.mirror_component, "#FB923C"),
        ]
        for idx, (text, cmd, color) in enumerate(actions):
            r, c = divmod(idx, 2)
            button = ModernButton(
                btn_frame, text=text, command=cmd, width=140, height=32,
                fg=color, hover_fg="#FFFFFF", hover_border=color,
                bold=True, anchor="center",
            )
            button.grid(row=r, column=c, sticky='ew', padx=3, pady=3)
            button.bind('<Configure>', lambda event, b=button: b._rebuild(event.width), add='+')

        self.props_frame.update_idletasks()
        self.props_canvas.configure(scrollregion=self.props_canvas.bbox("all"))

    def on_param_changed(self, component, param_name, value):
        component.update_parameter(param_name, value)
        if hasattr(self, '_history_record'):
            self._history_record()
        self.update_properties_panel(component)

    def create_property_widget(self, parent, label, units, row, col, widget_type="entry", var=None, callback=None, readonly=False):
        tk.Label(
            parent, text=label, bg="#0F1218", fg="#C9D1E0",
            font=("Segoe UI", 9), anchor='w',
        ).grid(row=row, column=col, sticky='w', padx=(0, 8), pady=4)

        if widget_type == "entry":
            entry = self._make_entry(parent, textvariable=var, readonly=readonly)
            entry.grid(row=row, column=col + 1, sticky='ew', pady=4)
            if callback and not readonly:
                var.trace_add('write', lambda *a: self._safe_str_callback(var, callback))

        elif widget_type == "checkbox":
            tk.Checkbutton(
                parent, variable=var, bg="#0F1218", activebackground="#0F1218",
                selectcolor="#1C212C", fg="#C9D1E0", highlightthickness=0, bd=0,
            ).grid(row=row, column=col + 1, sticky='w', pady=4)
            if callback:
                var.trace_add('write', lambda *a: callback(var.get()))

        elif widget_type == "combobox":
            values = ["cw", "pulsed", "modulated"] if "modulation" in label.lower() else []
            cb = ttk.Combobox(parent, textvariable=var, values=values, state="readonly", width=12)
            cb.grid(row=row, column=col + 1, sticky='ew', pady=4)
            if callback:
                var.trace_add('write', lambda *a: callback(var.get()))

        # Числовые поля: var уже содержит значение в отображаемых единицах (нм, мВт)
        elif widget_type == "numeric":
            entry = self._make_entry(parent)
            entry.grid(row=row, column=col + 1, sticky='ew', pady=4)

            def apply_numeric(event=None):
                txt = entry.get().replace(',', '.')
                try:
                    val = float(txt)
                    if callback:
                        param_name = label.lower()
                        if 'wavelength' in param_name or 'длина волны' in param_name:
                            val = val / 1e9           # нм -> м
                        elif 'power' in param_name or 'мощность' in param_name:
                            val = val / 1e3           # мВт -> Вт
                        callback(val)
                except ValueError:
                    pass

            entry.bind('<Return>', apply_numeric)
            entry.bind('<FocusOut>', apply_numeric)

            if var is not None:
                entry.insert(0, var.get())

            if units:
                tk.Label(
                    parent, text=units, bg="#0F1218", fg="#7D869B",
                    font=("Segoe UI", 8), anchor='w',
                ).grid(row=row, column=col + 2, sticky='w', padx=(6, 0), pady=4)

    def _safe_str_callback(self, var, callback):
        try:
            value = var.get()
            callback(value)
        except tk.TclError:
            pass

    def get_parameter_units(self, param_name):
        """Возвращает единицу измерения для параметра по его имени."""
        units_map = {
            'wavelength': 'нм',          # отображаем в нм
            'power': 'мВт',              # отображаем в мВт
            'frequency': 'Гц',
            'length': 'км',
            'attenuation': 'дБ/км',
            'temperature': '°C',
            'voltage': 'В',
            'phase': 'рад',
            'gain': 'дБ',
            'efficiency': '%',
            'linewidth': 'Гц',
            'pulse_width': 'с',
            'phase_noise': 'рад',
            'modulation_frequency': 'Гц',
            'sideband_suppression': 'дБ',
            'spectral_purity': '%',
            'insertion_loss': 'дБ',
            'excess_loss': 'дБ',
            'pdl': 'дБ',
            'isolation': 'дБ',
            'bandwidth': 'Гц',
            'resolution_bandwidth': 'нм',
            'sensitivity': 'дБм',
            'dynamic_range': 'дБ',
            'noise_figure': 'дБ',
            'saturation_power': 'дБм',
            'gain_compression': '',
            'reflection': 'дБ',
            'accuracy': '',
            'linearity_error': '',
            'calibration_factor': '',
            'response_time': 'с',
            'dead_time': 'с',
            'jitter': 'с',
            'recovery_time': 'с',
            'dark_count_rate': 'Гц',
            'quantum_efficiency': '%',
            'afterpulse_prob': '',
            'cross_talk': '',
            'excess_noise_factor': '',
            'modulation_depth': '',
            'temperature_coefficient': '',
            'resolution': 'дБ',
            'min_attenuation': 'дБ',
            'max_attenuation': 'дБ',
            'wavelength_dependence': '',
            'polarization_dependence': '',
            'directivity': 'дБ',
            'return_loss': 'дБ',
            'max_power': 'дБм',
            'gate_width': 'с',
            'gate_frequency': 'Гц',
            'timing_resolution': 'с',
            'photon_resolution': '',
            'coincidence_window': 'с',
        }
        # сначала ищем точное совпадение
        if param_name in units_map:
            return units_map[param_name]
        # затем по ключевым словам
        for key, unit in units_map.items():
            if key in param_name:
                return unit
        return ""

    def update_component_label(self, component, label):
        component.label = label
        self.redraw_component(component)
        if hasattr(self, '_history_record'):
            self._history_record()

    def _clear_metrics_frame(self):
        for w in self.metrics_frame.winfo_children():
            if w != self.no_metrics_label:
                w.destroy()
        if self.no_metrics_label.winfo_exists():
            self.no_metrics_label.pack_forget()

    def update_metrics_display(self):
        self._refresh_lab_plots()
        if not self.selected_component or self.selected_component not in self.simulation_engine.components:
            self._clear_metrics_frame()
            self.no_metrics_label.pack(pady=50)
            self.current_metrics_comp = None
            self.metric_labels.clear()
            return
        comp = self.simulation_engine.components[self.selected_component]
        metrics = comp.get_performance_metrics()
        active_names = {name for name, values in metrics.items() if values}
        if self.current_metrics_comp == comp.id and active_names == set(self.metric_labels) and self.metric_labels:
            for metric_name, values in metrics.items():
                if values and metric_name in self.metric_labels:
                    last_val = values[-1]
                    formatted = self.format_metric_value(metric_name, last_val)
                    self.metric_labels[metric_name]['value'].config(text=formatted)
            return
        self._clear_metrics_frame()
        self.current_metrics_comp = comp.id
        self.metric_labels.clear()
        title_frame = tk.Frame(self.metrics_frame, bg="#1C212C")
        title_frame.pack(fill=tk.X, pady=(0, 10))
        tk.Label(title_frame, text=f"Метрики: {comp.type}", bg="#1C212C", fg="#FFFFFF",
                 font=("Segoe UI", 12, "bold")).pack(pady=10)
        if not active_names:
            tk.Label(self.metrics_frame, text="Нет данных метрик", bg="#0F1218", fg="#7D869B").pack(pady=50)
            return
        main_frame = tk.Frame(self.metrics_frame, bg="#0F1218")
        main_frame.pack(fill=tk.X, padx=10)
        row = 0
        for metric_name, values in metrics.items():
            if not values: continue
            last_val = values[-1]
            formatted = self.format_metric_value(metric_name, last_val)
            units = self.get_metric_units(metric_name)
            mf = tk.Frame(main_frame, bg="#0F1218")
            mf.grid(row=row, column=0, sticky='ew', pady=2)
            tk.Label(mf, text=metric_name.replace('_', ' ').title(),
                     bg="#0F1218", fg="#C9D1E0", font=("Segoe UI", 9), anchor='w', width=25).pack(side=tk.LEFT)
            val_label = tk.Label(mf, text=formatted, bg="#0F1218", fg="#34D399", font=("Segoe UI", 9, "bold"))
            val_label.pack(side=tk.LEFT, padx=(10, 5))
            if units:
                tk.Label(mf, text=units, bg="#0F1218", fg="#7D869B", font=("Segoe UI", 8)).pack(side=tk.LEFT)
            self.metric_labels[metric_name] = {'value': val_label}
            row += 1

    def _show_lab_plot(self, fig, title, save_callback=None):
        self.dirty_metrics = True
        self._refresh_lab_plots()
        self._show_plot(fig, title, save_callback)

    def _refresh_lab_plots(self):
        manager = getattr(self, 'lab_manager', None)
        if manager is None or not hasattr(self, 'lab_plots_frame'):
            return
        lab = manager.current_lab_work
        plots = manager.lab_data.get(lab, {}).get('plots', {})
        signature = (lab, tuple((key, id(fig)) for key, fig in plots.items()))
        if signature == self._lab_plots_signature:
            return
        self._lab_plots_signature = signature
        for widget in self.lab_plots_frame.winfo_children():
            widget.destroy()
        if not plots:
            return
        tk.Label(self.lab_plots_frame, text=f"Графики ЛР{lab}", bg="#0F1218",
                 fg="#C9D1E0", font=("Segoe UI", 10, "bold"), anchor='w').pack(fill=tk.X, pady=(0, 4))
        for key, fig in plots.items():
            title = fig.axes[0].get_title() if fig.axes else key
            title = title or key
            button = ModernButton(
                self.lab_plots_frame, text=title, width=260, height=36,
                font_size=11, fg="#D4DCE8", hover_border="#5B8CFF",
                command=lambda f=fig, t=title: self._show_plot(
                    f, t, lambda: manager._save_plot(f, t)),
            )
            button.pack(fill=tk.X, pady=(2, 8))
            button.bind('<Configure>', lambda event, b=button: b._rebuild(event.width), add='+')

    def format_metric_value(self, metric_name, value):
        try:
            if isinstance(value, (int, float)):
                if abs(value) >= 1e6 or (abs(value) <= 1e-3 and value != 0):
                    return f"{value:.2e}"
                if abs(value) >= 1000:
                    return f"{value:.0f}"
                elif abs(value) >= 1:
                    return f"{value:.2f}"
                else:
                    return f"{value:.4f}"
            return str(value)
        except Exception:
            logger.debug("Не удалось отформатировать метрику %r", value, exc_info=True)
            return str(value)

    def get_metric_units(self, metric_name):
        units_map = {
            'power': 'Вт', 'wavelength': 'м', 'frequency': 'Гц', 'count_rate': 'Гц',
            'attenuation': 'дБ', 'phase': 'рад', 'voltage': 'В', 'time': 'с',
            'length': 'м', 'temperature': '°C', 'efficiency': '%', 'probability': '', 'ratio': ''
        }
        for key, unit in units_map.items():
            if key in metric_name.lower():
                return unit
        return ""

    def update_simulation_time(self):
        if not self.sim_time_label.winfo_exists(): return
        self.sim_time_label.config(text=f"{self.simulation_engine.simulation_time:.3f} с")
        self.step_label.config(text=str(self.simulation_engine.system_metrics.get('simulation_steps', 0)))

    def update_memory_usage(self):
        try:
            import psutil
            mem = psutil.Process().memory_info().rss / 1024 / 1024
            if self.memory_label.winfo_exists():
                self.memory_label.config(text=f"Память: {mem:.1f} МБ")
        except ImportError:
            if self.memory_label.winfo_exists():
                self.memory_label.config(text="Память: psutil не установлен")

    def update_simulation_info(self, data):
        if not self.simulation_info_text.winfo_exists(): return
        info = f"Время симуляции: {data.get('time', 0):.3f} с\n"
        info += f"Шаг: {data.get('step', 0)}\n"
        info += f"Коэффициент реального времени: {data.get('real_time_factor', 0):.2f}x\n\n"
        info += "Активные компоненты:\n"
        for cid, comp in self.simulation_engine.components.items():
            if comp.parameters.get('enabled', True):
                info += f"  • {comp.type} ({cid})\n"
        self.simulation_info_text.config(state=tk.NORMAL)
        self.simulation_info_text.delete(1.0, tk.END)
        self.simulation_info_text.insert(1.0, info)
        self.simulation_info_text.config(state=tk.DISABLED)

    def update_system_metrics(self):
        metrics = self.simulation_engine.get_system_metrics()
        for key, label in self.system_metrics_labels.items():
            val = metrics.get(key, 0)
            if key == 'real_time_factor':
                label.config(text=f"{val:.2f}x")
            else:
                label.config(text=str(val))

    def clear_cache(self):
        self.simulation_engine.clear_performance_data()
        for comp in self.simulation_engine.components.values():
            comp.clear_metrics()
        self.update_metrics_display()
        self.status_message.config(text="Кэш очищен")
