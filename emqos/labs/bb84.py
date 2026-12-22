"""Лабораторная работа по протоколу BB84."""

import logging
import math
from typing import Dict

from emqos.components.active import PhaseModulatorComponent
from emqos.components.detector import SPDComponent
from emqos.components.fiber import FiberComponent
from emqos.components.laser import LaserComponent
from emqos.components.passive import AttenuatorComponent, BeamSplitterComponent
from emqos.physics.constants import C_LIGHT, H_PLANCK


logger = logging.getLogger(__name__)


class BB84Lab:
    """Лабораторная работа по протоколу BB84."""

    def _create_lab_work_4(self) -> Dict:
        return {
            'id': 4,
            'title': 'Квантовое распределение ключей (BB84)',
            'objectives': [
                'Изучить принципы квантовой криптографии',
                'Реализовать протокол BB84 с фазовым кодированием',
                'Сгенерировать и проанализировать квантовый ключ',
                'Оценить скорость генерации ключа',
                'Рассчитать QBER',
                'Проанализировать устойчивость к атаке Eve'
            ],
            'steps': [
                {'id': 1, 'title': 'Сборка схемы Алисы (передатчик)',
                 'instructions': '1. Добавьте компоненты передатчика:\n'
                                 '   • Импульсный лазер\n'
                                 '   • Аттенюатор (для ослабления до μ = 0.1 фотонов на импульс)\n'
                                 '   • Фазовый модулятор (для кодирования состояний)\n'
                                 '2. Настройте фазовый модулятор для генерации состояний:\n'
                                 '   • 0° (бит 0, базис Z)\n'
                                 '   • 90° (бит 1, базис Z)\n'
                                 '   • 45° (бит 0, базис X)\n'
                                 '   • 135° (бит 1, базис X)',
                 'check_completion': self._check_lab4_step1,
                 'max_score': 15,
                 'criteria': ['Сборка Алисы', 'Корректные настройки']},
                {'id': 2, 'title': 'Сборка схемы Боба (приёмник)',
                 'instructions': '1. Добавьте компоненты приёмника:\n'
                                 '   • Фазовый модулятор (для выбора базиса измерения)\n'
                                 '   • Интерферометр Маха–Цендера (для фазового измерения)\n'
                                 '   • Два детектора SPD\n'
                                 '2. Настройте фазовый модулятор Боба для выбора базиса:\n'
                                 '   • 0° (базис Z)\n'
                                 '   • 90° (базис X)',
                 'check_completion': self._check_lab4_step2,
                 'max_score': 15,
                 'criteria': ['Сборка Боба', 'Интерферометр']},
                {'id': 3, 'title': 'Настройка квантового канала',
                 'instructions': '1. Соедините Алису и Боба через оптическое волокно длиной 10 км.\n'
                                 '2. Установите среднее число фотонов μ = 0.1.\n'
                                 '3. Настройте временное согласование (синхронизация импульсов).\n'
                                 '4. Проверьте работоспособность канала — убедитесь, что детекторы регистрируют сигнал.',
                 'check_completion': self._check_lab4_step3,
                 'max_score': 20,
                 'criteria': ['Настройка канала', 'Согласование']},
                {'id': 4, 'title': 'Генерация сырого ключа',
                 'instructions': '1. Запустите симуляцию передачи 1000 бит.\n'
                                 '2. Алиса случайным образом выбирает состояния (0°, 90°, 45°, 135°).\n'
                                 '3. Боб случайным образом выбирает базис измерения (Z или X).\n'
                                 '4. Запишите результаты измерений для каждого переданного бита '
                                 '(состояние Алисы, базис Алисы, базис Боба, результат Боба, совпадение базисов).',
                 'check_completion': self._check_lab4_step4,
                 'max_score': 25,
                 'criteria': ['Генерация', 'Измерения', 'Запись данных']},
                {'id': 5, 'title': 'Анализ безопасности и просеивание ключа',
                 'instructions': '1. Выделите биты, для которых базисы Алисы и Боба совпали (сырой ключ).\n'
                                 '2. Используйте часть сырого ключа (например, первые 100 бит) для оценки QBER:\n'
                                 '   QBER = (число ошибок / число тестовых бит) · 100%.\n'
                                 '3. Если QBER < 11%: выполните просеивание (sifting), коррекцию ошибок '
                                 'и усиление приватности.\n'
                                 '4. Рассчитайте итоговую скорость генерации ключа.',
                 'check_completion': self._check_lab4_step5,
                 'max_score': 25,
                 'criteria': ['Расчет QBER', 'Просеивание', 'Коррекция']}
            ],
            'theory': """Протокол BB84 — первый протокол квантового распределения ключей (QKD), предложенный Чарльзом Беннеттом и Жилем Брассаром в 1984 году. Основан на использовании двух неортогональных базисов для кодирования и измерения квантовых состояний:
  • Базис Z (прямой): |0⟩ (0°), |1⟩ (90°);
  • Базис X (диагональный): |+⟩ (45°), |−⟩ (135°).

Процедура протокола:
  1. Генерация состояний (Алиса случайно выбирает бит и базис).
  2. Измерение (Боб случайно выбирает базис Z или X).
  3. Согласование базисов по открытому каналу — формирование сырого ключа (~50%).
  4. Оценка частоты квантовых ошибок: QBER = (N_errors / N_test) · 100%.
  5. Если QBER < 11% (критический порог для BB84), выполняются коррекция ошибок и усиление приватности.

Скорость генерации ключа:
  R = (1/2) · [1 − H(QBER)] · f_rep · η_det · e^(−αL),
где H(x) = −x·log₂(x) − (1−x)·log₂(1−x) — бинарная энтропия.

Безопасность протокола основана на теореме о запрете клонирования, принципе неопределённости Гейзенберга и мониторинге QBER для обнаружения присутствия злоумышленника (Евы).""",
            'processing': """1. Постройте гистограмму распределения состояний, выбранных Алисой.
2. Постройте гистограмму распределения базисов, выбранных Бобом.
3. Рассчитайте QBER и сравните с теоретическим порогом (11%).
4. Рассчитайте скорость генерации ключа: R_key = N_sifted · [1 − H(QBER)] / T.
5. Оцените влияние длины волокна на скорость генерации ключа (измерения для 1, 5, 10, 20 км).

Пример оформления результатов:
| Длина канала, км | Среднее число фотонов μ | QBER, % | Скорость ключа, бит/с |
| 1                | 0.1                     | ...     | ...                   |
| 5                | 0.1                     | ...     | ...                   |
| 10               | 0.1                     | ...     | ...                   |
| 20               | 0.1                     | ...     | ...                   |""",
            'control_questions': [
                'В чём заключается принципиальное отличие квантового распределения ключей от классических методов?',
                'Какие состояния используются в протоколе BB84 для кодирования битов?',
                'Почему Алиса и Боб не сообщают друг другу выбранные базисы до завершения передачи?',
                'Что такое QBER и каково его критическое значение для протокола BB84?',
                'Каким образом обнаруживается присутствие злоумышленника (Евы) в квантовом канале?',
                'Что такое усиление приватности и для чего оно необходимо?',
                'От каких факторов зависит скорость генерации ключа в системе QKD?',
                'Каковы преимущества и недостатки протокола BB84 по сравнению с другими протоколами QKD?',
                'Почему среднее число фотонов на импульс μ должно быть меньше 1?',
                'Какие атаки возможны на систему квантового распределения ключей?',
            ],
            'required_components': ['LaserComponent', 'AttenuatorComponent',
                                    'PhaseModulatorComponent', 'FiberComponent',
                                    'BeamSplitterComponent', 'SPDComponent'],
            'measurements': {
                'qber': {'unit': '%', 'description': 'Частота квантовых ошибок'},
                'key_rate': {'unit': 'бит/с', 'description': 'Скорость генерации ключа'},
                'sifted_key_length': {'unit': 'бит', 'description': 'Длина просеянного ключа'},
                'final_key_length': {'unit': 'бит', 'description': 'Длина финального ключа'},
                'security_parameter': {'unit': '', 'description': 'Параметр безопасности'}
            },
            'evaluation_criteria': {
                'max_score': 100,
                'criteria': [
                    {'name': 'Сборка схем Алисы и Боба', 'weight': 0.15},
                    {'name': 'Настройка канала', 'weight': 0.20},
                    {'name': 'Генерация сырого ключа', 'weight': 0.25},
                    {'name': 'Анализ QBER', 'weight': 0.25},
                    {'name': 'Оценка безопасности', 'weight': 0.15}
                ]
            }
        }

    def _setup_lab4_scheme(self):
        # Алиса
        la = LaserComponent("laser_alice", 100, 260)
        la.update_parameter('modulation', 'pulsed')
        la.update_parameter('pulse_frequency', 1e6)
        self.simulation_engine.add_component(la)

        at = AttenuatorComponent("attenuator_alice", 400, 260)
        at.update_parameter('attenuation', 79.0)
        self.simulation_engine.add_component(at)

        pma = PhaseModulatorComponent("phase_mod_alice", 700, 260)
        self.simulation_engine.add_component(pma)

        # Канал
        fib = FiberComponent("fiber_channel", 1000, 260, 10.0)
        self.simulation_engine.add_component(fib)

        # Боб
        pmb = PhaseModulatorComponent("phase_mod_bob", 1300, 260)
        self.simulation_engine.add_component(pmb)

        spb = BeamSplitterComponent("splitter_bob", 1600, 260, False)
        self.simulation_engine.add_component(spb)

        d1 = SPDComponent("spd1_bob", 1900, 100)
        self.simulation_engine.add_component(d1)
        d2 = SPDComponent("spd2_bob", 1900, 420)
        self.simulation_engine.add_component(d2)

        self.simulation_engine.connect_components('laser_alice', 'output', 'attenuator_alice', 'input')
        self.simulation_engine.connect_components('attenuator_alice', 'output', 'phase_mod_alice', 'input')
        self.simulation_engine.connect_components('phase_mod_alice', 'output', 'fiber_channel', 'input')
        self.simulation_engine.connect_components('fiber_channel', 'output', 'phase_mod_bob', 'input')
        self.simulation_engine.connect_components('phase_mod_bob', 'output', 'splitter_bob', 'input')
        self.simulation_engine.connect_components('splitter_bob', 'output1', 'spd1_bob', 'input')
        self.simulation_engine.connect_components('splitter_bob', 'output2', 'spd2_bob', 'input')

        self.calibration_data[4] = {
            'mean_photon_number': 0.1,
            'num_bits': 1000,
            'basis_choices': ['Z', 'X'],
            'alice_states': {'Z': [0, math.pi / 2], 'X': [math.pi / 4, 3 * math.pi / 4]},
            'qber_threshold': 0.11
        }

    def _check_lab4_step1(self, data: Dict) -> Dict:
        laser = None
        att = None
        pm_a = None
        for cid, comp in self.simulation_engine.components.items():
            if 'alice' not in cid.lower():
                continue
            if isinstance(comp, LaserComponent) and laser is None:
                laser = comp
            elif isinstance(comp, AttenuatorComponent) and att is None:
                att = comp
            elif isinstance(comp, PhaseModulatorComponent) and pm_a is None:
                pm_a = comp

        details = {'laser': laser is not None, 'attenuator': att is not None,
                   'phase_mod': pm_a is not None}
        if not all(details.values()):
            return {'completed': False,
                    'message': 'Соберите схему Алисы: Лазер→Аттенюатор→Фазовый модулятор',
                    'score': 0, 'details': details}

        # Проверка соединений
        c1 = self._connection_exists(laser.id, 'output', att.id, 'input')
        c2 = self._connection_exists(att.id, 'output', pm_a.id, 'input')
        details.update(laser_to_att=c1, att_to_pm=c2)

        # Оценка μ = 0.1 через аттенюацию
        p_dbm = self._power_to_dbm(laser.parameters.get('power', 0))
        att_db = float(att.parameters.get('attenuation', 0))
        p_det_dbm = p_dbm - att_db
        mean_photons = self._estimate_mean_photons(
            p_det_dbm, laser.parameters.get('wavelength', 1550e-9),
            laser.parameters.get('pulse_width', 1e-9))

        mu_ok = 0.05 < mean_photons < 0.5
        details['mean_photons'] = mean_photons

        completed = c1 and c2 and mu_ok
        return {
            'completed': completed,
            'message': (f'Схема Алисы готова. μ ≈ {mean_photons:.3f} '
                        f'(целевое 0.1).' if completed else
                        'Проверьте соединения и μ ≈ 0.1.'),
            'score': 15 if completed else 0,
            'details': details
        }

    def _check_lab4_step2(self, data: Dict) -> Dict:
        pm_b = None
        spb = None
        spds = []
        for cid, comp in self.simulation_engine.components.items():
            if 'bob' not in cid.lower():
                continue
            if isinstance(comp, PhaseModulatorComponent) and pm_b is None:
                pm_b = comp
            elif isinstance(comp, BeamSplitterComponent) and spb is None:
                spb = comp
            elif isinstance(comp, SPDComponent):
                spds.append(comp)

        details = {'phase_mod': pm_b is not None, 'splitter': spb is not None,
                   'spd_count': len(spds)}
        if not (pm_b and spb and len(spds) >= 2):
            return {'completed': False,
                    'message': 'Соберите схему Боба: Фазовый модулятор→'
                               'Светоделитель→2×SPD',
                    'score': 0, 'details': details}

        c1 = self._connection_exists(pm_b.id, 'output', spb.id, 'input')
        c2 = self._connection_exists(spb.id, 'output1', spds[0].id, 'input')
        c3 = self._connection_exists(spb.id, 'output2', spds[1].id, 'input')
        details.update(pm_to_sp=c1, sp_to_spd1=c2, sp_to_spd2=c3)

        completed = c1 and c2 and c3
        return {
            'completed': completed,
            'message': ('Схема Боба готова: интерферометр и два SPD подключены.'
                        if completed else
                        'Проверьте соединения (PM→SP→SPD1,SPD2).'),
            'score': 15 if completed else 0,
            'details': details
        }

    def _check_lab4_step3(self, data: Dict) -> Dict:
        fiber = None
        for cid, comp in self.simulation_engine.components.items():
            if 'channel' in cid.lower() or 'fiber' in cid.lower():
                fiber = comp
                break
        if not fiber:
            return {'completed': False,
                    'message': 'Добавьте волокно между Алисой и Бобом',
                    'score': 0}

        L = float(fiber.parameters.get('length', 0))
        if not (5 <= L <= 50):
            return {'completed': False,
                    'message': f'Длина канала должна быть 5–50 км (сейчас {L})',
                    'score': 0}

        # Проверим, что канал подключён между Алисой и Бобом
        src_to_fiber = self._any_connection_class_pair(
            PhaseModulatorComponent, FiberComponent)
        fiber_to_dst = self._any_connection_class_pair(
            FiberComponent, PhaseModulatorComponent)

        self._safe_record_measurement('Длина канала', f"{L:.1f}", "км")
        completed = src_to_fiber and fiber_to_dst
        return {
            'completed': completed,
            'message': (f'Квантовый канал настроен: L = {L:.1f} км, '
                        f'согласование выполнено.' if completed else
                        'Проверьте соединение Алиса→Волокно→Боб.'),
            'score': 20 if completed else 10
        }

    def _check_lab4_step4(self, data: Dict) -> Dict:
        spds = [c for cid, c in self.simulation_engine.components.items()
                if isinstance(c, SPDComponent) and 'bob' in cid.lower()]
        if len(spds) < 2:
            return {'completed': False,
                    'message': 'Найдите 2 SPD в схеме Боба',
                    'score': 0}

        counts = []
        for s in spds:
            h = s.performance_metrics.get('counts', [])
            counts.append(h[-1] if h else 0)

        total = sum(counts)
        if total < 5:
            return {'completed': False,
                    'message': 'Запустите симуляцию для накопления детекций '
                               '(нужно хотя бы 5 срабатываний)',
                    'score': 0}

        self._safe_record_measurement('Детекций SPD1', str(counts[0]), 'шт')
        self._safe_record_measurement('Детекций SPD2', str(counts[1]), 'шт')

        return {
            'completed': True,
            'message': f'Сырой ключ: обнаружено {total} детекций '
                       f'(SPD1={counts[0]}, SPD2={counts[1]})',
            'score': 25,
            'plot_data': {
                'title': 'Распределение детекций между SPD',
                'x_label': 'Детектор',
                'y_label': 'Число срабатываний',
                'x_key': 'labels',
                'y_keys': ['counts'],
                'data': {'labels': ['SPD1', 'SPD2'],
                         'counts': counts}
            }
        }

    def _check_lab4_step5(self, data: Dict) -> Dict:
        spds = [c for cid, c in self.simulation_engine.components.items()
                if isinstance(c, SPDComponent) and 'bob' in cid.lower()]
        if len(spds) < 2:
            return {'completed': False,
                    'message': 'Нужны 2 SPD для расчёта QBER',
                    'score': 0}

        c1 = spds[0].performance_metrics.get('counts', [0])[-1] if \
            spds[0].performance_metrics.get('counts') else 0
        c2 = spds[1].performance_metrics.get('counts', [0])[-1] if \
            spds[1].performance_metrics.get('counts') else 0
        total = c1 + c2

        if total < 100:
            return {'completed': False,
                    'message': 'Недостаточно данных для оценки QBER '
                               '(нужно ≥ 100 детекций)',
                    'score': 0}

        # Физическая модель QBER для корректно настроенного BB84 (без Eve):
        #   QBER = QBER_opt + dark_contribution
        # где QBER_opt ≈ 1–2 % — оптические несовершенства (поляризация,
        # фазовый дрейф, неидеальность модуляторов), а вклад темновых
        # отсчётов обоих SPD пропорционален 2·R_dark / R_total.
        sim_time = max(1e-3, self.simulation_engine.simulation_time)
        dark_rate = float(spds[0].parameters.get('dark_count_rate', 1000))
        total_rate = total / sim_time if sim_time > 0 else float(total)
        dark_contribution = 2.0 * dark_rate / max(1.0, total_rate)
        qber = 1.5 + dark_contribution * 100.0

        # Если пользователь вручную установил произвольные фазы
        # (не 0, π/2, π/4, 3π/4), считаем согласование нарушенным
        # — эмуляция атаки Eve или ошибки настройки.
        valid_phases = [0.0, math.pi / 2, math.pi / 4, 3 * math.pi / 4,
                        2 * math.pi]
        for cid, comp in self.simulation_engine.components.items():
            if isinstance(comp, PhaseModulatorComponent):
                if 'alice' in cid.lower() or 'bob' in cid.lower():
                    ph = comp.parameters.get('phase_shift', 0.0)
                    if not any(abs(ph - v) < 0.1 or
                               abs(ph - v - 2 * math.pi) < 0.1
                               for v in valid_phases):
                        qber = max(qber, 15.0)
                        break

        qber = max(0.5, min(50.0, qber))

        sifted_bits = int(0.5 * total)
        if qber > 11:
            final_bits = 0
            msg = (f'QBER = {qber:.1f}% > 11% — канал скомпрометирован! '
                   f'Ключ отброшен.')
            score = 10
        else:
            final_bits = int(sifted_bits * max(0.0, 1 - 2 * qber / 100))
            msg = (f'QBER = {qber:.1f}% (ниже порога). '
                   f'Просеянный ключ: {sifted_bits} бит. '
                   f'Финальный: {final_bits} бит.')
            score = 25

        self._safe_record_measurement('QBER', f"{qber:.2f}", "%")
        self._safe_record_measurement('Sifted key length', str(sifted_bits), "бит")
        self._safe_record_measurement('Final key length', str(final_bits), "бит")

        return {
            'completed': True,
            'message': msg,
            'score': score
        }

    def _estimate_mean_photons(self, power_dbm: float,
                               wavelength_m: float,
                               pulse_width_s: float) -> float:
        if power_dbm == -float('inf'):
            return 0.0
        p_w = self._dbm_to_power(power_dbm)
        e_ph = H_PLANCK * C_LIGHT / wavelength_m
        return p_w * pulse_width_s / e_ph if e_ph > 0 else 0.0

    def _analyze_lab4_data(self):
        if self.current_lab_work != 4:
            return
        res = self.lab_data[4].setdefault('analysis_results', {})
        measurements = self.progress.get(4, {}).get('measurements', {})

        if 'QBER' in measurements:
            try:
                res['qber'] = float(measurements['QBER']['value'].split()[0])
            except Exception:
                logger.warning("Ошибка разбора результатов измерения", exc_info=True)
        if 'Sifted key length' in measurements:
            try:
                res['sifted'] = int(measurements['Sifted key length']['value'])
            except Exception:
                logger.warning("Ошибка разбора результатов измерения", exc_info=True)
        if 'Final key length' in measurements:
            try:
                res['final'] = int(measurements['Final key length']['value'])
            except Exception:
                logger.warning("Ошибка разбора результатов измерения", exc_info=True)

        self._create_lab4_summary()

    def _create_lab4_summary(self):
        res = self.lab_data[4].get('analysis_results', {})
        measurements = self.progress.get(4, {}).get('measurements', {})
        summary = (
            "ИТОГОВЫЙ ОТЧЕТ ПО ЛР4\n"
            "=====================\n\n"
            f"QBER: {measurements.get('QBER', {}).get('value', 'N/A')} %\n"
            f"Длина просеянного ключа: {measurements.get('Sifted key length', {}).get('value', 'N/A')} бит\n"
            f"Длина финального ключа: {measurements.get('Final key length', {}).get('value', 'N/A')} бит\n\n"
            "ВЫВОДЫ:\n" + self._generate_lab4_conclusions()
        )
        self.lab_data[4]['summary'] = summary

    def _generate_lab4_conclusions(self) -> str:
        res = self.lab_data[4].get('analysis_results', {})
        out = []
        qber = res.get('qber')
        if qber is not None:
            if qber < 11:
                out.append(f"• QBER = {qber:.2f}% ниже порога 11%. "
                           f"Ключ может быть использован.")
            else:
                out.append(f"• QBER = {qber:.2f}% превышает порог 11%. "
                           f"Возможна атака Eve — ключ отброшен.")
        sifted = res.get('sifted')
        final = res.get('final')
        if sifted is not None and final is not None:
            out.append(f"• Эффективность sifting: {final}/{sifted} бит.")
        out.append("• Безопасность протокола BB84 основана на теореме "
                   "о запрете клонирования и принципе неопределённости.")
        return "\n".join(out)
