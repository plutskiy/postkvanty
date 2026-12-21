from unittest.mock import Mock, patch

from emqos.labs.manager import LabWorkManager
from emqos.simulation.engine import SimulationEngine


def test_only_current_lab_collects_steps_and_reset_detaches_listener():
    engine = SimulationEngine()
    visualization = Mock()
    manager = LabWorkManager(engine, visualization)
    manager._show_lab_instructions = Mock()
    with patch("emqos.labs.manager.messagebox.showinfo"), patch(
        "emqos.labs.manager.messagebox.showerror"
    ):
        assert manager.start_lab_work(1)
        assert manager.start_lab_work(2)

    component = next(iter(engine.components.values()))
    component.performance_metrics["test_metric"].append(42)
    engine._notify_listeners("simulation_step", {"time": 1.0})

    assert manager.lab_data[1]["raw_data"] == {}
    assert manager.lab_data[2]["raw_data"]
    assert manager.lab_data[2]["raw_data"][f"{component.id}_test_metric"] == [
        {"time": 1.0, "value": 42}
    ]

    manager.reset_lab_progress(notify=False)
    assert manager._active_listener is None
    assert engine.event_listeners == []
