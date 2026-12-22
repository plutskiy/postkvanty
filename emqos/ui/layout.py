"""Меню, панели и базовая компоновка главного окна."""

import tkinter as tk
from tkinter import BooleanVar, messagebox, ttk

from emqos.components.active import OpticalAmplifierComponent, PhaseModulatorComponent
from emqos.components.detector import SPDComponent
from emqos.components.fiber import FiberComponent
from emqos.components.instruments import PowerMeterComponent, SpectrumAnalyzerComponent
from emqos.components.laser import LaserComponent
from emqos.components.passive import (
    AttenuatorComponent,
    BeamSplitterComponent,
    CirculatorComponent,
    FaradayMirrorComponent,
)
from emqos.ui.widgets import ModernButton, ModernIconButton, make_icon_photo


class ApplicationLayout:
    """Меню, панели и базовая компоновка главного окна."""

    def setup_styles(self):
        bg, surface, raised = '#0F1218', '#1C212C', '#2A3140'
        text, muted, accent, accent_hi = '#C9D1E0', '#7D869B', '#5B8CFF', '#7AA2FF'
        font = ('Segoe UI', 10)
        self.root.tk_setPalette(background=bg, foreground=text,
                                activeBackground=raised, activeForeground='#FFFFFF')
        self.root.option_add('*Font', font)
        self.root.option_add('*Menu.Font', font)
        self.root.option_add('*Menu.relief', 'flat')
        self.root.option_add('*Menu.activeBackground', accent)
        self.root.option_add('*Menu.activeForeground', '#FFFFFF')
        self.root.option_add('*Menu.borderWidth', 0)
        self._enable_dark_titlebar()
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('.', font=font, background=bg, foreground=text, bordercolor=raised,
                        lightcolor=bg, darkcolor=bg, focuscolor=accent, troughcolor=bg)
        style.configure('TFrame', background=bg)
        style.configure('TLabel', background=bg, foreground=text)
        style.configure('TLabelframe', background=bg, bordercolor=raised, relief='solid', borderwidth=1)
        style.configure('TLabelframe.Label', background=bg, foreground=muted, font=('Segoe UI Semibold', 9))
        style.configure('TButton', background=surface, foreground=text, borderwidth=0, padding=(12, 6),
                        focusthickness=0)
        style.map('TButton', background=[('active', raised), ('pressed', accent)],
                  foreground=[('active', '#FFFFFF')])
        style.configure('Accent.TButton', background=accent, foreground='#FFFFFF')
        style.map('Accent.TButton', background=[('active', accent_hi), ('pressed', accent)])
        for name in ('TEntry', 'TSpinbox', 'TCombobox'):
            style.configure(name, fieldbackground=surface, foreground=text, insertcolor=text,
                            bordercolor=raised, padding=5, arrowcolor=muted, arrowsize=14)
            style.map(name, bordercolor=[('focus', accent)], fieldbackground=[('readonly', surface)])
        self.root.option_add('*TCombobox*Listbox.background', surface)
        self.root.option_add('*TCombobox*Listbox.foreground', text)
        self.root.option_add('*TCombobox*Listbox.selectBackground', accent)
        style.configure('TCheckbutton', background=bg, foreground=text)
        style.configure('TRadiobutton', background=bg, foreground=text)
        style.map('TCheckbutton', background=[('active', bg)], indicatorcolor=[('selected', accent)])
        style.map('TRadiobutton', background=[('active', bg)], indicatorcolor=[('selected', accent)])
        style.configure('TSeparator', background=raised)
        style.configure('TNotebook', background=bg, borderwidth=0, tabmargins=(0, 0, 0, 0))
        style.configure('TNotebook.Tab', background=bg, foreground=muted, padding=(14, 8),
                        borderwidth=0, focusthickness=0, focuscolor=surface)
        style.map('TNotebook.Tab', background=[('selected', surface)],
                  foreground=[('selected', '#FFFFFF'), ('active', text)])
        style.configure('Treeview', background=surface, fieldbackground=surface, foreground=text,
                        rowheight=26, borderwidth=0)
        style.configure('Treeview.Heading', background=bg, foreground=muted, relief='flat',
                        padding=(8, 6), font=('Segoe UI Semibold', 9))
        style.map('Treeview', background=[('selected', accent)], foreground=[('selected', '#FFFFFF')])
        style.map('Treeview.Heading', background=[('active', surface)])
        for orient in ('Vertical', 'Horizontal'):
            style.configure(f'{orient}.TScrollbar', background=raised, troughcolor=bg, borderwidth=0,
                            arrowsize=0, relief='flat', gripcount=0)
            style.map(f'{orient}.TScrollbar', background=[('active', muted)])
        style.configure('TProgressbar', background=accent, troughcolor=surface, borderwidth=0,
                        thickness=6)
        style.configure('TPanedwindow', background=bg)
        style.configure('Sash', sashthickness=6, background=bg)

    def _enable_dark_titlebar(self):
        """Тёмная системная шапка окна на Windows 10/11 (без эффекта на других ОС)."""
        try:
            import ctypes
            self.root.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            value = ctypes.c_int(1)
            for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (новые/старые сборки)
                if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value), 4) == 0:
                    break
        except (AttributeError, OSError, ImportError):
            pass


    def create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Файл", menu=file_menu)
        file_menu.add_command(label="Новый проект", command=self.new_project, accelerator="Ctrl+N")
        file_menu.add_command(label="Открыть проект", command=self.open_project, accelerator="Ctrl+O")
        file_menu.add_command(label="Сохранить проект", command=self.save_project, accelerator="Ctrl+S")
        file_menu.add_separator()
        file_menu.add_command(label="Экспорт данных", command=self.export_data)
        file_menu.add_command(label="Экспорт отчета", command=self.export_report)
        file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.on_closing, accelerator="Alt+F4")
        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Правка", menu=edit_menu)
        edit_menu.add_command(label="Отменить", command=self.undo_scheme, accelerator="Cmd+Z")
        edit_menu.add_command(label="Повторить", command=self.redo_scheme, accelerator="Cmd+Shift+Z")
        
        sim_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Симуляция", menu=sim_menu)
        sim_menu.add_command(label="Запуск", command=self.start_simulation, accelerator="F5")
        sim_menu.add_command(label="Пауза", command=self.pause_simulation, accelerator="F6")
        sim_menu.add_command(label="Стоп", command=self.stop_simulation, accelerator="F7")
        sim_menu.add_separator()
        sim_menu.add_command(label="Сброс", command=self.reset_simulation)
        sim_menu.add_separator()
        sim_menu.add_command(label="Настройки симуляции", command=self.simulation_settings)
        
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Вид", menu=view_menu)
        self._grid_var = BooleanVar(value=True)
        self._anim_var = BooleanVar(value=True)
        self._grad_var = BooleanVar(value=True)
        view_menu.add_checkbutton(label="Сетка", variable=self._grid_var, command=self.toggle_grid)
        view_menu.add_checkbutton(label="Анимация импульсов", variable=self._anim_var, command=self.toggle_animation)
        view_menu.add_checkbutton(label="Градиент мощности", variable=self._grad_var, command=self.toggle_power_gradient)
        view_menu.add_separator()
        view_menu.add_command(label="Центрировать схему", command=self.center_scheme)
        view_menu.add_command(label="Увеличить", command=self.zoom_in)
        view_menu.add_command(label="Уменьшить", command=self.zoom_out)
        
        lab_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Лабораторные работы", menu=lab_menu)
        lab_menu.add_command(label="ЛР1: Характеристики SPD", command=lambda: self.start_lab_work(1))
        lab_menu.add_command(label="ЛР2: Интерферометр Маха-Цендера", command=lambda: self.start_lab_work(2))
        lab_menu.add_command(label="ЛР3: Оптическая рефлектометрия", command=lambda: self.start_lab_work(3))
        lab_menu.add_command(label="ЛР4: Квантовая криптография (BB84)", command=lambda: self.start_lab_work(4))
        lab_menu.add_separator()
        lab_menu.add_command(label="Сбросить схему к заготовке", command=self.reset_lab_scheme)
        lab_menu.add_command(label="Данные студента…", command=self.show_student_overlay)
        lab_menu.add_command(label="Менеджер лабораторных работ", command=self.show_lab_manager)
        
        analysis_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Анализ", menu=analysis_menu)
        analysis_menu.add_command(label="Метрики компонентов", command=self.show_component_metrics)
        analysis_menu.add_command(label="Системные метрики", command=self.show_system_metrics)
        analysis_menu.add_command(label="Анализатор спектра", command=self.show_spectrum_analyzer)
        analysis_menu.add_command(label="Осциллограф", command=self.show_oscilloscope)
        analysis_menu.add_separator()
        analysis_menu.add_command(label="Анализ данных", command=self.show_data_analysis)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Справка", menu=help_menu)
        help_menu.add_command(label="Документация", command=self.show_documentation)
        help_menu.add_command(label="О программе", command=self.show_about)
        
        self.root.bind('<Control-n>', lambda e: self.new_project())
        self.root.bind('<Control-o>', lambda e: self.open_project())
        self.root.bind('<Control-s>', lambda e: self.save_project())
        self.root.bind('<F5>', lambda e: self.start_simulation())
        self.root.bind('<F6>', lambda e: self.pause_simulation())
        self.root.bind('<F7>', lambda e: self.stop_simulation())
        self.root.bind('<Command-z>', self.undo_scheme)
        self.root.bind('<Command-Shift-z>', self.redo_scheme)
        self.root.bind('<Command-Shift-Z>', self.redo_scheme)
        self.root.bind('<Control-z>', self.undo_scheme)
        self.root.bind('<Control-Shift-z>', self.redo_scheme)
        self.root.bind('<Control-Shift-Z>', self.redo_scheme)

    def create_toolbar(self):
        bar_outer = tk.Frame(self.root, bg="#2A3140")
        bar_outer.pack(side=tk.TOP, fill=tk.X)
        toolbar_frame = ttk.Frame(bar_outer, padding=(10, 7))
        toolbar_frame.pack(side=tk.TOP, fill=tk.X, pady=(0, 1))
        col = 0

        def add_group_separator():
            nonlocal col
            tk.Frame(toolbar_frame, bg="#2A3140", width=1, height=24).grid(
                row=0, column=col, padx=10, pady=2
            )
            col += 1

        def add_button(icon_name, tooltip, command, **kwargs):
            nonlocal col
            self.create_toolbar_button(toolbar_frame, icon_name, tooltip, command, 0, col, **kwargs)
            col += 1

        # Проект
        add_button("new", "Новый проект (Ctrl+N)", self.new_project)
        add_button("open", "Открыть проект (Ctrl+O)", self.open_project)
        add_button("save", "Сохранить проект (Ctrl+S)", self.save_project)
        add_group_separator()
        # Управление симуляцией
        add_button("play", "Запуск (F5)", self.start_simulation,
                   icon_color="#34D399", hover_icon_color="#6EE7B7",
                   fill="#122822", hover_fill="#193A31", press_fill="#214E42",
                   border="#1E4A3E", hover_border="#34D399")
        add_button("pause", "Пауза (F6)", self.pause_simulation,
                   icon_color="#FB923C", hover_icon_color="#FDBA74",
                   fill="#2B1F14", hover_fill="#3B2A1A", press_fill="#4D3721",
                   border="#4F351E", hover_border="#FB923C")
        add_button("stop", "Стоп (F7)", self.stop_simulation,
                   icon_color="#F87171", hover_icon_color="#FCA5A5",
                   fill="#2B161A", hover_fill="#3B1E23", press_fill="#4F262D",
                   border="#4F262C", hover_border="#F87171")
        add_button("reset", "Сброс", self.reset_simulation)
        ttk.Label(toolbar_frame, text="Длительность, с:", foreground="#94A3B8").grid(
            row=0, column=col, padx=(12, 4)
        )
        col += 1
        self.sim_duration_var = tk.StringVar(value="10")
        ttk.Spinbox(toolbar_frame, from_=0.1, to=3600, increment=0.5, width=6,
                    textvariable=self.sim_duration_var).grid(row=0, column=col, padx=(0, 6))
        col += 1
        add_button("settings", "Настройки симуляции", self.simulation_settings)
        add_group_separator()
        # Вид
        add_button("zoom_in", "Увеличить", self.zoom_in)
        add_button("zoom_out", "Уменьшить", self.zoom_out)
        add_button("center", "Центрировать схему", self.center_scheme)
        add_group_separator()
        # Лабораторные работы
        add_button("lab", "Менеджер лабораторных работ", self.show_lab_manager,
                   icon_color="#7AA2FF", hover_icon_color="#A5BFFF",
                   fill="#172136", hover_fill="#1F2F4D", press_fill="#283C63",
                   border="#293C63", hover_border="#5B8CFF")
        add_button("reset", "Сбросить схему лабораторной к заготовке", self.reset_lab_scheme)
        add_group_separator()
        # Индикаторы справа
        toolbar_frame.columnconfigure(col, weight=1)
        col += 1
        ttk.Label(toolbar_frame, text="t =", foreground="#7D869B").grid(row=0, column=col, padx=(0, 2))
        col += 1
        self.sim_time_label = ttk.Label(toolbar_frame, text="0.0 с", width=11,
                                        font=("Consolas", 11, "bold"), foreground="#F1F5F9")
        self.sim_time_label.grid(row=0, column=col)
        col += 1
        ttk.Label(toolbar_frame, text="шаг", foreground="#7D869B").grid(row=0, column=col, padx=(10, 2))
        col += 1
        self.step_label = ttk.Label(toolbar_frame, text="0", width=8,
                                    font=("Consolas", 11, "bold"), foreground="#F1F5F9")
        self.step_label.grid(row=0, column=col)
        col += 1
        self.progress_bar = ttk.Progressbar(toolbar_frame, length=120, mode='indeterminate')
        self.progress_bar.grid(row=0, column=col, padx=(15, 5))
        col += 1
        self.status_indicator = tk.Label(toolbar_frame, text="●", bg="#0F1218", fg="#34D399", font=("Segoe UI", 14))
        self.status_indicator.grid(row=0, column=col, padx=(5, 4))

    def get_simulation_duration(self):
        """Длительность запуска из поля на панели инструментов (с проверкой ввода)."""
        try:
            value = float(self.sim_duration_var.get().replace(',', '.'))
        except (ValueError, tk.TclError):
            raise ValueError("Длительность симуляции должна быть числом")
        if value <= 0:
            raise ValueError("Длительность симуляции должна быть положительной")
        return value

    def create_toolbar_button(self, parent, icon_name, tooltip, command, row, column, **style_kwargs):
        btn = ModernIconButton(parent, icon_name=icon_name, command=command, **style_kwargs)
        btn.grid(row=row, column=column, padx=3)

        def on_enter(event):
            tw = tk.Toplevel()
            tw.wm_overrideredirect(True)
            tw.wm_geometry(f"+{event.x_root+10}+{event.y_root+14}")
            tk.Label(tw, text=tooltip, bg="#252D3D", fg="#F1F5F9", font=("Segoe UI", 9),
                     padx=8, pady=4, highlightbackground="#475569", highlightthickness=1).pack()
            _aid = self._tracked_after(tw, 2000, lambda w=tw: self._safe_destroy(w))
            event.widget.tooltip_window = tw
            event.widget.tooltip_after_id = _aid

        def on_leave(event):
            tid = getattr(event.widget, 'tooltip_after_id', None)
            if tid is not None:
                try:
                    event.widget.after_cancel(tid)
                except tk.TclError:
                    pass
                try:
                    self._global_after_ids.remove(tid)
                except (ValueError, AttributeError):
                    pass
                try:
                    del event.widget.tooltip_after_id
                except AttributeError:
                    pass
            if hasattr(event.widget, 'tooltip_window'):
                try:
                    event.widget.tooltip_window.destroy()
                except tk.TclError:
                    pass
                try:
                    del event.widget.tooltip_window
                except AttributeError:
                    pass

        btn.bind("<Enter>", on_enter, add="+")
        btn.bind("<Leave>", on_leave, add="+")
        return btn

    def create_main_panels(self):
        main_paned = ttk.Panedwindow(self.root, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=(0, 5))
        main_paned.add(self.create_components_panel(), weight=0)
        # Центр: схема сверху, сводка показаний приборов снизу
        center = ttk.Panedwindow(main_paned, orient=tk.VERTICAL)
        self.center_paned = center
        workspace = self.create_workspace_panel()
        center.add(workspace, weight=4)
        center.add(self.create_readouts_panel(center), weight=1)
        main_paned.add(center, weight=1)
        main_paned.add(self.create_properties_panel(), weight=0)

    COMPONENT_CATEGORIES = (
        ("Источники", (("Лазер", LaserComponent),)),
        ("Пассивные элементы", (
            ("Оптическое волокно", FiberComponent),
            ("Светоделитель", BeamSplitterComponent),
            ("Поляр. светоделитель", lambda cid, x, y: BeamSplitterComponent(cid, x, y, polarizing=True)),
            ("Аттенюатор", AttenuatorComponent),
            ("Циркулятор", CirculatorComponent),
            ("Зеркало Фарадея", FaradayMirrorComponent),
        )),
        ("Активные элементы", (
            ("Фазовый модулятор", PhaseModulatorComponent),
            ("Оптический усилитель", OpticalAmplifierComponent),
        )),
        ("Детекторы и приборы", (
            ("Детектор SPD", SPDComponent),
            ("Измеритель мощности", PowerMeterComponent),
            ("Спектр. анализатор", SpectrumAnalyzerComponent),
        )),
    )
    CATEGORY_COLORS = {
        "Источники": "#F87171",
        "Пассивные элементы": "#5B8CFF",
        "Активные элементы": "#A78BFA",
        "Детекторы и приборы": "#34D399",
    }
    LAB_SHORTCUTS = (
        (1, "ЛР1", "Детектор SPD"),
        (2, "ЛР2", "Интерферометр М–Ц"),
        (3, "ЛР3", "Рефлектометрия OTDR"),
        (4, "ЛР4", "Протокол BB84"),
    )

    def create_components_panel(self):
        frame = ttk.Frame(self.root, width=228)
        # --- Лабораторные работы (быстрый запуск) ---
        labs = ttk.LabelFrame(frame, text="Лабораторные работы", padding=8)
        labs.pack(side=tk.BOTTOM, fill=tk.X, pady=(8, 0))
        for number, badge, caption in self.LAB_SHORTCUTS:
            btn = ModernButton(
                labs, text=caption, badge=badge, badge_color="#5B8CFF",
                width=206, height=32, radius=7,
                fill="#161C28", hover_fill="#1E283B", press_fill="#26344E",
                border="#253044", hover_border="#5B8CFF",
                command=lambda n=number: self.start_lab_work(n),
            )
            btn.pack(fill=tk.X, pady=2)
        # --- Библиотека компонентов с поиском ---
        library = ttk.LabelFrame(frame, text="Компоненты", padding=8)
        library.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        search_row = ttk.Frame(library)
        search_row.pack(fill=tk.X, pady=(0, 6))
        self._search_icon_img = make_icon_photo("search", size=15, color="#7D869B", bg="#0F1218")
        tk.Label(search_row, image=self._search_icon_img, bg="#0F1218", bd=0).pack(side=tk.LEFT, padx=(0, 6))
        self.component_filter_var = tk.StringVar()
        ttk.Entry(search_row, textvariable=self.component_filter_var).pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.component_filter_var.trace_add('write', lambda *_: self._render_component_buttons())
        self.component_list_frame = ttk.Frame(library)
        self.component_list_frame.pack(fill=tk.BOTH, expand=True)
        self._render_component_buttons()
        return frame

    def _render_component_buttons(self):
        for child in self.component_list_frame.winfo_children():
            child.destroy()
        needle = self.component_filter_var.get().strip().lower()
        for category, items in self.COMPONENT_CATEGORIES:
            visible = [(n, c) for n, c in items if needle in n.lower() or needle in category.lower()]
            if not visible:
                continue
            dot_color = self.CATEGORY_COLORS.get(category, "#5B8CFF")
            tk.Label(self.component_list_frame, text=category.upper(), bg="#0F1218", fg="#7D869B",
                     font=("Segoe UI Semibold", 8), anchor='w').pack(fill=tk.X, pady=(8, 3))
            for name, comp_class in visible:
                btn = ModernButton(
                    self.component_list_frame, text=name, accent_dot=dot_color,
                    width=206, height=30, radius=7,
                    command=lambda c=comp_class: self.add_component(c),
                )
                btn.pack(fill=tk.X, pady=2)

    def create_workspace_panel(self):
        frame = ttk.Frame(self.root)
        self.canvas = tk.Canvas(frame, bg="#0F1218", highlightthickness=0)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.canvas.yview)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        self._update_scroll_region()
        return frame

    def create_properties_panel(self):
        notebook = ttk.Notebook(self.root, width=360)
        self.right_notebook = notebook
        lab_frame = ttk.Frame(notebook)
        self.create_lab_guide_tab(lab_frame)
        notebook.add(lab_frame, text="Ход работы")
        props_frame = ttk.Frame(notebook)
        self.create_properties_tab(props_frame)
        notebook.add(props_frame, text="Свойства")
        metrics_frame = ttk.Frame(notebook)
        self.create_metrics_tab(metrics_frame)
        notebook.add(metrics_frame, text="Метрики")
        analysis_frame = ttk.Frame(notebook)
        self.create_analysis_tab(analysis_frame)
        notebook.add(analysis_frame, text="Анализ")
        system_frame = ttk.Frame(notebook)
        self.create_system_tab(system_frame)
        notebook.add(system_frame, text="Система")
        return notebook

    def create_status_bar(self):
        status_outer = tk.Frame(self.root, bg="#2A3140")
        status_outer.pack(side=tk.BOTTOM, fill=tk.X)
        self.status_bar = tk.Frame(status_outer, bg="#161A22", height=28)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X, pady=(1, 0))
        self.status_message = tk.Label(self.status_bar, text="Готов", bg="#161A22", fg="#C9D1E0",
                                       font=("Segoe UI", 9), anchor='w')
        self.status_message.pack(side=tk.LEFT, padx=12, pady=4)
        info_frame = tk.Frame(self.status_bar, bg="#161A22")
        info_frame.pack(side=tk.RIGHT, padx=12, pady=4)
        self.mouse_coords = tk.Label(info_frame, text="x:0, y:0", bg="#161A22", fg="#7D869B",
                                     font=("Consolas", 9))
        self.mouse_coords.pack(side=tk.LEFT, padx=6)
        tk.Frame(info_frame, bg="#2A3140", width=1, height=14).pack(side=tk.LEFT, padx=4)
        self.zoom_label = tk.Label(info_frame, text="100%", bg="#161A22", fg="#7D869B",
                                   font=("Consolas", 9))
        self.zoom_label.pack(side=tk.LEFT, padx=6)
        tk.Frame(info_frame, bg="#2A3140", width=1, height=14).pack(side=tk.LEFT, padx=4)
        self.fps_label = tk.Label(info_frame, text="FPS: -", bg="#161A22", fg="#7D869B",
                                  font=("Consolas", 9))
        self.fps_label.pack(side=tk.LEFT, padx=6)
        tk.Frame(info_frame, bg="#2A3140", width=1, height=14).pack(side=tk.LEFT, padx=4)
        self.student_label = tk.Label(
            info_frame, text="Студент не указан", bg="#161A22", fg="#7D869B",
            font=("Segoe UI", 9), cursor="hand2"
        )
        self.student_label.pack(side=tk.LEFT, padx=6)
        self.student_label.bind("<Button-1>", lambda _e: self.show_student_overlay())

    def show_documentation(self):
        messagebox.showinfo("Документация", "Руководство пользователя доступно в репозитории проекта.")

    def show_about(self):
        body, close = self.open_inline_modal("О программе", max_width=420, max_height=290)
        tk.Label(body, text="EMQOS 4.0", font=("Segoe UI", 24, "bold"),
                 bg="#0F1218", fg="#5B8CFF").pack(pady=(24, 8))
        tk.Label(body, text="Модернизированный симулятор оптических схем\n\nВерсия 4.0 (исправленная)\n\n© 2026",
                 bg="#0F1218", fg="#C9D1E0", justify=tk.CENTER).pack()
        ModernButton(body, text="Закрыть", command=close,
                     width=130, height=34, radius=7, anchor="center", bold=True,
                     fill="#4F7DF0", hover_fill="#5B8CFF", press_fill="#3E6AD8",
                     border="#5B8CFF", hover_border="#7AA2FF", fg="#FFFFFF").pack(pady=18)
