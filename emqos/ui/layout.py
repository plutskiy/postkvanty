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
)


class ApplicationLayout:
    """Меню, панели и базовая компоновка главного окна."""

    def setup_styles(self):
        self.root.tk_setPalette(background='#1A202C', foreground='#CBD5E0',
                                activeBackground='#2D3748', activeForeground='#FFFFFF')
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TFrame', background='#1A202C')
        style.configure('TLabelframe', background='#1A202C', foreground='#CBD5E0')
        style.configure('TLabelframe.Label', background='#1A202C', foreground='#CBD5E0')
        style.configure('TLabel', background='#1A202C', foreground='#CBD5E0')
        style.configure('TButton', background='#2D3748', foreground='#CBD5E0')
        style.configure('TEntry', fieldbackground='#2D3748', foreground='#CBD5E0')
        style.configure('TCombobox', fieldbackground='#2D3748', foreground='#CBD5E0')
        style.configure('TCheckbutton', background='#1A202C', foreground='#CBD5E0')
        style.configure('TRadiobutton', background='#1A202C', foreground='#CBD5E0')
        style.configure('TNotebook', background='#1A202C')
        style.configure('TNotebook.Tab', background='#2D3748', foreground='#CBD5E0')
        style.map('TNotebook.Tab', background=[('selected', '#4A5568')])
        style.configure('Treeview', background='#2D3748', fieldbackground='#2D3748', foreground='#CBD5E0', rowheight=22)
        style.configure('Treeview.Heading', background='#4A5568', foreground='#FFFFFF')
        style.map('Treeview', background=[('selected', '#4299E1')], foreground=[('selected', '#FFFFFF')])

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

    def create_toolbar(self):
        toolbar_frame = ttk.Frame(self.root)
        toolbar_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
        col = 0

        def add_group_separator():
            nonlocal col
            ttk.Separator(toolbar_frame, orient=tk.VERTICAL).grid(row=0, column=col, padx=8, sticky='ns')
            col += 1

        def add_button(text, tooltip, command, **kwargs):
            nonlocal col
            self.create_toolbar_button(toolbar_frame, text, tooltip, command, 0, col, **kwargs)
            col += 1

        # Проект
        add_button("🗋", "Новый проект (Ctrl+N)", self.new_project)
        add_button("📂", "Открыть проект (Ctrl+O)", self.open_project)
        add_button("💾", "Сохранить проект (Ctrl+S)", self.save_project)
        add_group_separator()
        # Управление симуляцией
        add_button("▶", "Запуск (F5)", self.start_simulation, fg="#48BB78")
        add_button("⏸", "Пауза (F6)", self.pause_simulation, fg="#ED8936")
        add_button("⏹", "Стоп (F7)", self.stop_simulation, fg="#F56565")
        add_button("↻", "Сброс", self.reset_simulation)
        ttk.Label(toolbar_frame, text="Длительность, с:").grid(row=0, column=col, padx=(10, 3))
        col += 1
        self.sim_duration_var = tk.StringVar(value="10")
        ttk.Spinbox(toolbar_frame, from_=0.1, to=3600, increment=0.5, width=7,
                    textvariable=self.sim_duration_var).grid(row=0, column=col, padx=(0, 4))
        col += 1
        add_button("⚙", "Настройки симуляции", self.simulation_settings)
        add_group_separator()
        # Вид
        add_button("⊕", "Увеличить", self.zoom_in)
        add_button("⊖", "Уменьшить", self.zoom_out)
        add_button("⊞", "Центрировать схему", self.center_scheme)
        add_group_separator()
        # Лабораторные работы
        add_button("🧪", "Менеджер лабораторных работ", self.show_lab_manager)
        add_group_separator()
        # Индикаторы справа
        toolbar_frame.columnconfigure(col, weight=1)
        col += 1
        ttk.Label(toolbar_frame, text="t =").grid(row=0, column=col, padx=(0, 2))
        col += 1
        self.sim_time_label = ttk.Label(toolbar_frame, text="0.0 с", width=11,
                                        font=("Consolas", 11, "bold"))
        self.sim_time_label.grid(row=0, column=col)
        col += 1
        ttk.Label(toolbar_frame, text="шаг").grid(row=0, column=col, padx=(10, 2))
        col += 1
        self.step_label = ttk.Label(toolbar_frame, text="0", width=8, font=("Consolas", 11, "bold"))
        self.step_label.grid(row=0, column=col)
        col += 1
        self.progress_bar = ttk.Progressbar(toolbar_frame, length=120, mode='indeterminate')
        self.progress_bar.grid(row=0, column=col, padx=(15, 5))
        col += 1
        self.status_indicator = tk.Label(toolbar_frame, text="●", fg="#48BB78", font=("Arial", 14))
        self.status_indicator.grid(row=0, column=col, padx=(5, 10))

    def get_simulation_duration(self):
        """Длительность запуска из поля на панели инструментов (с проверкой ввода)."""
        try:
            value = float(self.sim_duration_var.get().replace(',', '.'))
        except (ValueError, tk.TclError):
            raise ValueError("Длительность симуляции должна быть числом")
        if value <= 0:
            raise ValueError("Длительность симуляции должна быть положительной")
        return value

    def create_toolbar_button(self, parent, text, tooltip, command, row, column, fg="#CBD5E0"):
        btn = tk.Button(
            parent, text=text, command=command,
            bg="#2D3748", fg=fg, bd=0, activebackground="#4A5568",
            font=("Arial", 11, "bold"), width=3, height=1
        )
        btn.grid(row=row, column=column, padx=2)

        # Объединённый обработчик наведения мыши
        def on_enter(event):
            # Изменение цвета кнопки
            event.widget.config(bg="#4A5568")
            # Показ всплывающей подсказки
            tw = tk.Toplevel()
            tw.wm_overrideredirect(True)
            tw.wm_geometry(f"+{event.x_root+10}+{event.y_root+10}")
            tk.Label(tw, text=tooltip, bg="#4A5568", fg="#FFFFFF", padx=5, pady=2).pack()
            # Планируем автозакрытие через 2 с с отслеживанием id
            _aid = self._tracked_after(tw, 2000, lambda w=tw: self._safe_destroy(w))
            # Сохраняем ссылку на окно подсказки и id отложенного вызова
            event.widget.tooltip_window = tw
            event.widget.tooltip_after_id = _aid

        def on_leave(event):
            event.widget.config(bg="#2D3748")
            # Отменяем отложенное закрытие подсказки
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
            # Уничтожаем подсказку, если она ещё существует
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
    LAB_SHORTCUTS = (
        (1, "ЛР1  Детектор SPD"),
        (2, "ЛР2  Интерферометр М–Ц"),
        (3, "ЛР3  Рефлектометрия OTDR"),
        (4, "ЛР4  Протокол BB84"),
    )

    def create_components_panel(self):
        frame = ttk.Frame(self.root, width=210)
        # --- Лабораторные работы (быстрый запуск) ---
        labs = ttk.LabelFrame(frame, text="Лабораторные работы", padding=6)
        labs.pack(side=tk.BOTTOM, fill=tk.X, pady=(8, 0))
        for number, caption in self.LAB_SHORTCUTS:
            tk.Button(labs, text=caption, anchor='w', bg="#2D3748", fg="#CBD5E0", bd=0, padx=8, pady=2,
                      activebackground="#4A5568", activeforeground="#FFFFFF",
                      command=lambda n=number: self.start_lab_work(n)).pack(fill=tk.X, pady=2)
        # --- Библиотека компонентов с поиском ---
        library = ttk.LabelFrame(frame, text="Компоненты", padding=6)
        library.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        search_row = ttk.Frame(library)
        search_row.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(search_row, text="🔍").pack(side=tk.LEFT)
        self.component_filter_var = tk.StringVar()
        ttk.Entry(search_row, textvariable=self.component_filter_var).pack(side=tk.LEFT, fill=tk.X,
                                                                           expand=True, padx=(4, 0))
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
            tk.Label(self.component_list_frame, text=category.upper(), bg="#1A202C", fg="#718096",
                     font=("Arial", 8, "bold"), anchor='w').pack(fill=tk.X, pady=(8, 2))
            for name, comp_class in visible:
                btn = tk.Button(self.component_list_frame, text=name, anchor='w', bd=0, padx=10, pady=4,
                                bg="#2D3748", fg="#CBD5E0", activebackground="#4A5568",
                                activeforeground="#FFFFFF",
                                command=lambda c=comp_class: self.add_component(c))
                btn.pack(fill=tk.X, pady=1)
                btn.bind("<Enter>", lambda e, b=btn: b.config(bg="#4A5568"))
                btn.bind("<Leave>", lambda e, b=btn: b.config(bg="#2D3748"))

    def create_workspace_panel(self):
        frame = ttk.Frame(self.root)
        self.canvas = tk.Canvas(frame, bg="#1A202C", highlightthickness=0)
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
        self.status_bar = tk.Frame(self.root, bg="#2D3748", height=25)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        self.status_message = tk.Label(self.status_bar, text="Готов", bg="#2D3748", fg="#CBD5E0", anchor='w')
        self.status_message.pack(side=tk.LEFT, padx=10)
        info_frame = tk.Frame(self.status_bar, bg="#2D3748")
        info_frame.pack(side=tk.RIGHT, padx=10)
        self.mouse_coords = tk.Label(info_frame, text="x:0, y:0", bg="#2D3748", fg="#718096")
        self.mouse_coords.pack(side=tk.LEFT, padx=5)
        ttk.Separator(info_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=5, fill=tk.Y)
        self.zoom_label = tk.Label(info_frame, text="100%", bg="#2D3748", fg="#718096")
        self.zoom_label.pack(side=tk.LEFT, padx=5)
        ttk.Separator(info_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=5, fill=tk.Y)
        self.fps_label = tk.Label(info_frame, text="FPS: -", bg="#2D3748", fg="#718096")
        self.fps_label.pack(side=tk.LEFT, padx=5)

    def show_documentation(self):
        messagebox.showinfo("Документация", "Руководство пользователя доступно в репозитории проекта.")

    def show_about(self):
        about = tk.Toplevel(self.root)
        about.title("О программе")
        about.geometry("500x400")
        about.configure(bg="#1A202C")
        tk.Label(about, text="EMQOS 4.0", font=("Arial", 24, "bold"), bg="#1A202C", fg="#4299E1").pack(pady=20)
        tk.Label(about, text="Модернизированный симулятор оптических схем\n\nВерсия 4.0 (исправленная)\n\n© 2026",
                 bg="#1A202C", fg="#CBD5E0", justify=tk.CENTER).pack()
        tk.Button(about, text="Закрыть", command=about.destroy, bg="#4299E1", fg="white").pack(pady=10)
