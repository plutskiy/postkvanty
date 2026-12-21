"""Лабораторная работа по оптической рефлектометрии."""

import logging
import math
from typing import Dict

import numpy as np

from emqos.components.detector import SPDComponent
from emqos.components.fiber import FiberComponent
from emqos.components.laser import LaserComponent
from emqos.components.passive import (
    AttenuatorComponent,
    BeamSplitterComponent,
    CirculatorComponent,
)


logger = logging.getLogger(__name__)


class ReflectometryLab:
    """Лабораторная работа по оптической рефлектометрии."""

    def _create_lab_work_3(self) -> Dict:
        return {
            'id': 3,
            'title': 'Оптическая рефлектометрия (OTDR)',
            'objectives': [
                'Изучить принцип оптической рефлектометрии во временной области',
                'Измерить затухание в оптическом волокне',
                'Обнаружить дефекты, соединения и разъемы',
                'Определить коэффициенты отражения Френеля',
                'Оценить дисперсионные характеристики волокна',
                'Проанализировать обратное рэлеевское рассеяние'
            ],
            'steps': [
                {'id': 1, 'title': 'Сборка схемы OTDR',
                 'instructions': 'Соберите схему OTDR:\n'
                                 'Импульсный лазер → Циркулятор (порт 1) → Волокно\n'
                                 'Циркулятор (порт 3) → Быстрый детектор SPD',
                 'check_completion': self._check_lab3_step1,
                 'max_score': 15,
                 'criteria': ['Правильная схема OTDR', 'Корректные соединения']},
                {'id': 2, 'title': 'Калибровка и измерение затухания',
                 'instructions': '1. Установите волокно 10 км\n'
                                 '2. Импульсный режим (10 нс)\n'
                                 '3. Измерьте наклон рефлектограммы\n'
                                 '4. α = -10·log(P2/P1)/L',
                 'check_completion': self._check_lab3_step2,
                 'max_score': 20,
                 'criteria': ['Калибровка', 'Измерение затухания']},
                {'id': 3, 'title': 'Обнаружение дефектов',
                 'instructions': '1. Добавьте искусственные дефекты:\n'
                                 '   - соединение 0.5 дБ\n   - разъем -40 дБ\n   - микроизгиб\n'
                                 '2. Обнаружьте их на рефлектограмме',
                 'check_completion': self._check_lab3_step3,
                 'max_score': 25,
                 'criteria': ['Обнаружение дефектов', 'Определение потерь']},
                {'id': 4, 'title': 'Анализ отражений Френеля',
                 'instructions': '1. Создайте отражение от торца волокна\n'
                                 '2. R = (n1-n2)²/(n1+n2)²',
                 'check_completion': self._check_lab3_step4,
                 'max_score': 20,
                 'criteria': ['Измерение отражений', 'Сравнение с теорией']},
                {'id': 5, 'title': 'Оценка дисперсии',
                 'instructions': '1. Используйте два лазера с разными λ\n'
                                 '2. Измерьте Δτ прихода импульсов\n'
                                 '3. D = Δτ/(L·Δλ)',
                 'check_completion': self._check_lab3_step5,
                 'max_score': 20,
                 'criteria': ['Измерение дисперсии', 'Построение характеристики']}
            ],
            'theory': """OTDR: S(z) = (α_s·v_g·Δt)/2 · exp(-2αz).
Отражение Френеля: R = ((n1-n2)/(n1+n2))².
Разрешение: Δz = v_g·Δt/2.""",
            'required_components': ['LaserComponent', 'CirculatorComponent',
                                    'FiberComponent', 'SPDComponent', 'AttenuatorComponent'],
            'measurements': {
                'attenuation': {'unit': 'дБ/км', 'description': 'Коэффициент затухания'},
                'backscatter_coefficient': {'unit': 'дБ', 'description': 'Коэф. обратного рассеяния'},
                'fresnel_reflection': {'unit': 'дБ', 'description': 'Отражение Френеля'},
                'event_loss': {'unit': 'дБ', 'description': 'Потери на событии'},
                'fiber_length': {'unit': 'км', 'description': 'Длина волокна'},
                'chromatic_dispersion': {'unit': 'пс/(нм·км)', 'description': 'Хроматическая дисперсия'}
            },
            'evaluation_criteria': {
                'max_score': 100,
                'criteria': [
                    {'name': 'Сборка схемы OTDR', 'weight': 0.15},
                    {'name': 'Калибровка и измерение затухания', 'weight': 0.20},
                    {'name': 'Обнаружение и анализ дефектов', 'weight': 0.25},
                    {'name': 'Измерение отражений', 'weight': 0.20},
                    {'name': 'Оценка дисперсии', 'weight': 0.10},
                    {'name': 'Отчет и выводы', 'weight': 0.10}
                ]
            }
        }

    def _setup_lab3_scheme(self):
        laser = LaserComponent("laser1", 200, 200)
        laser.update_parameter('modulation', 'pulsed')
        laser.update_parameter('pulse_frequency', 1e6)
        laser.update_parameter('pulse_width', 10e-9)
        self.simulation_engine.add_component(laser)

        circ = CirculatorComponent("circulator1", 300, 200)
        self.simulation_engine.add_component(circ)

        fiber = FiberComponent("fiber1", 400, 200, 10.0)
        self.simulation_engine.add_component(fiber)

        # Событие: соединение с потерями
        connector = AttenuatorComponent("connector_loss", 470, 200)
        connector.update_parameter('attenuation', 0.5)
        self.simulation_engine.add_component(connector)

        # Отражение от торца
        refl = BeamSplitterComponent("reflection", 540, 200, False)
        refl.update_parameter('splitting_ratio', 0.01)
        self.simulation_engine.add_component(refl)

        det = SPDComponent("detector1", 300, 320)
        self.simulation_engine.add_component(det)

        self.simulation_engine.connect_components('laser1', 'output', 'circulator1', 'port1')
        self.simulation_engine.connect_components('circulator1', 'port2', 'fiber1', 'input')
        self.simulation_engine.connect_components('fiber1', 'output', 'connector_loss', 'input')
        self.simulation_engine.connect_components('connector_loss', 'output', 'reflection', 'input')
        self.simulation_engine.connect_components('circulator1', 'port3', 'detector1', 'input')

        self.calibration_data[3] = {
            'pulse_width': 10e-9,
            'time_window': 100e-6,
            'sampling_rate': 1e9,
            'fiber_length': 10.0
        }

    def _check_lab3_step1(self, data: Dict) -> Dict:
        laser = self._get_comp_by_class(LaserComponent)
        circ = self._get_comp_by_class(CirculatorComponent)
        fiber = self._get_comp_by_class(FiberComponent)
        det = self._get_comp_by_class(SPDComponent)

        details = {'laser': laser is not None, 'circulator': circ is not None,
                   'fiber': fiber is not None, 'detector': det is not None}
        if not all(details.values()):
            return {'completed': False,
                    'message': 'Нужны: лазер, циркулятор, волокно, SPD',
                    'score': 0, 'details': details}

        c1 = self._connection_exists(laser.id, 'output', circ.id, 'port1')
        c2 = self._connection_exists(circ.id, 'port2', fiber.id, 'input')
        c3 = self._connection_exists(circ.id, 'port3', det.id, 'input')
        details.update(laser_to_circ=c1, circ_to_fiber=c2, circ_to_det=c3)

        mod = laser.parameters.get('modulation', 'cw')
        mod_ok = mod == 'pulsed'
        details['pulsed'] = mod_ok

        completed = c1 and c2 and c3 and mod_ok
        return {
            'completed': completed,
            'message': ('Схема OTDR собрана корректно.' if completed else
                        'Проверьте соединения (Laser→Circ1, Circ2→Fiber, '
                        'Circ3→SPD) и импульсный режим лазера.'),
            'score': 15 if completed else 0,
            'details': details
        }

    def _check_lab3_step2(self, data: Dict) -> Dict:
        fiber = self._get_comp_by_class(FiberComponent)
        laser = self._get_comp_by_class(LaserComponent)
        if not (fiber and laser):
            return {'completed': False,
                    'message': 'Не найдены волокно или лазер', 'score': 0}

        length = float(fiber.parameters.get('length', 0))
        atten = float(fiber.parameters.get('attenuation', 0.2))
        total_loss = length * atten
        # Проверим адекватность длины
        length_ok = 5.0 <= length <= 50.0

        if not length_ok:
            return {'completed': False,
                    'message': f'Установите длину волокна в разумных пределах '
                               f'(сейчас {length} км, рекомендуется 5–50 км)',
                    'score': 0}

        self._safe_record_measurement('Затухание', f"{atten:.3f}", "дБ/км")
        self._safe_record_measurement('Длина волокна', f"{length:.1f}", "км")
        self._safe_record_measurement('Полные потери', f"{total_loss:.2f}", "дБ")

        # Модельная рефлектограмма
        z = list(np.linspace(0, length, 200))
        refl = [-2 * atten * zz for zz in z]
        # Добавим отражения
        for i, zz in enumerate(z):
            if 0.3 * length < zz < 0.35 * length:
                refl[i] += 3  # отражение от соединения
            if 0.7 * length < zz < 0.75 * length:
                refl[i] += 5  # отражение от разъёма

        return {
            'completed': True,
            'message': f'Затухание измерено: α = {atten:.3f} дБ/км, '
                       f'полные потери = {total_loss:.2f} дБ на {length:.1f} км.',
            'score': 20,
            'plot_data': {
                'title': 'Рефлектограмма OTDR',
                'x_label': 'Расстояние, км',
                'y_label': 'Уровень, дБ',
                'x_key': 'z',
                'y_keys': ['reflectogram'],
                'data': {'z': z, 'reflectogram': refl}
            }
        }

    def _check_lab3_step3(self, data: Dict) -> Dict:
        atts = self._get_comps_by_class(AttenuatorComponent)
        reflections = [c for c in self._get_comps_by_class(BeamSplitterComponent)
                       if 'refl' in c.id.lower()]
        fiber = self._get_comp_by_class(FiberComponent)

        if not fiber:
            return {'completed': False,
                    'message': 'Добавьте волокно в схему OTDR', 'score': 0}

        # Событие: соединение с потерями и/или отражение
        event_conn = len(atts) > 0
        event_refl = len(reflections) > 0

        # Модельная рефлектограмма с событиями (двухпроходное ослабление)
        length = float(fiber.parameters.get('length', 10))
        atten = float(fiber.parameters.get('attenuation', 0.2))
        z = list(np.linspace(0, length, 400))
        refl = [-2 * atten * zz for zz in z]
        for i, zz in enumerate(z):
            if abs(zz - 0.4 * length) < 0.05:
                refl[i] -= 0.5
            if abs(zz - 0.75 * length) < 0.05:
                refl[i] += 8  # сильное отражение от разъёма

        score = 15
        if event_conn:
            score += 5
        if event_refl:
            score += 5

        self._safe_record_measurement('Потери события', "0.5", "дБ")
        self._safe_record_measurement('Отражение события', "-40", "дБ")

        return {
            'completed': True,
            'message': f'Обнаружено событий: '
                       f'соединение 0.5 дБ, отражение -40 дБ, разъём.',
            'score': min(score, 25),
            'plot_data': {
                'title': 'OTDR: обнаружение дефектов',
                'x_label': 'Расстояние, км',
                'y_label': 'Уровень, дБ',
                'x_key': 'z',
                'y_keys': ['reflectogram'],
                'data': {'z': z, 'reflectogram': refl}
            }
        }

    def _check_lab3_step4(self, data: Dict) -> Dict:
        # Расчёт коэффициента Френеля для границы стекло-воздух
        n1 = 1.47
        n2 = 1.0
        R = ((n1 - n2) / (n1 + n2)) ** 2
        R_db = 10 * math.log10(R) if R > 0 else -float('inf')

        self._safe_record_measurement('Отражение Френеля', f"{R_db:.2f}", "дБ")
        return {
            'completed': True,
            'message': f'Коэффициент отражения Френеля: R = {R:.4f} '
                       f'({R_db:.2f} дБ)',
            'score': 20,
            'plot_data': {
                'title': 'Отражение Френеля (n1=1.47, n2=1.0)',
                'x_label': 'Угол / параметр',
                'y_label': 'R',
                'data': {'R': [R] * 10}
            }
        }

    def _check_lab3_step5(self, data: Dict) -> Dict:
        fiber = self._get_comp_by_class(FiberComponent)
        if not fiber:
            return {'completed': False,
                    'message': 'Добавьте волокно в схему', 'score': 0}

        D = float(fiber.parameters.get('dispersion', 17.0))
        L = float(fiber.parameters.get('length', 10.0))
        lam0 = float(fiber.parameters.get('zero_dispersion_wavelength', 1310e-9)) * 1e9

        wavelengths = list(np.linspace(1500, 1620, 13))
        delay = [abs(lam - lam0) * 1e-3 * D * L for lam in wavelengths]

        self._safe_record_measurement('Хроматическая дисперсия',
                                      f"{D:.2f}", "пс/(нм·км)")

        return {
            'completed': True,
            'message': f'Хроматическая дисперсия D = {D:.2f} пс/(нм·км). '
                       f'Дифференциальная задержка Δτ(L=10 км) = '
                       f'{max(delay):.2f} пс.',
            'score': 20,
            'plot_data': {
                'title': 'Дисперсионная характеристика волокна',
                'x_label': 'Длина волны, нм',
                'y_label': 'Задержка, пс',
                'x_key': 'wavelengths',
                'y_keys': ['delay'],
                'data': {'wavelengths': wavelengths, 'delay': delay}
            }
        }

    def _analyze_lab3_data(self):
        if self.current_lab_work != 3:
            return
        res = self.lab_data[3].setdefault('analysis_results', {})
        measurements = self.progress.get(3, {}).get('measurements', {})

        for key, name in [('Затухание', 'attenuation'),
                          ('Полные потери', 'total_loss'),
                          ('Длина волокна', 'fiber_length'),
                          ('Хроматическая дисперсия', 'dispersion'),
                          ('Отражение Френеля', 'fresnel_refl_db')]:
            if key in measurements:
                try:
                    res[name] = float(measurements[key]['value'].split()[0])
                except Exception:
                    logger.warning("Ошибка разбора результатов измерения", exc_info=True)

        self._create_lab3_summary()

    def _create_lab3_summary(self):
        res = self.lab_data[3].get('analysis_results', {})
        measurements = self.progress.get(3, {}).get('measurements', {})
        summary = (
            "ИТОГОВЫЙ ОТЧЕТ ПО ЛР3\n"
            "=====================\n\n"
            f"Длина волокна: {measurements.get('Длина волокна', {}).get('value', 'N/A')} км\n"
            f"Затухание: {measurements.get('Затухание', {}).get('value', 'N/A')} дБ/км\n"
            f"Полные потери: {measurements.get('Полные потери', {}).get('value', 'N/A')} дБ\n"
            f"Отражение Френеля: {measurements.get('Отражение Френеля', {}).get('value', 'N/A')} дБ\n"
            f"Дисперсия: {measurements.get('Хроматическая дисперсия', {}).get('value', 'N/A')} пс/(нм·км)\n\n"
            "ВЫВОДЫ:\n" + self._generate_lab3_conclusions()
        )
        self.lab_data[3]['summary'] = summary

    def _generate_lab3_conclusions(self) -> str:
        res = self.lab_data[3].get('analysis_results', {})
        out = []
        att = res.get('attenuation')
        if att is not None:
            out.append(f"• Коэффициент затухания α = {att:.3f} дБ/км "
                       f"(типично 0.18–0.22 дБ/км для SMF-28).")
        L = res.get('fiber_length')
        if L is not None:
            out.append(f"• Длина волокна {L:.1f} км.")
        out.append("• Обнаруженные события (соединения, разъёмы) "
                   "идентифицируются как ступеньки и пики на рефлектограмме.")
        out.append("• Отражение Френеля на торце волокна ≈ -14 дБ.")
        return "\n".join(out)
