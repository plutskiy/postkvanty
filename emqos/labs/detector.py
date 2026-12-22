"""Лабораторная работа по детектору одиночных фотонов."""

import logging
import math
from typing import Dict

import numpy as np

from emqos.components.detector import SPDComponent
from emqos.components.laser import LaserComponent
from emqos.components.passive import AttenuatorComponent
from emqos.physics.constants import C_LIGHT, H_PLANCK, SPD_DEAD_TIME_TYPICAL


logger = logging.getLogger(__name__)


class DetectorLab:
    """Лабораторная работа по детектору одиночных фотонов."""

    def _create_lab_work_1(self) -> Dict:
        return {
            'id': 1,
            'title': 'Характеристики детектора одиночных фотонов',
            'objectives': [
                'Изучить принцип работы детектора одиночных фотонов (SPD)',
                'Измерить квантовую эффективность детектора',
                'Определить частоту темновых отсчетов (Dark Count Rate)',
                'Исследовать мертвое время детектора (Dead Time)',
                'Оценить вероятность остаточных импульсов (Afterpulse Probability)',
                'Построить зависимость скорости счета от мощности входного сигнала'
            ],
            'steps': [
                {'id': 1, 'title': 'Сборка измерительной схемы',
                 'instructions': '1. Добавьте на рабочее поле компоненты (слева направо):\n'
                                 '   • Лазер (Laser)\n'
                                 '   • Аттенюатор (Attenuator)\n'
                                 '   • Детектор одиночных фотонов (SPD)\n'
                                 '2. Установите соединения:\n'
                                 '   • Выход лазера → вход аттенюатора\n'
                                 '   • Выход аттенюатора → вход детектора\n'
                                 '3. Настройте параметры лазера: режим CW (непрерывный), '
                                 'мощность 0 дБм (1 мВт), длина волны 1550 нм.',
                 'check_completion': self._check_lab1_step1,
                 'max_score': 10,
                 'criteria': ['Правильная сборка схемы', 'Корректные настройки лазера']},
                {'id': 2, 'title': 'Измерение частоты темновых отсчётов',
                 'instructions': '1. Отключите лазер (параметр enabled = False).\n'
                                 '2. Запустите симуляцию на 1 секунду (кнопка «Запуск» или F5).\n'
                                 '3. По окончании симуляции считайте значение частоты счёта '
                                 'на вкладке «Метрики» детектора.\n'
                                 '4. Запишите полученное значение как R_dark.\n'
                                 'Ожидаемый результат: 10²–10⁴ Гц в зависимости от типа и температуры.',
                 'check_completion': self._check_lab1_step2,
                 'max_score': 20,
                 'criteria': ['Измерение темновых отсчетов', 'Точность измерений']},
                {'id': 3, 'title': 'Определение квантовой эффективности',
                 'instructions': '1. Включите лазер (enabled = True) и установите аттенюатор так, '
                                 'чтобы мощность на детекторе была ≈ −65 дБм (диапазон −67…−63 дБм).\n'
                                 '2. Запустите симуляцию и измерьте скорость счёта R_sig.\n'
                                 '3. Рассчитайте квантовую эффективность: η = (R_sig − R_dark) / (P_in / hν).\n'
                                 '   В симуляторе с учётом стробирования: η = R_signal / (f_gate · μ · steps_per_gate), '
                                 'где μ = photon_flux · gate_width.\n'
                                 'Примечание: для λ = 1550 нм энергия фотона hν = hc/λ ≈ 1.28·10⁻¹⁹ Дж.',
                 'check_completion': self._check_lab1_step3,
                 'max_score': 25,
                 'criteria': ['Измерение скорости счета', 'Расчет квантовой эффективности']},
                {'id': 4, 'title': 'Исследование зависимости скорости счёта от мощности',
                 'instructions': '1. Изменяйте ослабление аттенюатора от 0 до 40 дБ с шагом 5 дБ.\n'
                                 '2. Для каждого значения ослабления измеряйте скорость счёта детектора.\n'
                                 '3. Постройте график R_count(P_in) в логарифмическом масштабе '
                                 '(ось X — мощность в дБм, ось Y — скорость счёта в Гц).\n'
                                 '4. Определите диапазон линейности детектора и мощность насыщения.',
                 'check_completion': self._check_lab1_step4,
                 'max_score': 25,
                 'criteria': ['Сбор данных', 'Построение графика', 'Анализ режимов']},
                {'id': 5, 'title': 'Исследование мёртвого времени',
                 'instructions': '1. Переключите лазер в импульсный режим (modulation = \'pulsed\').\n'
                                 '2. Установите частоту следования импульсов f_rep = 1 МГц.\n'
                                 '3. Измерьте скорость счёта детектора.\n'
                                 '4. Повторите измерения для частот 100 кГц, 500 кГц, 2 МГц, 5 МГц, 10 МГц.\n'
                                 '5. Постройте график измеренной скорости счёта от частоты следования импульсов.\n'
                                 '6. Определите мёртвое время τ_dead из соотношения:\n'
                                 '   R_meas = f_rep / (1 + f_rep · τ_dead).',
                 'check_completion': self._check_lab1_step5,
                 'max_score': 20,
                 'criteria': ['Измерение мертвого времени', 'Корректность расчетов']}
            ],
            'theory': """Детектор одиночных фотонов (SPD) является ключевым элементом систем квантовой криптографии и квантовой оптики. В отличие от классических фотодетекторов, SPD способен регистрировать отдельные фотоны, что необходимо для реализации протоколов квантового распределения ключей.

Квантовая эффективность η определяется как отношение числа зарегистрированных фотонов к числу фотонов, падающих на детектор:
  η = N_det / N_inc = (R_sig − R_dark) / Φ_in,
где Φ_in = P_in / (hν) — поток фотонов на входе детектора.

Вероятность детектирования фотона:
  P_det = η(λ) · (1 − e^(−μ)) + R_dark · Δt + P_ap · e^(−Δt / τ_rec),
где μ = P₀·τ·λ / (hc) — среднее число фотонов в импульсе.

Частота темновых отсчётов (Dark Count Rate, DCR) — число срабатываний детектора в отсутствие оптического сигнала. Основные причины: термически генерируемые носители заряда и туннельные эффекты.

Мёртвое время τ_dead — интервал времени после регистрации фотона, в течение которого детектор нечувствителен к новым фотонам (восстановление после лавинного пробоя). Модель:
  R_meas = R_true / (1 + R_true · τ_dead).

Вероятность остаточных импульсов (Afterpulse Probability) — вероятность ложного срабатывания, вызванного носителями заряда, захваченными на глубоких уровнях в полупроводниковой структуре после предыдущей лавины.""",
            'processing': """1. Для каждого измерения рассчитайте среднее значение и среднеквадратическое отклонение (при наличии нескольких измерений).
2. Постройте графики в соответствии с требованиями шагов 4 и 5: R_count(P_in) и R_meas(f_rep).
3. Рассчитайте квантовую эффективность и мёртвое время, сравните с паспортными значениями (заданными в параметрах детектора).
4. Оцените погрешность измерений.

Пример оформления таблицы измерений:
| № | Ослабление, дБ | Мощность на входе SPD, дБм | Скорость счёта, Гц | ln(R_count) |
| 1 | 0              | 0                          | ...                | ...         |
| 2 | 5              | −5                         | ...                | ...         |""",
            'control_questions': [
                'Каков физический принцип работы детектора одиночных фотонов?',
                'Что такое квантовая эффективность и от каких факторов она зависит?',
                'Каковы основные причины возникновения темновых отсчётов?',
                'Как мёртвое время влияет на максимальную скорость счёта детектора?',
                'Каким образом вероятность остаточных импульсов (afterpulse) влияет на качество детектора?',
                'Почему при увеличении мощности входного сигнала скорость счёта перестаёт расти линейно?',
                'Какой тип детектора одиночных фотонов используется в современных системах квантовой криптографии?',
            ],
            'required_components': ['LaserComponent', 'AttenuatorComponent', 'SPDComponent'],
            'measurements': {
                'dark_count_rate': {'unit': 'Гц', 'description': 'Частота темновых отсчетов'},
                'quantum_efficiency': {'unit': '%', 'description': 'Квантовая эффективность'},
                'dead_time': {'unit': 'нс', 'description': 'Мертвое время'},
                'saturation_power': {'unit': 'дБм', 'description': 'Мощность насыщения'},
                'linearity_range': {'unit': 'дБ', 'description': 'Диапазон линейности'}
            },
            'evaluation_criteria': {
                'max_score': 100,
                'criteria': [
                    {'name': 'Правильность сборки схемы', 'weight': 0.15},
                    {'name': 'Точность измерений', 'weight': 0.30},
                    {'name': 'Анализ данных и графиков', 'weight': 0.30},
                    {'name': 'Понимание физических принципов', 'weight': 0.15},
                    {'name': 'Качество отчета', 'weight': 0.10}
                ]
            }
        }

    def _setup_lab1_scheme(self):
        self.simulation_engine.time_step = 1e-9
        self.simulation_engine.lab_step = self._lab1_batch_step
        laser = LaserComponent("laser1", 200, 200)
        laser.update_parameter('power', 1e-3)
        laser.update_parameter('wavelength', 1550e-9)
        laser.update_parameter('modulation', 'cw')
        self.simulation_engine.add_component(laser)

        att = AttenuatorComponent("attenuator1", 500, 200)
        att.update_parameter('attenuation', 10.0)
        self.simulation_engine.add_component(att)

        spd = SPDComponent("spd1", 800, 200)
        spd.update_parameter('quantum_efficiency', 0.1)
        spd.update_parameter('dark_count_rate', 1000)
        self.simulation_engine.add_component(spd)

        self.simulation_engine.connect_components('laser1', 'output', 'attenuator1', 'input')
        self.simulation_engine.connect_components('attenuator1', 'output', 'spd1', 'input')

        self.calibration_data[1] = {
            'laser_power': 1e-3,
            'wavelength': 1550e-9,
            'attenuation_range': list(range(0, 41, 5)),
            'measurement_duration': 1.0
        }

    def _lab1_batch_step(self, end_time):
        """Статистическое интегрирование счёта для штатной схемы ЛР1."""
        engine = self.simulation_engine
        laser = self._get_comp_by_class(LaserComponent)
        att = self._get_comp_by_class(AttenuatorComponent)
        spd = self._get_comp_by_class(SPDComponent)
        if not (laser and att and spd and len(engine.components) == 3 and
                self._connection_exists(laser.id, 'output', att.id, 'input') and
                self._connection_exists(att.id, 'output', spd.id, 'input')):
            return False
        start = engine.simulation_time
        end = start + 0.001
        if end_time is not None:
            end = min(end, end_time)
        dt = end - start
        if dt <= 0:
            return False
        dark = max(0.0, float(spd.parameters['dark_count_rate']))
        rate = 0.0
        if spd.parameters['enabled']:
            signal_rate = 0.0
            if laser.parameters['enabled']:
                power = max(0.0, float(laser.parameters['power']))
                if att.parameters['enabled']:
                    power *= 10 ** (-float(att.parameters['attenuation']) / 10)
                energy = H_PLANCK * C_LIGHT / float(laser.parameters['wavelength'])
                flux = power / energy
                efficiency = max(0.0, min(1.0, float(spd.parameters['quantum_efficiency'])))
                if laser.parameters['modulation'] == 'pulsed':
                    frequency = float(laser.parameters['pulse_frequency'])
                    photons = flux * float(laser.parameters['pulse_width'])
                    signal_rate = frequency * -math.expm1(-efficiency * photons)
                else:
                    duty = min(1.0, float(spd.parameters['gate_frequency']) *
                               float(spd.parameters['gate_width'])) if spd.parameters['gating_enabled'] else 1.0
                    signal_rate = efficiency * flux * duty
            raw_rate = signal_rate + dark
            dead = max(0.0, float(spd.parameters['dead_time']))
            rate = raw_rate / (1 + raw_rate * dead)
        counts = int(np.random.poisson(rate * dt))
        spd.state['counts'] += counts
        spd.state['count_rate'] = counts / dt
        spd.performance_metrics['count_rate'].append(counts / dt)
        spd.performance_metrics['counts'].append(spd.state['counts'])
        if counts:
            spd.state['last_detection_time'] = end
            spd.performance_metrics['detection_time'].append(end)
        engine.simulation_time = end
        engine.system_metrics['active_components'] = sum(
            1 for c in engine.components.values() if c.parameters.get('enabled', True))
        return True

    def _check_lab1_step1(self, data: Dict) -> Dict:
        laser = self._get_comp_by_class(LaserComponent)
        att = self._get_comp_by_class(AttenuatorComponent)
        spd = self._get_comp_by_class(SPDComponent)

        details = {
            'has_laser': laser is not None,
            'has_attenuator': att is not None,
            'has_spd': spd is not None
        }
        if not (laser and att and spd):
            return {'completed': False,
                    'message': 'Не все необходимые компоненты добавлены (Лазер→Аттенюатор→SPD)',
                    'score': 0, 'details': details}

        c1 = self._connection_exists(laser.id, 'output', att.id, 'input')
        c2 = self._connection_exists(att.id, 'output', spd.id, 'input')
        details['laser_to_att'] = c1
        details['att_to_spd'] = c2

        p_dbm = self._power_to_dbm(laser.parameters.get('power', 0))
        wl_nm = laser.parameters.get('wavelength', 0) * 1e9
        mod = laser.parameters.get('modulation', 'cw')
        details.update(power_dbm=p_dbm, wl_nm=wl_nm, modulation=mod)

        laser_ok = (abs(p_dbm) < 1.5 and abs(wl_nm - 1550) < 10 and mod == 'cw')
        details['laser_ok'] = laser_ok

        completed = c1 and c2 and laser_ok
        return {
            'completed': completed,
            'message': ('Схема собрана правильно, лазер настроен.'
                        if completed else
                        'Проверьте соединения и настройки лазера '
                        '(мощность ≈0 дБм, λ≈1550 нм, режим CW).'),
            'score': 10 if completed else 0,
            'details': details
        }

    def _check_lab1_step2(self, data: Dict) -> Dict:
        laser = self._get_comp_by_class(LaserComponent)
        spd = self._get_comp_by_class(SPDComponent)
        if not (laser and spd):
            return {'completed': False,
                    'message': 'Не найден лазер или детектор',
                    'score': 0}

        laser_off = not laser.parameters.get('enabled', True)
        count_rate = spd.performance_metrics.get('count_rate', [])
        counts = spd.performance_metrics.get('counts', [])

        if not laser_off:
            return {'completed': False,
                    'message': 'Лазер должен быть выключен (enabled=False)',
                    'score': 0}

        if not count_rate or not counts or counts[-1] < 1:
            return {'completed': False,
                    'message': 'Нет данных измерений. Запустите симуляцию после выключения лазера.',
                    'score': 0}

        avg_rate = float(np.mean(count_rate[-10:])) if len(count_rate) >= 10 else float(count_rate[-1])
        expected = float(spd.parameters.get('dark_count_rate', 1000))
        accuracy_ok = 0.5 * expected <= avg_rate <= 2.0 * expected

        score = 15 + (5 if accuracy_ok else 0)
        self._safe_record_measurement('Темновые отсчеты', f"{avg_rate:.0f}", "Гц")
        self._safe_record_measurement('DCR', f"{avg_rate:.0f}", "Гц")

        return {
            'completed': True,
            'message': f'Темновые отсчеты измерены: {avg_rate:.0f} Гц' +
                       (' (в пределах ожидаемого)' if accuracy_ok
                        else ' (отклонение от паспортного значения)'),
            'score': score,
            'plot_data': {
                'title': 'Скорость темновых отсчетов',
                'x_label': 'Шаг симуляции',
                'y_label': 'Скорость счета, Гц',
                'data': {'count_rate': list(count_rate[-100:])}
            }
        }

    def _check_lab1_step3(self, data: Dict) -> Dict:
        laser = self._get_comp_by_class(LaserComponent)
        att = self._get_comp_by_class(AttenuatorComponent)
        spd = self._get_comp_by_class(SPDComponent)
        if not (laser and att and spd):
            return {'completed': False,
                    'message': 'Не найдены необходимые компоненты',
                    'score': 0}

        if not laser.parameters.get('enabled', True):
            return {'completed': False,
                    'message': 'Включите лазер и установите мощность -30 дБм',
                    'score': 0}

        p_laser_dbm = self._power_to_dbm(laser.parameters.get('power', 0))
        att_db = float(att.parameters.get('attenuation', 0))
        p_det_dbm = p_laser_dbm - att_db

        if not (-67 <= p_det_dbm <= -63):
            return {'completed': False,
                    'message': f'Мощность на детекторе должна быть ≈ -65 дБм '
                               f'(сейчас {p_det_dbm:.1f} дБм). '
                               f'Установите аттенюатор так, чтобы мощность '
                               f'попадала в диапазон -67…-63 дБм.',
                    'score': 0}

        count_rate = spd.performance_metrics.get('count_rate', [])
        if len(count_rate) < 5:
            return {'completed': False,
                    'message': 'Запустите симуляцию для сбора статистики',
                    'score': 0}

        avg_rate = float(np.mean(count_rate[-10:]))
        dark_rate = float(spd.parameters.get('dark_count_rate', 1000))

        if avg_rate <= dark_rate:
            return {'completed': False,
                    'message': f'Скорость счета ({avg_rate:.0f} Гц) не превышает '
                               f'темновой уровень ({dark_rate:.0f} Гц)',
                    'score': 0}

        wavelength = laser.parameters.get('wavelength', 1550e-9)
        photon_energy = H_PLANCK * C_LIGHT / wavelength
        p_det = self._dbm_to_power(p_det_dbm)
        photon_flux = p_det / photon_energy if photon_energy > 0 else 0

        if photon_flux <= 0:
            return {'completed': False, 'message': 'Нулевой поток фотонов', 'score': 0}

        # Восстанавливаем истинную скорость из модели непарализующего
        # мёртвого времени, затем учитываем долю времени открытого строба.
        gate_enabled = spd.parameters.get('gating_enabled', True)
        duty = min(1.0, float(spd.parameters['gate_frequency']) *
                   float(spd.parameters['gate_width'])) if gate_enabled else 1.0
        dead = float(spd.parameters.get('dead_time', 0))
        if avg_rate * dead >= 1 or duty <= 0:
            return {'completed': False, 'score': 0,
                    'message': 'Детектор насыщен или строб закрыт; уменьшите мощность.'}
        true_rate = avg_rate / (1 - avg_rate * dead)
        signal_rate = max(0.0, true_rate - dark_rate)
        qe = signal_rate / (photon_flux * duty)
        qe_pct = qe * 100

        # Методика считается корректной, если рассчитанное значение
        # попадает в разумные пределы. Точное совпадение с паспортным
        # значением не требуется из-за упрощений модели стробирования.
        reasonable = 0.1 < qe_pct < 200.0
        score = 20 + (5 if reasonable else 0)

        self._safe_record_measurement('Квантовая эффективность', f"{qe_pct:.2f}", "%")
        self._safe_record_measurement('Скорость счета сигнала', f"{signal_rate:.0f}", "Гц")
        self._safe_record_measurement('Мощность на детекторе', f"{p_det_dbm:.1f}", "дБм")

        return {
            'completed': True,
            'message': f'Квантовая эффективность: {qe_pct:.2f}% '
                       f'(мощность {p_det_dbm:.1f} дБм, счёт {avg_rate:.0f} Гц)',
            'score': score,
            'plot_data': {
                'title': 'Скорость счета при -30 дБм',
                'x_label': 'Шаг симуляции',
                'y_label': 'Скорость счета, Гц',
                'data': {'total_rate': list(count_rate[-100:]),
                         'dark_rate': [dark_rate] * min(100, len(count_rate))}
            }
        }

    def _check_lab1_step4(self, data: Dict) -> Dict:
        samples = [s for s in self.lab_data[1].get('detector_samples', [])
                   if s['modulation'] == 'cw']
        by_attenuation = {round(s['attenuation'], 3): s for s in samples}
        if len(by_attenuation) < 5:
            return {'completed': False, 'score': 0,
                    'message': 'Выполните измерения при пяти или более значениях ослабления.'}
        samples = sorted(by_attenuation.values(), key=lambda s: s['attenuation'])
        powers = [self._power_to_dbm(s['power']) - s['attenuation'] for s in samples]
        rates = [s['rate'] for s in samples]
        return {'completed': True, 'score': 25,
                'message': f'Получено {len(samples)} измеренных точек зависимости скорости счёта от мощности.',
                'plot_data': {'title': 'Измеренная скорость счёта', 'x_label': 'Мощность, дБм',
                              'y_label': 'Скорость счёта, Гц', 'plot_type': 'semilogy',
                              'x_key': 'powers', 'y_keys': ['rates'],
                              'data': {'powers': powers, 'rates': rates}}}

    def _check_lab1_step5(self, data: Dict) -> Dict:
        samples = [s for s in self.lab_data[1].get('detector_samples', [])
                   if s['modulation'] == 'pulsed']
        by_frequency = {round(s['frequency']): s for s in samples}
        if len(by_frequency) < 5:
            return {'completed': False, 'score': 0,
                    'message': 'Выполните измерения при пяти или более частотах импульсов.'}
        samples = sorted(by_frequency.values(), key=lambda s: s['frequency'])
        frequencies = [s['frequency'] for s in samples]
        rates = [s['rate'] for s in samples]
        # Формула методички применима при почти гарантированном отсчёте каждого импульса.
        estimates = [1 / r - 1 / f for f, r in zip(frequencies, rates) if 0 < r < f]
        if not estimates:
            return {'completed': False, 'score': 0,
                    'message': 'По измеренным скоростям не удалось оценить мёртвое время.'}
        dead_time = float(np.median(estimates))
        self._safe_record_measurement('Мертвое время', f"{dead_time * 1e9:.1f}", 'нс')
        return {'completed': True, 'score': 20,
                'message': f'Оценка мёртвого времени по измерениям: {dead_time * 1e9:.1f} нс.',
                'plot_data': {'title': 'Измеренная скорость счёта', 'x_label': 'Частота импульсов, Гц',
                              'y_label': 'Скорость счёта, Гц', 'plot_type': 'loglog',
                              'x_key': 'frequencies', 'y_keys': ['measured'],
                              'data': {'frequencies': frequencies, 'measured': rates}}}

    def _simulate_spd_count_rate(self, laser_power_w: float,
                                 wavelength_m: float, atten_db: float,
                                 spd: 'SPDComponent') -> float:
        """Приближённая модель скорости счёта SPD с учётом аттенюации,
        квантовой эффективности, тёмнового счёта и мёртвого времени."""
        try:
            p_det = laser_power_w * (10 ** (-atten_db / 10.0))
            photon_energy = H_PLANCK * C_LIGHT / wavelength_m
            photon_flux = p_det / photon_energy if photon_energy > 0 else 0.0

            qe = float(spd.parameters.get('quantum_efficiency', 0.1))
            dark = float(spd.parameters.get('dark_count_rate', 1000))
            dead = float(spd.parameters.get('dead_time', 100e-9))

            # Идеальная (линейная) скорость счёта: R = qe * photon_flux * dead
            ideal_rate = qe * photon_flux * dead

            # Насыщение: R_max = 1 / (2 * tau_dead)
            max_rate = 1.0 / (2.0 * dead) if dead > 0 else 1e12
            signal_rate = max_rate * (1.0 - math.exp(-ideal_rate / max_rate))

            return signal_rate + dark
        except Exception:
            logger.warning("Ошибка расчёта скорости счёта", exc_info=True)
            return 0.0

    def _analyze_lab1_data(self):
        if self.current_lab_work != 1:
            return
        measurements = self.progress.get(1, {}).get('measurements', {})
        res = self.lab_data[1].setdefault('analysis_results', {})

        if 'Темновые отсчеты' in measurements:
            try:
                dr = float(measurements['Темновые отсчеты']['value'].split()[0])
                res['dark_count_rate'] = dr
                res['detector_quality'] = (
                    'Отличный' if dr < 500 else
                    'Хороший' if dr < 2000 else
                    'Средний' if dr < 5000 else 'Плохой')
            except Exception:
                logger.warning("Ошибка разбора результатов измерения", exc_info=True)

        if 'Квантовая эффективность' in measurements:
            try:
                qe = float(measurements['Квантовая эффективность']['value'].split()[0])
                res['quantum_efficiency'] = qe
                res['efficiency_rating'] = (
                    'Высокая' if qe > 20 else
                    'Средняя' if qe > 10 else
                    'Низкая' if qe > 5 else 'Очень низкая')
            except Exception:
                logger.warning("Ошибка разбора результатов измерения", exc_info=True)

        if 'Мертвое время' in measurements:
            try:
                dt = float(measurements['Мертвое время']['value'].split()[0])
                res['dead_time_ns'] = dt
            except Exception:
                logger.warning("Ошибка разбора результатов измерения", exc_info=True)

        self._create_lab1_summary()

    def _create_lab1_summary(self):
        res = self.lab_data[1].get('analysis_results', {})
        measurements = self.progress.get(1, {}).get('measurements', {})
        summary = (
            "ИТОГОВЫЙ ОТЧЕТ ПО ЛР1\n"
            "=====================\n\n"
            f"Темновые отсчеты: {measurements.get('Темновые отсчеты', {}).get('value', 'N/A')} Гц\n"
            f"Качество детектора: {res.get('detector_quality', 'N/A')}\n"
            f"Квантовая эффективность: {res.get('quantum_efficiency', 'N/A')} %\n"
            f"Оценка эффективности: {res.get('efficiency_rating', 'N/A')}\n"
            f"Мертвое время: {res.get('dead_time_ns', 'N/A')} нс\n\n"
            "ВЫВОДЫ:\n" + self._generate_lab1_conclusions()
        )
        self.lab_data[1]['summary'] = summary

    def _generate_lab1_conclusions(self) -> str:
        res = self.lab_data[1].get('analysis_results', {})
        out = []
        dr = res.get('dark_count_rate')
        if dr is not None:
            out.append(f"• Частота темновых отсчетов {dr:.0f} Гц "
                       f"({'низкая — хорошо' if dr < 1000 else 'повышенная'}).")
        qe = res.get('quantum_efficiency')
        if qe is not None:
            out.append(f"• Квантовая эффективность {qe:.2f}% "
                       f"({'высокая' if qe > 15 else 'средняя/низкая'}).")
        out.append("• Детектор демонстрирует типичное для SPD поведение "
                   "с насыщением при высокой мощности.")
        out.append("• Мертвое время ограничивает максимальную скорость счета.")
        return "\n".join(out)
