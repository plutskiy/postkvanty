"""Управление лабораторными работами, измерениями и прогрессом."""

import math
import logging
import time
from collections import defaultdict
from tkinter import messagebox
from typing import Any, Dict, List

import numpy as np

from emqos.labs.bb84 import BB84Lab
from emqos.labs.detector import DetectorLab
from emqos.labs.interferometer import InterferometerLab
from emqos.labs.reflectometry import ReflectometryLab
from emqos.labs.reports import LabReports
from emqos.labs.views import LabViews
from emqos.project import scheme_from_data, scheme_to_data

logger = logging.getLogger(__name__)


class LabWorkManager(DetectorLab, InterferometerLab, ReflectometryLab, BB84Lab, LabReports, LabViews):
    """Управление лабораторными работами, измерениями и прогрессом."""

    def __init__(self, simulation_engine, visualization_engine):
        self.simulation_engine = simulation_engine
        self.visualization_engine = visualization_engine
        self.lab_works = {
            1: self._create_lab_work_1(),
            2: self._create_lab_work_2(),
            3: self._create_lab_work_3(),
            4: self._create_lab_work_4()
        }

        self.current_lab_work = None
        self._lab_schemes = {}
        self.progress = {}
        self.achievements = set()
        self.student_name = ""
        self.student_group = ""
        self.lab_data = defaultdict(dict)
        self.plot_windows = {}

        # Служебные структуры
        self.data_loggers = {}
        self.calibration_data = {}
        self.analysis_figures = {}
        # Последние сохранённые значения параметров компонентов (для обнаружения
        # осмысленных изменений в процессе прохождения ЛР).
        self._param_snapshots = defaultdict(dict)
        self._active_listener = None

        self.setup_analysis_tools()

    def setup_analysis_tools(self):
        """Настройка инструментов анализа данных."""
        self.analysis_figures = {}
        self.data_loggers = {}
        self.calibration_data = {}

    def _get_comp_by_class(self, cls):
        for c in self.simulation_engine.components.values():
            if isinstance(c, cls):
                return c
        return None

    def _get_comps_by_class(self, cls):
        return [c for c in self.simulation_engine.components.values() if isinstance(c, cls)]

    def _connection_exists(self, src_id, src_port, dst_id, dst_port):
        return (src_id, src_port, dst_id, dst_port) in self.simulation_engine.connections

    def _any_connection_class_pair(self, src_cls, dst_cls,
                                   src_port=None, dst_port=None):
        for s_id, s_p, d_id, d_p in self.simulation_engine.connections:
            sc = self.simulation_engine.components.get(s_id)
            dc = self.simulation_engine.components.get(d_id)
            if sc and dc and isinstance(sc, src_cls) and isinstance(dc, dst_cls):
                if src_port is not None and s_p != src_port:
                    continue
                if dst_port is not None and d_p != dst_port:
                    continue
                return True
        return False

    def _count_connections_class_pair(self, src_cls, dst_cls):
        n = 0
        for s_id, s_p, d_id, d_p in self.simulation_engine.connections:
            sc = self.simulation_engine.components.get(s_id)
            dc = self.simulation_engine.components.get(d_id)
            if sc and dc and isinstance(sc, src_cls) and isinstance(dc, dst_cls):
                n += 1
        return n

    @staticmethod
    def _power_to_dbm(p_w):
        if p_w is None or p_w <= 0:
            return -float('inf')
        return 10 * math.log10(p_w * 1000.0)

    @staticmethod
    def _dbm_to_power(dbm):
        if dbm == -float('inf'):
            return 0.0
        return 10 ** (dbm / 10.0) / 1000.0

    def _last_metric(self, comp, metric_name):
        vals = comp.performance_metrics.get(metric_name, [])
        return vals[-1] if vals else None

    def _mean_last_n(self, comp, metric_name, n=10):
        vals = comp.performance_metrics.get(metric_name, [])
        if not vals:
            return 0.0
        return float(np.mean(vals[-n:]))

    def _has_metric_history(self, comp, metric_name, min_len=1):
        return len(comp.performance_metrics.get(metric_name, [])) >= min_len

    def start_lab_work(self, lab_number: int,
                       student_name: str = "",
                       student_group: str = ""):
        if lab_number not in self.lab_works:
            messagebox.showerror("Ошибка",
                                 f"Лабораторная работа №{lab_number} не найдена")
            return False

        # Stop the previous run while its old lab state is still current.
        self._detach_data_collection()
        self.simulation_engine.reset_simulation()
        if self.current_lab_work is not None:
            self._lab_schemes[self.current_lab_work] = scheme_to_data(self.simulation_engine)
        self.current_lab_work = lab_number
        self.student_name = student_name
        self.student_group = student_group
        lab = self.lab_works[lab_number]

        self.progress.setdefault(lab_number, {
            'current_step': 0,
            'completed_steps': [],
            'start_time': time.time(),
            'measurements': {},
            'scores': {},
            'errors': [],
            'data_points': defaultdict(list),
            'plots_created': False
        })

        # Сброс предыдущей схемы и загрузка шаблона
        if lab_number in self._lab_schemes:
            self.simulation_engine.replace_scheme_from(scheme_from_data(self._lab_schemes[lab_number]))
        else:
            self._load_lab_scheme_template(lab_number)

        if lab_number not in self.lab_data:
            self.lab_data[lab_number] = {
                'raw_data': defaultdict(list),
                'processed_data': {},
                'analysis_results': {},
                'summary': ''
            }

        self._start_data_collection(lab_number)
        self._show_lab_instructions(lab)

        started_cb = getattr(self, "on_lab_started", None)
        if started_cb is not None:
            started_cb(lab_number, lab)
            return True

        messagebox.showinfo("Начало работы",
                            f"Лабораторная работа №{lab_number} начата.\n"
                            f"Тема: {lab['title']}\n"
                            f"Студент: {student_name}\n"
                            f"Группа: {student_group}")
        return True

    def _load_lab_scheme_template(self, lab_number: int):
        self.simulation_engine.lab_step = None
        for comp_id in list(self.simulation_engine.components.keys()):
            self.simulation_engine.remove_component(comp_id)

        if lab_number == 1:
            self._setup_lab1_scheme()
        elif lab_number == 2:
            self._setup_lab2_scheme()
        elif lab_number == 3:
            self._setup_lab3_scheme()
        elif lab_number == 4:
            self._setup_lab4_scheme()

        self.visualization_engine.clear()
        for component in self.simulation_engine.components.values():
            self.visualization_engine.draw_component(component)
        for connection in self.simulation_engine.connections:
            self.visualization_engine.draw_connection(*connection)

    def _start_data_collection(self, lab_number: int):
        self._detach_data_collection()

        self.data_loggers[lab_number] = {
            'start_time': time.time(),
            'measurements': [],
            'component_data': defaultdict(list),
            'connection_data': defaultdict(list)
        }
        listener = lambda et, d, ln=lab_number: (
            self._on_simulation_event(ln, et, d)
            if self.current_lab_work == ln else None)
        self._active_listener = listener
        self.simulation_engine.add_event_listener(listener)

    def _detach_data_collection(self):
        if self._active_listener is not None:
            self.simulation_engine.remove_event_listener(self._active_listener)
            self._active_listener = None

    def _on_simulation_event(self, lab_number: int,
                             event_type: str, data: Any):
        if lab_number not in self.progress:
            return
        if event_type == 'simulation_step' and data.get('metric_sampled', True):
            self._collect_step_data(lab_number, data)
        elif event_type == 'simulation_completed':
            self._process_simulation_results(lab_number, data)

    def _collect_step_data(self, lab_number: int, data: Dict):
        t = data.get('time', 0)
        if lab_number == 2:
            from emqos.components.active import PhaseModulatorComponent
            from emqos.components.passive import BeamSplitterComponent
            modulators = self._get_comps_by_class(PhaseModulatorComponent)
            combiners = [c for c in self._get_comps_by_class(BeamSplitterComponent)
                         if c.parameters.get('combine_inputs')]
            if modulators and combiners:
                combiner = combiners[0]
                p1 = combiner.performance_metrics.get('output1_power', [])
                p2 = combiner.performance_metrics.get('output2_power', [])
                if p1 and p2:
                    samples = self.lab_data[2].setdefault('interferometer_samples', [])
                    sample = (float(modulators[0].parameters['applied_voltage']), p1[-1], p2[-1])
                    if not samples or abs(sample[0] - samples[-1][0]) > 1e-9:
                        samples.append(sample)
        for comp_id, comp in self.simulation_engine.components.items():
            for metric_name, values in comp.get_performance_metrics().items():
                if values:
                    key = f"{comp_id}_{metric_name}"
                    self.lab_data[lab_number]['raw_data'][key].append(
                        {'time': t, 'value': values[-1]})

    def _process_simulation_results(self, lab_number: int, data: Dict):
        try:
            if lab_number == 1:
                from emqos.components.detector import SPDComponent
                from emqos.components.laser import LaserComponent
                from emqos.components.passive import AttenuatorComponent
                laser = self._get_comp_by_class(LaserComponent)
                att = self._get_comp_by_class(AttenuatorComponent)
                detector = self._get_comp_by_class(SPDComponent)
                if laser and att and detector and laser.parameters.get('enabled', True):
                    times = detector.performance_metrics.get('detection_time', [])
                    rates = detector.performance_metrics.get('count_rate', [])
                    start = self.simulation_engine.simulation_time - data.get('duration', 0)
                    if times and rates and times[-1] >= start:
                        sample = {'modulation': laser.parameters['modulation'],
                                  'frequency': float(laser.parameters['pulse_frequency']),
                                  'attenuation': float(att.parameters['attenuation']),
                                  'power': float(laser.parameters['power']),
                                  'rate': float(np.mean(rates[-10:]))}
                        self.lab_data[1].setdefault('detector_samples', []).append(sample)
                self._analyze_lab1_data()
            elif lab_number == 2:
                self._analyze_lab2_data()
            elif lab_number == 3:
                self._analyze_lab3_data()
            elif lab_number == 4:
                self._analyze_lab4_data()
        except Exception:
            logger.exception("Ошибка анализа данных ЛР%s", lab_number)

    def check_step_completion(self, step_index: int,
                              auto_advance: bool = True) -> Dict:
        if not self.current_lab_work:
            return {'completed': False, 'message': 'Лабораторная работа не выбрана'}

        lab_work = self.lab_works[self.current_lab_work]
        if not (0 <= step_index < len(lab_work['steps'])):
            return {'completed': False, 'message': 'Неверный номер шага'}

        progress = self.progress[self.current_lab_work]
        if step_index in progress['completed_steps']:
            return {'completed': True, 'message': 'Шаг уже зачтён',
                    'score': progress['scores'].get(f'step_{step_index}', {}).get('score', 0)}

        step = lab_work['steps'][step_index]
        try:
            result = step['check_completion']({})
        except Exception as e:
            logger.exception("Ошибка проверки шага %d ЛР%s", step_index, self.current_lab_work)
            result = {'completed': False,
                      'message': f'Ошибка проверки: {e}', 'score': 0}

        if result.get('completed') and auto_advance:
            self.complete_step(step_index,
                               result.get('score', 0),
                               result.get('message', ''))
            if 'plot_data' in result and result['plot_data']:
                try:
                    self._create_step_plot(self.current_lab_work,
                                           step_index, result['plot_data'])
                except Exception:
                    logger.exception("Ошибка построения графика шага %d", step_index)
        return result

    def complete_step(self, step_index: int,
                      score: float = 0.0, notes: str = ""):
        if not (self.current_lab_work and self.current_lab_work in self.progress):
            return
        progress = self.progress[self.current_lab_work]
        lab_work = self.lab_works[self.current_lab_work]
        step = lab_work['steps'][step_index]

        if step_index in progress['completed_steps']:
            return

        progress['completed_steps'].append(step_index)
        logger.info("Шаг %d ЛР%s засчитан, баллы=%s", step_index, self.current_lab_work, score)
        progress['current_step'] = step_index + 1

        max_score = step.get('max_score', 20)
        norm = max(0.0, min(float(score), float(max_score)))
        progress['scores'][f'step_{step_index}'] = {
            'score': norm,
            'max_score': max_score,
            'notes': notes,
            'timestamp': time.time(),
            'percentage': (norm / max_score * 100) if max_score > 0 else 0
        }
        self.record_achievement(
            f"Выполнен шаг {step_index + 1}: {step['title']}",
            norm, max_score)

        if step_index == len(lab_work['steps']) - 1:
            self._complete_lab_work()

    def record_achievement(self, description: str,
                           score: float, max_score: float):
        if not self.current_lab_work:
            return
        ach = {
            'description': description,
            'score': score,
            'max_score': max_score,
            'timestamp': time.time(),
            'percentage': (score / max_score * 100) if max_score > 0 else 0
        }
        self.progress[self.current_lab_work].setdefault('achievements', []).append(ach)

    def _complete_lab_work(self):
        if not self.current_lab_work:
            return
        n = self.current_lab_work
        progress = self.progress[n]
        lab_work = self.lab_works[n]

        total = sum(s['score'] for s in progress['scores'].values())
        max_total = sum(s['max_score'] for s in progress['scores'].values())
        progress['total_score'] = total
        progress['max_total_score'] = max_total or 100
        progress['percentage'] = (total / progress['max_total_score'] * 100) if progress['max_total_score'] else 0

        if progress['percentage'] >= 90:
            grade, grade_text = 5, "Отлично"
        elif progress['percentage'] >= 75:
            grade, grade_text = 4, "Хорошо"
        elif progress['percentage'] >= 60:
            grade, grade_text = 3, "Удовлетворительно"
        else:
            grade, grade_text = 2, "Неудовлетворительно"
        progress['grade'] = grade
        progress['grade_text'] = grade_text
        progress['completion_time'] = time.time()
        progress['duration'] = progress['completion_time'] - progress['start_time']

        self._show_completion_dialog(lab_work, progress)
        try:
            self.generate_report(n)
        except Exception:
            logger.exception("Ошибка формирования отчёта ЛР%s", n)

    def _safe_record_measurement(self, name: str,
                                 value: Any, units: str = ""):
        """Запись измерения с защитой от повторной перезаписи
        в рамках одного и того же шага."""
        if not (self.current_lab_work and
                self.current_lab_work in self.progress):
            return
        m = self.progress[self.current_lab_work]['measurements']
        now = time.time()
        # Не перезаписываем чаще, чем раз в секунду — защита от
        # быстрых повторных проверок одного шага; при этом
        # сохраняется возможность обновить измерение при
        # следующем запуске симуляции.
        existing = m.get(name)
        if existing and (now - existing.get('timestamp', 0)) < 1.0:
            return
        m[name] = {'value': str(value), 'units': units, 'timestamp': now}
        key = f"measurement_{name}"
        self.lab_data[self.current_lab_work]['raw_data'][key].append(
            {'value': value, 'units': units, 'timestamp': now})

    def record_measurement(self, measurement_name: str,
                           value: Any, units: str = ""):
        self._safe_record_measurement(measurement_name, value, units)

    def record_error(self, error_message: str, severity: str = "warning"):
        if self.current_lab_work and self.current_lab_work in self.progress:
            self.progress[self.current_lab_work]['errors'].append({
                'message': error_message,
                'severity': severity,
                'timestamp': time.time()
            })

    def get_progress(self, lab_number: int = None) -> Dict:
        if lab_number is None:
            lab_number = self.current_lab_work
        if lab_number not in self.progress:
            return {}
        # Копия верхнего уровня — не мутируем состояние менеджера
        # при каждом обращении к прогрессу.
        progress = dict(self.progress[lab_number])
        lab_work = self.lab_works.get(lab_number, {})

        total = sum(s['score'] for s in progress.get('scores', {}).values())
        max_total = sum(s['max_score'] for s in progress.get('scores', {}).values())
        progress['total_score'] = total
        progress['max_total_score'] = max_total or 100
        progress['percentage'] = (total / progress['max_total_score'] * 100) if progress['max_total_score'] else 0
        if progress['percentage'] >= 90:
            grade = 5
        elif progress['percentage'] >= 75:
            grade = 4
        elif progress['percentage'] >= 60:
            grade = 3
        else:
            grade = 2
        progress['grade'] = grade
        progress['lab_title'] = lab_work.get('title', '')
        progress['objectives'] = lab_work.get('objectives', [])
        progress['student_name'] = self.student_name
        progress['student_group'] = self.student_group
        return progress

    def get_available_lab_works(self) -> List[Dict]:
        return [{'id': lid, 'title': l['title'],
                 'objectives': l['objectives'][:2],
                 'steps_count': len(l['steps']),
                 'max_score': l['evaluation_criteria']['max_score']}
                for lid, l in self.lab_works.items()]

    def get_student_statistics(self) -> Dict:
        stats = {
            'total_labs': len(self.lab_works),
            'completed_labs': 0,
            'total_score': 0,
            'max_total_score': 0,
            'average_percentage': 0,
            'lab_details': []
        }
        for lid in self.lab_works:
            p = self.progress.get(lid)
            if p and 'scores' in p:
                total = sum(s['score'] for s in p['scores'].values())
                max_total = sum(s['max_score'] for s in p['scores'].values())
                pct = (total / max_total * 100) if max_total else 0
                stats['completed_labs'] += 1
                stats['total_score'] += total
                stats['max_total_score'] += max_total
                stats['lab_details'].append({
                    'lab_id': lid,
                    'title': self.lab_works[lid]['title'],
                    'percentage': pct,
                    'grade': p.get('grade', 0),
                    'completion_time': p.get('completion_time')
                })
        if stats['max_total_score'] > 0:
            stats['average_percentage'] = (
                stats['total_score'] / stats['max_total_score'] * 100)
        return stats

    def reset_lab_progress(self, lab_number: int = None, *, notify: bool = True):
        if lab_number:
            if self.current_lab_work == lab_number:
                self._detach_data_collection()
            self.progress.pop(lab_number, None)
            self.lab_data.pop(lab_number, None)
            self._lab_schemes.pop(lab_number, None)
            if self.current_lab_work == lab_number:
                self.current_lab_work = None
            if notify:
                messagebox.showinfo("Сброс", f"Прогресс ЛР{lab_number} сброшен")
        else:
            self._detach_data_collection()
            self.progress.clear()
            self.lab_data.clear()
            self._lab_schemes.clear()
            self.current_lab_work = None
            self.student_name = ""
            self.student_group = ""
            if notify:
                messagebox.showinfo("Сброс", "Весь прогресс сброшен")
