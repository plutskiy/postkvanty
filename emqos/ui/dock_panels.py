"""Док-панели: ход лабораторной работы, сводка показаний и встроенные модальные панели."""

import logging
import tkinter as tk
from tkinter import ttk

from emqos.ui.widgets import ModernButton
from emqos.ui.markdown_text import render_markdown

logger = logging.getLogger(__name__)

# Какая метрика считается «главной» для компонента (в порядке приоритета).
PRIMARY_METRICS = (
    "count_rate", "power_dbm", "output_power", "total_power",
    "peak_wavelength", "phase_shift", "input_power",
)
METRIC_CAPTIONS = {
    "count_rate": "Скорость счёта",
    "power_dbm": "Мощность",
    "output_power": "Вых. мощность",
    "total_power": "Полная мощность",
    "peak_wavelength": "Пик. длина волны",
    "phase_shift": "Фазовый сдвиг",
    "input_power": "Вх. мощность",
}
METRIC_UNITS = {
    "count_rate": "Гц", "power_dbm": "дБм", "output_power": "Вт",
    "total_power": "Вт", "peak_wavelength": "м", "phase_shift": "рад",
    "input_power": "Вт",
}
SECONDARY_METRICS = ("counts", "attenuation_db", "gain_db", "power_std")

COLOR_BG = "#0F1218"
COLOR_CARD = "#161B24"
COLOR_SURFACE = "#1C212C"
COLOR_BORDER = "#2A3140"
COLOR_TEXT = "#C9D1E0"
COLOR_OK = "#34D399"
COLOR_MUTED = "#7D869B"
COLOR_ACCENT = "#5B8CFF"


