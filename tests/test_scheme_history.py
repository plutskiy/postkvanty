from unittest.mock import Mock, patch

from emqos.components.laser import LaserComponent
from emqos.labs.manager import LabWorkManager
from emqos.project import scheme_from_data, scheme_to_data
from emqos.simulation.engine import SimulationEngine
from emqos.ui.scheme_history import SchemeHistory


def test_snapshot_restores_appearance_and_is_independent():
    engine = SimulationEngine()
    laser = LaserComponent('laser', 10, 20)
    laser.label = 'Источник'
    laser.rotation = 90
    laser.mirrored = True
    engine.add_component(laser)
    snapshot = scheme_to_data(engine)
    laser.label = 'Изменено'
    laser.parameters['power'] = 999
    restored = scheme_from_data(snapshot).components['laser']
    assert (restored.label, restored.rotation, restored.mirrored) == ('Источник', 90, True)
    assert restored.parameters['power'] != 999


def test_lab_switch_preserves_scheme_and_progress():
    engine = SimulationEngine()
    manager = LabWorkManager(engine, Mock())
    manager._show_lab_instructions = Mock()
    with patch('emqos.labs.manager.messagebox.showinfo'):
        manager.start_lab_work(1)
        component = next(iter(engine.components.values()))
        component.x = 1234
        component.label = 'Мой элемент'
        manager.progress[1]['current_step'] = 1
        manager.start_lab_work(2)
        manager.start_lab_work(1)
    assert engine.components[component.id].x == 1234
    assert engine.components[component.id].label == 'Мой элемент'
    assert manager.progress[1]['current_step'] == 1


def test_history_undo_redo_branch_and_lab_isolation():
    app = SchemeHistory()
    app.simulation_engine = SimulationEngine()
    app.lab_manager = Mock(current_lab_work=1)
    app.status_message = Mock()
    app._restore_scheme = lambda data: app.simulation_engine.replace_scheme_from(scheme_from_data(data))
    app._history_begin()
    app.simulation_engine.add_component(LaserComponent('laser', 0, 0))
    app._history_record()
    app.undo_scheme()
    assert not app.simulation_engine.components
    app.redo_scheme()
    assert 'laser' in app.simulation_engine.components
    app.undo_scheme()
    app.simulation_engine.add_component(LaserComponent('other', 0, 0))
    app._history_record()
    app.redo_scheme()
    assert list(app.simulation_engine.components) == ['other']
    app.lab_manager.current_lab_work = 2
    app._history_select()
    app.undo_scheme()
    assert list(app.simulation_engine.components) == ['other']


def test_reset_to_template_can_be_undone():
    app = SchemeHistory()
    app.simulation_engine = SimulationEngine()
    app.lab_manager = LabWorkManager(app.simulation_engine, Mock())
    app.lab_manager._show_lab_instructions = Mock()
    with patch('emqos.labs.manager.messagebox.showinfo'):
        app.lab_manager.start_lab_work(1)
    app.status_message = Mock()
    app._restore_scheme = lambda data: app.simulation_engine.replace_scheme_from(scheme_from_data(data))
    app._history_begin()
    component = next(iter(app.simulation_engine.components.values()))
    original_x = component.x
    component.x = original_x + 500
    app._history_record()
    app.reset_lab_scheme()
    assert app.simulation_engine.components[component.id].x == original_x
    app.undo_scheme()
    assert app.simulation_engine.components[component.id].x == original_x + 500
