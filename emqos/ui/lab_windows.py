"""Окна запуска и прохождения лабораторных работ."""

import tkinter as tk
from tkinter import messagebox, ttk

from emqos.ui.widgets import ModernButton


class LabWindows:
    """Окна запуска и прохождения лабораторных работ."""

    def show_student_overlay(self, on_done=None, allow_skip=True):
        """Показывает встроенную панель ввода данных студента прямо внутри главного окна."""
        self._close_student_overlay()
        overlay = tk.Frame(self.root, bg="#0B0E14")
        overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
        overlay.lift()
        self._student_overlay = overlay

        card = tk.Frame(overlay, bg="#161B24", highlightbackground="#2A3140",
                        highlightthickness=1, padx=32, pady=28)
        card.place(relx=0.5, rely=0.46, anchor="center")

        tk.Label(card, text="EMQOS 4.0", font=("Segoe UI", 20, "bold"),
                 bg="#161B24", fg="#5B8CFF").pack(anchor="w")
        tk.Label(card, text="Данные студента", font=("Segoe UI Semibold", 12),
                 bg="#161B24", fg="#F1F5F9").pack(anchor="w", pady=(6, 2))
        tk.Label(card, text="Укажите ФИО и группу один раз — они будут использоваться для всех ЛР и отчётов.",
                 font=("Segoe UI", 9), bg="#161B24", fg="#7D869B",
                 wraplength=340, justify=tk.LEFT).pack(anchor="w", pady=(0, 18))

        tk.Label(card, text="ФИО", font=("Segoe UI Semibold", 9),
                 bg="#161B24", fg="#C9D1E0").pack(anchor="w", pady=(0, 4))
        name_var = tk.StringVar(value=getattr(self, "student_name", ""))
        name_entry = ttk.Entry(card, textvariable=name_var, width=38)
        name_entry.pack(fill=tk.X, pady=(0, 12))

        tk.Label(card, text="Группа", font=("Segoe UI Semibold", 9),
                 bg="#161B24", fg="#C9D1E0").pack(anchor="w", pady=(0, 4))
        group_var = tk.StringVar(value=getattr(self, "student_group", ""))
        group_entry = ttk.Entry(card, textvariable=group_var, width=38)
        group_entry.pack(fill=tk.X, pady=(0, 6))

        error_label = tk.Label(card, text="", font=("Segoe UI", 9),
                               bg="#161B24", fg="#F87171", anchor="w")
        error_label.pack(fill=tk.X, pady=(0, 14))

        def submit(_event=None):
            name = name_var.get().strip()
            group = group_var.get().strip()
            if not name or not group:
                error_label.config(text="Заполните оба поля: ФИО и группа")
                if not name:
                    name_entry.focus_set()
                else:
                    group_entry.focus_set()
                return
            self.student_name = name
            self.student_group = group
            if self.lab_manager is not None:
                self.lab_manager.student_name = name
                self.lab_manager.student_group = group
            self._update_student_badge()
            self._close_student_overlay()
            if on_done:
                on_done()

        def skip():
            self._close_student_overlay()

        name_entry.bind("<Return>", lambda _e: group_entry.focus_set())
        group_entry.bind("<Return>", submit)
        overlay.bind("<Escape>", lambda _e: skip() if allow_skip else None)

        btn_row = tk.Frame(card, bg="#161B24")
        btn_row.pack(fill=tk.X)
        ModernButton(
            btn_row, text="Продолжить", command=submit,
            width=160, height=34, radius=7, anchor="center", bold=True,
            bg="#161B24", fill="#4F7DF0", hover_fill="#5B8CFF", press_fill="#3E6AD8",
            border="#5B8CFF", hover_border="#7AA2FF", fg="#FFFFFF",
        ).pack(side=tk.LEFT, padx=(0, 12))
        if allow_skip:
            ModernButton(
                btn_row, text="Пропустить", command=skip,
                width=148, height=34, radius=7, anchor="center",
                bg="#161B24", fill="#1C212C", hover_fill="#252D3D", press_fill="#2E3950",
                border="#2A3140", hover_border="#475569", fg="#C9D1E0",
            ).pack(side=tk.RIGHT)

        name_entry.focus_set()

    def _close_student_overlay(self):
        overlay = getattr(self, "_student_overlay", None)
        if overlay is not None:
            try:
                if overlay.winfo_exists():
                    overlay.destroy()
            except tk.TclError:
                pass
            self._student_overlay = None

    def _update_student_badge(self):
        label = getattr(self, "student_label", None)
        if label is None or not label.winfo_exists():
            return
        name = getattr(self, "student_name", "").strip()
        group = getattr(self, "student_group", "").strip()
        if name and group:
            label.config(text=f"{name} · {group}", fg="#C9D1E0")
        else:
            label.config(text="Студент не указан", fg="#7D869B")

    def _launch_lab_work(self, lab_number):
        self._history_record()
        self.lab_manager.start_lab_work(lab_number, self.student_name, self.student_group)
        self.dirty_metrics = True
        self._history_select()
        self.selected_component = None
        self.selected_components = set()
        self._clear_props_frame()
        self.no_selection_label.pack(pady=50)
        if hasattr(self, 'sim_duration_var') and lab_number in (2, 3):
            self.sim_duration_var.set('0.00001' if lab_number == 2 else '0.0025')
        self.redraw_all()
        self.update_component_list()
        self.refresh_lab_guide()
        self.right_notebook.select(0)
        if hasattr(self, "lab_sub_notebook"):
            self.lab_sub_notebook.select(0)
        self.status_message.config(text=f"Запущена ЛР{lab_number}")

    def start_lab_work(self, lab_number):
        if getattr(self, "student_name", "").strip() and getattr(self, "student_group", "").strip():
            self._launch_lab_work(lab_number)
            return
        self.show_student_overlay(on_done=lambda: self._launch_lab_work(lab_number))

    def load_selected_lab(self, combobox):
        sel = combobox.get()
        if sel:
            lab_number = int(sel[2])
            self.start_lab_work(lab_number)

    def show_lab_manager(self):
        """Открывает встроенную вкладку «Ход работы» вместо отдельного окна менеджера ЛР."""
        self.refresh_lab_guide()
        if hasattr(self, "right_notebook"):
            self.right_notebook.select(0)
        if hasattr(self, "lab_sub_notebook"):
            self.lab_sub_notebook.select(0 if self.lab_manager.current_lab_work else 2)

    def show_certificate_inline(self, title, cert, save_callback=None):
        """Показывает сертификат внутри главного окна."""
        body, close = self.open_inline_modal(title, max_width=640, max_height=460)
        txt = tk.Text(body, font=("Consolas", 10), wrap=tk.NONE, bg="#1C212C", fg="#C9D1E0",
                      bd=0, padx=12, pady=12)
        sbx = ttk.Scrollbar(body, orient=tk.HORIZONTAL, command=txt.xview)
        sby = ttk.Scrollbar(body, orient=tk.VERTICAL, command=txt.yview)
        txt.configure(xscrollcommand=sbx.set, yscrollcommand=sby.set)
        txt.insert("1.0", cert)
        txt.config(state=tk.DISABLED)
        bf = tk.Frame(body, bg="#0F1218")
        bf.pack(side=tk.BOTTOM, fill=tk.X, padx=12, pady=10)
        if save_callback:
            ModernButton(bf, text="Сохранить", command=save_callback,
                         width=120, height=32, radius=7, anchor="center", bold=True,
                         fill="#4F7DF0", hover_fill="#5B8CFF", press_fill="#3E6AD8",
                         border="#5B8CFF", hover_border="#7AA2FF", fg="#FFFFFF").pack(side=tk.RIGHT)
        ModernButton(bf, text="Закрыть", command=close,
                     width=110, height=32, radius=7, anchor="center").pack(side=tk.RIGHT, padx=(0, 8))
        txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(12, 0), pady=(12, 0))
        sby.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 12), pady=(12, 0))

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
        frame = tk.Frame(parent, bg="#0F1218")
        scrollbar = ttk.Scrollbar(frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas = tk.Canvas(frame, bg="#0F1218", highlightthickness=0, yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=canvas.yview)
        content = tk.Frame(canvas, bg="#0F1218")
        canvas.create_window((0, 0), window=content, anchor="nw")
        tk.Label(content, text=f"Лабораторная работа №{lab_work['id']}", bg="#0F1218", fg="#FFFFFF",
                 font=("Segoe UI", 16, "bold")).pack(pady=20)
        tk.Label(content, text=lab_work['title'], bg="#0F1218", fg="#5B8CFF", font=("Segoe UI", 14)).pack(pady=(0, 20))
        progress = self.lab_manager.get_progress(lab_work['id'])
        for step in lab_work['steps']:
            step_frame = tk.Frame(content, bg="#1C212C", relief=tk.FLAT, bd=0,
                                  highlightbackground="#2A3140", highlightthickness=1)
            step_frame.pack(fill=tk.X, padx=20, pady=5)
            header = tk.Frame(step_frame, bg="#1C212C")
            header.pack(fill=tk.X, padx=10, pady=10)
            tk.Label(header, text=f"Шаг {step['id']}", bg="#1C212C", fg="#FFFFFF", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT)
            tk.Label(header, text=step['title'], bg="#1C212C", fg="#C9D1E0", font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=(10, 0))
            if step['id'] - 1 in progress.get('completed_steps', []):
                tk.Label(header, text="✓ ВЫПОЛНЕНО", bg="#34D399", fg="#FFFFFF", font=("Segoe UI", 8, "bold"), padx=5, pady=2).pack(side=tk.RIGHT)
            else:
                tk.Label(header, text="○ НЕ ВЫПОЛНЕНО", bg="#7D869B", fg="#FFFFFF", font=("Segoe UI", 8, "bold"), padx=5, pady=2).pack(side=tk.RIGHT)
            instr = tk.Text(step_frame, height=4, bg="#2A3140", fg="#C9D1E0", font=("Segoe UI", 9), wrap=tk.WORD)
            instr.insert(1.0, step['instructions'])
            instr.config(state=tk.DISABLED)
            instr.pack(fill=tk.X, padx=10, pady=(0, 10))
            if step['id'] - 1 not in progress.get('completed_steps', []):
                ModernButton(step_frame, text="Проверить выполнение",
                             command=lambda s=step['id'] - 1: self.check_lab_step(s),
                             bg="#1C212C", width=190, anchor="center").pack(pady=(0, 10))
        content.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        return frame

    def create_all_labs_frame(self, parent):
        frame = tk.Frame(parent, bg="#0F1218")
        scrollbar = ttk.Scrollbar(frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas = tk.Canvas(frame, bg="#0F1218", highlightthickness=0, yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=canvas.yview)
        content = tk.Frame(canvas, bg="#0F1218")
        canvas.create_window((0, 0), window=content, anchor="nw")
        for lab_number, lab in self.lab_manager.lab_works.items():
            lab_frame = tk.Frame(content, bg="#1C212C", relief=tk.FLAT, bd=0,
                                 highlightbackground="#2A3140", highlightthickness=1)
            lab_frame.pack(fill=tk.X, padx=20, pady=10)
            info = tk.Frame(lab_frame, bg="#1C212C")
            info.pack(fill=tk.X, padx=15, pady=15)
            tk.Label(info, text=f"ЛР{lab_number}", bg="#1C212C", fg="#5B8CFF", font=("Segoe UI", 14, "bold")).pack(side=tk.LEFT)
            tk.Label(info, text=lab['title'], bg="#1C212C", fg="#FFFFFF", font=("Segoe UI", 12)).pack(side=tk.LEFT, padx=(10, 20))
            ModernButton(info, text="Загрузить", command=lambda ln=lab_number: self.load_lab_work(ln),
                         bg="#1C212C", width=115, anchor="center", fg="#34D399").pack(side=tk.RIGHT)
            desc = tk.Frame(lab_frame, bg="#1C212C")
            desc.pack(fill=tk.X, padx=15, pady=(0, 15))
            objectives_text = "\n".join([f"• {obj}" for obj in lab['objectives'][:2]])
            if len(lab['objectives']) > 2:
                objectives_text += "\n• ..."
            tk.Label(desc, text=objectives_text, bg="#1C212C", fg="#C9D1E0", font=("Segoe UI", 9), justify=tk.LEFT,
                     wraplength=600).pack(anchor='w')
        content.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        return frame

    def create_progress_frame(self, parent):
        frame = tk.Frame(parent, bg="#0F1218")
        stats = self.lab_manager.get_student_statistics()
        tk.Label(frame, text="Прогресс выполнения лабораторных работ", bg="#0F1218", fg="#FFFFFF",
                 font=("Segoe UI", 16, "bold")).pack(pady=20)
        stats_frame = tk.Frame(frame, bg="#1C212C", relief=tk.FLAT, bd=0,
                               highlightbackground="#2A3140", highlightthickness=1)
        stats_frame.pack(fill=tk.X, padx=20, pady=10)
        for label, value in [("Всего работ:", stats['total_labs']), ("Выполнено:", stats['completed_labs']),
                             ("Общий балл:", f"{stats['total_score']:.1f}/{stats['max_total_score']:.1f}"),
                             ("Средний процент:", f"{stats['average_percentage']:.1f}%")]:
            sf = tk.Frame(stats_frame, bg="#1C212C")
            sf.pack(fill=tk.X, padx=15, pady=5)
            tk.Label(sf, text=label, bg="#1C212C", fg="#C9D1E0", font=("Segoe UI", 10)).pack(side=tk.LEFT)
            tk.Label(sf, text=value, bg="#1C212C", fg="#FFFFFF", font=("Segoe UI", 10, "bold")).pack(side=tk.RIGHT)
        if stats['lab_details']:
            details_frame = tk.Frame(frame, bg="#0F1218")
            details_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
            ttk.Label(details_frame, text="Детали по работам:", font=("Segoe UI", 12, "bold")).pack(anchor='w', pady=(0, 10))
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