class DockPanels:
    """Ход лабораторной работы, сводка показаний и встроенные панели вместо отдельных окон."""

    # ---------- Встроенная модальная панель внутри главного окна ----------

    def open_inline_modal(self, title: str, fill: bool = False,
                          max_width: int = 500, max_height: int = 500,
                          on_close=None):
        """Открывает панель поверх рабочей области главного окна (без Toplevel)."""
        self._close_inline_modal()
        overlay = tk.Frame(self.root, bg="#0B0E14")
        overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
        overlay.lift()
        self._inline_modal = overlay

        card = tk.Frame(overlay, bg=COLOR_CARD, highlightbackground=COLOR_BORDER,
                        highlightthickness=1)
        if fill:
            card.place(relx=0.02, rely=0.02, relwidth=0.96, relheight=0.96)
        else:
            card.place(relx=0.5, rely=0.5, anchor="center", width=max_width, height=max_height)

        header = tk.Frame(card, bg="#1C2230", height=44)
        header.pack(side=tk.TOP, fill=tk.X)
        header.pack_propagate(False)
        tk.Label(header, text=title, bg="#1C2230", fg="#F1F5F9",
                 font=("Segoe UI Semibold", 11)).pack(side=tk.LEFT, padx=16)

        closed = [False]

        def close():
            if closed[0]:
                return
            closed[0] = True
            if on_close:
                try:
                    on_close()
                except Exception:
                    logger.debug("Ошибка в обработчике закрытия панели %r", title, exc_info=True)
            self._close_inline_modal()

        ModernButton(
            header, text="Закрыть", command=close,
            width=92, height=28, radius=6, anchor="center", font_size=9,
            bg="#1C2230", fill="#252D3D", hover_fill="#323C52", press_fill="#3E4A64",
            border="#384359", hover_border="#5B8CFF", fg="#E2E8F0",
        ).pack(side=tk.RIGHT, padx=12)

        tk.Frame(card, bg=COLOR_BORDER, height=1).pack(side=tk.TOP, fill=tk.X)

        body = tk.Frame(card, bg=COLOR_BG)
        body.pack(fill=tk.BOTH, expand=True)

        overlay.bind("<Escape>", lambda _e: close())
        overlay.focus_set()
        self._inline_modal_close = close
        return body, close

    def _close_inline_modal(self):
        overlay = getattr(self, "_inline_modal", None)
        if overlay is not None:
            try:
                if overlay.winfo_exists():
                    overlay.destroy()
            except tk.TclError:
                pass
        self._inline_modal = None
        self._inline_modal_close = None

    # ---------- Сводка показаний (нижняя док-панель) ----------

    def create_readouts_panel(self, parent):
        frame = ttk.LabelFrame(parent, text="Показания приборов (в реальном времени)", padding=4)
        columns = ("id", "type", "metric", "value", "extra")
        self.readouts_tree = ttk.Treeview(frame, columns=columns, show="headings", height=6,
                                          selectmode="browse")
        for col, title, width in (("id", "Компонент", 130), ("type", "Тип", 150),
                                  ("metric", "Параметр", 150), ("value", "Значение", 140),
                                  ("extra", "Дополнительно", 220)):
            self.readouts_tree.heading(col, text=title)
            self.readouts_tree.column(col, width=width, anchor="w")
        self.readouts_tree.tag_configure("selected_comp", foreground="#FBBF24")
        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.readouts_tree.yview)
        self.readouts_tree.configure(yscrollcommand=scroll.set)
        self.readouts_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.readouts_tree.bind("<<TreeviewSelect>>", self._on_readout_select)
        return frame

    def _on_readout_select(self, _event=None):
        selection = self.readouts_tree.selection()
        if selection and selection[0] in self.simulation_engine.components:
            self.select_component(selection[0])

    @staticmethod
    def _last_value(metrics, name):
        values = metrics.get(name)
        return values[-1] if values else None

    def _primary_readout(self, comp):
        """Возвращает (заголовок, значение-строка, дополнительно) для компонента."""
        try:
            metrics = comp.get_performance_metrics()
        except Exception:
            logger.debug("Метрики %s недоступны", comp.id, exc_info=True)
            return "—", "—", ""
        for name in PRIMARY_METRICS:
            value = self._last_value(metrics, name)
            if value is None:
                continue
            text = self.format_metric_value(name, value)
            unit = METRIC_UNITS.get(name, "")
            extra = []
            for sec in SECONDARY_METRICS:
                sec_val = self._last_value(metrics, sec)
                if sec_val is not None:
                    extra.append(f"{sec.replace('_', ' ')}: {self.format_metric_value(sec, sec_val)}")
            return METRIC_CAPTIONS.get(name, name), f"{text} {unit}".strip(), "; ".join(extra[:2])
        return "—", "нет данных", ""

    def update_readouts(self):
        tree = getattr(self, "readouts_tree", None)
        if tree is None or not tree.winfo_exists():
            return
        components = self.simulation_engine.components
        existing = set(tree.get_children())
        for stale in existing - set(components):
            tree.delete(stale)
        for cid, comp in components.items():
            metric, value, extra = self._primary_readout(comp)
            tags = ("selected_comp",) if cid == self.selected_component else ()
            values = (comp.label or cid, comp.type, metric, value, extra)
            if cid in existing:
                tree.item(cid, values=values, tags=tags)
            else:
                tree.insert("", tk.END, iid=cid, values=values, tags=tags)

    # ---------- Ход лабораторной работы (вкладка справа с подвкладками Шаги / Теория / Прогресс) ----------

    def create_lab_guide_tab(self, parent):
        self.lab_guide_title = tk.Label(parent, text="Лабораторная работа не выбрана", bg=COLOR_BG,
                                        fg="#FFFFFF", font=("Segoe UI", 11, "bold"),
                                        wraplength=330, justify=tk.LEFT, anchor="w")
        self.lab_guide_title.pack(fill=tk.X, padx=10, pady=(10, 2))
        self.lab_guide_progress = tk.Label(parent, text="Запустите ЛР из панели слева", bg=COLOR_BG,
                                           fg=COLOR_MUTED, anchor="w", font=("Segoe UI", 9))
        self.lab_guide_progress.pack(fill=tk.X, padx=10, pady=(0, 6))

        self.lab_sub_notebook = ttk.Notebook(parent)
        self.lab_sub_notebook.pack(fill=tk.BOTH, expand=True, padx=4, pady=(0, 4))

        # --- Подвкладка 1: Шаги ---
        steps_tab = ttk.Frame(self.lab_sub_notebook)
        self.lab_sub_notebook.add(steps_tab, text="Шаги")

        self.lab_steps_list = tk.Listbox(steps_tab, height=7, bg=COLOR_SURFACE, fg=COLOR_TEXT,
                                         selectbackground="#2A3140", activestyle="none",
                                         highlightthickness=0, bd=0, exportselection=False,
                                         font=("Segoe UI", 9))
        self.lab_steps_list.pack(fill=tk.X, padx=6, pady=(6, 8))
        self.lab_steps_list.bind("<<ListboxSelect>>", self._on_lab_step_select)

        buttons = tk.Frame(steps_tab, bg=COLOR_BG)
        buttons.pack(side=tk.BOTTOM, fill=tk.X, padx=6, pady=8)

        self.lab_step_text = tk.Text(steps_tab, height=10, bg=COLOR_SURFACE, fg=COLOR_TEXT,
                                     font=("Segoe UI", 9), wrap=tk.WORD, state=tk.DISABLED,
                                     bd=0, padx=10, pady=8,
                                     highlightbackground=COLOR_BORDER, highlightthickness=1)
        self.lab_step_text.pack(fill=tk.BOTH, expand=True, padx=6)

        ModernButton(
            buttons, text="Проверить шаг", command=self._check_selected_lab_step,
            width=180, height=34, radius=7, anchor="center", bold=True,
            fill="#4F7DF0", hover_fill="#5B8CFF", press_fill="#3E6AD8",
            border="#5B8CFF", hover_border="#7AA2FF", fg="#FFFFFF",
        ).pack(side=tk.LEFT)
        ModernButton(
            buttons, text="Прогресс",
            command=lambda: (self._refresh_lab_progress(), self.lab_sub_notebook.select(2)),
            width=110, height=34, radius=7, anchor="center",
        ).pack(side=tk.RIGHT)

        # --- Подвкладка 2: Теория и цели ---
        theory_tab = ttk.Frame(self.lab_sub_notebook)
        self.lab_sub_notebook.add(theory_tab, text="Теория")
        theory_scroll = ttk.Scrollbar(theory_tab, orient=tk.VERTICAL)
        theory_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        theory_horizontal = ttk.Scrollbar(theory_tab, orient=tk.HORIZONTAL)
        theory_horizontal.pack(side=tk.BOTTOM, fill=tk.X)
        self.lab_theory_text = tk.Text(theory_tab, bg=COLOR_SURFACE, fg=COLOR_TEXT,
                                       font=("Segoe UI", 9), wrap=tk.WORD, state=tk.DISABLED,
                                       bd=0, padx=10, pady=10, yscrollcommand=theory_scroll.set,
                                       xscrollcommand=theory_horizontal.set)
        self.lab_theory_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 0), pady=6)
        theory_scroll.config(command=self.lab_theory_text.yview)
        theory_horizontal.config(command=self.lab_theory_text.xview)

        # --- Подвкладка 3: Прогресс по всем ЛР ---
        progress_tab = ttk.Frame(self.lab_sub_notebook)
        self.lab_sub_notebook.add(progress_tab, text="Прогресс")
        self.lab_progress_container = tk.Frame(progress_tab, bg=COLOR_BG)
        self.lab_progress_container.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        self.lab_sub_notebook.bind("<<NotebookTabChanged>>", self._on_lab_subtab_changed)

    def _on_lab_subtab_changed(self, _event=None):
        try:
            if self.lab_sub_notebook.index(self.lab_sub_notebook.select()) == 2:
                self._refresh_lab_progress()
        except tk.TclError:
            pass

    def _current_lab(self):
        manager = getattr(self, "lab_manager", None)
        if manager is None or not manager.current_lab_work:
            return None
        return manager.lab_works.get(manager.current_lab_work)

    def refresh_lab_guide(self):
        """Перерисовывает шаги, теорию и прогресс текущей ЛР прямо в правой панели."""
        if not hasattr(self, "lab_steps_list") or not self.lab_steps_list.winfo_exists():
            return
        lab = self._current_lab()
        self.lab_steps_list.delete(0, tk.END)
        if lab is None:
            self.lab_guide_title.config(text="Лабораторная работа не выбрана")
            self.lab_guide_progress.config(text="Запустите ЛР из панели слева")
            self._set_lab_step_text("")
            self._set_text_widget(self.lab_theory_text, "Выберите лабораторную работу в панели слева.")
            self._refresh_lab_progress()
            return
        progress = self.lab_manager.get_progress(lab["id"])
        done = set(progress.get("completed_steps", []))
        self.lab_guide_title.config(text=f"ЛР{lab['id']}: {lab['title']}")
        self.lab_guide_progress.config(text=f"Выполнено шагов: {len(done)} из {len(lab['steps'])}")
        for step in lab["steps"]:
            mark = "✓" if step["id"] - 1 in done else "○"
            self.lab_steps_list.insert(tk.END, f" {mark}  Шаг {step['id']}. {step['title']}")
            if step["id"] - 1 in done:
                self.lab_steps_list.itemconfig(tk.END, fg=COLOR_OK)
        target = min(progress.get("current_step", 0), len(lab["steps"]) - 1)
        if lab["steps"]:
            self.lab_steps_list.selection_set(max(target, 0))
            self._on_lab_step_select()

        # Заполняем подвкладку «Теория»
        theory_lines = [f"# ЛАБОРАТОРНАЯ РАБОТА №{lab['id']}", lab["title"], "", "## ЦЕЛИ РАБОТЫ"]
        for i, obj in enumerate(lab.get("objectives", []), 1):
            theory_lines.append(f"{i}. {obj}")
        if lab.get("theory"):
            theory_lines.extend(["", "## ТЕОРЕТИЧЕСКАЯ ЧАСТЬ", lab["theory"].strip()])
        theory_lines.extend(["", "## ПЛАН РАБОТЫ"])
        for step in lab.get("steps", []):
            theory_lines.extend(["", f"### Шаг {step['id']}: {step['title']}", step["instructions"]])
        if lab.get("processing"):
            theory_lines.extend(["", "## ОБРАБОТКА РЕЗУЛЬТАТОВ ИЗМЕРЕНИЙ", lab["processing"].strip()])
        if lab.get("control_questions"):
            theory_lines.extend(["", "## КОНТРОЛЬНЫЕ ВОПРОСЫ"])
            for i, q in enumerate(lab["control_questions"], 1):
                theory_lines.append(f"{i}. {q}")
        render_markdown(self.lab_theory_text, "\n".join(theory_lines))
        self._refresh_lab_progress()

    def _refresh_lab_progress(self):
        container = getattr(self, "lab_progress_container", None)
        if container is None or not container.winfo_exists():
            return
        for w in container.winfo_children():
            w.destroy()
        manager = getattr(self, "lab_manager", None)
        if manager is None:
            return
        stats = manager.get_student_statistics()
        stats_card = tk.Frame(container, bg=COLOR_SURFACE, highlightbackground=COLOR_BORDER,
                              highlightthickness=1, padx=12, pady=10)
        stats_card.pack(fill=tk.X, pady=(0, 10))
        rows = (
            ("Всего работ:", str(stats["total_labs"])),
            ("Выполнено:", str(stats["completed_labs"])),
            ("Общий балл:", f"{stats['total_score']:.1f}/{stats['max_total_score']:.1f}"),
            ("Средний процент:", f"{stats['average_percentage']:.1f}%"),
        )
        for label, value in rows:
            row = tk.Frame(stats_card, bg=COLOR_SURFACE)
            row.pack(fill=tk.X, pady=2)
            tk.Label(row, text=label, bg=COLOR_SURFACE, fg=COLOR_MUTED,
                     font=("Segoe UI", 9)).pack(side=tk.LEFT)
            tk.Label(row, text=value, bg=COLOR_SURFACE, fg="#F1F5F9",
                     font=("Segoe UI Semibold", 9)).pack(side=tk.RIGHT)

        details = stats.get("lab_details", [])
        if details:
            tree = ttk.Treeview(container, columns=("lab", "pct", "grade"),
                                show="headings", height=6)
            tree.heading("lab", text="Работа")
            tree.heading("pct", text="%")
            tree.heading("grade", text="Оценка")
            tree.column("lab", width=110, anchor="w")
            tree.column("pct", width=70, anchor="center")
            tree.column("grade", width=80, anchor="center")
            for d in details:
                tree.insert("", tk.END, values=(f"ЛР{d['lab_id']}", f"{d['percentage']:.1f}%", d["grade"]))
            tree.pack(fill=tk.BOTH, expand=True)
        else:
            tk.Label(container, text="Завершённых работ пока нет.", bg=COLOR_BG,
                     fg=COLOR_MUTED, font=("Segoe UI", 9, "italic")).pack(pady=16)

    @staticmethod
    def _set_text_widget(widget, text: str):
        if widget is None or not widget.winfo_exists():
            return
        widget.config(state=tk.NORMAL)
        widget.delete("1.0", tk.END)
        widget.insert("1.0", text)
        widget.config(state=tk.DISABLED)

    def _set_lab_step_text(self, text):
        self._set_text_widget(self.lab_step_text, text)

    def _on_lab_step_select(self, _event=None):
        lab = self._current_lab()
        selection = self.lab_steps_list.curselection()
        if lab is None or not selection:
            return
        step = lab["steps"][selection[0]]
        self._set_lab_step_text(f"{step['title']}\n\n{step['instructions']}")

    def _check_selected_lab_step(self):
        selection = self.lab_steps_list.curselection()
        if not selection:
            self.status_message.config(text="Выберите шаг для проверки")
            return
        self.check_lab_step(selection[0])
        self.refresh_lab_guide()
