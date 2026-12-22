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
                 'instructions': '1. Добавьте на рабочее поле:\n'
                                 '   • Импульсный лазер\n'
                                 '   • Циркулятор\n'
                                 '   • Оптическое волокно (длина 10 км)\n'
                                 '   • Детектор SPD (быстродействующий)\n'
                                 '2. Выполните соединения:\n'
                                 '   • Выход лазера → порт 1 циркулятора\n'
                                 '   • Порт 2 циркулятора → вход волокна\n'
                                 '   • Порт 3 циркулятора → вход детектора\n'
                                 '3. Настройте лазер: режим pulsed, частота 1 кГц, длительность импульса 10 нс.\n'
                                 'Для 10 км частота 1 МГц из методички вызывает наложение отражений.',
                 'check_completion': self._check_lab3_step1,
                 'max_score': 15,
                 'criteria': ['Правильная схема OTDR', 'Корректные соединения']},
                {'id': 2, 'title': 'Измерение затухания',
                 'instructions': '1. Запустите симуляцию (волокно 10 км, импульсный режим 10 нс).\n'
                                 '2. Зафиксируйте рефлектограмму (зависимость мощности обратного рассеяния от времени).\n'
                                 '3. По наклону рефлектограммы определите коэффициент затухания:\n'
                                 '   α = −(10 / L) · log₁₀(P₂ / P₁), '
                                 'где P₁ и P₂ — мощности в двух точках, L — расстояние между ними.',
                 'check_completion': self._check_lab3_step2,
                 'max_score': 20,
                 'criteria': ['Калибровка', 'Измерение затухания']},
                {'id': 3, 'title': 'Обнаружение дефектов',
                 'instructions': '1. Добавьте в схему искусственные дефекты:\n'
                                 '   • Соединение с потерями 0.5 дБ (аттенюатор 0.5 дБ)\n'
                                 '   • Разъём с отражением −40 дБ (светоделитель с коэффициентом отражения 0.01%)\n'
                                 '   • Микроизгиб (дополнительное затухание 0.2 дБ)\n'
                                 '2. Для каждого дефекта определите местоположение по задержке: '
                                 'z = c·t / (2n).\n'
                                 '3. Измерьте величину потерь (ступенька) или отражения (пик).',
                 'check_completion': self._check_lab3_step3,
                 'max_score': 25,
                 'criteria': ['Обнаружение дефектов', 'Определение потерь']},
                {'id': 4, 'title': 'Анализ отражений Френеля',
                 'instructions': '1. Создайте отражение от торца волокна (обрыв линии).\n'
                                 '2. Измерьте амплитуду отражённого сигнала.\n'
                                 '3. Рассчитайте коэффициент отражения R = ((n₁ − n₂)/(n₁ + n₂))² '
                                 'и сравните с теоретическим значением (≈ 0.035, или −14.5 дБ).\n'
                                 '4. Оцените динамический диапазон рефлектометра.',
                 'check_completion': self._check_lab3_step4,
                 'max_score': 20,
                 'criteria': ['Измерение отражений', 'Сравнение с теорией']},
                {'id': 5, 'title': 'Оценка дисперсионных характеристик',
                 'instructions': '1. Используйте два лазера с разными длинами волн (например, 1310 нм и 1550 нм).\n'
                                 '2. Для каждой длины волны измерьте время прихода отражённого импульса.\n'
                                 '3. Рассчитайте хроматическую дисперсию:\n'
                                 '   D = Δτ / (L · Δλ), '
                                 'где Δτ — разница во времени прихода, Δλ — разница длин волн.',
                 'check_completion': self._check_lab3_step5,
                 'max_score': 20,
                 'criteria': ['Измерение дисперсии', 'Построение характеристики']}
            ],
            'theory': """Оптический рефлектометр во временной области (OTDR) является основным инструментом диагностики волоконно-оптических линий связи. Принцип его работы основан на измерении обратно рассеянного излучения как функции времени.

Обратное рэлеевское рассеяние: при распространении оптического импульса по волокну часть света рассеивается назад на неоднородностях показателя преломления. Мощность обратно рассеянного сигнала:
  P_back(z) = (P₀ · α_s · v_g · τ / 2) · e^(−2αz),
где P₀ — мощность зондирующего импульса, α_s — коэффициент рэлеевского рассеяния, v_g — групповая скорость, τ — длительность импульса, α — коэффициент затухания, z — расстояние до точки рассеяния.

Отражение Френеля на границах раздела сред (например, торец волокна или разъём):
  R = ((n₁ − n₂) / (n₁ + n₂))².
Для границы стекло–воздух (n₁ = 1.47, n₂ = 1.0): R ≈ 0.035 (или −14.5 дБ).

Разрешение по расстоянию определяется длительностью зондирующего импульса:
  Δz = v_g · τ / 2 = c · τ / (2n).

Динамический диапазон OTDR — отношение максимальной измеряемой мощности обратного рассеяния к уровню шума.""",
            'processing': """1. Постройте рефлектограмму в координатах «расстояние (км) — мощность (дБ)».
2. Отметьте на рефлектограмме все обнаруженные события (дефекты, соединения, отражения).
3. Для каждого события укажите: расстояние, величину потерь (дБ) или коэффициент отражения (дБ), тип события (соединение, разъём, микроизгиб, обрыв).
4. Рассчитайте коэффициент затухания волокна и сравните с эталонным значением (0.2 дБ/км для SMF-28 на 1550 нм).

Пример оформления таблицы событий:
| № | Расстояние, км | Тип события   | Потери, дБ | Отражение, дБ |
| 1 | 0.0            | Начало волокна| —          | −14.5         |
| 2 | 5.2            | Соединение    | 0.5        | —             |
| 3 | 8.7            | Разъём        | 0.3        | −40           |
| 4 | 10.0           | Конец волокна | —          | −14.5         |""",
            'control_questions': [
                'Каков физический принцип работы OTDR?',
                'Что такое обратное рэлеевское рассеяние и как оно используется в рефлектометрии?',
                'Как определить расстояние до дефекта по рефлектограмме?',
                'Что такое отражение Френеля и как оно проявляется на рефлектограмме?',
                'Какие типы событий можно обнаружить с помощью OTDR?',
                'Как длительность зондирующего импульса влияет на разрешение по расстоянию?',
                'Что такое динамический диапазон OTDR и от каких факторов он зависит?',
                'Каким образом можно измерить хроматическую дисперсию с помощью OTDR?',
            ],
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
        self.simulation_engine.lab_step = None
        self.simulation_engine.time_step = 1e-6
        laser = LaserComponent("laser1", 100, 200)
        laser.update_parameter('modulation', 'pulsed')
        # 10 км требуют периода больше времени двойного прохода (~100 мкс).
        laser.update_parameter('pulse_frequency', 1e3)
        laser.update_parameter('timing_jitter_fraction', 0.0)
        laser.update_parameter('pulse_width', 10e-9)
        self.simulation_engine.add_component(laser)

        circ = CirculatorComponent("circulator1", 400, 200)
        self.simulation_engine.add_component(circ)

        fiber = FiberComponent("fiber1", 700, 200, 10.0)
        fiber.update_parameter('backscatter_enabled', True)
        self.simulation_engine.add_component(fiber)

        # Событие: соединение с потерями
        connector = AttenuatorComponent("connector_loss", 1000, 200)
        connector.update_parameter('attenuation', 0.5)
        self.simulation_engine.add_component(connector)

        # Отражение от торца
        refl = BeamSplitterComponent("reflection", 1300, 200, False)
        refl.update_parameter('splitting_ratio', 0.01)
        self.simulation_engine.add_component(refl)

        det = SPDComponent("detector1", 400, 440)
        self.simulation_engine.add_component(det)

        self.simulation_engine.connect_components('laser1', 'output', 'circulator1', 'port1')
        self.simulation_engine.connect_components('circulator1', 'port2', 'fiber1', 'input')
        self.simulation_engine.connect_components('fiber1', 'backscatter', 'circulator1', 'return')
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
        detector = self._get_comp_by_class(SPDComponent)
        times = list(detector.performance_metrics.get('received_time', [])) if detector else []
        powers = list(detector.performance_metrics.get('received_power', [])) if detector else []
        # Каждый зонд даёт 201 отсчёт; последний может быть ещё не принят.
        if len(times) < 201 or len(powers) < 201:
            return {'completed': False, 'score': 0,
                    'message': 'Запустите симуляцию и дождитесь полного обратного сигнала.'}
        groups = []
        group = []
        gap = 2 * length * 1000 * float(fiber.parameters['refractive_index']) / 299792458.0
        for t, power in zip(times, powers):
            if group and t - group[-1][0] > gap / 4:
                groups.append(group)
                group = []
            group.append((t, power))
        groups.append(group)
        complete = [g for g in groups if len(g) >= 201]
        if not complete:
            return {'completed': False, 'score': 0,
                    'message': 'Нет полной рефлектограммы; проверьте частоту и соединения.'}
        trace = complete[-1][:201]
        z = [(t - trace[0][0]) * 299792458.0 /
             (2 * float(fiber.parameters['refractive_index']) * 1000) for t, _ in trace]
        refl = [10 * math.log10(max(power, 1e-300)) for _, power in trace]
        # Начальный участок до дефекта; двукратный проход учитывается делением на 2.
        a, b = 10, 70
        atten = -(refl[b] - refl[a]) / (2 * (z[b] - z[a]))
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
        measured = self._check_lab3_step2(data)
        if not measured['completed']:
            return measured
        trace = measured['plot_data']['data']
        z = trace['z']
        levels = trace['reflectogram']
        # Исключаем торец и ищем локальный пик относительно соседних точек.
        peak = max(range(2, len(z) - 3),
                   key=lambda i: levels[i] - (levels[i - 1] + levels[i + 1]) / 2)
        contrast = levels[peak] - (levels[peak - 1] + levels[peak + 1]) / 2
        if contrast < 1:
            return {'completed': False, 'score': 0,
                    'message': 'На измеренной рефлектограмме отражающий дефект не найден.'}
        slope = (levels[70] - levels[10]) / (z[70] - z[10])
        before, after = peak - 2, peak + 2
        loss = max(0.0, (levels[before] + slope * (z[after] - z[before]) - levels[after]) / 2)
        self._safe_record_measurement('Расстояние до события', f"{z[peak]:.2f}", 'км')
        self._safe_record_measurement('Потери события', f"{loss:.2f}", 'дБ')
        return {'completed': True, 'score': 25,
                'message': f'Отражение на {z[peak]:.2f} км; потери {loss:.2f} дБ.',
                'plot_data': measured['plot_data']}

    def _check_lab3_step4(self, data: Dict) -> Dict:
        measured = self._check_lab3_step2(data)
        if not measured['completed']:
            return measured
        fiber = self._get_comp_by_class(FiberComponent)
        circ = self._get_comp_by_class(CirculatorComponent)
        powers = fiber.performance_metrics.get('input_power', [])
        if not powers or not circ:
            return {'completed': False, 'score': 0, 'message': 'Нет входной мощности для калибровки.'}
        trace = measured['plot_data']['data']
        levels, z = trace['reflectogram'], trace['z']
        attenuation = -(levels[70] - levels[10]) / (2 * (z[70] - z[10]))
        loss = max(0.0, (levels[98] + (levels[70] - levels[10]) /
                         (z[70] - z[10]) * (z[102] - z[98]) - levels[102]) / 2)
        reflected_db = (levels[-1] - 10 * math.log10(powers[-1]) +
                        float(circ.parameters['insertion_loss']) +
                        2 * attenuation * z[-1] + 2 * loss)
        self._safe_record_measurement('Отражение Френеля', f"{reflected_db:.2f}", 'дБ')
        return {'completed': True, 'score': 20,
                'message': f'Измеренное отражение торца: {reflected_db:.2f} дБ.',
                'plot_data': measured['plot_data']}

    def _check_lab3_step5(self, data: Dict) -> Dict:
        fiber = self._get_comp_by_class(FiberComponent)
        det = self._get_comp_by_class(SPDComponent)
        if not fiber or not det:
            return {'completed': False, 'score': 0, 'message': 'Нужны волокно и детектор.'}
        metrics = det.performance_metrics
        traces = {}
        for arrival, emission, wavelength in zip(metrics.get('received_time', []),
                                                   metrics.get('emission_time', []),
                                                   metrics.get('received_wavelength', [])):
            key = (emission, wavelength)
            traces.setdefault(key, []).append(arrival - emission)
        complete = [(wave, max(delays)) for (_, wave), delays in traces.items() if len(delays) >= 201]
        if len(complete) < 2:
            return {'completed': False, 'score': 0,
                    'message': 'Запишите полные рефлектограммы для двух разных длин волн.'}
        first = complete[0]
        second = next((sample for sample in reversed(complete)
                       if abs(sample[0] - first[0]) > 1e-9), None)
        if second is None:
            return {'completed': False, 'score': 0,
                    'message': 'Измените длину волны лазера и повторите измерение.'}
        delta_nm = (second[0] - first[0]) * 1e9
        length = float(fiber.parameters['length'])
        if length <= 0:
            return {'completed': False, 'score': 0, 'message': 'Длина волокна должна быть положительной.'}
        dispersion = (second[1] - first[1]) * 1e12 / (2 * length * delta_nm)
        self._safe_record_measurement('Хроматическая дисперсия', f"{dispersion:.2f}", 'пс/(нм·км)')
        return {'completed': True, 'score': 20,
                'message': f'Измеренная дисперсия D = {dispersion:.2f} пс/(нм·км); учтён двойной проход.',
                'plot_data': {'title': 'Задержка отражения', 'x_label': 'Длина волны, нм',
                              'y_label': 'Задержка, пс', 'x_key': 'wavelengths',
                              'y_keys': ['delay'], 'data': {
                                  'wavelengths': [first[0] * 1e9, second[0] * 1e9],
                                  'delay': [first[1] * 1e12, second[1] * 1e12]}}}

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
