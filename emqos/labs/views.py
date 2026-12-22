"""Диалоги, графики и отображение прогресса лабораторных работ."""

import logging
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Dict

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

logger = logging.getLogger(__name__)


class LabViews:
    """Диалоги, графики и отображение прогресса лабораторных работ."""

    def _show_lab_instructions(self, lab):
        callback = getattr(self, "on_lab_instructions", None)
        if callback is not None:
            callback(lab)
            return
        text = (f"ЛАБОРАТОРНАЯ РАБОТА №{lab['id']}\n"
                f"{'=' * 40}\n"
                f"Тема: {lab['title']}\n\n"
                "ЦЕЛИ РАБОТЫ:\n")
        for i, o in enumerate(lab['objectives'], 1):
            text += f"{i}. {o}\n"
        text += "\nТЕОРЕТИЧЕСКАЯ ЧАСТЬ:\n" + lab['theory'] + "\n\nПЛАН РАБОТЫ:\n"
        for step in lab['steps']:
            text += f"\nШаг {step['id']}: {step['title']}\n{step['instructions']}\n"
        if lab.get('processing'):
            text += "\nОБРАБОТКА РЕЗУЛЬТАТОВ ИЗМЕРЕНИЙ:\n" + lab['processing'].strip() + "\n"
        if lab.get('control_questions'):
            text += "\nКОНТРОЛЬНЫЕ ВОПРОСЫ:\n"
            for i, q in enumerate(lab['control_questions'], 1):
                text += f"{i}. {q}\n"
        self._create_instruction_window(text, lab['id'])

    def _create_instruction_window(self, instructions, lab_id):
        if lab_id in self.plot_windows:
            try:
                self.plot_windows[lab_id].destroy()
            except Exception:
                logger.debug("Не удалось закрыть окно инструкции ЛР%s", lab_id, exc_info=True)

        win = tk.Toplevel()
        win.title(f"Инструкция - ЛР{lab_id}")
        win.geometry("800x600")

        txt = tk.Text(win, wrap=tk.WORD, font=("Segoe UI", 10))
        sb = ttk.Scrollbar(win, command=txt.yview)
        txt.configure(yscrollcommand=sb.set)
        txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        txt.insert(1.0, instructions)
        txt.config(state=tk.DISABLED)

        ttk.Button(win, text="Закрыть", command=win.destroy).pack(pady=10)
        self.plot_windows[lab_id] = win

    def _show_completion_dialog(self, lab_work, progress):
        msg = (f"ЛАБОРАТОРНАЯ РАБОТА ЗАВЕРШЕНА\n"
               f"==============================\n\n"
               f"Тема: {lab_work['title']}\n"
               f"Студент: {self.student_name}\n"
               f"Группа: {self.student_group}\n\n"
               f"РЕЗУЛЬТАТЫ:\n"
               f"• Выполнено шагов: {len(progress['completed_steps'])}/{len(lab_work['steps'])}\n"
               f"• Набрано баллов: {progress['total_score']:.1f}/{progress['max_total_score']:.1f}\n"
               f"• Процент выполнения: {progress['percentage']:.1f}%\n"
               f"• Оценка: {progress['grade']} ({progress['grade_text']})\n"
               f"• Время выполнения: {progress['duration']:.1f} с\n")
        messagebox.showinfo("Завершение работы", msg)

    def _create_step_plot(self, lab_number: int,
                          step_index: int, plot_data: Dict):
        if not plot_data or 'data' not in plot_data:
            return

        fig = plt.Figure(figsize=(10, 6), dpi=100)
        ax = fig.add_subplot(111)

        title = plot_data.get('title', f'График для шага {step_index+1}')
        x_label = plot_data.get('x_label', 'X')
        y_label = plot_data.get('y_label', 'Y')
        ptype = plot_data.get('plot_type', 'plot')
        x_key = plot_data.get('x_key')
        y_keys = plot_data.get('y_keys')
        data = plot_data['data']

        try:
            if x_key and y_keys:
                x_vals = data.get(x_key, [])
                for yk in y_keys:
                    y_vals = data.get(yk, [])
                    if not x_vals or not y_vals:
                        continue
                    n = min(len(x_vals), len(y_vals))
                    xv, yv = x_vals[:n], y_vals[:n]
                    if ptype == 'semilogy':
                        ax.semilogy(xv, yv, 'o-', label=yk, linewidth=2)
                    elif ptype == 'loglog':
                        ax.loglog(xv, yv, 'o-', label=yk, linewidth=2)
                    else:
                        ax.plot(xv, yv, 'o-', label=yk, linewidth=2)
            else:
                # Автоматический режим
                for key, values in data.items():
                    if not values:
                        continue
                    try:
                        if ptype == 'semilogy':
                            ax.semilogy(range(len(values)), values,
                                        label=key, linewidth=2)
                        elif ptype == 'loglog':
                            ax.loglog(range(len(values)), values,
                                      label=key, linewidth=2)
                        else:
                            ax.plot(range(len(values)), values,
                                    label=key, linewidth=2)
                    except Exception:
                        logger.warning("Не удалось нарисовать ряд %r", key, exc_info=True)
        except Exception:
            logger.exception("Ошибка построения графика шага %d ЛР%s", step_index, lab_number)

        ax.set_xlabel(x_label, fontsize=12)
        ax.set_ylabel(y_label, fontsize=12)
        ax.set_title(title, fontsize=14, fontweight='bold')
        try:
            ax.legend()
        except Exception:
            logger.debug("Легенда не построена", exc_info=True)
        ax.grid(True, alpha=0.3)

        self.lab_data[lab_number].setdefault('plots', {})
        self.lab_data[lab_number]['plots'][f'step_{step_index}'] = fig
        self._show_plot_window(fig, title)

    def _show_plot_window(self, fig, title: str):
        callback = getattr(self, "on_show_plot", None)
        if callback is not None:
            callback(fig, title, lambda: self._save_plot(fig, title))
            return
        try:
            win = tk.Toplevel()
            win.title(title)
            win.geometry("800x600")

            canvas = FigureCanvasTkAgg(fig, win)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

            toolbar = NavigationToolbar2Tk(canvas, win)
            toolbar.update()

            btn = ttk.Button(win, text="Сохранить график",
                             command=lambda: self._save_plot(fig, title))
            btn.pack(pady=5)
        except Exception:
            logger.exception("Ошибка отображения окна графика %r", title)

    def _save_plot(self, fig, title: str):
        filename = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG files", "*.png"),
                       ("PDF files", "*.pdf"),
                       ("All files", "*.*")],
            title="Сохранить график")
        if filename:
            try:
                fig.savefig(filename, dpi=300, bbox_inches='tight')
                messagebox.showinfo("Сохранение", f"График сохранён: {filename}")
            except Exception as e:
                logger.exception("Не удалось сохранить график в %s", filename)
                messagebox.showerror("Ошибка", f"Не удалось сохранить: {e}")

    def create_lab_gui(self, parent):
        frame = ttk.Frame(parent)
        notebook = ttk.Notebook(frame)
        notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        for lab_id, lab in self.lab_works.items():
            tab = self._create_lab_tab(notebook, lab)
            notebook.add(tab, text=f"ЛР{lab_id}")
        return frame

    def _create_lab_tab(self, parent, lab):
        frame = ttk.Frame(parent)

        info_frame = ttk.LabelFrame(frame,
                                    text=f"ЛР{lab['id']}: {lab['title']}",
                                    padding=10)
        info_frame.pack(fill=tk.X, padx=10, pady=5)
        ttk.Label(info_frame, text="Цели работы:",
                  font=('Segoe UI', 10, 'bold')).pack(anchor=tk.W)
        for o in lab['objectives']:
            ttk.Label(info_frame, text=f"• {o}",
                      wraplength=600).pack(anchor=tk.W, padx=20)

        pf = ttk.LabelFrame(frame, text="Прогресс выполнения", padding=10)
        pf.pack(fill=tk.X, padx=10, pady=5)
        if not hasattr(self, 'progress_labels'):
            self.progress_labels = {}
        for i, step in enumerate(lab['steps']):
            sf = ttk.Frame(pf)
            sf.pack(fill=tk.X, pady=2)
            ttk.Label(sf, text=f"Шаг {i+1}: {step['title']}",
                      width=40).pack(side=tk.LEFT)
            var = tk.StringVar(value="○ Не начат")
            ttk.Label(sf, textvariable=var, width=15).pack(side=tk.LEFT, padx=10)
            self.progress_labels[f"lab{lab['id']}_step{i}"] = var
            ttk.Button(sf, text="Проверить",
                       command=lambda idx=i: self._check_and_update_step(idx)
                       ).pack(side=tk.LEFT)

        cf = ttk.Frame(frame)
        cf.pack(fill=tk.X, padx=10, pady=10)
        ttk.Button(cf, text="Начать работу",
                   command=lambda: self.start_lab_work(lab['id'])
                   ).pack(side=tk.LEFT, padx=5)
        ttk.Button(cf, text="Отчёт",
                   command=lambda: self.save_report(lab_number=lab['id'])
                   ).pack(side=tk.LEFT, padx=5)
        ttk.Button(cf, text="Сертификат",
                   command=lambda: self.print_certificate(lab['id'])
                   ).pack(side=tk.LEFT, padx=5)
        return frame

    def _check_and_update_step(self, step_index: int):
        result = self.check_step_completion(step_index)
        if self.current_lab_work:
            key = f"lab{self.current_lab_work}_step{step_index}"
            if key in getattr(self, 'progress_labels', {}):
                if result.get('completed'):
                    self.progress_labels[key].set("✓ Выполнен")
        messagebox.showinfo("Результат проверки",
                            result.get('message', 'Проверка выполнена'))

    def update_progress_display(self):
        if not self.current_lab_work:
            return
        lab_id = self.current_lab_work
        completed = self.progress.get(lab_id, {}).get('completed_steps', [])
        for i in range(len(self.lab_works[lab_id]['steps'])):
            key = f"lab{lab_id}_step{i}"
            if key in getattr(self, 'progress_labels', {}):
                self.progress_labels[key].set(
                    "✓ Выполнен" if i in completed else "○ Не начат")
