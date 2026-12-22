"""Отчёты, сохранение результатов и экспорт лабораторных работ."""

import json
import logging
import re
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

import numpy as np

logger = logging.getLogger(__name__)


class LabReports:
    """Отчёты, сохранение результатов и экспорт лабораторных работ."""

    def generate_report(self, lab_number: int = None) -> str:
        if lab_number is None:
            lab_number = self.current_lab_work
        if lab_number not in self.lab_works:
            return ""

        lab = self.lab_works[lab_number]
        progress = self.get_progress(lab_number)

        lines = []
        lines.append("=" * 80)
        lines.append("ОТЧЕТ ПО ЛАБОРАТОРНОЙ РАБОТЕ")
        lines.append("=" * 80)
        lines.append(f"Номер работы: ЛР{lab_number}")
        lines.append(f"Тема: {lab['title']}")
        lines.append(f"Студент: {progress.get('student_name', 'Не указано')}")
        lines.append(f"Группа: {progress.get('student_group', 'Не указана')}")
        lines.append(f"Дата: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}")
        lines.append(f"Время выполнения: {progress.get('duration', 0):.1f} с")
        lines.append("")
        lines.append("ЦЕЛИ РАБОТЫ:")
        for i, o in enumerate(lab['objectives'], 1):
            lines.append(f"{i}. {o}")
        lines.append("")
        lines.append("ТЕОРЕТИЧЕСКАЯ ЧАСТЬ:")
        lines.append(lab['theory'])
        lines.append("")
        lines.append("ВЫПОЛНЕНИЕ РАБОТЫ:")
        lines.append(f"Выполнено шагов: "
                     f"{len(progress.get('completed_steps', []))}/"
                     f"{len(lab['steps'])}")
        lines.append("")
        for i, step in enumerate(lab['steps']):
            status = ("✓ ВЫПОЛНЕНО"
                      if i in progress.get('completed_steps', [])
                      else "○ НЕ ВЫПОЛНЕНО")
            sc = progress.get('scores', {}).get(f'step_{i}', {})
            sc_txt = (f" - {sc.get('score', 0):.1f}/{sc.get('max_score', 0):.1f}"
                      if sc else "")
            lines.append(f"{status} Шаг {i+1}: {step['title']}{sc_txt}")
            if sc.get('notes'):
                lines.append(f"    Примечание: {sc['notes']}")
        lines.append("")
        if progress.get('measurements'):
            lines.append("РЕЗУЛЬТАТЫ ИЗМЕРЕНИЙ:")
            for k, m in progress['measurements'].items():
                lines.append(f"• {k}: {m['value']} {m['units']}")
            lines.append("")
        lines.append("ИТОГОВЫЕ РЕЗУЛЬТАТЫ:")
        lines.append(f"Общий балл: {progress.get('total_score', 0):.1f}/"
                     f"{progress.get('max_total_score', 100):.1f}")
        lines.append(f"Процент выполнения: "
                     f"{progress.get('percentage', 0):.1f}%")
        lines.append(f"Оценка: {progress.get('grade', 0)} "
                     f"({progress.get('grade_text', '')})")
        lines.append("")
        if lab_number in self.lab_data and self.lab_data[lab_number].get('summary'):
            lines.append("АНАЛИЗ И ВЫВОДЫ:")
            lines.append(self.lab_data[lab_number]['summary'])
            lines.append("")
        if lab.get('processing'):
            lines.append("ОБРАБОТКА РЕЗУЛЬТАТОВ ИЗМЕРЕНИЙ:")
            lines.append(lab['processing'].strip())
            lines.append("")
        if lab.get('control_questions'):
            lines.append("КОНТРОЛЬНЫЕ ВОПРОСЫ:")
            for i, q in enumerate(lab['control_questions'], 1):
                lines.append(f"{i}. {q}")
            lines.append("")
        lines.append("=" * 80)
        return "\n".join(lines)

    def save_report(self, filename: str = None, lab_number: int = None):
        if lab_number is None:
            lab_number = self.current_lab_work
        if not filename:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            name = re.sub(r'[^\w\s-]', '',
                          self.student_name).replace(' ', '_') or 'student'
            filename = f"Отчет_ЛР{lab_number}_{name}_{ts}.txt"
        report = self.generate_report(lab_number)
        if report:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(report)
                json_filename = filename.replace('.txt', '.json')
                self._save_lab_data(json_filename, lab_number)
                messagebox.showinfo("Сохранение", f"Отчет сохранён: {filename}")
                return True
            except Exception as e:
                logger.exception("Не удалось сохранить отчёт %s", filename)
                messagebox.showerror("Ошибка",
                                     f"Не удалось сохранить: {e}")
                return False
        return False

    def _save_lab_data(self, filename: str, lab_number: int):
        def _default(o):
            if isinstance(o, (np.floating,)):
                return float(o)
            if isinstance(o, (np.integer,)):
                return int(o)
            if isinstance(o, np.ndarray):
                return o.tolist()
            return str(o)

        data = {
            'lab_info': self.lab_works.get(lab_number, {}),
            'progress': self.progress.get(lab_number, {}),
            'lab_data': {k: v for k, v in self.lab_data.get(lab_number, {}).items()
                         if k != 'plots'},
            'student_info': {'name': self.student_name,
                             'group': self.student_group},
            'timestamp': datetime.now().isoformat()
        }
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False,
                          default=_default)
        except Exception:
            logger.exception("Ошибка сохранения данных лабораторной в %s", filename)

    def load_lab_data(self, filename: str) -> bool:
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
            lab_number = data.get('lab_info', {}).get('id')
            if not lab_number:
                messagebox.showerror("Ошибка", "Неверный формат файла")
                return False
            self.lab_works[lab_number] = data['lab_info']
            self.progress[lab_number] = data['progress']
            self.lab_data[lab_number] = data.get('lab_data', {})
            self.lab_data[lab_number].setdefault('plots', {})
            si = data.get('student_info', {})
            self.student_name = si.get('name', '')
            self.student_group = si.get('group', '')
            self.current_lab_work = lab_number
            self._load_lab_scheme_template(lab_number)
            messagebox.showinfo("Загрузка",
                                f"Данные ЛР{lab_number} загружены")
            return True
        except Exception as e:
            logger.exception("Не удалось загрузить данные из %s", filename)
            messagebox.showerror("Ошибка",
                                 f"Не удалось загрузить: {e}")
            return False

    def export_to_excel(self, filename: str = None,
                        lab_number: int = None) -> bool:
        if lab_number is None:
            lab_number = self.current_lab_work
        if not filename:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"Данные_ЛР{lab_number}_{ts}.xlsx"
        try:
            import pandas as pd
            with pd.ExcelWriter(filename, engine='openpyxl') as w:
                m = self.progress.get(lab_number, {}).get('measurements', {})
                if m:
                    df = pd.DataFrame([
                        {'Измерение': k, 'Значение': v['value'],
                         'Единицы': v['units'],
                         'Время': datetime.fromtimestamp(
                             v['timestamp']).strftime('%H:%M:%S')}
                        for k, v in m.items()
                    ])
                    df.to_excel(w, sheet_name='Измерения', index=False)
                s = self.progress.get(lab_number, {}).get('scores', {})
                if s:
                    df = pd.DataFrame([
                        {'Шаг': k.replace('step_', ''),
                         'Баллы': v['score'], 'Максимум': v['max_score'],
                         'Процент': v['percentage'],
                         'Примечания': v.get('notes', '')}
                        for k, v in s.items()
                    ])
                    df.to_excel(w, sheet_name='Оценки', index=False)
                raw = self.lab_data.get(lab_number, {}).get('raw_data', {})
                for key, values in raw.items():
                    if values:
                        df = pd.DataFrame(values)
                        df.to_excel(w, sheet_name=key[:31], index=False)
            messagebox.showinfo("Экспорт", f"Сохранено: {filename}")
            return True
        except ImportError:
            logger.warning("Экспорт в Excel невозможен: нет pandas/openpyxl")
            messagebox.showerror("Ошибка",
                                 "Требуются pandas и openpyxl")
            return False
        except Exception as e:
            logger.exception("Ошибка экспорта в Excel %s", filename)
            messagebox.showerror("Ошибка", f"Не удалось: {e}")
            return False

    def print_certificate(self, lab_number: int = None):
        if lab_number is None:
            lab_number = self.current_lab_work
        if lab_number not in self.progress:
            messagebox.showwarning("Сертификат",
                                   "Лабораторная работа не выполнена")
            return
        p = self.progress[lab_number]
        lab = self.lab_works[lab_number]

        total = sum(s['score'] for s in p.get('scores', {}).values())
        max_total = sum(s['max_score'] for s in p.get('scores', {}).values()) or 100
        pct = total / max_total * 100 if max_total else 0
        grade = p.get('grade', '-')
        duration = p.get('duration', 0)

        cert = (
            "╔══════════════════════════════════════════════════════╗\n"
            "║                  СЕРТИФИКАТ                          ║\n"
            "║           о выполнении лабораторной работы           ║\n"
            "╠══════════════════════════════════════════════════════╣\n"
            "║                                                      ║\n"
            "║  Настоящий сертификат удостоверяет, что              ║\n"
            "║                                                      ║\n"
            f"║  {self.student_name:^48}  ║\n"
            "║                                                      ║\n"
            "║  успешно выполнил(а) лабораторную работу             ║\n"
            "║                                                      ║\n"
            f"║  «{lab['title'][:48]:^48}»  ║\n"
            "║                                                      ║\n"
            "║  Результаты:                                         ║\n"
            f"║  • Процент выполнения: {pct:5.1f}%          ║\n"
            f"║  • Итоговая оценка:    {grade!s:^5}               ║\n"
            f"║  • Время выполнения:   {duration:5.1f} с        ║\n"
            "║                                                      ║\n"
            f"║  Дата: {datetime.now().strftime('%d.%m.%Y'):^40}  ║\n"
            "║                                                      ║\n"
            "╚══════════════════════════════════════════════════════╝\n"
        )

        callback = getattr(self, "on_show_certificate", None)
        if callback is not None:
            callback("Сертификат", cert, lambda: self._save_text_file(cert, f"Сертификат_ЛР{lab_number}.txt"))
            return
        win = tk.Toplevel()
        win.title("Сертификат")
        win.geometry("600x400")
        txt = tk.Text(win, font=("Courier", 10), wrap=tk.NONE)
        sbx = ttk.Scrollbar(win, orient=tk.HORIZONTAL, command=txt.xview)
        sby = ttk.Scrollbar(win, orient=tk.VERTICAL, command=txt.yview)
        txt.configure(xscrollcommand=sbx.set, yscrollcommand=sby.set)
        txt.grid(row=0, column=0, sticky="nsew")
        sbx.grid(row=1, column=0, sticky="ew")
        sby.grid(row=0, column=1, sticky="ns")
        win.grid_rowconfigure(0, weight=1)
        win.grid_columnconfigure(0, weight=1)
        txt.insert(1.0, cert)
        txt.config(state=tk.DISABLED)

        bf = ttk.Frame(win)
        bf.grid(row=2, column=0, columnspan=2, pady=10)
        ttk.Button(bf, text="Сохранить",
                   command=lambda: self._save_text_file(
                       cert, f"Сертификат_ЛР{lab_number}.txt")
                   ).pack(side=tk.LEFT, padx=5)
        ttk.Button(bf, text="Закрыть",
                   command=win.destroy).pack(side=tk.LEFT, padx=5)

    def _save_text_file(self, content: str, filename: str):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt", initialfile=filename,
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if path:
            try:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                messagebox.showinfo("Сохранение", f"Файл: {path}")
            except Exception as e:
                logger.exception("Не удалось сохранить файл %s", path)
                messagebox.showerror("Ошибка", f"Не удалось: {e}")

    def _print_certificate(self, content: str):
        try:
            import tempfile, os, webbrowser, threading
            with tempfile.NamedTemporaryFile(mode='w', suffix='.html',
                                             delete=False,
                                             encoding='utf-8') as f:
                f.write(
                    "<!DOCTYPE html><html><head><meta charset='UTF-8'>"
                    "<title>Сертификат</title>"
                    "<style>body{font-family:'Courier New',monospace;"
                    "margin:50px;}pre{white-space:pre;}</style></head>"
                    f"<body><pre>{content}</pre></body></html>")
                tmp = f.name
            webbrowser.open(f'file://{tmp}')
            threading.Timer(10, lambda: os.unlink(tmp)).start()
        except Exception as e:
            logger.exception("Ошибка печати сертификата")
            messagebox.showerror("Ошибка", f"Печать: {e}")
