from unittest.mock import Mock, patch

import pytest

from emqos.labs.manager import LabWorkManager
from emqos.simulation.engine import SimulationEngine


def _make_manager():
    engine = SimulationEngine()
    visualization = Mock()
    manager = LabWorkManager(engine, visualization)
    manager._show_lab_instructions = Mock()
    return manager


def test_all_four_labs_registered_with_expected_structure():
    manager = _make_manager()
    assert sorted(manager.lab_works.keys()) == [1, 2, 3, 4]

    expected_questions = {1: 7, 2: 7, 3: 8, 4: 10}
    for lab_id, q_count in expected_questions.items():
        lab = manager.lab_works[lab_id]
        assert len(lab["steps"]) == 5
        assert len(lab["theory"]) > 150
        assert "processing" in lab and len(lab["processing"]) > 80
        assert "control_questions" in lab
        assert len(lab["control_questions"]) == q_count
        assert all(isinstance(q, str) and q.strip().endswith("?") for q in lab["control_questions"])


@pytest.mark.parametrize("lab_id", [1, 2, 3, 4])
def test_generate_report_includes_processing_and_control_questions(lab_id):
    manager = _make_manager()
    with patch("emqos.labs.manager.messagebox.showinfo"), patch(
        "emqos.labs.manager.messagebox.showerror"
    ):
        assert manager.start_lab_work(lab_id, "Иванов И.И.", "ИБ-101")

    report = manager.generate_report(lab_id)
    assert "ОБРАБОТКА РЕЗУЛЬТАТОВ ИЗМЕРЕНИЙ:" in report
    assert "КОНТРОЛЬНЫЕ ВОПРОСЫ:" in report
    first_question = manager.lab_works[lab_id]["control_questions"][0]
    assert first_question in report
