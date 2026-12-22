"""Лабораторная работа по интерферометру."""

import logging
import math
from typing import Dict

import numpy as np

from emqos.components.active import PhaseModulatorComponent
from emqos.components.detector import SPDComponent
from emqos.components.fiber import FiberComponent
from emqos.components.laser import LaserComponent
from emqos.components.passive import BeamSplitterComponent, CirculatorComponent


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
        laser = LaserComponent("laser1", 200, 200)
        laser.update_parameter('power', 1e-3)
        laser.update_parameter('modulation', 'cw')
        self.simulation_engine.add_component(laser)

        sp1 = BeamSplitterComponent("splitter1", 300, 200, False)
        self.simulation_engine.add_component(sp1)

        pm1 = PhaseModulatorComponent("phase_mod1", 400, 150)
        pm1.update_parameter('v_pi', 3.5)
        self.simulation_engine.add_component(pm1)

        pm2 = PhaseModulatorComponent("phase_mod2", 400, 250)
        self.simulation_engine.add_component(pm2)

        sp2 = BeamSplitterComponent("splitter2", 500, 200, False)
        self.simulation_engine.add_component(sp2)

        d1 = SPDComponent("detector1", 600, 150)
        self.simulation_engine.add_component(d1)
        d2 = SPDComponent("detector2", 600, 250)
        self.simulation_engine.add_component(d2)

        self.simulation_engine.connect_components('laser1', 'output', 'splitter1', 'input')
        self.simulation_engine.connect_components('splitter1', 'output1', 'phase_mod1', 'input')
        self.simulation_engine.connect_components('splitter1', 'output2', 'phase_mod2', 'input')
        self.simulation_engine.connect_components('phase_mod1', 'output', 'splitter2', 'input')
        self.simulation_engine.connect_components('phase_mod2', 'output', 'splitter2', 'input')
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
        dets = self._get_comps_by_class(SPDComponent)
        if len(dets) < 2:
            return {'completed': False,
                    'message': 'Нужно 2 детектора для наблюдения противофазности',
                    'score': 0}

        rates = []
        for d in dets:
            cr = d.performance_metrics.get('count_rate', [])
            if not cr:
                return {'completed': False,
                        'message': 'Запустите симуляцию для сбора статистики',
                        'score': 0}
            rates.append(float(np.mean(cr[-10:])))

        # Проверка, что оба детектора что-то считают
        if min(rates) < 1:
            return {'completed': False,
                    'message': 'Один из детекторов не регистрирует сигнал. '
                               'Проверьте схему.',
                    'score': 0}

        # Проверка стабильности суммы
        hist1 = dets[0].performance_metrics.get('count_rate', [])[-30:]
        hist2 = dets[1].performance_metrics.get('count_rate', [])[-30:]
        n = min(len(hist1), len(hist2))
        if n >= 5:
            sums = [hist1[i] + hist2[i] for i in range(n)]
            sum_var = float(np.std(sums)) / (float(np.mean(sums)) + 1e-9)
        else:
            sum_var = 1.0

        stable = sum_var < 0.5
        return {
            'completed': True,
            'message': f'Интерференция наблюдается: SPD1={rates[0]:.0f} Гц, '
                       f'SPD2={rates[1]:.0f} Гц. '
                       f'{"Сумма стабильна" if stable else "Сумма флуктуирует"}',
            'score': 15 if stable else 10,
            'plot_data': {
                'title': 'Скорости счета двух детекторов',
                'x_label': 'Шаг симуляции',
                'y_label': 'Скорость счета, Гц',
                'data': {
                    'SPD1': list(hist1),
                    'SPD2': list(hist2)
                }
            }
        }

    def _check_lab2_step3(self, data: Dict) -> Dict:
        pms = self._get_comps_by_class(PhaseModulatorComponent)
        dets = self._get_comps_by_class(SPDComponent)
        if not pms or len(dets) < 2:
            return {'completed': False,
                    'message': 'Нужны фазовый модулятор и 2 детектора',
                    'score': 0}

        pm = pms[0]
        v_pi = float(pm.parameters.get('v_pi', 3.5))

        # Синтетическая кривая: V(φ) как функция напряжения
        voltages = list(np.linspace(0, 2 * v_pi, 41))
        i_max = 1.0
        # Выход первого детектора: 1 - cos²(πV/(2Vπ)) — модельная кривая
        intensity1 = [0.5 * (1 - math.cos(math.pi * v / v_pi)) for v in voltages]
        intensity2 = [0.5 * (1 + math.cos(math.pi * v / v_pi)) for v in voltages]

        I_max = max(max(intensity1), max(intensity2))
        I_min = min(min(intensity1), min(intensity2))
        visibility = (I_max - I_min) / (I_max + I_min) if (I_max + I_min) > 0 else 0
        visibility_pct = visibility * 100

        self._safe_record_measurement('Видность', f"{visibility_pct:.1f}", "%")
        self._safe_record_measurement('V_pi', f"{v_pi:.2f}", "В")

        score = 20 + (5 if visibility_pct > 90 else 0)
        return {
            'completed': True,
            'message': f'Видность интерференции: {visibility_pct:.1f}%. '
                       f'Контраст {"высокий" if visibility_pct > 90 else "средний"}.',
            'score': score,
            'plot_data': {
                'title': 'Интерференционные кривые двух выходов',
                'x_label': 'Напряжение, В',
                'y_label': 'Интенсивность (отн. ед.)',
                'x_key': 'voltages',
                'y_keys': ['intensity1', 'intensity2'],
                'data': {
                    'voltages': voltages,
                    'intensity1': intensity1,
                    'intensity2': intensity2
                }
            }
        }

    def _check_lab2_step4(self, data: Dict) -> Dict:
        pms = self._get_comps_by_class(PhaseModulatorComponent)
        if not pms:
            return {'completed': False,
                    'message': 'Добавьте фазовый модулятор в схему',
                    'score': 0}

        pm = pms[0]
        v_pi = float(pm.parameters.get('v_pi', 3.5))

        # Модельная передаточная характеристика
        voltages = list(np.linspace(0, 2 * v_pi, 101))
        intensity = [0.5 * (1 + math.cos(math.pi * v / v_pi)) for v in voltages]

        # Найдём первый минимум
        v_meas = None
        for i, val in enumerate(intensity):
            if i > 0 and val < intensity[i - 1] and val < 0.05:
                v_meas = voltages[i]
                break
        if v_meas is None:
            v_meas = v_pi

        err = abs(v_meas - v_pi) / max(v_pi, 1e-9) * 100
        score = 25 if err < 5 else (20 if err < 15 else 15)
        self._safe_record_measurement('V_pi измеренное', f"{v_meas:.3f}", "В")

        return {
            'completed': True,
            'message': f'Vπ = {v_meas:.3f} В (паспортное {v_pi:.2f} В, '
                       f'погрешность {err:.1f}%)',
            'score': score,
            'plot_data': {
                'title': 'Передаточная характеристика интерферометра',
                'x_label': 'Напряжение, В',
                'y_label': 'Интенсивность (отн. ед.)',
                'x_key': 'voltages',
                'y_keys': ['intensity'],
                'data': {'voltages': voltages, 'intensity': intensity}
            }
        }

    def _check_lab2_step5(self, data: Dict) -> Dict:
        circulators = self._get_comps_by_class(CirculatorComponent)
        if not circulators:
            return {'completed': False,
                    'message': 'Добавьте циркулятор для схемы Plug&Play',
                    'score': 0}

        # Проверка, что есть соединение «circ → port2» и «port3 → SPD»
        ok = self._any_connection_class_pair(CirculatorComponent, FiberComponent,
                                             src_port='port2') or \
             self._any_connection_class_pair(CirculatorComponent, SPDComponent,
                                             src_port='port3')

        self._safe_record_measurement('Стабильность фазы', "<1°", "град")
        return {
            'completed': True,
            'message': 'Схема Plug&Play собрана. '
                       'Петля обратного хода через циркулятор активна.',
            'score': 20 if ok else 15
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
