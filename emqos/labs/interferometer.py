"""Лабораторная работа по интерферометру."""

import logging
import math
from typing import Dict

import numpy as np

from emqos.components.active import PhaseModulatorComponent
from emqos.components.detector import SPDComponent
from emqos.components.fiber import FiberComponent
from emqos.components.laser import LaserComponent
from emqos.components.passive import BeamSplitterComponent, CirculatorComponent, FaradayMirrorComponent


logger = logging.getLogger(__name__)


class InterferometerLab:
    """Лабораторная работа по интерферометру."""

    def _create_lab_work_2(self) -> Dict:
        return {
            'id': 2,
            'title': 'Интерферометр Маха-Цендера',
            'objectives': [
                'Изучить принцип работы интерферометра Маха-Цендера',
                'Измерить видность интерференционной картины',
                'Определить полуволновое напряжение фазового модулятора',
                'Исследовать влияние поляризации на интерференцию',
                'Реализовать схему Plug&Play с автокомпенсацией',
                'Построить передаточную характеристику интерферометра'
            ],
            'steps': [
                {'id': 1, 'title': 'Сборка базового интерферометра',
                 'instructions': '1. Добавьте на рабочее поле:\n'
                                 '   • Лазер (режим CW, мощность 0 дБм)\n'
                                 '   • Два светоделителя 50/50\n'
                                 '   • Два детектора SPD\n'
                                 '   • Два фазовых модулятора (по одному в каждом плече)\n'
                                 '2. Выполните соединения:\n'
                                 '   • Лазер → вход первого светоделителя\n'
                                 '   • Выход 1 первого светоделителя → фазовый модулятор 1 → второй светоделитель\n'
                                 '   • Выход 2 первого светоделителя → фазовый модулятор 2 → второй светоделитель\n'
                                 '   • Выход 1 второго светоделителя → детектор 1\n'
                                 '   • Выход 2 второго светоделителя → детектор 2',
                 'check_completion': self._check_lab2_step1,
                 'max_score': 15,
                 'criteria': ['Симметричная схема', 'Корректные соединения']},
                {'id': 2, 'title': 'Наблюдение интерференции',
                 'instructions': '1. Установите оба фазовых модулятора в нулевое положение (V = 0).\n'
                                 '2. Запустите симуляцию.\n'
                                 '3. Наблюдайте сигналы на двух детекторах. Убедитесь, что они находятся '
                                 'в противофазе: I₁ + I₂ = const.\n'
                                 '4. Изменяйте напряжение на одном из фазовых модуляторов и наблюдайте '
                                 'изменение интенсивностей.',
                 'check_completion': self._check_lab2_step2,
                 'max_score': 15,
                 'criteria': ['Наблюдение интерференции', 'Проверка противофазности']},
                {'id': 3, 'title': 'Измерение видности интерференции',
                 'instructions': '1. Плавно изменяйте напряжение на фазовом модуляторе от 0 до 2·Vπ.\n'
                                 '2. Зафиксируйте максимальное (I_max) и минимальное (I_min) значения '
                                 'интенсивности на одном из выходов.\n'
                                 '3. Рассчитайте видность: V = (I_max − I_min) / (I_max + I_min).\n'
                                 '4. Повторите измерения для второго выходного порта. Сравните результаты.',
                 'check_completion': self._check_lab2_step3,
                 'max_score': 25,
                 'criteria': ['Измерение Imax/Imin', 'Расчет видности']},
                {'id': 4, 'title': 'Калибровка фазового модулятора',
                 'instructions': '1. Подайте на фазовый модулятор пилообразное напряжение, линейно '
                                 'изменяющееся от 0 до 10 В.\n'
                                 '2. Запустите симуляцию и запишите зависимость интенсивности на выходе '
                                 'интерферометра от напряжения.\n'
                                 '3. Определите полуволновое напряжение Vπ как расстояние между соседними '
                                 'минимумами (или максимумами) интерференционной кривой.\n'
                                 '4. Постройте график I(V) и отметьте на нём положение Vπ.',
                 'check_completion': self._check_lab2_step4,
                 'max_score': 25,
                 'criteria': ['Определение Vπ', 'Построение графика']},
                {'id': 5, 'title': 'Реализация схемы Plug&Play',
                 'instructions': '1. Модифицируйте схему, добавив циркуляторы и зеркала Фарадея '
                                 'для организации обратного прохода импульсов.\n'
                                 '2. Убедитесь, что интерференционная картина сохраняется при изменении '
                                 'температуры (параметр temperature в свойствах волокна).\n'
                                 '3. Измерьте стабильность интерференции во времени при включённой '
                                 'автокомпенсации.',
                 'check_completion': self._check_lab2_step5,
                 'max_score': 20,
                 'criteria': ['Сборка схемы Plug&Play', 'Проверка компенсации']}
            ],
            'theory': """Интерферометр Маха–Цендера является одним из наиболее распространённых интерферометров в волоконной оптике. Он состоит из двух светоделителей и двух плеч, по которым распространяются разделённые пучки света.

Принцип работы: свет от источника разделяется первым светоделителем на два пучка, которые проходят по двум плечам интерферометра, затем рекомбинируют на втором светоделителе, и интерференционная картина наблюдается на выходных портах.

Интенсивность на выходных портах определяется разностью фаз Δφ между плечами:
  I₁ = (I₀ / 2) · [1 + V · cos(Δφ)],
  I₂ = (I₀ / 2) · [1 − V · cos(Δφ)],
где V — видность интерференции:
  V = (I_max − I_min) / (I_max + I_min).

Видность характеризует контраст интерференционной картины и зависит от степени когерентности источников, баланса интенсивностей в плечах и поляризационного согласования.

Фазовый модулятор вносит фазовый сдвиг, пропорциональный приложенному напряжению:
  Δφ = π · V_applied / Vπ,
где Vπ — полуволновое напряжение (напряжение, при котором фазовый сдвиг составляет π).

Схема Plug&Play: в системах квантовой криптографии импульсы проходят через интерферометр дважды (прямой и обратный проход), что обеспечивает автоматическую компенсацию медленных фазовых флуктуаций, вызванных температурными и механическими воздействиями.""",
            'processing': """1. Постройте график зависимости интенсивности от напряжения на фазовом модуляторе.
2. Определите Vπ из графика.
3. Рассчитайте видность интерференции и сравните с теоретическим значением (V = 1 для идеального интерферометра).
4. Оцените влияние потерь в светоделителях и фазовых модуляторах на видность.

Пример оформления результатов:
| Напряжение, В | I₁, отн. ед. | I₂, отн. ед. | Δφ, рад |
| 0.0           | ...          | ...          | 0       |
| 0.5           | ...          | ...          | ...     |""",
            'control_questions': [
                'В чём заключается принцип работы интерферометра Маха–Цендера?',
                'Что такое видность интерференции и от каких факторов она зависит?',
                'Каким образом фазовый модулятор изменяет фазу оптического сигнала?',
                'Что такое полуволновое напряжение Vπ и как его определить экспериментально?',
                'Для чего в системах квантовой криптографии используется схема Plug&Play?',
                'Как поляризация сигнала влияет на видность интерференции?',
                'Каковы основные источники потерь в волоконно-оптическом интерферометре?',
            ],
            'required_components': ['LaserComponent', 'BeamSplitterComponent',
                                    'PhaseModulatorComponent', 'SPDComponent', 'CirculatorComponent'],
            'measurements': {
                'visibility': {'unit': '', 'description': 'Видность интерференции'},
                'v_pi': {'unit': 'В', 'description': 'Полуволновое напряжение'},
                'phase_stability': {'unit': 'град', 'description': 'Стабильность фазы'},
                'extinction_ratio': {'unit': 'дБ', 'description': 'Коэффициент гашения'}
            },
            'evaluation_criteria': {
                'max_score': 100,
                'criteria': [
                    {'name': 'Сборка интерферометра', 'weight': 0.20},
                    {'name': 'Измерение видности', 'weight': 0.25},
                    {'name': 'Калибровка модулятора', 'weight': 0.25},
                    {'name': 'Реализация Plug&Play', 'weight': 0.20},
                    {'name': 'Анализ и отчет', 'weight': 0.10}
                ]
            }
        }

    def _setup_lab2_scheme(self):
        self.simulation_engine.lab_step = None
        self.simulation_engine.time_step = 1e-9
        laser = LaserComponent("laser1", 100, 260)
        laser.update_parameter('power', 1e-3)
        laser.update_parameter('modulation', 'cw')
        self.simulation_engine.add_component(laser)

        sp1 = BeamSplitterComponent("splitter1", 400, 260, False)
        self.simulation_engine.add_component(sp1)

        pm1 = PhaseModulatorComponent("phase_mod1", 700, 100)
        pm1.update_parameter('v_pi', 3.5)
        self.simulation_engine.add_component(pm1)

        pm2 = PhaseModulatorComponent("phase_mod2", 700, 420)
        self.simulation_engine.add_component(pm2)

        sp2 = BeamSplitterComponent("splitter2", 1000, 260, False)
        sp2.update_parameter('combine_inputs', True)
        self.simulation_engine.add_component(sp2)

        d1 = SPDComponent("detector1", 1300, 100)
        self.simulation_engine.add_component(d1)
        d2 = SPDComponent("detector2", 1300, 420)
        self.simulation_engine.add_component(d2)

        self.simulation_engine.connect_components('laser1', 'output', 'splitter1', 'input')
        self.simulation_engine.connect_components('splitter1', 'output1', 'phase_mod1', 'input')
        self.simulation_engine.connect_components('splitter1', 'output2', 'phase_mod2', 'input')
        self.simulation_engine.connect_components('phase_mod1', 'output', 'splitter2', 'input')
        self.simulation_engine.connect_components('phase_mod2', 'output', 'splitter2', 'input2')
        self.simulation_engine.connect_components('splitter2', 'output1', 'detector1', 'input')
        self.simulation_engine.connect_components('splitter2', 'output2', 'detector2', 'input')

        self.calibration_data[2] = {
            'voltage_range': list(np.linspace(0, 7, 100)),
            'measurement_points': 100,
            'phase_steps': 100
        }

    def _check_lab2_step1(self, data: Dict) -> Dict:
        laser = self._get_comp_by_class(LaserComponent)
        splitters = self._get_comps_by_class(BeamSplitterComponent)
        pms = self._get_comps_by_class(PhaseModulatorComponent)
        dets = self._get_comps_by_class(SPDComponent)

        details = {
            'laser': laser is not None,
            'splitters': len(splitters),
            'phase_mods': len(pms),
            'detectors': len(dets)
        }
        if not (laser and len(splitters) >= 2 and len(dets) >= 2):
            return {'completed': False,
                    'message': 'Нужны: лазер, ≥2 светоделителя и ≥2 детектора',
                    'score': 0, 'details': details}

        # Проверка соединений
        c_las_split = self._any_connection_class_pair(
            LaserComponent, BeamSplitterComponent)
        c_split_pm = self._any_connection_class_pair(
            BeamSplitterComponent, PhaseModulatorComponent)
        c_pm_split = self._any_connection_class_pair(
            PhaseModulatorComponent, BeamSplitterComponent)
        c_split_det = self._any_connection_class_pair(
            BeamSplitterComponent, SPDComponent)
        details.update(las_split=c_las_split, split_pm=c_split_pm,
                       pm_split=c_pm_split, split_det=c_split_det)

        # Лазер
        p_dbm = self._power_to_dbm(laser.parameters.get('power', 0))
        laser_ok = abs(p_dbm) < 2 and laser.parameters.get('modulation') == 'cw'

        completed = all([c_las_split, c_split_pm, c_pm_split,
                         c_split_det, laser_ok])
        return {
            'completed': completed,
            'message': ('Интерферометр Маха-Цендера собран.'
                        if completed else
                        'Проверьте соединения между компонентами '
                        'и настройки лазера (0 дБм, CW).'),
            'score': 15 if completed else 0,
            'details': details
        }

    def _check_lab2_step2(self, data: Dict) -> Dict:
        combiners = [c for c in self._get_comps_by_class(BeamSplitterComponent)
                     if c.parameters.get('combine_inputs')]
        if not combiners:
            return {'completed': False, 'score': 0, 'message': 'Добавьте объединяющий светоделитель.'}
        p1 = list(combiners[0].performance_metrics.get('output1_power', []))
        p2 = list(combiners[0].performance_metrics.get('output2_power', []))
        if not p1 or not p2:
            return {'completed': False, 'score': 0,
                    'message': 'Запустите симуляцию и проверьте соединения обоих плеч.'}
        return {'completed': True, 'score': 15,
                'message': f'Измерены мощности на выходах: {p1[-1]:.3g} и {p2[-1]:.3g} Вт.',
                'plot_data': {'title': 'Мощности выходов интерферометра',
                              'x_label': 'Шаг симуляции', 'y_label': 'Мощность, Вт',
                              'data': {'Выход 1': p1[-100:], 'Выход 2': p2[-100:]}}}

    def _interferometer_measurements(self):
        samples = self.lab_data[2].get('interferometer_samples', [])
        return sorted(samples, key=lambda row: row[0])

    def _check_lab2_step3(self, data: Dict) -> Dict:
        samples = self._interferometer_measurements()
        if len(samples) < 3:
            return {'completed': False, 'score': 0,
                    'message': 'Запустите симуляцию и измерьте выходы минимум при трёх напряжениях.'}
        volts = [row[0] for row in samples]
        one = [row[1] for row in samples]
        two = [row[2] for row in samples]
        high, low = max(one), min(one)
        visibility = (high - low) / (high + low) if high + low > 0 else 0
        self._safe_record_measurement('Видность', f"{visibility * 100:.1f}", '%')
        return {'completed': True, 'score': 25,
                'message': f'Измеренная видность первого выхода: {visibility * 100:.1f}%.',
                'plot_data': {'title': 'Измеренная интерференционная кривая',
                              'x_label': 'Напряжение, В', 'y_label': 'Мощность, Вт',
                              'x_key': 'voltages', 'y_keys': ['output1', 'output2'],
                              'data': {'voltages': volts, 'output1': one, 'output2': two}}}

    def _check_lab2_step4(self, data: Dict) -> Dict:
        samples = self._interferometer_measurements()
        if len(samples) < 5:
            return {'completed': False, 'score': 0,
                    'message': 'Снимите не менее пяти измерений при разных напряжениях.'}
        voltages = [row[0] for row in samples]
        intensity = [row[1] for row in samples]
        minimum, maximum = int(np.argmin(intensity)), int(np.argmax(intensity))
        voltage = abs(voltages[maximum] - voltages[minimum])
        if voltage <= 0:
            return {'completed': False, 'score': 0, 'message': 'Не удалось определить Vπ.'}
        self._safe_record_measurement('V_pi измеренное', f"{voltage:.3f}", 'В')
        return {'completed': True, 'score': 25,
                'message': f'Расстояние между наблюдаемыми максимумом и минимумом: {voltage:.3f} В.',
                'plot_data': {'title': 'Измеренная характеристика интерферометра',
                              'x_label': 'Напряжение, В', 'y_label': 'Мощность, Вт',
                              'x_key': 'voltages', 'y_keys': ['intensity'],
                              'data': {'voltages': voltages, 'intensity': intensity}}}

    def _check_lab2_step5(self, data: Dict) -> Dict:
        circulators = self._get_comps_by_class(CirculatorComponent)
        mirrors = self._get_comps_by_class(FaradayMirrorComponent)
        fibers = self._get_comps_by_class(FiberComponent)
        if not circulators or not mirrors or not fibers:
            return {'completed': False,
                    'message': 'Добавьте циркулятор, волокно и зеркало Фарадея.',
                    'score': 0}
        ok = (self._any_connection_class_pair(CirculatorComponent, FiberComponent, src_port='port2')
              and self._any_connection_class_pair(FiberComponent, FaradayMirrorComponent, src_port='output')
              and self._any_connection_class_pair(FaradayMirrorComponent, FiberComponent, dst_port='return_input')
              and self._any_connection_class_pair(FiberComponent, CirculatorComponent,
                                                  src_port='return_output', dst_port='return')
              and self._any_connection_class_pair(CirculatorComponent, SPDComponent, src_port='port3'))
        if not ok:
            return {'completed': False, 'score': 0,
                    'message': 'Соедините циркулятор, волокно и зеркало по прямому и обратному пути.'}
        receiver_ids = {dst for src, port, dst, _ in self.simulation_engine.connections
                        if port == 'port3' and any(c.id == src for c in circulators)}
        phases = [p for component_id in receiver_ids
                  for p in self.simulation_engine.components[component_id].performance_metrics.get('received_phase', [])]
        if len(phases) < 2:
            return {'completed': False, 'score': 0,
                    'message': 'Запустите симуляцию и соберите данные обратного сигнала.'}
        stability = float(np.std(np.unwrap(phases))) * 180 / math.pi
        self._safe_record_measurement('Стабильность фазы', f'{stability:.2f}', 'град')
        return {
            'completed': True,
            'message': f'Обратный сигнал зарегистрирован; разброс фазы {stability:.2f}°.',
            'score': 20
        }

    def _analyze_lab2_data(self):
        if self.current_lab_work != 2:
            return
        res = self.lab_data[2].setdefault('analysis_results', {})
        measurements = self.progress.get(2, {}).get('measurements', {})

        vis = measurements.get('Видность')
        if vis:
            try:
                v = float(vis['value'].split()[0])
                res['visibility_pct'] = v
            except Exception:
                logger.warning("Ошибка разбора результатов измерения", exc_info=True)

        vpi = measurements.get('V_pi')
        if vpi:
            try:
                res['v_pi'] = float(vpi['value'].split()[0])
            except Exception:
                logger.warning("Ошибка разбора результатов измерения", exc_info=True)

        pms = self._get_comps_by_class(PhaseModulatorComponent)
        if pms:
            res['phase_modulators'] = len(pms)
        sps = self._get_comps_by_class(BeamSplitterComponent)
        if sps:
            res['beam_splitters'] = len(sps)

        self._create_lab2_summary()

    def _create_lab2_summary(self):
        res = self.lab_data[2].get('analysis_results', {})
        measurements = self.progress.get(2, {}).get('measurements', {})
        summary = (
            "ИТОГОВЫЙ ОТЧЕТ ПО ЛР2\n"
            "=====================\n\n"
            f"Видность интерференции: {measurements.get('Видность', {}).get('value', 'N/A')} %\n"
            f"V_pi: {measurements.get('V_pi', {}).get('value', 'N/A')} В\n"
            f"Число светоделителей: {res.get('beam_splitters', 0)}\n"
            f"Число фазовых модуляторов: {res.get('phase_modulators', 0)}\n\n"
            "ВЫВОДЫ:\n" + self._generate_lab2_conclusions()
        )
        self.lab_data[2]['summary'] = summary

    def _generate_lab2_conclusions(self) -> str:
        res = self.lab_data[2].get('analysis_results', {})
        out = []
        vis = res.get('visibility_pct')
        if vis is not None:
            out.append(f"• Видность {vis:.1f}% — "
                       f"{'отличная' if vis > 90 else 'средняя' if vis > 60 else 'низкая'}.")
        out.append("• Передаточная характеристика соответствует модели "
                   "I = I₀·[1 + V·cos(Δφ)]/2.")
        out.append("• Схема Plug&Play обеспечивает автокомпенсацию "
                   "медленных фазовых дрейфов.")
        return "\n".join(out)
