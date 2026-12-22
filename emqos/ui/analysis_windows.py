"""Вкладка анализа, окна графиков и измерений."""

import csv
import math
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

from emqos.components.active import PhaseModulatorComponent
from emqos.components.detector import SPDComponent
from emqos.components.instruments import SpectrumAnalyzerComponent
from emqos.ui.widgets import ModernButton


class AnalysisWindows:
    """Вкладка анализа, окна графиков и измерений."""

    def create_analysis_tab(self, parent):
        frame = tk.Frame(parent, bg="#0F1218")
        analysis_buttons = [
            ("График мощности", "#34D399", self.show_power_plot),
            ("Спектральный анализ", "#5B8CFF", self.show_spectrum_plot),
            ("Временной анализ", "#FBBF24", self.show_temporal_analysis),
            ("Анализ ошибок", "#F87171", self.show_error_analysis),
            ("Детальный анализ", "#A78BFA", self.show_data_analysis),
        ]
        for text, dot_color, command in analysis_buttons:
            button = ModernButton(
                frame, text=text, accent_dot=dot_color, command=command,
                width=260, height=36, radius=7, font_size=11,
                hover_border="#5B8CFF",
            )
            button.pack(fill=tk.X, pady=3, padx=12)
            button.bind('<Configure>', lambda event, b=button: b._rebuild(event.width), add='+')
        ttk.Separator(frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        ttk.Label(frame, text="Быстрый анализ:", font=("Segoe UI", 9, "bold")).pack(anchor='w', padx=10, pady=5)
        comp_frame = tk.Frame(frame, bg="#0F1218")
        comp_frame.pack(fill=tk.X, padx=10, pady=5)
        ttk.Label(comp_frame, text="Компонент:").pack(side=tk.LEFT, padx=(0, 5))
        self.analysis_combo = ttk.Combobox(comp_frame, state="readonly", width=20)
        self.analysis_combo.pack(side=tk.LEFT)
        ttk.Label(frame, text="Тип анализа:", font=("Segoe UI", 9, "bold")).pack(anchor='w', padx=10, pady=(10, 5))
        analysis_type = tk.StringVar(value="power")
        for text, value in [("Мощность", "power"), ("Спектр", "spectrum"), ("Время", "temporal"),
                            ("Ошибки", "errors")]:
            ttk.Radiobutton(frame, text=text, variable=analysis_type, value=value).pack(anchor='w', padx=20)
        run_button = ModernButton(
            frame, text="Выполнить анализ",
            command=lambda: self.quick_analysis(self.analysis_combo.get(), analysis_type.get()),
            width=220, height=38, radius=7, anchor="center", bold=True, font_size=11,
            fill="#4F7DF0", hover_fill="#5B8CFF", press_fill="#3E6AD8",
            border="#5B8CFF", hover_border="#7AA2FF", fg="#FFFFFF",
        )
        run_button.pack(fill=tk.X, padx=12, pady=18)
        run_button.bind('<Configure>', lambda event: run_button._rebuild(event.width), add='+')
        frame.pack(fill=tk.BOTH, expand=True)

    def _show_plot(self, fig, title, save_callback=None):
        """Отображает matplotlib фигуру внутри главного окна."""
        width = max(300, min(900, self.root.winfo_width() - 40))
        height = max(250, min(650, self.root.winfo_height() - 40))
        body, _close = self.open_inline_modal(title, max_width=width, max_height=height)
        if save_callback:
            bar = tk.Frame(body, bg="#0F1218")
            bar.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=6)
            ModernButton(bar, text="Сохранить график", command=save_callback,
                         width=160, height=30, radius=6, anchor="center",
                         fill="#4F7DF0", hover_fill="#5B8CFF", press_fill="#3E6AD8",
                         border="#5B8CFF", hover_border="#7AA2FF", fg="#FFFFFF").pack(side=tk.RIGHT)
        canvas = FigureCanvasTkAgg(fig, body)
        toolbar = NavigationToolbar2Tk(canvas, body)
        toolbar.update()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        canvas.draw()

    def update_component_list(self):
        comps = list(self.simulation_engine.components.keys())
        if self.analysis_combo.winfo_exists():
            self.analysis_combo['values'] = comps
            if comps and not self.analysis_combo.get():
                self.analysis_combo.set(comps[0])
        self.update_readouts()

    def show_power_plot(self, component_id=None):
        if component_id:
            comp = self.simulation_engine.components.get(component_id)
            if comp is None:
                messagebox.showerror("Ошибка", f"Компонент {component_id} не найден")
                return
            components = [comp]
        else:
            components = self.simulation_engine.components.values()
        fig = plt.Figure(figsize=(12, 8), dpi=100)
        ax = fig.add_subplot(111)
        has_data = False
        for comp in components:
            metrics = comp.get_performance_metrics()
            if 'output_power' in metrics and metrics['output_power']:
                ax.plot(metrics['output_power'][-100:], label=comp.id)
                has_data = True
        if has_data:
            ax.legend()
            ax.set_xlabel('Шаг симуляции')
            ax.set_ylabel('Мощность, Вт')
            self._show_plot(fig, "Мощность")
        else:
            messagebox.showinfo("Нет данных", "Нет данных о мощности для выбранного компонента")

    def show_spectrum_plot(self, component_id=None):
        fig = plt.Figure(figsize=(12, 8), dpi=100)
        ax = fig.add_subplot(111)
        spec_comp = None
        if component_id:
            comp = self.simulation_engine.components.get(component_id)
            if isinstance(comp, SpectrumAnalyzerComponent):
                spec_comp = comp
        else:
            for comp in self.simulation_engine.components.values():
                if isinstance(comp, SpectrumAnalyzerComponent):
                    spec_comp = comp
                    break
        if spec_comp and spec_comp.state.get('spectrum'):
            wls = list(spec_comp.state['spectrum'].keys())
            pows = list(spec_comp.state['spectrum'].values())
            ax.plot(wls, pows)
            ax.set_xlabel('Длина волны, м')
            ax.set_ylabel('Мощность, дБм')
            self._show_plot(fig, "Спектр")
        else:
            messagebox.showinfo("Нет данных", "Спектральный анализатор не найден или нет данных")

    def show_temporal_analysis(self, component_id=None):
        """Временной анализ – по сути график мощности, поэтому делегируем."""
        self.show_power_plot(component_id)

    def show_error_analysis(self, component_id=None):
        fig, axes = plt.subplots(2, 2, figsize=(12, 8), dpi=100)
        if component_id:
            comp = self.simulation_engine.components.get(component_id)
            if comp is None or not isinstance(comp, SPDComponent):
                messagebox.showinfo("Нет данных", "Выбранный компонент не является SPD")
                return
            spds = [comp]
        else:
            spds = [c for c in self.simulation_engine.components.values() if isinstance(c, SPDComponent)]
        for i, spd in enumerate(spds[:4]):
            ax = axes.flat[i]
            if 'count_rate' in spd.performance_metrics and spd.performance_metrics['count_rate']:
                ax.plot(spd.performance_metrics['count_rate'][-50:])
                ax.set_title(f"Детектор {spd.id}")
                ax.set_xlabel('Шаг симуляции')
                ax.set_ylabel('Скорость счёта, Гц')
        for i in range(len(spds), 4):
            axes.flat[i].set_visible(False)
        if spds:
            self._show_plot(fig, "Ошибки детекторов")
        else:
            messagebox.showinfo("Нет данных", "Детекторы SPD не найдены")

    def show_oscilloscope(self, component_id=None):
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5), dpi=100)
        has_signal = False
        for comp in (self.simulation_engine.components.values() if not component_id
                    else [self.simulation_engine.components.get(component_id)]):
            if not comp:
                continue
            if 'output_power' in comp.performance_metrics and comp.performance_metrics['output_power']:
                signal = comp.performance_metrics['output_power'][-100:]
                ax1.plot(signal, label=comp.id)
                fft = np.fft.fft(signal)
                freqs = np.fft.fftfreq(len(signal))
                ax2.plot(freqs[:len(freqs)//2], np.abs(fft)[:len(fft)//2])
                has_signal = True
        if has_signal:
            ax1.legend()
            ax1.set_xlabel('Отсчёты')
            ax1.set_ylabel('Мощность, Вт')
            ax1.set_title('Временная область')
            ax2.set_xlabel('Частота (нормированная)')
            ax2.set_ylabel('|Амплитуда|')
            ax2.set_title('Частотная область')
            self._show_plot(fig, "Осциллограф")
        else:
            messagebox.showinfo("Нет данных", "Нет данных для осциллографа")

    def quick_analysis(self, component_id, analysis_type):
        if not component_id:
            messagebox.showwarning("Анализ", "Выберите компонент в выпадающем списке")
            return
        if analysis_type == "power":
            self.show_power_plot(component_id)
        elif analysis_type == "spectrum":
            self.show_spectrum_plot(component_id)
        elif analysis_type == "temporal":
            self.show_temporal_analysis(component_id)
        elif analysis_type == "errors":
            self.show_error_analysis(component_id)

    def show_component_metrics(self):
        if self.selected_component:
            self.dirty_metrics = True
            self.update_metrics_display()
            self.right_notebook.select(2)
        else:
            messagebox.showinfo("Метрики", "Сначала выберите компонент")

    def show_system_metrics(self):
        metrics = self.simulation_engine.get_system_metrics()
        msg = "Системные метрики:\n\n" + "\n".join(f"{k}: {v}" for k, v in metrics.items())
        messagebox.showinfo("Системные метрики", msg)

    def show_spectrum_analyzer(self):
        for comp in self.simulation_engine.components.values():
            if isinstance(comp, SpectrumAnalyzerComponent):
                self.select_component(comp.id)
                return
        self.add_component(SpectrumAnalyzerComponent)

    def show_data_analysis(self):
        """Расширенная панель анализа внутри главного окна: SPD, QBER, отладка, экспорт."""
        top, _close = self.open_inline_modal("Анализ данных", fill=True)

        if not hasattr(self, 'qber_history'):
            self.qber_history = []

        # Вспомогательная функция для копирования текста
        def make_text_copyable(tw):
            tw.bind('<Control-c>', lambda e: tw.event_generate('<<Copy>>'))
            tw.bind('<Control-a>', lambda e: tw.tag_add('sel', '1.0', 'end'))
            tw.bind('<Key>', lambda e: 'break' if e.keysym not in (
                'Control_L', 'Control_R', 'c', 'C', 'a', 'A',
                'Tab', 'F5', 'F6', 'F7', 'Left', 'Right', 'Up', 'Down',
                'Home', 'End', 'Prior', 'Next'
            ) else None)
            tw.bind('<<Paste>>', lambda e: 'break')
            tw.bind('<Button-1>', lambda e: tw.focus_set())
            tw.bind('<B1-Motion>', lambda e: None)

        # Форматирование малых чисел
        def fmt_small(val):
            if val == 0:
                return "0"
            if abs(val) < 1e-4:
                return f"{val:.2e}"
            return f"{val:.6g}"

        nb = ttk.Notebook(top)
        nb.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # ================== Вкладка SPD ==================
        spd_tab = ttk.Frame(nb)
        nb.add(spd_tab, text="SPD")
        spd_list_frame = ttk.Frame(spd_tab)
        spd_list_frame.pack(fill=tk.X, padx=10, pady=5)
        ttk.Label(spd_list_frame, text="Детекторы:", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT)
        spd_combo = ttk.Combobox(spd_list_frame, state="readonly", width=25)
        spd_combo.pack(side=tk.LEFT, padx=10)
        ttk.Button(spd_list_frame, text="Обновить", command=lambda: refresh_spd_list()).pack(side=tk.LEFT)

        spd_data_text = tk.Text(spd_tab, height=15, bg="#1C212C", fg="#C9D1E0", font=("Consolas", 10), wrap=tk.WORD)
        spd_data_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        make_text_copyable(spd_data_text)

        def refresh_spd_list():
            spd_ids = [cid for cid, c in self.simulation_engine.components.items() if isinstance(c, SPDComponent)]
            spd_combo['values'] = spd_ids
            if spd_ids:
                spd_combo.set(spd_ids[0])
        refresh_spd_list()

        def show_spd_data():
            spd_id = spd_combo.get()
            if not spd_id:
                return
            comp = self.simulation_engine.components.get(spd_id)
            if not comp:
                return
            metrics = comp.get_performance_metrics()
            text = f"=== {spd_id} ({comp.type}) ===\n"
            if metrics.get('counts'):
                text += f"• Отсчётов: {metrics['counts'][-1]}\n"
            if metrics.get('count_rate'):
                text += f"• Тек. скорость: {metrics['count_rate'][-1]:.1f} Гц\n"
            if metrics.get('detection_time'):
                text += "• Последние времена (с):\n"
                for t in metrics['detection_time'][-10:]:
                    text += f"  {t:.9f}\n"
            if metrics.get('mean_photons'):
                text += f"• Средн. фотонов: {fmt_small(metrics['mean_photons'][-1])}\n"
            if metrics.get('detection_probability'):
                text += f"• P(det): {fmt_small(metrics['detection_probability'][-1])}\n"
            if hasattr(comp, 'state') and 'timing_histogram' in comp.state:
                hist = comp.state['timing_histogram']
                if any(hist.values()):
                    text += "• Гистограмма (последние 10 бинов):\n"
                    for b, cnt in sorted(hist.items())[-10:]:
                        text += f"  bin {b}: {cnt}\n"
                else:
                    text += "• Гистограмма: нет отсчётов\n"
            else:
                text += "• Гистограмма недоступна\n"
            spd_data_text.config(state=tk.NORMAL)
            spd_data_text.delete(1.0, tk.END)
            spd_data_text.insert(1.0, text)
            spd_data_text.config(state=tk.NORMAL)

        ttk.Button(spd_tab, text="Показать данные", command=show_spd_data).pack(pady=5)

        # ================== Вкладка QBER ==================
        qber_tab = ttk.Frame(nb)
        nb.add(qber_tab, text="QBER (BB84)")
        qber_text = tk.Text(qber_tab, height=15, bg="#1C212C", fg="#C9D1E0", font=("Consolas", 10), wrap=tk.WORD)
        qber_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        make_text_copyable(qber_text)

        qber_auto_update = True

        def calc_qber():
            text = "=== QBER ===\n"
            # Данные из лабораторной работы
            if self.lab_manager and 4 in self.lab_manager.progress:
                meas = self.lab_manager.progress[4].get('measurements', {})
                if 'qber' in meas:
                    text += f"• QBER (ЛР4): {meas['qber']['value']} {meas['qber']['units']}\n"
                else:
                    text += "• QBER не сохранён в ЛР4\n"
            else:
                text += "• ЛР4 не активна\n"

            # Ручной расчёт (приближённый, корректен только при случайных базисах)
            spds = [c for c in self.simulation_engine.components.values() if isinstance(c, SPDComponent)]
            if len(spds) >= 2:
                spd1, spd2 = spds[0], spds[1]
                cnt1 = spd1.performance_metrics.get('counts', [0])[-1]
                cnt2 = spd2.performance_metrics.get('counts', [0])[-1]
                text += f"\n--- Ручной расчёт (текущие фазы) ---\n"
                text += f"• SPD1: {cnt1} отсчётов\n"
                text += f"• SPD2: {cnt2} отсчётов\n"

                alice_mod = bob_mod = None
                for cid, comp in self.simulation_engine.components.items():
                    if isinstance(comp, PhaseModulatorComponent):
                        if 'alice' in cid.lower():
                            alice_mod = comp
                        elif 'bob' in cid.lower():
                            bob_mod = comp
                if alice_mod and bob_mod:
                    alice_phase = alice_mod.parameters.get('phase_shift', 0.0)
                    bob_phase = bob_mod.parameters.get('phase_shift', 0.0)
                    alice_basis = 'Z' if (abs(alice_phase - 0) < 0.1 or abs(alice_phase - math.pi/2) < 0.1) else 'X'
                    bob_basis = 'Z' if (abs(bob_phase - 0) < 0.1 or abs(bob_phase - math.pi/2) < 0.1) else 'X'
                    text += f"• Алиса: {alice_phase:.2f} рад ({alice_basis})\n"
                    text += f"• Боб: {bob_phase:.2f} рад ({bob_basis})\n"
                    if alice_basis == bob_basis:
                        if abs(alice_phase - bob_phase) < 0.1 or abs(alice_phase - bob_phase - 2*math.pi) < 0.1:
                            errors = cnt2
                            expected = 'SPD1'
                        else:
                            errors = cnt1
                            expected = 'SPD2'
                        total = cnt1 + cnt2
                        if total > 0:
                            qber_val = (errors / total) * 100
                            text += f"• Ожидался {expected}, ошибок: {errors}/{total}\n"
                            text += f"• QBER ≈ {fmt_small(qber_val)}%\n"
                            text += "⚠️ Этот расчёт точен только при случайных базисах (ЛР4)\n"
                            self.qber_history.append((self.simulation_engine.simulation_time, qber_val))
                            if len(self.qber_history) > 200:
                                self.qber_history.pop(0)
                        else:
                            text += "• Нет отсчётов для расчёта QBER\n"
                    else:
                        text += "• Базисы не совпадают – QBER не определён\n"
                else:
                    text += "• Не найдены фазовые модуляторы\n"
            else:
                text += "• Недостаточно SPD для расчёта\n"

            qber_text.config(state=tk.NORMAL)
            qber_text.delete(1.0, tk.END)
            qber_text.insert(1.0, text)
            qber_text.config(state=tk.NORMAL)

        qber_after_id = [None]

        def _cancel_qber_after():
            if qber_after_id[0] is not None:
                try:
                    top.after_cancel(qber_after_id[0])
                except tk.TclError:
                    pass
                try:
                    self._global_after_ids.remove(qber_after_id[0])
                except (ValueError, AttributeError):
                    pass
                qber_after_id[0] = None

        def auto_update_qber():
            if getattr(self, '_closing', False):
                return
            if not qber_auto_update:
                return
            try:
                if not top.winfo_exists():
                    return
            except tk.TclError:
                return
            try:
                calc_qber()
            except tk.TclError:
                return
            qber_after_id[0] = self._tracked_after(top, 2000, auto_update_qber)

        auto_update_qber()

        def on_close():
            nonlocal qber_auto_update
            qber_auto_update = False
            _cancel_qber_after()
            self._safe_destroy(top)

        self._inline_on_close_handler = on_close

        def _on_top_destroy_qber(event):
            if event.widget is not top:
                return
            nonlocal qber_auto_update
            qber_auto_update = False
            _cancel_qber_after()

        top.bind('<Destroy>', _on_top_destroy_qber, add='+')

        ttk.Button(qber_tab, text="Обновить сейчас", command=calc_qber).pack(pady=5)

        # ================== Вкладка Состояния BB84 ==================
        state_tab = ttk.Frame(nb)
        nb.add(state_tab, text="Состояния BB84")
        state_text = tk.Text(state_tab, height=15, bg="#1C212C", fg="#C9D1E0", font=("Consolas", 10), wrap=tk.WORD)
        state_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        make_text_copyable(state_text)

        def show_bb84_states():
            if not self.lab_manager or self.lab_manager.current_lab_work != 4:
                state_text.config(state=tk.NORMAL)
                state_text.delete(1.0, tk.END)
                state_text.insert(1.0, "ЛР4 не активна. Запустите лабораторную работу BB84.")
                state_text.config(state=tk.NORMAL)
                return
            alice_phase_mod = bob_phase_mod = None
            spd1 = spd2 = None
            for cid, comp in self.simulation_engine.components.items():
                if 'alice' in cid and isinstance(comp, PhaseModulatorComponent):
                    alice_phase_mod = comp
                elif 'bob' in cid and isinstance(comp, PhaseModulatorComponent):
                    bob_phase_mod = comp
                elif cid == 'spd1_bob':
                    spd1 = comp
                elif cid == 'spd2_bob':
                    spd2 = comp
            text = "=== Состояния BB84 ===\n"
            if alice_phase_mod:
                phase = alice_phase_mod.parameters.get('phase_shift', 0)
                text += f"• Алиса: phase={phase:.2f} рад "
                if abs(phase - 0) < 0.1: text += "(0°)\n"
                elif abs(phase - math.pi/2) < 0.1: text += "(90°)\n"
                elif abs(phase - math.pi/4) < 0.1: text += "(45°)\n"
                elif abs(phase - 3*math.pi/4) < 0.1: text += "(135°)\n"
                else: text += "\n"
            if bob_phase_mod:
                phase = bob_phase_mod.parameters.get('phase_shift', 0)
                text += f"• Боб: phase={phase:.2f} рад "
                if abs(phase - 0) < 0.1: text += "(Z базис)\n"
                elif abs(phase - math.pi/2) < 0.1: text += "(X базис)\n"
                else: text += "\n"
            if spd1:
                text += f"• SPD1 отсчётов: {spd1.performance_metrics.get('counts',[0])[-1]}\n"
            if spd2:
                text += f"• SPD2 отсчётов: {spd2.performance_metrics.get('counts',[0])[-1]}\n"
            state_text.config(state=tk.NORMAL)
            state_text.delete(1.0, tk.END)
            state_text.insert(1.0, text)
            state_text.config(state=tk.NORMAL)

        ttk.Button(state_tab, text="Обновить состояния", command=show_bb84_states).pack(pady=5)
        show_bb84_states()

        # ================== Вкладка Отладка SPD ==================
        debug_tab = ttk.Frame(nb)
        nb.add(debug_tab, text="Отладка SPD")
        debug_text = tk.Text(debug_tab, height=15, bg="#1C212C", fg="#C9D1E0", font=("Consolas", 10), wrap=tk.WORD)
        debug_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        make_text_copyable(debug_text)

        def refresh_debug():
            lines = []
            for cid, comp in self.simulation_engine.components.items():
                if isinstance(comp, SPDComponent):
                    lines.append(f"{cid}:")
                    if hasattr(comp, 'state') and 'timing_histogram' in comp.state:
                        hist = comp.state['timing_histogram']
                        if hist:
                            total = sum(hist.values())
                            lines.append(f"  Бинов: {len(hist)}, всего отсчётов в гистограмме: {total}")
                            lines.append(f"  Примеры бинов: {list(hist.items())[:5]}")
                        else:
                            lines.append("  Гистограмма существует, но пуста (0 бинов)")
                    else:
                        lines.append("  Нет timing_histogram в state")
            debug_text.config(state=tk.NORMAL)
            debug_text.delete(1.0, tk.END)
            debug_text.insert(1.0, "\n".join(lines) if lines else "Нет SPD")
            debug_text.config(state=tk.NORMAL)

        ttk.Button(debug_tab, text="Обновить отладку", command=refresh_debug).pack(pady=5)
        refresh_debug()

        # ================== Вкладка Графики (исправлено!) ==================
        graph_tab = ttk.Frame(nb)
        nb.add(graph_tab, text="Графики")
        graph_control = ttk.Frame(graph_tab)
        graph_control.pack(fill=tk.X, padx=10, pady=5)
        ttk.Label(graph_control, text="Тип графика:").pack(side=tk.LEFT)
        graph_type = tk.StringVar(value="power")
        ttk.Radiobutton(graph_control, text="Мощность", variable=graph_type, value="power").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(graph_control, text="Скорость счёта SPD", variable=graph_type, value="count_rate").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(graph_control, text="QBER (график)", variable=graph_type, value="qber_plot").pack(side=tk.LEFT, padx=5)

        auto_graph_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(graph_control, text="Автообновление графика", variable=auto_graph_var).pack(side=tk.LEFT, padx=20)

        graph_frame = ttk.Frame(graph_tab)
        graph_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        current_graph_canvas = [None]

        def draw_graph():
            if current_graph_canvas[0]:
                current_graph_canvas[0].get_tk_widget().destroy()
            fig = plt.Figure(figsize=(8, 5), dpi=100)
            ax = fig.add_subplot(111)
            typ = graph_type.get()
            if typ == "power":
                for c in self.simulation_engine.components.values():
                    metrics = c.get_performance_metrics()
                    if 'output_power' in metrics and metrics['output_power']:
                        ax.plot(metrics['output_power'][-100:], label=c.id)
                ax.set_xlabel("Шаг")
                ax.set_ylabel("Мощность, Вт")
                ax.legend()
            elif typ == "count_rate":
                # График скорости счёта (count_rate) для всех SPD
                spds = [c for c in self.simulation_engine.components.values() if isinstance(c, SPDComponent)]
                if not spds:
                    ax.text(0.5, 0.5, "Нет SPD в схеме", ha='center', va='center', transform=ax.transAxes)
                else:
                    for spd in spds:
                        rates = spd.performance_metrics.get('count_rate', [])
                        if rates:
                            ax.plot(rates[-100:], label=spd.id)
                    ax.set_xlabel("Шаг симуляции (последние 100)")
                    ax.set_ylabel("Скорость счёта, Гц")
                    ax.legend()
            elif typ == "qber_plot":
                if self.qber_history:
                    times, qbers = zip(*self.qber_history)
                    ax.plot(times, qbers, 'o-', color='#F87171')
                    ax.set_xlabel("Время симуляции, с")
                    ax.set_ylabel("QBER, %")
                    ax.set_title("Динамика QBER")
                    ax.grid(True, alpha=0.3)
                else:
                    ax.text(0.5, 0.5, "Нет данных QBER.\nНажмите «Обновить сейчас» на вкладке QBER.",
                            ha='center', va='center', transform=ax.transAxes)
            fig.tight_layout()
            canvas = FigureCanvasTkAgg(fig, graph_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
            current_graph_canvas[0] = canvas

        graph_after_id = [None]

        def _cancel_graph_after():
            if graph_after_id[0] is not None:
                try:
                    top.after_cancel(graph_after_id[0])
                except tk.TclError:
                    pass
                try:
                    self._global_after_ids.remove(graph_after_id[0])
                except (ValueError, AttributeError):
                    pass
                graph_after_id[0] = None

        def auto_update_graph():
            if getattr(self, '_closing', False):
                return
            try:
                if not top.winfo_exists():
                    return
            except tk.TclError:
                return
            try:
                if auto_graph_var.get() and graph_type.get() == "qber_plot":
                    draw_graph()
            except tk.TclError:
                return
            graph_after_id[0] = self._tracked_after(top, 2000, auto_update_graph)

        auto_update_graph()

        def _on_top_destroy_graph(event):
            if event.widget is not top:
                return
            _cancel_graph_after()

        top.bind('<Destroy>', _on_top_destroy_graph, add='+')

        ttk.Button(graph_control, text="Построить", command=draw_graph).pack(side=tk.LEFT, padx=20)
        draw_graph()

        # ================== Вкладка Экспорт ==================
        export_tab = ttk.Frame(nb)
        nb.add(export_tab, text="Экспорт")
        ttk.Label(export_tab, text="Экспорт данных SPD в CSV", font=("Segoe UI", 10, "bold")).pack(pady=10)

        def export_spd_csv():
            spds = [c for c in self.simulation_engine.components.values() if isinstance(c, SPDComponent)]
            if not spds:
                messagebox.showwarning("Экспорт", "Нет SPD для экспорта")
                return
            filename = filedialog.asksaveasfilename(defaultextension=".csv",
                                                    filetypes=[("CSV files", "*.csv")])
            if not filename:
                return
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                header = ['detector', 'total_counts', 'count_rate', 'last_detection_time', 'mean_photons']
                writer.writerow(header)
                for spd in spds:
                    m = spd.get_performance_metrics()
                    row = [
                        spd.id,
                        m.get('counts', [0])[-1],
                        m.get('count_rate', [0])[-1],
                        m.get('detection_time', [0])[-1] if m.get('detection_time') else 0,
                        fmt_small(m.get('mean_photons', [0])[-1])
                    ]
                    writer.writerow(row)
            messagebox.showinfo("Экспорт", f"Данные SPD сохранены в {filename}")

        ttk.Button(export_tab, text="Экспортировать SPD в CSV", command=export_spd_csv).pack(pady=5)
