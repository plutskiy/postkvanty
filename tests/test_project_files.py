import json
from unittest.mock import Mock

import pytest

from emqos.components.laser import LaserComponent
from emqos.simulation.engine import SimulationEngine
from emqos.ui.project_files import ProjectFiles


@pytest.fixture
def application(monkeypatch):
    app = ProjectFiles()
    app.simulation_engine = SimulationEngine()
    app.simulation_engine.add_component(LaserComponent("laser_1", 0, 0))
    app.selected_component = "laser_1"
    for name in (
        "lab_manager", "visualization_engine", "_clear_props_frame", "no_selection_label",
        "_clear_metrics_frame", "no_metrics_label", "redraw_all", "analysis_combo",
        "update_component_list", "update_system_metrics", "sim_time_label", "step_label",
        "progress_bar", "status_indicator", "status_message",
    ):
        setattr(app, name, Mock())
    monkeypatch.setattr("tkinter.messagebox.askyesno", lambda *args: True)
    monkeypatch.setattr("tkinter.messagebox.showinfo", lambda *args: None)
    monkeypatch.setattr("tkinter.messagebox.showerror", lambda *args: pytest.fail(str(args)))
    return app


def test_new_project_empties_scheme(application):
    engine = application.simulation_engine
    application.new_project()
    assert application.simulation_engine is engine
    assert engine.components == {}
    assert engine.connections == []
    assert application.selected_component is None


def test_open_project_replaces_active_scheme(application, tmp_path, monkeypatch):
    engine = application.simulation_engine
    path = tmp_path / "next.emqos"
    path.write_text(json.dumps({
        "components": [{"id": "next", "type": "LaserComponent", "x": 4, "y": 2}],
        "connections": [],
    }), encoding="utf-8")
    monkeypatch.setattr("tkinter.filedialog.askopenfilename", lambda **kwargs: path)
    events = []
    engine.add_event_listener(lambda kind, data: events.append(kind))
    removed = engine.components["laser_1"]
    application.open_project()
    assert list(engine.components) == ["next"]
    assert application.selected_component is None
    removed.update_parameter("power", .002)
    assert "component_updated" not in events
    engine.components["next"].update_parameter("power", .002)
    assert "component_updated" in events


def test_failed_open_preserves_active_scheme(application, tmp_path, monkeypatch):
    engine = application.simulation_engine
    original = engine.components["laser_1"]
    original.update_parameter("power", .002)
    path = tmp_path / "invalid.emqos"
    path.write_text(json.dumps({
        "components": [{"id": "next", "type": "LaserComponent", "x": 4, "y": 2}],
        "connections": [["next", "output", "missing", "input"]],
    }), encoding="utf-8")
    monkeypatch.setattr("tkinter.filedialog.askopenfilename", lambda **kwargs: path)
    errors = []
    monkeypatch.setattr("tkinter.messagebox.showerror", lambda *args: errors.append(args))
    application.open_project()
    assert errors
    assert engine.components == {"laser_1": original}
    assert original.parameters["power"] == .002
