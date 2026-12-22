"""Undoable scheme snapshots, kept separately for each laboratory."""

from tkinter import messagebox

from emqos.project import scheme_from_data, scheme_to_data


class SchemeHistory:
    def _history_key(self):
        return self.lab_manager.current_lab_work

    def _history_begin(self):
        self._scheme_histories = {}
        self._history_select()

    def _history_select(self):
        key = self._history_key()
        if key not in self._scheme_histories:
            self._scheme_histories[key] = [[scheme_to_data(self.simulation_engine)], 0]

    def _history_record(self):
        if not hasattr(self, '_scheme_histories'):
            return
        self._history_select()
        states, index = self._scheme_histories[self._history_key()]
        snapshot = scheme_to_data(self.simulation_engine)
        if snapshot == states[index]:
            return
        del states[index + 1:]
        states.append(snapshot)
        if len(states) > 101:
            del states[0]
        self._scheme_histories[self._history_key()][1] = len(states) - 1

    def _restore_scheme(self, snapshot):
        self.simulation_engine.replace_scheme_from(scheme_from_data(snapshot))
        self.selected_component = None
        self.selected_components = set()
        self.dragging = self.connecting = False
        self.connection_start = self.temp_line = None
        self._clear_props_frame()
        self.no_selection_label.pack(pady=50)
        self._clear_metrics_frame()
        self.no_metrics_label.pack(pady=50)
        self.redraw_all()
        self.update_component_list()
        self.update_system_metrics()
        self.dirty_metrics = True
        self.sim_time_label.config(text='0.0 с')
        self.step_label.config(text='0')
        self.progress_bar.stop()
        self.status_indicator.config(fg='#34D399')

    def _history_step(self, delta, event=None):
        self._history_record()
        states, index = self._scheme_histories[self._history_key()]
        target = index + delta
        if 0 <= target < len(states):
            try:
                self._restore_scheme(states[target])
            except RuntimeError as error:
                messagebox.showerror('Ошибка', str(error))
                return 'break'
            self._scheme_histories[self._history_key()][1] = target
            self.status_message.config(text='Изменение отменено' if delta < 0 else 'Изменение возвращено')
        return 'break'

    def undo_scheme(self, event=None):
        return self._history_step(-1, event)

    def redo_scheme(self, event=None):
        return self._history_step(1, event)

    def reset_lab_scheme(self):
        lab = self.lab_manager.current_lab_work
        if lab is None:
            messagebox.showinfo('Сброс схемы', 'Сначала выберите лабораторную работу.')
            return
        self._history_record()
        try:
            self.simulation_engine.reset_simulation()
            self.lab_manager._load_lab_scheme_template(lab)
            self._restore_scheme(scheme_to_data(self.simulation_engine))
        except RuntimeError as error:
            messagebox.showerror('Ошибка', str(error))
            return
        self._history_record()
        self.status_message.config(text=f'Схема ЛР{lab} сброшена к заготовке')
