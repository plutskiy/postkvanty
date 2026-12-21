"""Док-панели: ход лабораторной работы и сводка показаний приборов."""

import logging
import tkinter as tk
from tkinter import ttk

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

COLOR_BG = "#1A202C"
COLOR_CARD = "#2D3748"
COLOR_TEXT = "#CBD5E0"
COLOR_OK = "#48BB78"
COLOR_MUTED = "#718096"
COLOR_ACCENT = "#4299E1"


class DockPanels:
    """Ход лабораторной работы и сводка показаний приборов."""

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
        self.readouts_tree.tag_configure("selected_comp", foreground="#F6E05E")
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

    # ---------- Ход лабораторной работы (вкладка справа) ----------

    def create_lab_guide_tab(self, parent):
        self.lab_guide_title = tk.Label(parent, text="Лабораторная работа не выбрана", bg=COLOR_BG,
                                        fg="#FFFFFF", font=("Arial", 11, "bold"),
                                        wraplength=300, justify=tk.LEFT, anchor="w")
        self.lab_guide_title.pack(fill=tk.X, padx=10, pady=(10, 2))
        self.lab_guide_progress = tk.Label(parent, text="Запустите ЛР из панели слева", bg=COLOR_BG,
                                           fg=COLOR_MUTED, anchor="w")
        self.lab_guide_progress.pack(fill=tk.X, padx=10)
        self.lab_steps_list = tk.Listbox(parent, height=7, bg=COLOR_CARD, fg=COLOR_TEXT,
                                         selectbackground="#4A5568", activestyle="none",
                                         highlightthickness=0, bd=0, exportselection=False)
        self.lab_steps_list.pack(fill=tk.X, padx=10, pady=8)
        self.lab_steps_list.bind("<<ListboxSelect>>", self._on_lab_step_select)
        buttons = tk.Frame(parent, bg=COLOR_BG)
        buttons.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=10)
        self.lab_step_text = tk.Text(parent, height=10, bg="#4A5568", fg=COLOR_TEXT,
                                     font=("Arial", 9), wrap=tk.WORD, state=tk.DISABLED, bd=0)
        self.lab_step_text.pack(fill=tk.BOTH, expand=True, padx=10)
        tk.Button(buttons, text="Проверить шаг", command=self._check_selected_lab_step,
                  bg=COLOR_ACCENT, fg="#FFFFFF", bd=0, padx=10, pady=5).pack(side=tk.LEFT)
        tk.Button(buttons, text="Менеджер ЛР", command=self.show_lab_manager,
                  bg=COLOR_CARD, fg=COLOR_TEXT, bd=0, padx=10, pady=5).pack(side=tk.RIGHT)

    def _current_lab(self):
        manager = getattr(self, "lab_manager", None)
        if manager is None or not manager.current_lab_work:
            return None
        return manager.lab_works.get(manager.current_lab_work)

    def refresh_lab_guide(self):
        """Перерисовывает список шагов и прогресс текущей ЛР."""
        if not hasattr(self, "lab_steps_list") or not self.lab_steps_list.winfo_exists():
            return
        lab = self._current_lab()
        self.lab_steps_list.delete(0, tk.END)
        if lab is None:
            self.lab_guide_title.config(text="Лабораторная работа не выбрана")
            self.lab_guide_progress.config(text="Запустите ЛР из панели слева")
            self._set_lab_step_text("")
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

    def _set_lab_step_text(self, text):
        self.lab_step_text.config(state=tk.NORMAL)
        self.lab_step_text.delete("1.0", tk.END)
        self.lab_step_text.insert("1.0", text)
        self.lab_step_text.config(state=tk.DISABLED)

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
