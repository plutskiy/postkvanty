"""Окна запуска и прохождения лабораторных работ."""

import tkinter as tk
from tkinter import messagebox, ttk


class LabWindows:
    """Окна запуска и прохождения лабораторных работ."""

    def start_lab_work(self, lab_number):
        win = tk.Toplevel(self.root)
        win.title("Данные студента")
        win.geometry("300x200")
        win.configure(bg="#1A202C")
        frame = tk.Frame(win, bg="#1A202C", padx=20, pady=20)
        frame.pack(fill=tk.BOTH, expand=True)
        ttk.Label(frame, text="ФИО:").pack(anchor='w')
        name_var = tk.StringVar()
        ttk.Entry(frame, textvariable=name_var, width=30).pack(pady=(0, 10))
        ttk.Label(frame, text="Группа:").pack(anchor='w')
        group_var = tk.StringVar()
        ttk.Entry(frame, textvariable=group_var, width=30).pack(pady=(0, 20))
        def proceed():
            if not name_var.get() or not group_var.get():
                messagebox.showerror("Ошибка", "Заполните все поля")
                return
            if not win.winfo_exists():
                return
            win.destroy()
            self.lab_manager.start_lab_work(lab_number, name_var.get(), group_var.get())
            self.redraw_all()
            self.update_component_list()
            self.refresh_lab_guide()
            self.right_notebook.select(0)
            self.show_lab_manager()
        ttk.Button(frame, text="Начать", command=proceed).pack(side=tk.LEFT, padx=5)
        ttk.Button(frame, text="Отмена", command=win.destroy).pack(side=tk.LEFT, padx=5)

    def load_selected_lab(self, combobox):
        sel = combobox.get()
        if sel:
            lab_number = int(sel[2])
            self.start_lab_work(lab_number)

    def show_lab_manager(self):
        if not hasattr(self, 'lab_manager_window') or self.lab_manager_window is None:
            self.lab_manager_window = tk.Toplevel(self.root)
            self.lab_manager_window.title("Менеджер лабораторных работ")
            self.lab_manager_window.geometry("800x600")
            self.lab_manager_window.configure(bg="#1A202C")
            self.lab_manager_window.protocol("WM_DELETE_WINDOW", self._on_lab_manager_close)
            self.create_lab_manager_ui(self.lab_manager_window)
        else:
            try:
                if self.lab_manager_window.winfo_exists():
                    self.lab_manager_window.lift()
                else:
                    self.lab_manager_window = None
                    self.show_lab_manager()
            except tk.TclError:
                self.lab_manager_window = None
                self.show_lab_manager()

    def _on_lab_manager_close(self):
        if hasattr(self, 'lab_manager_window') and self.lab_manager_window is not None:
            try:
                self.lab_manager_window.destroy()
            except tk.TclError:
                pass
        self.lab_manager_window = None

    def create_lab_manager_ui(self, parent):
        notebook = ttk.Notebook(parent)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        if self.lab_manager.current_lab_work:
            lab = self.lab_manager.lab_works[self.lab_manager.current_lab_work]
            notebook.add(self.create_lab_info_frame(notebook, lab), text="Текущая работа")
        notebook.add(self.create_all_labs_frame(notebook), text="Все работы")
        notebook.add(self.create_progress_frame(notebook), text="Прогресс")

    def create_lab_info_frame(self, parent, lab_work):
        frame = tk.Frame(parent, bg="#1A202C")
        scrollbar = ttk.Scrollbar(frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas = tk.Canvas(frame, bg="#1A202C", highlightthickness=0, yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=canvas.yview)
        content = tk.Frame(canvas, bg="#1A202C")
        canvas.create_window((0, 0), window=content, anchor="nw")
        tk.Label(content, text=f"Лабораторная работа №{lab_work['id']}", bg="#1A202C", fg="#FFFFFF",
                 font=("Arial", 16, "bold")).pack(pady=20)
        tk.Label(content, text=lab_work['title'], bg="#1A202C", fg="#4299E1", font=("Arial", 14)).pack(pady=(0, 20))
        progress = self.lab_manager.get_progress(lab_work['id'])
        for step in lab_work['steps']:
            step_frame = tk.Frame(content, bg="#2D3748", relief=tk.RAISED, bd=1)
            step_frame.pack(fill=tk.X, padx=20, pady=5)
            header = tk.Frame(step_frame, bg="#2D3748")
            header.pack(fill=tk.X, padx=10, pady=10)
            tk.Label(header, text=f"Шаг {step['id']}", bg="#2D3748", fg="#FFFFFF", font=("Arial", 10, "bold")).pack(side=tk.LEFT)
            tk.Label(header, text=step['title'], bg="#2D3748", fg="#CBD5E0", font=("Arial", 10)).pack(side=tk.LEFT, padx=(10, 0))
            if step['id'] - 1 in progress.get('completed_steps', []):
                tk.Label(header, text="✓ ВЫПОЛНЕНО", bg="#48BB78", fg="#FFFFFF", font=("Arial", 8, "bold"), padx=5, pady=2).pack(side=tk.RIGHT)
            else:
                tk.Label(header, text="○ НЕ ВЫПОЛНЕНО", bg="#718096", fg="#FFFFFF", font=("Arial", 8, "bold"), padx=5, pady=2).pack(side=tk.RIGHT)
            instr = tk.Text(step_frame, height=4, bg="#4A5568", fg="#CBD5E0", font=("Arial", 9), wrap=tk.WORD)
            instr.insert(1.0, step['instructions'])
            instr.config(state=tk.DISABLED)
            instr.pack(fill=tk.X, padx=10, pady=(0, 10))
            if step['id'] - 1 not in progress.get('completed_steps', []):
                tk.Button(step_frame, text="Проверить выполнение",
                          command=lambda s=step['id'] - 1: self.check_lab_step(s),
                          bg="#4299E1", fg="#FFFFFF", bd=0, padx=10, pady=5).pack(pady=(0, 10))
        content.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        return frame

    def create_all_labs_frame(self, parent):
        frame = tk.Frame(parent, bg="#1A202C")
        scrollbar = ttk.Scrollbar(frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas = tk.Canvas(frame, bg="#1A202C", highlightthickness=0, yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=canvas.yview)
        content = tk.Frame(canvas, bg="#1A202C")
        canvas.create_window((0, 0), window=content, anchor="nw")
        for lab_number, lab in self.lab_manager.lab_works.items():
            lab_frame = tk.Frame(content, bg="#2D3748", relief=tk.RAISED, bd=1)
            lab_frame.pack(fill=tk.X, padx=20, pady=10)
            info = tk.Frame(lab_frame, bg="#2D3748")
            info.pack(fill=tk.X, padx=15, pady=15)
            tk.Label(info, text=f"ЛР{lab_number}", bg="#2D3748", fg="#4299E1", font=("Arial", 14, "bold")).pack(side=tk.LEFT)
            tk.Label(info, text=lab['title'], bg="#2D3748", fg="#FFFFFF", font=("Arial", 12)).pack(side=tk.LEFT, padx=(10, 20))
            tk.Button(info, text="Загрузить", command=lambda ln=lab_number: self.load_lab_work(ln),
                      bg="#48BB78", fg="#FFFFFF", bd=0, padx=15, pady=5).pack(side=tk.RIGHT)
            desc = tk.Frame(lab_frame, bg="#2D3748")
            desc.pack(fill=tk.X, padx=15, pady=(0, 15))
            objectives_text = "\n".join([f"• {obj}" for obj in lab['objectives'][:2]])
            if len(lab['objectives']) > 2:
                objectives_text += "\n• ..."
            tk.Label(desc, text=objectives_text, bg="#2D3748", fg="#CBD5E0", font=("Arial", 9), justify=tk.LEFT,
                     wraplength=600).pack(anchor='w')
        content.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        return frame

    def create_progress_frame(self, parent):
        frame = tk.Frame(parent, bg="#1A202C")
        stats = self.lab_manager.get_student_statistics()
        tk.Label(frame, text="Прогресс выполнения лабораторных работ", bg="#1A202C", fg="#FFFFFF",
                 font=("Arial", 16, "bold")).pack(pady=20)
        stats_frame = tk.Frame(frame, bg="#2D3748", relief=tk.RAISED, bd=1)
        stats_frame.pack(fill=tk.X, padx=20, pady=10)
        for label, value in [("Всего работ:", stats['total_labs']), ("Выполнено:", stats['completed_labs']),
                             ("Общий балл:", f"{stats['total_score']:.1f}/{stats['max_total_score']:.1f}"),
                             ("Средний процент:", f"{stats['average_percentage']:.1f}%")]:
            sf = tk.Frame(stats_frame, bg="#2D3748")
            sf.pack(fill=tk.X, padx=15, pady=5)
            tk.Label(sf, text=label, bg="#2D3748", fg="#CBD5E0", font=("Arial", 10)).pack(side=tk.LEFT)
            tk.Label(sf, text=value, bg="#2D3748", fg="#FFFFFF", font=("Arial", 10, "bold")).pack(side=tk.RIGHT)
        if stats['lab_details']:
            details_frame = tk.Frame(frame, bg="#1A202C")
            details_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
            ttk.Label(details_frame, text="Детали по работам:", font=("Arial", 12, "bold")).pack(anchor='w', pady=(0, 10))
            tree = ttk.Treeview(details_frame, columns=("lab", "title", "pct", "grade"), show="headings", height=8)
            tree.heading("lab", text="Работа")
            tree.heading("title", text="Название")
            tree.heading("pct", text="Процент")
            tree.heading("grade", text="Оценка")
            for d in stats['lab_details']:
                tree.insert("", tk.END, values=(f"ЛР{d['lab_id']}",
                                                self.lab_manager.lab_works[d['lab_id']]['title'][:30] + "...",
                                                f"{d['percentage']:.1f}%", d['grade']))
            scrollbar = ttk.Scrollbar(details_frame, orient=tk.VERTICAL, command=tree.yview)
            tree.configure(yscrollcommand=scrollbar.set)
            tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        return frame

    def load_lab_work(self, lab_number):
        self.start_lab_work(lab_number)
        # после старта работы пересоздадим менеджер (проще закрыть старый и открыть новый)
        if self.lab_manager_window and self.lab_manager_window.winfo_exists():
            self.lab_manager_window.destroy()
        self.show_lab_manager()

    def check_lab_step(self, step_index):
        if not self.lab_manager.current_lab_work:
            messagebox.showwarning("Ошибка", "Лабораторная работа не запущена")
            return
        result = self.lab_manager.check_step_completion(step_index)
        if result['completed']:
            messagebox.showinfo("Проверка", f"Шаг выполнен! Оценка: {result.get('score', 0)}/{result.get('max_score', 0)}")
        else:
            messagebox.showerror("Проверка", f"Шаг не выполнен!\n{result.get('message', '')}")
