"""Открытие, сохранение и экспорт проекта."""

import csv
import json
import logging
from datetime import datetime
from tkinter import filedialog, messagebox

from emqos.project import load_project, save_project
from emqos.simulation.engine import SimulationEngine

logger = logging.getLogger(__name__)


class ProjectFiles:
    """Открытие, сохранение и экспорт проекта."""

    def _install_project(self, project):
        self.simulation_engine.replace_scheme_from(project)
        self.selected_component = None
        self.dragging = False
        self.connecting = False
        self.connection_start = None
        self.temp_line = None
        self.lab_manager.reset_lab_progress(notify=False)
        if hasattr(self, '_scheme_histories'):
            self._history_begin()
        self.visualization_engine.clear()
        self._clear_props_frame()
        self.no_selection_label.pack(pady=50)
        self._clear_metrics_frame()
        self.no_metrics_label.pack(pady=50)
        self.redraw_all()
        self.analysis_combo.set("")
        self.update_component_list()
        self.update_system_metrics()
        self.sim_time_label.config(text="0.0 с")
        self.step_label.config(text="0")
        self.progress_bar.stop()
        self.status_indicator.config(fg="#34D399")
        self.visualization_engine.start_animation()

    def new_project(self):
        if not messagebox.askyesno("Новый проект", "Создать новый проект? Текущая схема будет удалена."):
            return
        try:
            self._install_project(SimulationEngine())
        except RuntimeError as error:
            logger.exception("Не удалось создать новый проект")
            messagebox.showerror("Ошибка", str(error))
            return
        self.status_message.config(text="Новый проект создан")

    def open_project(self):
        filename = filedialog.askopenfilename(
            defaultextension=".emqos",
            filetypes=[("EMQOS project", "*.emqos"), ("JSON files", "*.json")],
        )
        if not filename:
            return
        try:
            project = load_project(filename)
            self._install_project(project)
        except (OSError, ValueError, RuntimeError) as error:
            messagebox.showerror("Ошибка", f"Не удалось загрузить проект: {error}")
            return
        self.status_message.config(text=f"Проект загружен: {filename}")

    def save_project(self):
        filename = filedialog.asksaveasfilename(
            defaultextension=".emqos",
            filetypes=[("EMQOS project", "*.emqos"), ("JSON files", "*.json")],
        )
        if not filename:
            return
        try:
            save_project(filename, self.simulation_engine)
        except (OSError, ValueError, TypeError) as error:
            messagebox.showerror("Ошибка", f"Не удалось сохранить проект: {error}")
            return
        self.status_message.config(text=f"Проект сохранен: {filename}")

    def export_data(self):
        filename = filedialog.asksaveasfilename(defaultextension=".csv",
                                                filetypes=[("CSV files", "*.csv"), ("Excel files", "*.xlsx"),
                                                           ("JSON files", "*.json")])
        if not filename:
            return
        try:
            if filename.endswith('.csv'):
                self.export_to_csv(filename)
            elif filename.endswith('.xlsx'):
                self.export_to_excel(filename)
            elif filename.endswith('.json'):
                self.export_to_json(filename)
            else:
                self.export_to_csv(filename + '.csv')
            self.status_message.config(text=f"Данные экспортированы: {filename}")
        except Exception as e:
            logger.exception("Экспорт данных в %s не удался", filename)
            messagebox.showerror("Ошибка", f"Экспорт не удался: {e}")

    def export_report(self):
        if self.lab_manager.current_lab_work:
            self.lab_manager.save_report()
        else:
            messagebox.showinfo("Экспорт отчета", "Текущая лабораторная работа не выбрана")

    def export_to_csv(self, filename):
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["Component ID", "Type", "X", "Y", "Parameters"])
            for cid, comp in self.simulation_engine.components.items():
                params = "; ".join(f"{k}={v}" for k, v in comp.parameters.items())
                writer.writerow([cid, comp.type, comp.x, comp.y, params])

    def export_to_excel(self, filename):
        try:
            import pandas as pd
            rows = [{'ID': cid, 'Type': comp.type, 'X': comp.x, 'Y': comp.y} for cid, comp in
                    self.simulation_engine.components.items()]
            pd.DataFrame(rows).to_excel(filename, index=False)
        except ImportError:
            logger.warning("Экспорт в Excel невозможен: нет pandas/openpyxl")
            messagebox.showerror("Ошибка", "Установите pandas и openpyxl")

    def export_to_json(self, filename):
        data = {'components': [], 'connections': self.simulation_engine.connections,
                'export_time': datetime.now().isoformat()}
        for cid, comp in self.simulation_engine.components.items():
            data['components'].append(
                {'id': cid, 'type': comp.type, 'x': comp.x, 'y': comp.y, 'parameters': comp.parameters})
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
